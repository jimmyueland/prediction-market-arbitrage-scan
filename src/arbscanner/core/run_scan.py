import asyncio
from arbscanner.adapters.kalshi import fetch_kalshi_contracts_live
from arbscanner.adapters.polymarket import fetch_polymarket_contracts_live
from arbscanner.core.match import bucket_by_event, is_true_complement
from arbscanner.core.price import sweep_buy_price
from arbscanner.core.fees import fees_per_dollar
from arbscanner.core.edge import compute_edge
from arbscanner.utils.logging import get_logger
from arbscanner.llm.canonicalize import canonicalize_event

log = get_logger("scan")

async def scan_once(cfg: dict):
    q = float(cfg.get("target_payout", 5000))
    latency_buffer_cents = float(cfg.get("latency_buffer_cents", 0.2))
    venues_cfg = cfg.get("venues", {})

    # 1) Fetch live contracts from both venues
    kal, poly = await asyncio.gather(
        fetch_kalshi_contracts_live(q),
        fetch_polymarket_contracts_live(q),
    )

    log.info(f"fetched {len(kal)} kalshi and {len(poly)} polymarket contracts")    

    # 2) LLM canonicalization: assign a shared event_key to each contract
    all_contracts = []
    for c in kal + poly:
        try:
            info = canonicalize_event(c.title, c.description, c.venue)
            event_key = info["event_key"]
            rules_hash = info.get("rules_hash") or event_key
        except Exception as e:
            # Fallback if LLM fails for some reason
            event_key = getattr(c, "event_key", c.title)
            rules_hash = getattr(c, "rules_hash", event_key)
            log.info(f"LLM canonicalization failed for {c.venue} / {c.market_id}: {e}")

        c.event_key = event_key
        c.rules_hash = rules_hash
        all_contracts.append(c)

    log.info(f"canonicalized {len(all_contracts)} contracts; bucketing by event_key...")

    # 3) Bucket by event_key (across both venues)
    buckets = bucket_by_event(all_contracts)
    opps = []

    # 4) For each event, try Kalshi vs Polymarket complement pairs
    for ek, contracts in buckets.items():
        kalshi = [c for c in contracts if c.venue == "kalshi"]
        polym = [c for c in contracts if c.venue == "polymarket"]

        for a in kalshi:
            for b in polym:
                if not is_true_complement(a, b):
                    continue

                # Try both orientations and keep the better YES/NO combo
                combos = []
                for yes_leg, no_leg in ((a, b), (b, a)):
                    try:
                        py = sweep_buy_price(yes_leg.liq, q)
                        pn = sweep_buy_price(no_leg.liq, q)
                    except Exception as e:
                        log.info(f"depth fail: {e}")
                        continue

                    fy = fees_per_dollar(venues_cfg.get(yes_leg.venue, {}))
                    fn = fees_per_dollar(venues_cfg.get(no_leg.venue, {}))
                    edge = compute_edge(py, pn, fy, fn, latency_buffer_cents)
                    combos.append((edge, yes_leg, no_leg, py, pn, fy, fn))

                if not combos:
                    continue

                edge, yleg, nleg, py, pn, fy, fn = max(combos, key=lambda x: x[0])

                min_edge = float(cfg.get("min_edge", 0.01))
                if edge >= min_edge:
                    opps.append(
                        {
                            "event_key": ek,
                            "candidate_leg": yleg.outcome_key,
                            "edge": round(edge, 4),
                            "legs": {
                                "YES": {
                                    "venue": yleg.venue,
                                    "market_id": yleg.market_id,
                                    "avg_fill_price": round(py, 4),
                                },
                                "NO": {
                                    "venue": nleg.venue,
                                    "market_id": nleg.market_id,
                                    "avg_fill_price": round(pn, 4),
                                },
                            },
                        }
                    )

    log.info(f"found {len(opps)} opportunities")
    return sorted(opps, key=lambda x: -x["edge"])

