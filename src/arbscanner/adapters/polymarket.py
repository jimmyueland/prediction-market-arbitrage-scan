import httpx
from typing import List

from arbscanner.core.schema import Contract, LiquiditySnapshot, DepthLevel
# If the line above ever fails, use the relative import instead:
# from ..core.schema import Contract, LiquiditySnapshot, DepthLevel

POLYMARKET_MARKETS_URL = "https://gamma-api.polymarket.com/markets"


async def fetch_polymarket_contracts_live(target_q: float) -> List[Contract]:
    """
    Very simple live Polymarket adapter:
    - Calls the public gamma markets endpoint
    - Keeps only markets that have at least one outcome
    - Builds Contract objects with empty liquidity (bids/asks = [])
    """

    params = {
        "limit": 200,
        "closed": False,
    }

    resp = httpx.get(POLYMARKET_MARKETS_URL, params=params, timeout=10.0)
    resp.raise_for_status()
    data = resp.json()

    print(f"[polymarket adapter] raw markets from API: {len(data)}")

    contracts: List[Contract] = []

    for m in data:
        title = m.get("question") or m.get("title") or ""
        desc = m.get("description") or ""
        market_id = str(m.get("slug") or m.get("id") or m.get("market_hash") or "")

        outcomes = m.get("outcomes") or []
        if not outcomes:
            continue

        # Empty liquidity snapshot for now
        liq = LiquiditySnapshot(
            venue="polymarket",
            bids=[],
            asks=[],
        )

        outcome0 = outcomes[0]
        outcome_key = outcome0.lower() if isinstance(outcome0, str) else str(outcome0)

        # Always provide a string event_key so Pydantic is happy
        default_event_key = (
            market_id
            or (title.lower() if title else "polymarket_unknown")
        )

        c = Contract(
            venue="polymarket",
            market_id=market_id,
            contract_id=f"{market_id}::{outcome_key}",
            title=title,
            description=desc,
            resolution_source=m.get("resolution_source") or "Polymarket",
            resolution_time_iso=m.get("endDate") or m.get("endsAt"),
            outcome_type="binary",
            outcome_key=outcome_key,
            event_key=default_event_key,
            rules_blob=desc,
            rules_hash="",
            tick_size=0.01,
            liq=liq,
        )

        contracts.append(c)

    print(f"[polymarket adapter] built {len(contracts)} Contract objects")

    return contracts
