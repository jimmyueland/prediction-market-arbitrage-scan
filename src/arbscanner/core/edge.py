# src/arbscanner/core/edge.py

def compute_edge(price_yes: float, price_no: float, fee_yes: float, fee_no: float, latency_buffer_cents: float) -> float:
    """
    Compute after-fee edge for a yes/no arbitrage pair.

    price_yes: VWAP price of the YES leg per $1 payout
    price_no: VWAP price of the NO leg per $1 payout
    fee_yes / fee_no: fee per dollar payout on each venue
    latency_buffer_cents: additional buffer in cents (e.g., 0.2 for 0.2¢)
    """
    # Convert buffer from cents to dollars
    buffer = latency_buffer_cents / 100.0

    # Total cost of both sides after fees and buffer
    total_cost = price_yes + price_no + fee_yes + fee_no + buffer

    # Edge = 1 - total_cost (the "free" value you lock in)
    edge = 1.0 - total_cost
    return edge
