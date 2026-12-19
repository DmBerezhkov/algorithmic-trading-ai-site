#!/usr/bin/env python3
"""PAPER registrar for two strategy candidates on OKX public market data.

Never places orders, never reads keys or account data. Each run:
  1. tops up a local SQLite store of confirmed OKX candles (1H and 1Dutc) for six swaps;
  2. replays both candidates deterministically over the stored candles;
  3. writes trades.csv + state.json; once per UTC day writes a report and, if
     /etc/paper-registrar/telegram.env provides TELEGRAM_BOT_TOKEN and
     TELEGRAM_CHAT_ID, sends it to Telegram marked PAPER.

Candidates (chosen in-sample 2021/2022-2023, held up out-of-sample 2024-2026):
  ROT14  daily rotation: leader by 14-day return if > 0, BTC close >= SMA50,
         hold at least 7 days, LONG, stop 2 x ATR14(daily), execution at 00:00 UTC open.
  BRK55  1H channel breakout per coin: close beyond previous 55-bar high/low,
         LONG or SHORT next-bar open, stop 2 x ATR14(1H), no target, exit after 96 bars.
Costs in R: taker fee 0.05 % per side + slippage 0.02 % per side; ROT14 also
0.03 %/day funding on notional. Results are hypothetical, not proof of profit.
"""
import csv
import json
import os
import sqlite3
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ASSETS = ("BTC", "ETH", "SOL", "SUI", "NEAR", "AVAX")
HOUR, DAY = 3_600_000, 86_400_000
FEE, SLIP, FUNDING_DAILY = 0.0005, 0.0002, 0.0003
STATE = Path(os.environ.get("STATE_DIRECTORY", "/var/lib/paper-registrar"))
API = "https://www.okx.com/api/v5/market/"
WARMUP = {"1H": 400 * HOUR, "1Dutc": 320 * DAY}


# ---------------------------------------------------------------- market data
def _get(path, params):
    url = API + path + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "paper-registrar/1"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                payload = json.load(resp)
            if payload.get("code") == "0":
                return payload["data"]
            raise RuntimeError("OKX " + str(payload.get("code")))
        except Exception:
            if attempt == 3:
                raise
            time.sleep(2 * (attempt + 1))


def open_store(path):
    db = sqlite3.connect(str(path))
    db.execute("CREATE TABLE IF NOT EXISTS candles (inst TEXT, bar TEXT, ts INTEGER, o REAL, h REAL,"
               " l REAL, c REAL, PRIMARY KEY (inst, bar, ts))")
    db.execute("CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v TEXT)")
    return db


def _save(db, inst, bar, rows):
    db.executemany("INSERT OR REPLACE INTO candles VALUES (?,?,?,?,?,?,?)",
                   [(inst, bar, int(r[0]), float(r[1]), float(r[2]), float(r[3]), float(r[4]))
                    for r in rows if r[8] == "1"])


def update_store(db, start_ms, now_ms):
    """Make the store continuous from start_ms - WARMUP to the last confirmed bar."""
    for a in ASSETS:
        inst = a + "-USDT-SWAP"
        for bar, step in (("1H", HOUR), ("1Dutc", DAY)):
            _save(db, inst, bar, _get("candles", {"instId": inst, "bar": bar, "limit": 300}))
            want_first = start_ms - WARMUP[bar]
            for _ in range(200):  # page back until the warm-up start is covered
                first = db.execute("SELECT MIN(ts) FROM candles WHERE inst=? AND bar=?", (inst, bar)).fetchone()[0]
                if first is None or first <= want_first:
                    break
                page = _get("history-candles", {"instId": inst, "bar": bar, "limit": 100, "after": first})
                if not page:
                    break
                _save(db, inst, bar, page)
            # fill any interior hole (e.g. after a long outage) from history-candles
            ts = [r[0] for r in db.execute("SELECT ts FROM candles WHERE inst=? AND bar=? ORDER BY ts", (inst, bar))]
            for x, y in zip(ts, ts[1:]):
                if y - x != step:
                    page = _get("history-candles", {"instId": inst, "bar": bar, "limit": 100, "after": y})
                    _save(db, inst, bar, page)
            db.commit()


def load(db, inst, bar):
    rows = db.execute("SELECT ts,o,h,l,c FROM candles WHERE inst=? AND bar=? ORDER BY ts", (inst, bar)).fetchall()
    return rows


def continuous(rows, step):
    return all(b[0] - a[0] == step for a, b in zip(rows, rows[1:]))


# ---------------------------------------------------------------- indicators
def wilder_atr(rows, n=14):
    """pandas ewm(alpha=1/n, adjust=False) of true range, first TR = high - low."""
    out, atr, pc = [], None, None
    for _, o, h, l, c in rows:
        tr = h - l if pc is None else max(h - l, abs(h - pc), abs(l - pc))
        atr = tr if atr is None else atr + (tr - atr) / n
        out.append(atr)
        pc = c
    return out


# ---------------------------------------------------------------- BRK55
def replay_breakout(rows, *, n=55, stop_mult=2.0, max_bars=96, start_ms=0, warm=210):
    """Mirror of intraday_bt.simulate for family 'breakout' (n=55, trend off, no target)."""
    atr = wilder_atr(rows)
    ts = [r[0] for r in rows]
    o = [r[1] for r in rows]
    h = [r[2] for r in rows]
    l = [r[3] for r in rows]
    c = [r[4] for r in rows]
    trades, opened, i, N = [], None, max(warm, n), len(rows)
    while i < N - 1:
        hh, ll = max(h[i - n:i]), min(l[i - n:i])
        side = 1 if c[i] > hh else (-1 if c[i] < ll else 0)
        if side == 0 or atr[i] <= 0 or ts[i + 1] < start_ms:
            i += 1
            continue
        e = i + 1
        entry = o[e] * (1 + side * SLIP)
        risk = stop_mult * atr[i]
        stop = entry - side * risk
        exit_px, j, why = None, e, None
        while j < N and j - e < max_bars:
            if side == 1 and l[j] <= stop:
                exit_px, why = (min(o[j], stop) if j > e else stop), "STOP"
                break
            if side == -1 and h[j] >= stop:
                exit_px, why = (max(o[j], stop) if j > e else stop), "STOP"
                break
            j += 1
        if exit_px is None:
            if j - e < max_bars:          # still running at the last stored bar
                opened = {"side": side, "entry_ts": ts[e], "entry": entry, "stop": stop, "bars": j - e}
                break
            j = min(j, N - 1)
            exit_px, why = c[j], "TIME"
        exit_px *= (1 - side * SLIP)
        r = (side * (exit_px - entry) - FEE * (entry + exit_px)) / risk
        trades.append({"entry_ts": ts[e], "exit_ts": ts[j], "side": "LONG" if side == 1 else "SHORT",
                       "entry": entry, "exit": exit_px, "stop": stop, "R": r, "reason": why})
        i = j + 1
    return trades, opened


# ---------------------------------------------------------------- ROT14
def replay_rotation(daily, hourly, *, lookback=14, min_hold=7, btc_sma=50, stop_mult=2.0, start_ms=0):
    """Daily decision at 00:00 UTC from closed days; stops checked on 1H bars.

    daily/hourly: {asset: [(ts,o,h,l,c), ...]}; days must be common to all assets.
    """
    dmap = {a: {r[0]: r for r in daily[a]} for a in ASSETS}
    atr = {a: dict(zip([r[0] for r in daily[a]], wilder_atr(daily[a]))) for a in ASSETS}
    hmap = {a: hourly[a] for a in ASSETS}
    hidx = {a: {r[0]: k for k, r in enumerate(hourly[a])} for a in ASSETS}
    days = sorted(set.intersection(*[set(dmap[a]) for a in ASSETS]))
    if days:  # today's daily candle is still open; its decision needs only closed days
        days.append(days[-1] + DAY)
    trades, pos, decisions = [], None, {}

    def close_pos(px, t_exit, why):
        nonlocal pos
        px *= (1 - SLIP)
        held = max(1, (t_exit - pos["entry_ts"] + DAY - 1) // DAY)
        cost = FEE * (pos["entry"] + px) + FUNDING_DAILY * held * pos["entry"]
        trades.append({"entry_ts": pos["entry_ts"], "exit_ts": t_exit, "side": "LONG", "asset": pos["asset"],
                       "entry": pos["entry"], "exit": px, "stop": pos["stop"],
                       "R": (px - pos["entry"] - cost) / pos["risk"], "reason": why})
        pos = None

    last_hour = min(hmap[a][-1][0] for a in ASSETS)
    for t in days:
        if t < start_ms or t + 0 > last_hour:
            continue
        prev = t - DAY
        if any(prev - lookback * DAY not in dmap[a] or prev not in atr[a] for a in ASSETS):
            continue
        if any(prev - k * DAY not in dmap["BTC"] for k in range(btc_sma)):
            continue
        rets = {a: dmap[a][prev][4] / dmap[a][prev - lookback * DAY][4] - 1 for a in ASSETS}
        best = max(rets.values())
        target = max(rets, key=rets.get) if best > 0 else None
        sma = sum(dmap["BTC"][prev - k * DAY][4] for k in range(btc_sma)) / btc_sma
        if target and dmap["BTC"][prev][4] < sma:
            target = None
        if pos and target != pos["asset"] and (t - pos["entry_ts"]) // DAY < min_hold:
            target = pos["asset"]
        decisions[t] = {"target": target, "returns": rets, "btc_above_sma50": dmap["BTC"][prev][4] >= sma}
        if pos and pos["asset"] != target and t in hidx[pos["asset"]]:
            close_pos(hmap[pos["asset"]][hidx[pos["asset"]][t]][1], t, "ROTATION" if target else "CASH")
        if pos is None and target and t in hidx[target]:
            entry = hmap[target][hidx[target][t]][1] * (1 + SLIP)
            risk = stop_mult * atr[target][prev]
            if entry - risk > 0:
                pos = {"asset": target, "entry_ts": t, "entry": entry, "risk": risk, "stop": entry - risk}
        if pos:  # walk this day's hours for the stop
            k0 = hidx[pos["asset"]].get(t)
            if k0 is None:
                continue
            for k in range(k0, len(hmap[pos["asset"]])):
                ts_k, o, h, l, c = hmap[pos["asset"]][k]
                if ts_k >= t + DAY:
                    break
                if l <= pos["stop"]:
                    close_pos(min(o, pos["stop"]) if ts_k > pos["entry_ts"] else pos["stop"], ts_k, "STOP")
                    break
    return trades, pos, decisions


# ---------------------------------------------------------------- reporting
def stats(trades):
    if not trades:
        return {"trades": 0, "sum_R": 0.0, "avg_R": None, "pf": None, "win_pct": None}
    rs = [t["R"] for t in trades]
    gp = sum(r for r in rs if r > 0)
    gl = -sum(r for r in rs if r <= 0)
    return {"trades": len(rs), "sum_R": round(sum(rs), 2), "avg_R": round(sum(rs) / len(rs), 3),
            "pf": round(gp / gl, 2) if gl else None, "win_pct": round(100 * sum(r > 0 for r in rs) / len(rs), 1)}


def iso(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).strftime("%Y-%m-%d %H:%M")


def build_report(day_ms, rot, brk, start_ms):
    rot_trades, rot_pos, decisions = rot
    lines = ["PAPER | Algorithmic Trading AI | " + iso(day_ms)[:10] + " UTC",
             "Гипотетические сделки без ордеров. Старт учёта " + iso(start_ms)[:10] + ".", ""]
    d = decisions.get(day_ms)
    lines.append("ROT14 (ротация 14д, BTC>SMA50, удержание ≥7д)")
    if d:
        top = sorted(d["returns"].items(), key=lambda kv: -kv[1])[:3]
        lines.append("  Решение: " + (d["target"] or "CASH") + " | BTC выше SMA50: " + ("да" if d["btc_above_sma50"] else "нет"))
        lines.append("  14д: " + ", ".join(f"{a} {v * 100:+.1f}%" for a, v in top))
    lines.append("  Позиция: " + (f'{rot_pos["asset"]} LONG от {rot_pos["entry"]:.6g}, стоп {rot_pos["stop"]:.6g}' if rot_pos else "нет"))
    s = stats(rot_trades)
    lines.append(f'  Итого: сделок {s["trades"]}, сумма {s["sum_R"]:+.2f}R' + (f', средняя {s["avg_R"]:+.3f}R, PF {s["pf"]}' if s["trades"] else ""))
    lines += ["", "BRK55 (пробой 55 часов, стоп 2 ATR, выход ≤96ч)"]
    all_b = [t for a in ASSETS for t in brk[a][0]]
    y = [t for t in all_b if day_ms - DAY <= t["exit_ts"] < day_ms]
    lines.append(f"  Закрыто за сутки: {len(y)}, сумма {sum(t['R'] for t in y):+.2f}R")
    open_b = [f"{a} {'LONG' if brk[a][1]['side'] == 1 else 'SHORT'}" for a in ASSETS if brk[a][1]]
    lines.append("  Открыто: " + (", ".join(open_b) if open_b else "нет"))
    s = stats(all_b)
    lines.append(f'  Итого: сделок {s["trades"]}, сумма {s["sum_R"]:+.2f}R' + (f', средняя {s["avg_R"]:+.3f}R, PF {s["pf"]}, прибыльных {s["win_pct"]}%' if s["trades"] else ""))
    lines += ["", "1R = риск на сделку. Порог проверки: 180+ сделок. Не инвестиционная рекомендация."]
    return "\n".join(lines)


def send_telegram(text):
    token, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat:
        return "TELEGRAM_NOT_CONFIGURED"
    data = urllib.parse.urlencode({"chat_id": chat, "text": text}).encode()
    req = urllib.request.Request(f"https://api.telegram.org/bot{token}/sendMessage", data=data)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return "TELEGRAM_SENT" if json.load(resp).get("ok") else "TELEGRAM_FAILED"


def run(now_ms=None, fetch=True):
    STATE.mkdir(parents=True, exist_ok=True)
    now_ms = now_ms or int(time.time() * 1000)
    db = open_store(STATE / "candles.sqlite3")
    row = db.execute("SELECT v FROM meta WHERE k='start_ms'").fetchone()
    if row is None:  # the paper record starts at the next 00:00 UTC after the first run
        start_ms = (now_ms // DAY + 1) * DAY
        db.execute("INSERT INTO meta VALUES ('start_ms', ?)", (str(start_ms),))
        db.commit()
    else:
        start_ms = int(row[0])
    if fetch:
        update_store(db, start_ms, now_ms)
    hourly = {a: load(db, a + "-USDT-SWAP", "1H") for a in ASSETS}
    daily = {a: load(db, a + "-USDT-SWAP", "1Dutc") for a in ASSETS}
    gaps = [a for a in ASSETS if not continuous(hourly[a], HOUR) or not continuous(daily[a], DAY)]
    brk = {a: replay_breakout(hourly[a], start_ms=start_ms) for a in ASSETS}
    rot = replay_rotation(daily, hourly, start_ms=start_ms)
    with open(STATE / "trades.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["strategy", "asset", "side", "entry_utc", "exit_utc", "entry", "exit", "stop", "R", "reason"])
        for t in rot[0]:
            w.writerow(["ROT14", t["asset"], t["side"], iso(t["entry_ts"]), iso(t["exit_ts"]),
                        f'{t["entry"]:.8g}', f'{t["exit"]:.8g}', f'{t["stop"]:.8g}', f'{t["R"]:.4f}', t["reason"]])
        for a in ASSETS:
            for t in brk[a][0]:
                w.writerow(["BRK55", a, t["side"], iso(t["entry_ts"]), iso(t["exit_ts"]),
                            f'{t["entry"]:.8g}', f'{t["exit"]:.8g}', f'{t["stop"]:.8g}', f'{t["R"]:.4f}', t["reason"]])
    state = {"paper_start_utc": iso(start_ms), "updated_utc": iso(now_ms), "data_gaps": gaps,
             "ROT14": stats(rot[0]), "BRK55": stats([t for a in ASSETS for t in brk[a][0]]),
             "orders_sent": 0, "keys_used": False}
    (STATE / "state.json").write_text(json.dumps(state, ensure_ascii=False, indent=1))
    today = now_ms // DAY * DAY
    sent = db.execute("SELECT v FROM meta WHERE k='last_report_day'").fetchone()
    result = "NO_REPORT_DUE"
    # report once per UTC day, after the 00:00 hourly candle is confirmed (needed for ROT14)
    if (today >= start_ms and now_ms - today >= HOUR + 60_000
            and (sent is None or int(sent[0]) < today)):
        text = build_report(today, rot, brk, start_ms)
        if gaps:  # report anyway, but say so: replay may skip bars around a hole
            text += "\nВНИМАНИЕ: пропуски свечей OKX по " + ", ".join(gaps) + "."
        (STATE / f"report_{iso(today)[:10]}.txt").write_text(text + "\n")
        result = send_telegram(text)
        db.execute("INSERT OR REPLACE INTO meta VALUES ('last_report_day', ?)", (str(today),))
        db.commit()
    print(json.dumps({**state, "report": result}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(run())
