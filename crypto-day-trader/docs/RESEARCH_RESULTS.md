# Phase 9 research results: CryptoDayTrader v1.0 (Dec 2, 2026)

**Verdict: rejected for live trading on Kraken Tier 1 spot fees.** No configuration showed an edge that held up out-of-sample after costs.

These are **backtest results**, not paper or live results. They come from an offline replica of the Pine strategy (`research/backtest.py`) run on Binance spot BTCUSDT and ETHUSDT 1h data from Jan 2020 to Oct 2026, used as a proxy for Kraken prices. The fill model is conservative: market entry at the next bar's open plus slippage, a stop wins if the stop and target are both touched in the same bar, maker fee on targets and taker fee on stops. **In-sample (IS)** is 2020–2023; **out-of-sample (OOS)** is Jan 2024 to Oct 2026. Kraken Tier 1 fees are 0.40% maker and 0.80% taker, plus 0.05% slippage per fill. Risk is 1% per trade on $300.

A TradingView cross-check of the 1h default on KRAKEN:BTCUSD over Dec 2025 to Dec 2026 gave 0 trades with the cost filter on and 1 trade (−$2.92) with it off. The replica gives the same picture: almost no trades, with hundreds of setups blocked by the cost filter.

## 1. Do the signals have an edge before costs?
| Entries | Coin | IS profit factor | OOS profit factor | Trades/yr |
|---|---|---|---|---|
| 1h | BTC | 1.07 | 1.22 | ~40 |
| 1h | ETH | 0.97 | 0.88 | ~25–45 |
| 4h | BTC | 1.65 | 1.27 | ~12 |
| 4h | ETH | 1.79 | **0.78** | ~12 |

1h entries have essentially no edge even with zero fees. 4h entries showed some edge in 2020–2023, but it faded or reversed in 2024–2026.

## 2. After Kraken Tier 1 costs
| Entries | Cost filter | BTC OOS | ETH OOS |
|---|---|---|---|
| 1h | off | −37% (PF 0.33) | −27% (PF 0.35) |
| 1h | 0.30R (default) | 1 trade in 34 months | 1 trade in 34 months |
| 4h | off | −5% (PF 0.74) | −12% (PF 0.46) |
| 4h | 0.30R | −3%, 3 trades | −5%, 10 trades (PF 0.36) |

At 1h, costs consume about 0.6–1.0R per trade.

## 3. Parameter sensitivity (4h, 96 configurations)
The grid varied risk:reward (2, 3), trailing stop (off, on), minimum score (70, 80, 90), ATR stop multiplier (2, 3), swing lookback (10, 20) and cost filter (0.3, off).
- **90 of 96** configurations were profitable on both coins **in-sample**.
- **0 of 96** were profitable on both coins **out-of-sample**.
- The best in-sample configuration (score ≥ 90, wider stops) had IS profit factors of 2.4–3.5, then OOS profit factors of **0.49–0.64 on BTC**.

This is the classic overfitting pattern: settings tuned to one period don't carry over to the next. The trade counts (5–9 per year) are also too small to separate skill from luck.

## 4. A simple daily trend filter (for comparison only)
The rule: hold the coin while the daily close is above its 150-day EMA, otherwise hold cash. The position is all-in, not risk-sized.
| | 2024–Oct 2026 return | Max drawdown | Buy & hold return | Buy & hold max drawdown |
|---|---|---|---|---|
| BTC | +32% | 41% | +76% | 53% |
| ETH | +35% | 42% | −4% | 68% |

It trades rarely, so fees barely matter, and it cut drawdowns compared with buy & hold. But it **still had 40%+ drawdowns** and it underperformed buy & hold on BTC. Results also swing a lot with the EMA length (on ETH, the 100-day EMA returned −34% OOS). This isn't a recommendation. It shows that slow trend rules are cheap to run on Kraken, but they don't come close to the brief's 10% drawdown target.

## What would change the verdict
- **Much lower fees.** Even at zero fees, the 4h signals were inconsistent out-of-sample, so lower fees alone don't create an edge.
- **A different signal family** with an edge that holds in both periods before costs. It would need to be tested the same way: in-sample, then out-of-sample once, then walk-forward.
