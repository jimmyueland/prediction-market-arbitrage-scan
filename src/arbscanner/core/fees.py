# src/arbscanner/core/fees.py

def all_in_fees_bps(venue_cfg: dict) -> float:
    """
    Sum your fee components in basis points (bps).
    Example config keys: taker_fee_bps, settle_fee_bps, profit_fee_bps
    """
    taker  = float(venue_cfg.get("taker_fee_bps", 0))
    settle = float(venue_cfg.get("settle_fee_bps", 0))
    profit = float(venue_cfg.get("profit_fee_bps", 0))
    return taker + settle + profit


def fees_per_dollar(venue_cfg: dict) -> float:
    """
    Convert bps to $ per $1 payout.
    100 bps = 1% = $0.01 per $1 payout.
    """
    return all_in_fees_bps(venue_cfg) / 10000.0
