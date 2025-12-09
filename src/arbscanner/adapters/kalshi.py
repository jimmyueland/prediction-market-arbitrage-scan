from ..core.schema import Contract, LiquiditySnapshot, DepthLevel
from ..core.normalize import canonical_event_key, fingerprint_rules
import httpx

async def fetch_kalshi_contracts(target_q: float) -> list[Contract]:
    # MOCK: One candidate-specific YES (Cuomo)
    event_key = canonical_event_key(
        jurisdiction="NYC",
        office="Mayor",
        year="2025",
        resolution_source="NYC Board of Elections"
    )
    rules_blob = "NYC BOE certification – winner market rules v1"
    rules_hash = fingerprint_rules(rules_blob, "NYC Board of Elections")

    # A small, realistic ask ladder (to BUY we lift asks)
    asks = [
        DepthLevel(price=0.62, size=1000),
        DepthLevel(price=0.63, size=3000),
        DepthLevel(price=0.64, size=5000),
    ]

    c = Contract(
        venue="kalshi",
        market_id="kal:nyc_mayor_2025_winner",
        contract_id="kal:nyc_mayor_2025_winner|candidate=andrew cuomo",
        title="NYC Mayor 2025 — Andrew Cuomo to be certified winner",
        description="Pays $1 if NYC BOE certifies Andrew Cuomo winner of 2025 NYC Mayoral election.",
        resolution_source="NYC Board of Elections",
        resolution_time_iso=None,
        outcome_type="multi",
        outcome_key="winner|candidate=andrew cuomo",
        event_key=event_key,
        rules_blob=rules_blob,
        rules_hash=rules_hash,
        tick_size=0.01,
        liq=LiquiditySnapshot(venue="kalshi", bids=[], asks=asks),
    )
    return [c]

async def fetch_kalshi_contracts_live(target_q: float) -> list[Contract]:
    """
    Use Kalshi's public market data API and return a list of Contract objects.

    v1 (diagnostic version):
    - Call the public /markets endpoint
    - Don't over-filter: we keep most markets
    - Try several possible fields for a YES price (yes_ask, yes_bid)
    - If we can't find a price, fall back to 0.50 so we at least get a contract

    This is mainly to prove plumbing / structure. We'll refine pricing and
    filtering once we see how the real Kalshi JSON looks for you.
    """
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            "https://api.elections.kalshi.com/trade-api/v2/markets",
            params={"status": "open", "limit": 50},
        )
        resp.raise_for_status()
        data = resp.json()

    markets = data.get("markets", [])
    contracts: list[Contract] = []

    for m in markets:
        # --- Try to infer a YES price in cents from a few possible fields ---
        yes_price_cents = None

        # Some Kalshi APIs expose yes_ask / yes_bid instead of yes_price
        for key in ("yes_price", "yes_ask", "yes_bid"):
            val = m.get(key)
            if isinstance(val, (int, float)):
                yes_price_cents = val
                break

        if yes_price_cents is None:
            # As a fallback, assume a mid price of 0.50 so we still get a contract.
            yes_price = 0.50
        else:
            yes_price = yes_price_cents / 100.0  # cents → dollars per $1 payout

        ticker = m.get("ticker") or ""
        title = m.get("title") or ""
        subtitle = m.get("subtitle") or ""
        event_ticker = m.get("event_ticker") or ticker

        # Simple event key for now: event_ticker
        event_key = event_ticker

        rules_blob = m.get("rules") or ""
        resolution_source = "Kalshi"
        rules_hash = fingerprint_rules(rules_blob, resolution_source)

        # Simple liquidity: one ask at yes_price with size target_q
        asks = [DepthLevel(price=yes_price, size=target_q)]
        liq = LiquiditySnapshot(
            venue="kalshi",
            bids=[],
            asks=asks,
            amm=None,
        )

        c = Contract(
            venue="kalshi",
            market_id=ticker,
            contract_id=ticker,
            title=title,
            description=subtitle,
            resolution_source=resolution_source,
            resolution_time_iso=m.get("expiration_time"),
            outcome_type="binary",
            outcome_key="yes",
            event_key=event_key,
            rules_blob=rules_blob,
            rules_hash=rules_hash,
            tick_size=0.01,
            liq=liq,
        )

        contracts.append(c)

    return contracts

