from pydantic import BaseModel
from typing import Literal, Optional, List, Dict

OutcomeType = Literal["binary", "multi"]

class DepthLevel(BaseModel):
    price: float  # price per $1 payout
    size: float   # $1-payout notional available at this price

class LiquiditySnapshot(BaseModel):
    venue: Literal["kalshi", "polymarket"]
    # orderbook perspective (what's resting)
    bids: List[DepthLevel] = []  # people willing to buy from you
    asks: List[DepthLevel] = []  # people willing to sell to you
    # if an AMM is used later, we’ll store params here
    amm: Optional[Dict] = None

class Contract(BaseModel):
    venue: Literal["kalshi", "polymarket"]
    market_id: str
    contract_id: str
    title: str
    description: str
    resolution_source: str
    resolution_time_iso: Optional[str]
    outcome_type: OutcomeType
    # Examples:
    #   "winner|candidate=andrew cuomo"
    #   "winner|field_except=andrew cuomo"
    #   "yes" / "no" (for pure binary with explicit YES/NO legs)
    outcome_key: str
    # Canonical key that lets us match contracts across venues
    event_key: str
    # Raw rules blob & its hash (to ensure same resolution rules)
    rules_blob: str
    rules_hash: str
    tick_size: float
    # Optional mids (not required for executable pricing)
    price_yes_mid: Optional[float] = None
    price_no_mid: Optional[float] = None
    # Depth snapshot for executable pricing
    liq: LiquiditySnapshot
