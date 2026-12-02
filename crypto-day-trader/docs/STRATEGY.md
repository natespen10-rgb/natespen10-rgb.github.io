# Strategy design: CryptoDayTrader v1.0 (Option A)

**Venue:** Kraken Pro spot (US), longs only by default, 1x, no leverage.
**Timeframes:** 1H chart for entries, 4H for confirmation, 1D for the major trend. All three are inputs.

## Why not 5-minute day trading (Phase 2 finding)
Kraken's Tier 1 spot fees (July 2026) are 0.40% maker and 0.80% taker. On a $300 account at 1x, a 1:2 trade with market orders in and out needs a win rate of about 87% just to break even. Even with maker fills on both entry and target it still needs about 65%. Typical trend systems win 35–45% of trades. Costs only fall to a manageable share of each trade when stops are several percent wide, which means slower timeframes.

## Signal logic
| Step | Rule |
|---|---|
| Major trend (1D, last **closed** candle) | Longs require close > 200 EMA. Full points need 50 EMA > 200 EMA and a rising 50 EMA. |
| Confirmation (4H, last closed candle) | MACD histogram above 0 and rising; RSI above 50. |
| Entry (1H) | **Breakout:** close above a tight 20-bar range, with relative volume ≥ 1.5 and Bollinger width expanding. **Pullback:** 20 EMA > 50 EMA, price dips to the 20/50 EMA zone, then a bullish rejection candle. **Sweep** (off by default): wick below the last swing low, close back above it. |
| Score ≥ 80 | Major trend 25, confirmation 20, EMA alignment 15, ADX 10, trigger quality 20, volatility fits 10. |
| Hard blocks | ATR above 2.5× its average, signal candle over 3× ATR, relative volume under 0.5, close more than 2.5 ATR from the 20 EMA, stop wider than 6 ATR, below the exchange minimums, **costs above 0.30R**, and any risk lockout. |

## Exits
- **Stop:** the wider of 2×ATR and the 10-bar swing low minus 0.2 ATR. Placed at entry, and it only ever tightens.
- **Target:** 2R, re-anchored to the actual fill price. Optional: partial exit at 1R, break-even stop plus costs, ATR trailing stop.
- **Discretionary:** exit if the daily close crosses back through its 200 EMA. Optional maximum bars in a trade.

## Position size
`qty = (equity × risk%) ÷ (stop distance + entry fee + exit fee + slippage on both fills)`. The size is capped at 95% of equity (1x spot), rounded down to the quantity increment, and the trade is skipped if it falls below Kraken's minimum quantity or minimum order value.

## Known limitations
1. **Pine's risk limits use simulated equity.** The daily, weekly, losing-streak and trades-per-day limits are calculated from TradingView's backtest equity, not your Kraken balance. If the live account diverges (missed fills, manual trades, deposits), Pine won't know. **The Python service enforces the real limits using Kraken's actual balance.**
2. **Day and week boundaries are UTC**, based on the chart's time zone for crypto symbols.
3. **TradingView backtests fill at bar prices.** Bar Magnifier improves intrabar fill order but doesn't model order-book depth. The commission setting is one flat rate (0.80%, the taker rate, as a conservative assumption), even though limit exits would really pay 0.40%.
4. **Pine can't see the spread, order book or live fees.** Those checks run in the service before every order.
5. **The EMERGENCY STOP input is only a backup.** Changing an input on a running alert means recreating the alert. The real kill switch is in the service.
6. **The score is a checklist rating, not a probability.** Any component that doesn't improve out-of-sample results should be removed in Phase 9.
7. **Fees may still dominate.** The dashboard shows the minimum stop width the cost filter accepts and how many setups the cost filter blocked. If most setups are blocked on 1H, Phase 9 will compare 1H against 4H entries rather than loosening the filter.
