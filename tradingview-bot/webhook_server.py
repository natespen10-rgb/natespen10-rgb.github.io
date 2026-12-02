"""Receives TradingView strategy alerts and places orders on Alpaca.

Defaults are safe: DRY_RUN=true (only logs) and Alpaca *paper* trading.

Env vars:
  WEBHOOK_SECRET    must match "secret" in the Pine script's alert JSON
  ALPACA_KEY_ID     Alpaca API key
  ALPACA_SECRET     Alpaca API secret
  ALPACA_PAPER      "true" (default) for paper trading
  ORDER_QTY         shares/units per trade (default 1)
  DRY_RUN           "true" (default) = log only, send no orders
"""
import hmac
import logging
import os

import requests
from flask import Flask, abort, jsonify, request

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
log = logging.getLogger("tv-bot")

SECRET = os.environ.get("WEBHOOK_SECRET", "")
KEY_ID = os.environ.get("ALPACA_KEY_ID", "")
KEY_SECRET = os.environ.get("ALPACA_SECRET", "")
PAPER = os.environ.get("ALPACA_PAPER", "true").lower() == "true"
QTY = os.environ.get("ORDER_QTY", "1")
DRY_RUN = os.environ.get("DRY_RUN", "true").lower() == "true"
BASE = "https://paper-api.alpaca.markets" if PAPER else "https://api.alpaca.markets"
HEADERS = {"APCA-API-KEY-ID": KEY_ID, "APCA-API-SECRET-KEY": KEY_SECRET}

app = Flask(__name__)


def place_bracket(symbol, side, stop_loss, take_profit):
    order = {"symbol": symbol, "qty": QTY, "side": side,
             "type": "market", "time_in_force": "gtc"}
    if stop_loss is not None and take_profit is not None:
        order.update(order_class="bracket",
                     stop_loss={"stop_price": round(float(stop_loss), 2)},
                     take_profit={"limit_price": round(float(take_profit), 2)})
    return send("POST", "/v2/orders", json=order)


def close_position(symbol):
    return send("DELETE", f"/v2/positions/{symbol}")


def send(method, path, **kw):
    if DRY_RUN:
        log.info("DRY RUN %s %s %s", method, path, kw.get("json", ""))
        return {"dry_run": True}
    r = requests.request(method, BASE + path, headers=HEADERS, timeout=10, **kw)
    log.info("Alpaca %s %s -> %s %s", method, path, r.status_code, r.text[:300])
    r.raise_for_status()
    return r.json() if r.text else {}


@app.post("/webhook")
def webhook():
    data = request.get_json(force=True, silent=True) or {}
    if not SECRET or not hmac.compare_digest(str(data.get("secret", "")), SECRET):
        abort(401)
    action = data.get("action")
    symbol = str(data.get("ticker", "")).upper()
    if not symbol:
        abort(400, "missing ticker")
    log.info("Alert: %s %s @ %s", action, symbol, data.get("price"))

    if action == "buy":
        result = place_bracket(symbol, "buy", data.get("stop_loss"), data.get("take_profit"))
    elif action == "sell":
        result = place_bracket(symbol, "sell", data.get("stop_loss"), data.get("take_profit"))
    elif action in ("close_long", "close_short"):
        result = close_position(symbol)
    else:
        abort(400, f"unknown action {action!r}")
    return jsonify(ok=True, result=result)


@app.get("/")
def health():
    return jsonify(ok=True, paper=PAPER, dry_run=DRY_RUN)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8080)))
