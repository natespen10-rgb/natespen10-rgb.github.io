# CryptoDayTrader: TradingView signals with Kraken spot execution

A small-account (under $500) crypto trading system. **Component A** is a Pine Script v6 strategy that produces signals. **Component B** is a Python service that receives the webhooks and places orders on Kraken.

> Nothing here has been shown to be profitable. Backtest, then paper trade, then go live with small size. Those are three separate stages, and their results are reported separately.

| Phase | Status | Files |
|---|---|---|
| 1. Exchange & market | ✅ Kraken Pro, spot, US, running on your own computer | — |
| 2. Strategy & limitations | ✅ Option A chosen (slower timeframes because of fees) | `docs/STRATEGY.md` |
| 3. Pine strategy | ✅ Written | `pine/CryptoDayTrader.pine` |
| 4. Check & debug | ✅ Compiles and runs in TradingView (Bar Magnifier turned off, since it needs Premium) | — |
| 5. Python execution service | ⏳ | `service/` |
| 6. Account-level risk & safety | ⏳ | |
| 7. Installation | ⏳ | |
| 8. TradingView alerts | ⏳ | `docs/ALERT_MESSAGES.md` (message format is done) |
| 9. Backtesting & evaluation | ❌ **Rejected**: no out-of-sample edge after Kraken fees | `docs/RESEARCH_RESULTS.md`, `research/` |
| 10. Paper trading | ⏳ | |

## Load the strategy (for Phase 4)
1. Open the chart **KRAKEN:BTCUSD** at the **1-hour** timeframe. Kraken's USD pairs are more liquid than its USDT pairs; KRAKEN:BTCUSDT also works.
2. Open Pine Editor, paste `pine/CryptoDayTrader.pine`, then click **Save** and **Add to chart**.
3. In the strategy's **Properties** tab, check: initial capital 300, commission 0.8%, slippage 2 ticks. Bar Magnifier is off by default because it needs TradingView Premium.

## Settings that must match your exchange
| Setting | Where | Kraken value to check |
|---|---|---|
| Maker / taker fee | Inputs → 2 and Properties → Commission | Your tier on Kraken Pro → Settings → Fees |
| Minimum order quantity, quantity increment, minimum order value | Inputs → 2 | Kraken's public `AssetPairs` API (`ordermin`, `lot_decimals`, `costmin`). The service reads these automatically. |
| Symbol | Chart | The same pair the service trades |
