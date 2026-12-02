"""Offline replica of pine/CryptoDayTrader.pine for research (Phase 9).

Uses Binance spot OHLCV (data.binance.vision monthly 1h klines) as a proxy for
Kraken prices. Results are an approximation of the TradingView strategy, not a
substitute for it: confirm any promising configuration in TradingView, then
paper trade.

Fill model (deliberately conservative):
  * entries are market orders at the NEXT bar's open, plus slippage, taker fee
  * stop-losses fill at the stop (or the open if it gapped through), minus
    slippage, taker fee
  * take-profits fill at the limit price, maker fee
  * if the stop and the target are both touched inside one bar, the STOP wins
  * higher-timeframe values come from the last CLOSED higher-timeframe candle

Usage:
  python backtest.py DATA_DIR            # runs the default research suite
"""
from __future__ import annotations

import glob
import io
import math
import os
import sys
import zipfile
from dataclasses import dataclass, replace

import numpy as np
import pandas as pd


# ───────────────────────────── data ──────────────────────────────
def load_klines(data_dir: str, symbol: str) -> pd.DataFrame:
    frames = []
    for path in sorted(glob.glob(os.path.join(data_dir, f"{symbol}-1h-*.zip"))):
        with zipfile.ZipFile(path) as z:
            raw = z.read(z.namelist()[0]).decode()
        df = pd.read_csv(io.StringIO(raw), header=None, usecols=range(6),
                         names=["t", "open", "high", "low", "close", "volume"])
        df = df[pd.to_numeric(df["t"], errors="coerce").notna()]  # drop header rows if any
        frames.append(df.astype(float))
    df = pd.concat(frames, ignore_index=True)
    # Binance switched spot timestamps from ms to µs in 2025.
    t = df["t"].to_numpy()
    t = np.where(t > 1e14, t / 1000.0, t)
    df.index = pd.to_datetime(t, unit="ms", utc=True)
    df = df.drop(columns="t")
    return df[~df.index.duplicated()].sort_index()


def resample(df: pd.DataFrame, rule: str) -> pd.DataFrame:
    agg = {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}
    if rule == "1W":
        out = df.resample("W-MON", label="left", closed="left").agg(agg)
    else:
        out = df.resample(rule, label="left", closed="left").agg(agg)
    return out.dropna()


# ─────────────────────────── indicators ───────────────────────────
def ema(x: pd.Series, n: int) -> pd.Series:
    return x.ewm(span=n, adjust=False).mean()


def rma(x: pd.Series, n: int) -> pd.Series:
    return x.ewm(alpha=1.0 / n, adjust=False).mean()


def true_range(df: pd.DataFrame) -> pd.Series:
    pc = df["close"].shift(1)
    return pd.concat([df["high"] - df["low"], (df["high"] - pc).abs(), (df["low"] - pc).abs()], axis=1).max(axis=1)


def atr(df: pd.DataFrame, n: int) -> pd.Series:
    return rma(true_range(df), n)


def rsi(close: pd.Series, n: int) -> pd.Series:
    d = close.diff()
    up, dn = rma(d.clip(lower=0), n), rma((-d).clip(lower=0), n)
    return 100 - 100 / (1 + up / dn)


def dmi(df: pd.DataFrame, n: int):
    up = df["high"].diff()
    dn = -df["low"].diff()
    plus_dm = np.where((up > dn) & (up > 0), up, 0.0)
    minus_dm = np.where((dn > up) & (dn > 0), dn, 0.0)
    tr = rma(true_range(df), n)
    p = 100 * rma(pd.Series(plus_dm, index=df.index), n) / tr
    m = 100 * rma(pd.Series(minus_dm, index=df.index), n) / tr
    dx = 100 * (p - m).abs() / (p + m)
    return p, m, rma(dx, n)


def percentrank(x: pd.Series, n: int) -> pd.Series:
    return x.rolling(n + 1).apply(lambda w: (w[:-1] <= w[-1]).mean() * 100, raw=True)


def htf_frame(df_htf: pd.DataFrame) -> pd.DataFrame:
    c = df_htf["close"]
    e50, e200 = ema(c, 50), ema(c, 200)
    hist = (ema(c, 12) - ema(c, 26))
    hist = hist - ema(hist, 9)
    a = atr(df_htf, 14)
    out = pd.DataFrame({
        "c": c, "e50": e50, "e200": e200, "slope": (e50 - e50.shift(3)) / a,
        "h": hist, "h2": hist.shift(1), "r": rsi(c, 14)})
    return out.shift(1)  # value of the last CLOSED candle


def align(htf: pd.DataFrame, idx: pd.DatetimeIndex) -> pd.DataFrame:
    pos = htf.index.searchsorted(idx, side="right") - 1
    out = htf.iloc[np.clip(pos, 0, None)].copy()
    out.index = idx
    out[pos < 0] = np.nan
    return out


# ──────────────────────────── settings ────────────────────────────
@dataclass(frozen=True)
class P:
    entry_tf: str = "1h"
    mid_tf: str = "4h"
    major_tf: str = "1D"
    capital: float = 300.0
    risk_pct: float = 1.0
    max_alloc_pct: float = 95.0
    fee_maker: float = 0.40
    fee_taker: float = 0.80
    slip_pct: float = 0.05
    max_cost_r: float = 0.30
    min_qty: float = 0.00005
    min_notional: float = 5.0
    allow_long: bool = True
    allow_short: bool = False
    min_score: int = 80
    need_major: bool = True
    use_breakout: bool = True
    use_pullback: bool = True
    use_sweep: bool = False
    box_len: int = 20
    box_max_atr: float = 4.0
    vol_mult: float = 1.5
    pb_tol_atr: float = 0.3
    rej_wick: float = 0.4
    max_ext_atr: float = 2.5
    piv_len: int = 5
    adx_len: int = 14
    adx_min: float = 20
    bb_len: int = 20
    bb_mult: float = 2.0
    sqz_pctile: float = 15
    use_shock: bool = True
    shock_atr: float = 2.5
    big_candle: float = 3.0
    min_rel_vol: float = 0.5
    stop_mode: str = "wider"   # wider | atr | swing
    atr_len: int = 14
    atr_mult: float = 2.0
    swing_len: int = 10
    swing_buf: float = 0.2
    max_stop_atr: float = 6.0
    rr: float = 2.0
    use_be: bool = False
    be_r: float = 1.0
    use_trail: bool = False
    trail_r: float = 1.5
    trail_atr: float = 2.5
    exit_on_flip: bool = True
    max_bars: int = 0
    max_day_loss: float = 3.0
    max_week_loss: float = 6.0
    max_consec: int = 3
    max_trades_day: int = 5
    cooldown_bars: int = 3


# ─────────────────────────── signals ───────────────────────────
def build(df1h: pd.DataFrame, p: P) -> pd.DataFrame:
    df = df1h if p.entry_tf == "1h" else resample(df1h, p.entry_tf)
    o, h, l, c, v = (df[k] for k in ("open", "high", "low", "close", "volume"))
    mj = align(htf_frame(resample(df1h, p.major_tf)), df.index)
    md = align(htf_frame(resample(df1h, p.mid_tf)), df.index)

    e20, e50, e200 = ema(c, 20), ema(c, 50), ema(c, 200)
    a = atr(df, p.atr_len)
    dip, dim, adx = dmi(df, p.adx_len)
    basis = c.rolling(p.bb_len).mean()
    dev = p.bb_mult * c.rolling(p.bb_len).std(ddof=0)
    bbw = (2 * dev) / basis
    bbw_rank = percentrank(bbw, 200)
    rel_vol = v / v.rolling(20).mean()
    atr_ratio = a / a.rolling(50).mean()

    L = p.piv_len
    win = 2 * L + 1
    ph = h.shift(L).where(h.shift(L) == h.rolling(win).max())
    pl = l.shift(L).where(l.shift(L) == l.rolling(win).min())
    last_ph = ph.ffill()
    prev_ph = ph.dropna().shift(1).reindex(df.index).ffill()
    last_pl = pl.ffill()
    prev_pl = pl.dropna().shift(1).reindex(df.index).ffill()
    struct_up = (last_ph > prev_ph) & (last_pl > prev_pl)
    struct_dn = (last_ph < prev_ph) & (last_pl < prev_pl)

    ranging = adx < p.adx_min
    squeeze = bbw_rank < p.sqz_pctile
    shock = (atr_ratio > p.shock_atr) if p.use_shock else pd.Series(False, index=df.index)
    big_bar = (h - l) > p.big_candle * a.shift(1)
    low_vol = rel_vol < p.min_rel_vol
    market_ok = ~shock & ~big_bar & ~low_vol

    box_hi = h.rolling(p.box_len).max().shift(1)
    box_lo = l.rolling(p.box_len).min().shift(1)
    box_tight = (box_hi - box_lo) <= p.box_max_atr * a.shift(1)
    expanding = bbw > bbw.shift(1)
    rng = h - l
    lw = np.minimum(o, c) - l
    uw = h - np.maximum(o, c)
    bull = (c > o) & ((lw >= p.rej_wick * rng) | (c > h.shift(1)))
    bear = (c < o) & ((uw >= p.rej_wick * rng) | (c < l.shift(1)))

    brk_l = p.use_breakout & box_tight & expanding & (c > box_hi) & (rel_vol >= p.vol_mult)
    brk_s = p.use_breakout & box_tight & expanding & (c < box_lo) & (rel_vol >= p.vol_mult)
    pb_l = p.use_pullback & ~squeeze & ~ranging & (e20 > e50) & (l <= e20 + p.pb_tol_atr * a) & (l >= e50 - p.pb_tol_atr * a) & (c > e20) & bull
    pb_s = p.use_pullback & ~squeeze & ~ranging & (e20 < e50) & (h >= e20 - p.pb_tol_atr * a) & (h <= e50 + p.pb_tol_atr * a) & (c < e20) & bear
    sw_l = p.use_sweep & last_pl.notna() & (l < last_pl) & (c > last_pl) & (lw >= 0.5 * rng) & (rel_vol >= 1.0)
    sw_s = p.use_sweep & last_ph.notna() & (h > last_ph) & (c < last_ph) & (uw >= 0.5 * rng) & (rel_vol >= 1.0)

    s_maj_l = np.where((mj.c > mj.e200) & (mj.e50 > mj.e200) & (mj.slope > 0), 25, np.where(mj.c > mj.e200, 12, 0))
    s_maj_s = np.where((mj.c < mj.e200) & (mj.e50 < mj.e200) & (mj.slope < 0), 25, np.where(mj.c < mj.e200, 12, 0))
    s_mid_l = np.where(md.h > 0, 8, 0) + np.where(md.r > 50, 6, 0) + np.where(md.h > md.h2, 6, 0)
    s_mid_s = np.where(md.h < 0, 8, 0) + np.where(md.r < 50, 6, 0) + np.where(md.h < md.h2, 6, 0)
    s_ema_l = np.where((e20 > e50) & (e50 > e200), 15, np.where(e20 > e50, 8, 0))
    s_ema_s = np.where((e20 < e50) & (e50 < e200), 15, np.where(e20 < e50, 8, 0))
    adx_up = adx > adx.shift(1)
    s_adx_l = np.where(dip > dim, np.where(adx >= p.adx_min, 6, 0) + np.where(adx_up, 4, 0), 0)
    s_adx_s = np.where(dim > dip, np.where(adx >= p.adx_min, 6, 0) + np.where(adx_up, 4, 0), 0)
    strong_vol = rel_vol >= p.vol_mult * 1.5
    s_trg_l = np.where(brk_l, np.where(strong_vol, 20, 15), np.where(pb_l, np.where(struct_up, 20, 15), np.where(sw_l, 15, 0)))
    s_trg_s = np.where(brk_s, np.where(strong_vol, 20, 15), np.where(pb_s, np.where(struct_dn, 20, 15), np.where(sw_s, 15, 0)))
    s_vol = np.where((atr_ratio >= 0.8) & (atr_ratio <= 1.8), 10, np.where((atr_ratio >= 0.6) & (atr_ratio <= p.shock_atr), 5, 0))

    atr_stop_l, atr_stop_s = c - p.atr_mult * a, c + p.atr_mult * a
    swing_lo = l.rolling(p.swing_len).min() - p.swing_buf * a
    swing_hi = h.rolling(p.swing_len).max() + p.swing_buf * a
    if p.stop_mode == "atr":
        stop_l, stop_s = atr_stop_l, atr_stop_s
    elif p.stop_mode == "swing":
        stop_l, stop_s = swing_lo, swing_hi
    else:
        stop_l, stop_s = np.minimum(atr_stop_l, swing_lo), np.maximum(atr_stop_s, swing_hi)

    out = pd.DataFrame({
        "open": o, "high": h, "low": l, "close": c, "atr": a,
        "setup_l": brk_l | pb_l | sw_l, "setup_s": brk_s | pb_s | sw_s,
        "score_l": s_maj_l + s_mid_l + s_ema_l + s_adx_l + s_trg_l + s_vol,
        "score_s": s_maj_s + s_mid_s + s_ema_s + s_adx_s + s_trg_s + s_vol,
        "maj_up": mj.c > mj.e200, "maj_dn": mj.c < mj.e200,
        "ext_l": (c - e20) > p.max_ext_atr * a, "ext_s": (e20 - c) > p.max_ext_atr * a,
        "market_ok": market_ok, "stop_l": stop_l, "stop_s": stop_s,
    }, index=df.index)
    warm = mj.e200.notna() & md.e200.notna() & e200.notna() & bbw_rank.notna() & a.notna()
    return out[warm]


# ─────────────────────────── simulation ───────────────────────────
def simulate(sig: pd.DataFrame, p: P, start=None, end=None) -> dict:
    if start is not None:
        sig = sig[sig.index >= pd.Timestamp(start, tz="UTC")]
    if end is not None:
        sig = sig[sig.index < pd.Timestamp(end, tz="UTC")]
    n = len(sig)
    O, H, Lo, C, A = (sig[k].to_numpy() for k in ("open", "high", "low", "close", "atr"))
    idx = sig.index
    day = idx.floor("D").asi8
    week = (idx - pd.to_timedelta(idx.dayofweek, unit="D")).floor("D").asi8

    fe_in = p.fee_taker / 100
    fe_sl = p.fee_taker / 100
    fe_tp = p.fee_maker / 100
    slip = p.slip_pct / 100

    cash = p.capital
    pos_dir, qty, entry, stop, tp, best, ebar, maj_dir = 0, 0.0, 0.0, 0.0, 0.0, 0.0, 0, 0
    trade_pnl, trade_risk = 0.0, 0.0
    pending = None
    exit_next = False
    day_start = week_start = p.capital
    trades_today, consec, consec_lock, last_loss = 0, 0, False, -10**9
    trades, eq_curve = [], np.empty(n)
    cost_blocked = 0

    def close_pos(price: float, fee: float, i: int, why: str):
        nonlocal cash, pos_dir, qty, trade_pnl, consec, consec_lock, last_loss
        pnl = pos_dir * (price - entry) * qty - price * qty * fee
        cash += pnl
        trade_pnl += pnl
        trades.append({"exit_time": idx[i], "dir": pos_dir, "pnl": trade_pnl,
                       "r": trade_pnl / trade_risk if trade_risk else 0.0, "why": why})
        if trade_pnl > 0:
            consec = 0
        else:
            consec += 1
            last_loss = i
            if consec >= p.max_consec:
                consec_lock = True
        pos_dir, qty = 0, 0.0

    for i in range(n):
        # 1) fill pending market entry at this bar's open
        if pending is not None:
            d, q, stp, rr_ = pending
            pending = None
            fill = O[i] * (1 + d * slip)
            if d * (fill - stp) <= 0:  # gapped through the stop
                pass
            else:
                pos_dir, qty, entry, stop = d, q, fill, stp
                risk = abs(fill - stp)
                tp = fill + d * rr_ * risk
                best, ebar = (H[i] if d > 0 else Lo[i]), i
                fee = fill * q * fe_in
                cash -= fee
                trade_pnl, trade_risk = -fee, risk * q
        # 2) discretionary exit at open
        if exit_next and pos_dir != 0:
            close_pos(O[i] * (1 - pos_dir * slip), fe_sl, i, "signal")
        exit_next = False
        # 3) intrabar protective exits (stop wins ties)
        if pos_dir != 0:
            if pos_dir > 0:
                if Lo[i] <= stop:
                    close_pos(min(O[i], stop) * (1 - slip), fe_sl, i, "stop")
                elif H[i] >= tp:
                    close_pos(tp, fe_tp, i, "target")
            else:
                if H[i] >= stop:
                    close_pos(max(O[i], stop) * (1 + slip), fe_sl, i, "stop")
                elif Lo[i] <= tp:
                    close_pos(tp, fe_tp, i, "target")

        equity = cash + (pos_dir * (C[i] - entry) * qty if pos_dir else 0.0)
        # 4) new day / week
        if i == 0 or day[i] != day[i - 1]:
            day_start, trades_today, consec, consec_lock = equity, 0, 0, False
        if i == 0 or week[i] != week[i - 1]:
            week_start = equity

        # 5) manage open position at the close (stop only tightens)
        if pos_dir != 0:
            best = max(best, H[i]) if pos_dir > 0 else min(best, Lo[i])
            run_r = pos_dir * (best - entry) / (trade_risk / qty)
            cand = stop
            if p.use_be and run_r >= p.be_r:
                be = entry * (1 + pos_dir * (fe_in + fe_sl + 2 * slip))
                cand = max(cand, be) if pos_dir > 0 else min(cand, be)
            if p.use_trail and run_r >= p.trail_r:
                trl = best - pos_dir * p.trail_atr * A[i]
                cand = max(cand, trl) if pos_dir > 0 else min(cand, trl)
            if (cand > stop and cand < C[i]) if pos_dir > 0 else (cand < stop and cand > C[i]):
                stop = cand
            flip = p.exit_on_flip and ((pos_dir > 0 and maj_dir == 1 and sig["maj_dn"].iat[i]) or
                                       (pos_dir < 0 and maj_dir == -1 and sig["maj_up"].iat[i]))
            if flip or (p.max_bars > 0 and i - ebar >= p.max_bars):
                exit_next = True

        # 6) lockouts + entries
        eq_curve[i] = equity
        if pos_dir == 0 and pending is None and i < n - 1:
            locked = (equity - day_start) / day_start * 100 <= -p.max_day_loss or \
                     (equity - week_start) / week_start * 100 <= -p.max_week_loss or consec_lock or \
                     trades_today >= p.max_trades_day or i - last_loss <= p.cooldown_bars
            if not locked and sig["market_ok"].iat[i]:
                for d in ((1,) if p.allow_long else ()) + ((-1,) if p.allow_short else ()):
                    k = "l" if d > 0 else "s"
                    if not sig[f"setup_{k}"].iat[i] or sig[f"score_{k}"].iat[i] < p.min_score:
                        continue
                    if p.need_major and not sig["maj_up" if d > 0 else "maj_dn"].iat[i]:
                        continue
                    if sig[f"ext_{k}"].iat[i]:
                        continue
                    stp = sig[f"stop_{k}"].iat[i]
                    dist = d * (C[i] - stp)
                    if not (dist > 0 and dist <= p.max_stop_atr * A[i]):
                        continue
                    per_unit = dist + C[i] * (fe_in + slip) + stp * (fe_sl + slip)
                    q = min(equity * p.risk_pct / 100 / per_unit,
                            equity * p.max_alloc_pct / 100 / (C[i] * (1 + fe_in + slip)))
                    if q < p.min_qty or q * C[i] < p.min_notional:
                        continue
                    if (C[i] * (fe_in + slip) + stp * (fe_sl + slip)) / dist > p.max_cost_r:
                        cost_blocked += 1
                        continue
                    pending = (d, q, stp, p.rr)
                    maj_dir = 1 if sig["maj_up"].iat[i] else -1
                    trades_today += 1
                    break

    if pos_dir != 0:  # mark-to-market close at the end
        close_pos(C[-1], fe_sl, n - 1, "end")
        eq_curve[-1] = cash
    return metrics(trades, pd.Series(eq_curve, index=idx), p, sig, cost_blocked)


def metrics(trades, eq: pd.Series, p: P, sig: pd.DataFrame, cost_blocked: int) -> dict:
    t = pd.DataFrame(trades)
    n = len(t)
    wins = t[t.pnl > 0] if n else t
    losses = t[t.pnl <= 0] if n else t
    gp, gl = (wins.pnl.sum() if n else 0.0), (-losses.pnl.sum() if n else 0.0)
    peak = eq.cummax()
    dd = ((peak - eq) / peak).max() * 100 if len(eq) else 0.0
    daily = eq.resample("1D").last().dropna()
    rets = daily.pct_change().dropna()
    sharpe = rets.mean() / rets.std() * math.sqrt(365) if rets.std() > 0 else 0.0
    downside = rets[rets < 0].std()
    sortino = rets.mean() / downside * math.sqrt(365) if downside and downside > 0 else 0.0
    net = eq.iloc[-1] - p.capital if len(eq) else 0.0
    years = (eq.index[-1] - eq.index[0]).days / 365.25 if len(eq) > 1 else 0
    bh = (sig["close"].iloc[-1] / sig["close"].iloc[0] - 1) * 100 if len(sig) else 0.0
    return {
        "trades": n, "trades_per_year": n / years if years else 0.0,
        "win_rate": len(wins) / n * 100 if n else 0.0,
        "net": net, "net_pct": net / p.capital * 100,
        "pf": gp / gl if gl > 0 else (float("inf") if gp > 0 else 0.0),
        "max_dd_pct": dd, "avg_win": wins.pnl.mean() if len(wins) else 0.0,
        "avg_loss": losses.pnl.mean() if len(losses) else 0.0,
        "expectancy": t.pnl.mean() if n else 0.0,
        "exp_r": t.r.mean() if n else 0.0,
        "sharpe": sharpe, "sortino": sortino,
        "recovery": net / (dd / 100 * p.capital) if dd > 0 else 0.0,
        "buy_hold_pct": bh, "cost_blocked": cost_blocked,
    }


COLS = ["trades", "trades_per_year", "win_rate", "net_pct", "pf", "max_dd_pct", "exp_r", "sharpe", "sortino", "recovery", "cost_blocked"]


def fmt(r: dict) -> str:
    pf = "inf" if r["pf"] == float("inf") else f"{r['pf']:.2f}"
    return (f"trades={r['trades']:4d} ({r['trades_per_year']:5.1f}/yr) win={r['win_rate']:5.1f}% "
            f"net={r['net_pct']:+7.2f}% PF={pf:>5} maxDD={r['max_dd_pct']:5.2f}% "
            f"expR={r['exp_r']:+.3f} sharpe={r['sharpe']:+.2f} blocked_by_cost={r['cost_blocked']}")


if __name__ == "__main__":
    data_dir = sys.argv[1]
    for sym in ("BTCUSDT", "ETHUSDT"):
        df = load_klines(data_dir, sym)
        print(f"\n{sym}: {df.index[0]} → {df.index[-1]} ({len(df)} hourly bars)")
        p = P()
        sig = build(df, p)
        print("default 1h  ALL:", fmt(simulate(sig, p)))
