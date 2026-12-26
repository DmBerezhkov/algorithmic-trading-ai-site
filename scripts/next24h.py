#!/usr/bin/env python3
"""Builds the "Next 24 hours" data of the Market page from OKX public hourly candles.

market/data/next24h.json      the current forecast per coin and the last 30 days
market/data/next24h_log.json  the live record: the first forecast of each UTC day, written before its window opens.
                              A forecast in it is never changed; only the outcome is added when the window is over.

Volatility only, never direction. How it is built and checked: research/protocol-2026-12-next-24h.md
Public data only: no keys, no orders.
"""
import json, math, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from market_site import COINS, OUT, get  # noqa: E402

HOUR = 3_600_000
DAY = 24 * HOUR
BLOCKS = 22                       # days of history one forecast needs
PAST = 30                         # days shown in the chart
MODEL = json.loads((ROOT / "scripts" / "next24h_model.json").read_text())


def candles(coin, need=(BLOCKS + PAST + 2) * 24 + 8):
    """{open time in ms: (open, high, low, close)} of confirmed hourly candles."""
    out, after = {}, None
    while len(out) < need:
        q = {"instId": f"{coin}-USDT-SWAP", "bar": "1H", "limit": 100}
        if after:
            q["after"] = after
        rows = get("market/history-candles" if after else "market/candles", q)
        if not rows:
            break
        for r in rows:
            if r[8] == "1":
                out[int(r[0])] = tuple(float(x) for x in r[1:5])
        after = min(int(r[0]) for r in rows)
        time.sleep(0.12)
    return out


def forecast(k, end):
    """Forecast from candles that closed at or before `end` (ms). Shares of the price, or None if hours are missing."""
    logs = []
    for b in range(BLOCKS):
        v = 0.0
        for i in range(24):
            t = end - (b * 24 + i + 1) * HOUR
            if t not in k or t - HOUR not in k:
                return None
            v += math.log(k[t][3] / k[t - HOUR][3]) ** 2
        if v <= 0:
            return None
        logs.append(math.log(v))
    w = MODEL["weights"]
    s = math.exp((w[0] + w[1] * logs[0] + w[2] * sum(logs[:5]) / 5 + w[3] * sum(logs) / BLOCKS) / 2)
    r = MODEL["range"]
    return {"lo": r[0] * s, "mid": r[1] * s, "hi": r[2] * s, "long": MODEL["long"] * s, "short": MODEL["short"] * s}


def outcome(k, start):
    """What happened in the 24 hours from `start`, or None if the window is not complete."""
    w = [k.get(start + i * HOUR) for i in range(24)]
    if None in w:
        return None
    p, high, low = w[0][0], max(c[1] for c in w), min(c[2] for c in w)
    return {"range": (high - low) / p, "down": (p - low) / p, "up": (high - p) / p}


def window_start(now):
    """The next full hour that is at least 10 minutes away."""
    return (now + 10 * 60_000 + HOUR - 1) // HOUR * HOUR


def pct(d):
    return {a: round(100 * b, 2) for a, b in d.items()}


def utc(ms):
    return time.strftime("%Y-%m-%d %H:%M", time.gmtime(ms / 1000))


def update_log(log, now, start, current, data):
    """Adds outcomes to finished windows and today's first forecast. Never edits a forecast."""
    for e in log:
        for c, f in e["coins"].items():
            if "range" not in f and c in data:
                r = outcome(data[c], e["start"])
                if r:
                    f.update(pct(r))
    if current and not any(e["made"][:10] == utc(now)[:10] for e in log):
        log.append({"made": utc(now), "start": start, "start_utc": utc(start), "coins": {c: dict(f) for c, f in current.items()}})
    return log


def record(log, coin=None):
    """Totals of the live record, for one coin or for all: every finished coin-window counts once."""
    done = [f for e in log for c, f in e["coins"].items() if "range" in f and coin in (None, c)]
    return {"since": log[0]["made"][:10] if log else None, "scored": len(done),
            "in_band": sum(f["lo"] <= f["range"] <= f["hi"] for f in done),
            "long_reached": sum(f["down"] >= f["long"] for f in done),
            "short_reached": sum(f["up"] >= f["short"] for f in done)}


def history(coin, k, start, log):
    """One point a day for the chart. live: from the record; otherwise recalculated from data before each window."""
    live = {e["start_utc"][:10]: e for e in log if coin in e["coins"]}
    first = min(live) if live else "9999"
    out = []
    for d in range(PAST + 1, 0, -1):
        s = start - d * DAY
        day = utc(s)[:10]
        if day >= first:
            continue
        f, r = forecast(k, s - HOUR), outcome(k, s)
        if f and r:
            f = pct(f)
            out.append({"day": day, "lo": f["lo"], "hi": f["hi"], "range": pct(r)["range"], "live": False})
    for day, e in sorted(live.items()):
        f = e["coins"][coin]
        if e["start"] >= start - PAST * DAY and "range" in f:
            out.append({"day": day, "lo": f["lo"], "hi": f["hi"], "range": f["range"], "live": True})
    return out[-PAST:]


def build(data, now, log):
    start = window_start(now)
    current, coins, errors = {}, [], []
    for c in COINS:
        k = data.get(c)
        if not k:
            errors.append(f"{c}: no candles")
            continue
        end = min(max(k) + HOUR, start)
        f = forecast(k, end) if start - end <= 3 * HOUR else None
        if not f:
            errors.append(f"{c}: candles are missing or late")
            continue
        current[c] = pct(f)
        coins.append({"coin": c, "price": k[end - HOUR][3], **current[c]})
    log = update_log(log, now, start, current, data)
    for x in coins:
        x["history"] = MODEL["by_coin"].get(x["coin"])
        x["record"] = record(log, x["coin"])
        x["past"] = history(x["coin"], data[x["coin"]], start, log)
    page = {"updated_utc": utc(now), "start_utc": utc(start), "end_utc": utc(start + DAY), "source": "OKX public API",
            "check": MODEL["checked"], "record": record(log), "coins": coins, "errors": errors}
    return page, log


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    data = {}
    for c in COINS:
        try:
            data[c] = candles(c)
        except Exception as e:  # one broken contract must not stop the others
            print(f"{c}: {e}", file=sys.stderr)
    path = OUT / "next24h_log.json"
    log = json.loads(path.read_text()) if path.exists() else []
    page, log = build(data, int(time.time() * 1000), log)
    if not page["coins"]:
        print("No forecast this time; the last good data was kept.", file=sys.stderr)
        return 1
    (OUT / "next24h.json").write_text(json.dumps(page, separators=(",", ":")))
    path.write_text(json.dumps(log, indent=0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
