from .schema import LiquiditySnapshot

def sweep_buy_price(liq: LiquiditySnapshot, size: float) -> float:
    """
    Buy $size payout by lifting asks (VWAP).
    DepthLevel.size is in $1-payout notional.
    """
    remain = size
    spent = 0.0
    for lvl in liq.asks:
        if remain <= 0:
            break
        take = min(remain, lvl.size)
        spent += take * lvl.price
        remain -= take
    if remain > 0:
        raise ValueError("Not enough ask depth to fill desired size")
    return spent / size
