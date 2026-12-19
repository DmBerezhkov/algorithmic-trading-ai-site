#!/usr/bin/env python3
"""Builds market/data/summary.json for the site from OKX public endpoints.

Per coin (USDT perpetual swap): last price, 24h change, ATR(14 days) in % of price,
the stop distance a 2 x ATR stop would need today, the share of the planned risk
that fees and slippage would take with that stop, 30-day realised volatility
(annualised) and the current funding rate. Public data only: no keys, no orders.
"""
import json, math, sys, time, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "market" / "data"
API = "https://www.okx.com/api/v5/"
COINS = ["BTC", "ETH", "SOL", "XRP", "BNB", "DOGE", "ADA", "LTC", "LINK", "AVAX", "SUI", "NEAR"]
COST_PER_SIDE = 0.0005 + 0.0003  # taker fee + slippage, as in the free calculator defaults


def get(path, params):
    url = API + path + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "algorithmic-trading-ai-site/1"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                j = json.load(r)
            if j.get("code") == "0":
                return j["data"]
            raise RuntimeError(f"{path}: {j.get('code')} {j.get('msg')}")
        except Exception:
            if attempt == 3:
                raise
            time.sleep(2 * (attempt + 1))


def wilder_atr(h, l, cl, n=14):
    tr = [max(h[i] - l[i], abs(h[i] - cl[i - 1]), abs(l[i] - cl[i - 1])) for i in range(1, len(cl))]
    atr = sum(tr[:n]) / n
    for x in tr[n:]:
        atr = (atr * (n - 1) + x) / n
    return atr


def coin(c):
    inst = f"{c}-USDT-SWAP"
    t = get("market/ticker", {"instId": inst})[0]
    last, open24 = float(t["last"]), float(t["open24h"])
    rows = get("market/candles", {"instId": inst, "bar": "1Dutc", "limit": 60})
    rows = sorted((r for r in rows if r[8] == "1"), key=lambda r: int(r[0]))  # confirmed daily candles
    h = [float(r[2]) for r in rows]; l = [float(r[3]) for r in rows]; cl = [float(r[4]) for r in rows]
    if len(cl) < 31:
        raise RuntimeError(f"{inst}: only {len(cl)} daily candles")
    atr_pct = 100 * wilder_atr(h, l, cl) / cl[-1]
    rets = [math.log(cl[i] / cl[i - 1]) for i in range(len(cl) - 30, len(cl))]
    m = sum(rets) / len(rets)
    vol = 100 * math.sqrt(sum((r - m) ** 2 for r in rets) / (len(rets) - 1)) * math.sqrt(365)
    hr = get("market/candles", {"instId": inst, "bar": "1H", "limit": 100})
    hr = sorted((r for r in hr if r[8] == "1"), key=lambda r: int(r[0]))
    atr1h_pct = 100 * wilder_atr([float(r[2]) for r in hr], [float(r[3]) for r in hr], [float(r[4]) for r in hr]) / float(hr[-1][4])
    f = get("public/funding-rate", {"instId": inst})[0]
    rate = float(f["fundingRate"])
    interval_h = (int(f["nextFundingTime"]) - int(f["fundingTime"])) / 3_600_000 or 8
    stop_pct = 2 * atr_pct
    return {
        "coin": c, "price": last, "change24h_pct": round(100 * (last / open24 - 1), 2),
        "atr14_pct": round(atr_pct, 2), "stop2atr_pct": round(stop_pct, 2),
        "costs_share_pct": round(100 * 2 * COST_PER_SIDE * 100 / (stop_pct + 2 * COST_PER_SIDE * 100), 1),
        "atr1h_pct": round(atr1h_pct, 3), "stop2atr1h_pct": round(2 * atr1h_pct, 2),
        # share of a risk limit that includes costs (the calculator default): costs / (move + costs)
        "costs_share_1h_pct": round(100 * 2 * COST_PER_SIDE * 100 / (2 * atr1h_pct + 2 * COST_PER_SIDE * 100), 1),
        "last_hour_utc": time.strftime("%Y-%m-%d %H:00", time.gmtime(int(hr[-1][0]) / 1000 + 3600)),
        "vol30_pct": round(vol, 1),
        "funding_pct": round(100 * rate, 4), "funding_interval_h": round(interval_h, 2),
        "funding_annual_pct": round(100 * rate * 24 * 365 / interval_h, 1),
        "last_daily_close_utc": time.strftime("%Y-%m-%d", time.gmtime(int(rows[-1][0]) / 1000)),
    }


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    coins, errors = [], []
    for c in COINS:
        try:
            coins.append(coin(c))
        except Exception as e:  # a delisted or renamed contract must not break the page
            errors.append(f"{c}: {e}"[:200])
    out = {"updated_utc": time.strftime("%Y-%m-%d %H:%M", time.gmtime()), "source": "OKX public API",
           "cost_per_side_pct": round(100 * COST_PER_SIDE, 3), "coins": coins, "errors": errors}
    if coins:
        (OUT / "summary.json").write_text(json.dumps(out, indent=1))
    (OUT / "status.json").write_text(json.dumps({"ok": bool(coins), "utc": out["updated_utc"], "errors": errors}, indent=1))
    return 0 if coins else 1


if __name__ == "__main__":
    sys.exit(main())
