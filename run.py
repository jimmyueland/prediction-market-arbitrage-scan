import os, sys, asyncio, orjson

# Add ./src to the module search path
THIS_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.join(THIS_DIR, "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from arbscanner.core.run_scan import scan_once

CFG = {
    "target_payout": 5000,          # $ of $1-payout you want to quote
    "min_edge": 0.01,               # 1% threshold for now
    "latency_buffer_cents": 0.2,    # conservative buffer
    "venues": {
        "kalshi": {"taker_fee_bps": 0, "settle_fee_bps": 0, "profit_fee_bps": 0},
        "polymarket": {"taker_fee_bps": 0, "settle_fee_bps": 0, "profit_fee_bps": 0},
    }
}

if __name__ == "__main__":
    opps = asyncio.run(scan_once(CFG))
    import orjson
    print(orjson.dumps(opps, option=orjson.OPT_INDENT_2).decode())
