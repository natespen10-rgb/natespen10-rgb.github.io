# Webhook messages (Component A → Component B)
The Pine script sends these with `alert()` at the close of a confirmed bar. Every message has the **same fields**, set to `null` when a field doesn't apply, so the service can validate them against one schema. No secrets are included: the service authenticates using a token in the webhook URL (set up in Phase 5).
`event_id` is deterministic: strategy, symbol, timeframe, action and bar open time. If TradingView delivers the same alert twice, the service sees the same `event_id` and ignores the duplicate. `qty_hint` is only Pine's *simulated* size. The service recalculates the real size from your actual Kraken balance.
| Field | Meaning |
|---|---|
| `price` | Close of the signal bar |
| `order_type` | `market`, `limit` or null |
| `expire_seconds` | Lifetime of a limit entry |
| `stop_loss` / `take_profit` | Actual calculated prices. The service keeps the stop and re-anchors the target to the real fill using `rr` |
| `take_profit_1` / `partial_pct` | Partial take-profit, when enabled |
| `score` | 0–100 setup rating (not a probability) |
| `reason` | Setup name or exit/lockout cause |

## ENTER_LONG
```json
{
  "strategy": "CryptoDayTrader",
  "version": "1.0",
  "event_id": "CryptoDayTrader-BTCUSD-60-ENTER_LONG-1764658800000",
  "action": "ENTER_LONG",
  "symbol": "BTCUSD",
  "exchange": "KRAKEN",
  "timeframe": "60",
  "bar_time": 1764658800000,
  "price": 91250.4,
  "order_type": "market",
  "limit_price": null,
  "expire_seconds": null,
  "risk_percent": 1,
  "rr": 2,
  "stop_loss": 88010.2,
  "take_profit": 97730.8,
  "take_profit_1": null,
  "partial_pct": null,
  "qty_hint": 0.00081412,
  "score": 86,
  "reason": "pullback"
}
```

## ENTER_SHORT (only if shorts are enabled; not used on US spot)
```json
{
  "strategy": "CryptoDayTrader",
  "version": "1.0",
  "event_id": "CryptoDayTrader-BTCUSD-60-ENTER_SHORT-1764658800000",
  "action": "ENTER_SHORT",
  "symbol": "BTCUSD",
  "exchange": "KRAKEN",
  "timeframe": "60",
  "bar_time": 1764658800000,
  "price": 91250.4,
  "order_type": "limit",
  "limit_price": 91250.4,
  "expire_seconds": 7200,
  "risk_percent": 1,
  "rr": 2,
  "stop_loss": 94100.0,
  "take_profit": 85551.2,
  "take_profit_1": null,
  "partial_pct": null,
  "qty_hint": 0.00092,
  "score": 82,
  "reason": "breakout"
}
```

## EXIT_LONG
```json
{
  "strategy": "CryptoDayTrader",
  "version": "1.0",
  "event_id": "CryptoDayTrader-BTCUSD-60-EXIT_LONG-1764658800000",
  "action": "EXIT_LONG",
  "symbol": "BTCUSD",
  "exchange": "KRAKEN",
  "timeframe": "60",
  "bar_time": 1764658800000,
  "price": 91250.4,
  "order_type": null,
  "limit_price": null,
  "expire_seconds": null,
  "risk_percent": 1,
  "rr": 2,
  "stop_loss": null,
  "take_profit": null,
  "take_profit_1": null,
  "partial_pct": null,
  "qty_hint": null,
  "score": null,
  "reason": "major_trend_flip"
}
```

## EXIT_SHORT
```json
{
  "strategy": "CryptoDayTrader",
  "version": "1.0",
  "event_id": "CryptoDayTrader-BTCUSD-60-EXIT_SHORT-1764658800000",
  "action": "EXIT_SHORT",
  "symbol": "BTCUSD",
  "exchange": "KRAKEN",
  "timeframe": "60",
  "bar_time": 1764658800000,
  "price": 91250.4,
  "order_type": null,
  "limit_price": null,
  "expire_seconds": null,
  "risk_percent": 1,
  "rr": 2,
  "stop_loss": null,
  "take_profit": null,
  "take_profit_1": null,
  "partial_pct": null,
  "qty_hint": null,
  "score": null,
  "reason": "protective_order_filled"
}
```

## UPDATE_STOP
```json
{
  "strategy": "CryptoDayTrader",
  "version": "1.0",
  "event_id": "CryptoDayTrader-BTCUSD-60-UPDATE_STOP-1764658800000",
  "action": "UPDATE_STOP",
  "symbol": "BTCUSD",
  "exchange": "KRAKEN",
  "timeframe": "60",
  "bar_time": 1764658800000,
  "price": 91250.4,
  "order_type": null,
  "limit_price": null,
  "expire_seconds": null,
  "risk_percent": 1,
  "rr": 2,
  "stop_loss": 91910.3,
  "take_profit": 97730.8,
  "take_profit_1": null,
  "partial_pct": null,
  "qty_hint": null,
  "score": null,
  "reason": "break_even"
}
```

## CANCEL_PENDING
```json
{
  "strategy": "CryptoDayTrader",
  "version": "1.0",
  "event_id": "CryptoDayTrader-BTCUSD-60-CANCEL_PENDING-1764658800000",
  "action": "CANCEL_PENDING",
  "symbol": "BTCUSD",
  "exchange": "KRAKEN",
  "timeframe": "60",
  "bar_time": 1764658800000,
  "price": 91250.4,
  "order_type": null,
  "limit_price": null,
  "expire_seconds": null,
  "risk_percent": 1,
  "rr": 2,
  "stop_loss": null,
  "take_profit": null,
  "take_profit_1": null,
  "partial_pct": null,
  "qty_hint": null,
  "score": null,
  "reason": "limit_entry_expired"
}
```

## DAILY_RISK_LOCKOUT
```json
{
  "strategy": "CryptoDayTrader",
  "version": "1.0",
  "event_id": "CryptoDayTrader-BTCUSD-60-DAILY_RISK_LOCKOUT-1764658800000",
  "action": "DAILY_RISK_LOCKOUT",
  "symbol": "BTCUSD",
  "exchange": "KRAKEN",
  "timeframe": "60",
  "bar_time": 1764658800000,
  "price": 91250.4,
  "order_type": null,
  "limit_price": null,
  "expire_seconds": null,
  "risk_percent": 1,
  "rr": 2,
  "stop_loss": null,
  "take_profit": null,
  "take_profit_1": null,
  "partial_pct": null,
  "qty_hint": null,
  "score": null,
  "reason": "daily_loss_limit"
}
```

## EMERGENCY_STOP
```json
{
  "strategy": "CryptoDayTrader",
  "version": "1.0",
  "event_id": "CryptoDayTrader-BTCUSD-60-EMERGENCY_STOP-1764658800000",
  "action": "EMERGENCY_STOP",
  "symbol": "BTCUSD",
  "exchange": "KRAKEN",
  "timeframe": "60",
  "bar_time": 1764658800000,
  "price": 91250.4,
  "order_type": null,
  "limit_price": null,
  "expire_seconds": null,
  "risk_percent": 1,
  "rr": 2,
  "stop_loss": null,
  "take_profit": null,
  "take_profit_1": null,
  "partial_pct": null,
  "qty_hint": null,
  "score": null,
  "reason": "extreme_candle"
}
```
