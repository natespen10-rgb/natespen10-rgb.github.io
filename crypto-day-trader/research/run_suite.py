"""Reproduces the Phase 9 research results in docs/RESEARCH_RESULTS.md.

  python run_suite.py DATA_DIR    (DATA_DIR = Binance monthly 1h kline zips for BTCUSDT and ETHUSDT)
"""
import itertools
import sys
import warnings

from backtest import P, build, fmt, load_klines, simulate

warnings.filterwarnings("ignore")
IS, OOS = ("2020-01-01", "2024-01-01"), ("2024-01-01", "2026-11-01")
TFS = {"1h": dict(entry_tf="1h", mid_tf="4h", major_tf="1D"), "4h": dict(entry_tf="4h", mid_tf="1D", major_tf="1W")}

data = {s: load_klines(sys.argv[1], s) for s in ("BTCUSDT", "ETHUSDT")}

print("== 1. Gross edge vs Kraken Tier 1 costs ==")
for tf, kw in TFS.items():
    for label, fees in [("gross", dict(fee_maker=0, fee_taker=0, slip_pct=0, max_cost_r=99)),
                        ("kraken_t1_nofilter", dict(max_cost_r=99)), ("kraken_t1_filter0.3", {})]:
        p = P(**kw, **fees)
        for s, df in data.items():
            sig = build(df, p)
            print(tf, label, s, "IS ", fmt(simulate(sig, p, *IS)))
            print(tf, label, s, "OOS", fmt(simulate(sig, p, *OOS)))

print("\n== 2. 4h parameter grid (96 configs), Kraken Tier 1 ==")
rows = []
for rr, trail, ms, am, sl, mc in itertools.product([2.0, 3.0], [False, True], [70, 80, 90], [2.0, 3.0], [10, 20], [0.3, 99]):
    p = P(**TFS["4h"], rr=rr, use_trail=trail, trail_r=1.5, trail_atr=3.0, min_score=ms, atr_mult=am, swing_len=sl, max_cost_r=mc)
    res = {}
    for s, df in data.items():
        sig = build(df, p)
        res[s] = (simulate(sig, p, *IS), simulate(sig, p, *OOS))
    rows.append(res)
is_pos = sum(all(r[s][0]["net"] > 0 for s in r) for r in rows)
oos_pos = sum(all(r[s][1]["net"] > 0 for s in r) for r in rows)
print(f"profitable on both coins: in-sample {is_pos}/{len(rows)}, out-of-sample {oos_pos}/{len(rows)}")
