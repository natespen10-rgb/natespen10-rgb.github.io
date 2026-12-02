# TradingView Trading Bot

There are two parts:

1. **`trend_bot.pine`**: a TradingView strategy that decides when to buy and sell.
2. **`webhook_server.py`** (optional): a small server that gets TradingView's alerts and places real orders on Alpaca.

> ⚠️ This is not financial advice. Most automated strategies lose money. Backtest first, then paper trade. Only use real money once you understand how the bot behaves.

## The strategy

| Rule | Default |
|---|---|
| Buy | Fast EMA (9) crosses above slow EMA (21), price is above the 200 EMA, and RSI is under 70 |
| Sell short (off by default) | Fast EMA crosses below slow EMA, price is below the 200 EMA, and RSI is over 30 |
| Stop-loss | 1.5 × ATR(14) from entry |
| Take-profit | 3 × ATR(14) from entry (2:1 reward-to-risk) |
| Early exit | The EMAs cross the opposite way |
| Size | 10% of equity per trade, with 0.05% commission modeled |

You can change all of these in the strategy's ⚙️ settings.

## Step 1: Add it to TradingView
1. Open a chart on tradingview.com, then open **Pine Editor** at the bottom.
2. Delete what's there, paste in all of `trend_bot.pine`, and click **Save**, then **Add to chart**.
3. Open the **Strategy Tester** tab to see the backtest: net profit, drawdown, win rate and the list of trades.
4. Try different symbols and timeframes. Tune the inputs, but don't over-fit to past data.

## Step 2: Send alerts (needs a paid TradingView plan for webhooks)
1. In `trend_bot.pine`, change `CHANGE_ME` to a long random password, then save.
2. Click **Alerts (⏰) → Create alert**. For Condition, pick **Trend Bot** and choose "alert() function calls and order fills" (or "Order fills only").
3. In **Message**, delete everything and type exactly: `{{strategy.order.alert_message}}`
4. Under **Notifications**, tick **Webhook URL** and enter your server address (Step 3) ending in `/webhook`.

Each alert sends JSON like this:
```json
{"action":"buy","ticker":"AAPL","price":189.5,"stop_loss":186.2,"take_profit":196.1,"secret":"..."}
```

You don't have to run your own server. Services like TradersPost, 3Commas or PineConnector can take TradingView webhooks and connect to many brokers. If you use one, adjust the message to the format it expects.

## Step 3: Run the order server (Alpaca)
```bash
pip install -r requirements.txt
export WEBHOOK_SECRET="same password as in the Pine script"
export ALPACA_KEY_ID="..." ALPACA_SECRET="..."   # from your Alpaca paper account
export DRY_RUN=true          # logs only; set to false to send orders
export ALPACA_PAPER=true     # keep true until you trust it
python webhook_server.py
```
TradingView needs a public HTTPS URL on port 80 or 443. You can host the server on a service like Render, Railway or Fly.io, or tunnel to your computer with ngrok while testing.

## Safety checklist
- [ ] Backtest across several symbols and time periods.
- [ ] Run with `DRY_RUN=true` and check that the logs look right.
- [ ] Paper trade for a few weeks with `ALPACA_PAPER=true`.
- [ ] Keep your secret and API keys private, and never commit them.
