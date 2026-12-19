#!/usr/bin/env python3
"""Forward paper record of the hypothesis F1_xmom_L30_H3 (cross-sectional momentum, long/short).

Spec (from strategy-market, checked independently):
- Universe on day t: OKX USDT perpetuals without stablecoins and gold, at least 90 daily candles,
  30-day median daily turnover >= 2 million USDT (at least 20 candles); the 100 largest by it.
- Signal: close(t) / close(t-30) - 1.
- Every 3rd day from the start, at the close of day t: long the top 20 % by signal at 0.5/q each,
  short the bottom 20 % at -0.5/q each (q = round(0.2 N), N >= 10). Gross 1, net 0, no leverage.
  Weights drift between rebalances.
- Costs 0.10 % of traded notional; funding per day: longs pay 0.03 %, shorts pay 0.01 %.
Public data only, no keys, no orders. State is kept in paper/data/xmom_state.json and advanced one
confirmed UTC day at a time.
"""
import calendar, json, statistics, sys, time, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "paper" / "data"
STATE = OUT / "xmom_state.json"
API = "https://www.okx.com/api/v5/"
START = "2026-12-20"
H, L, Q, MIN_TURNOVER, MIN_CANDLES, TOP = 3, 30, 0.2, 2e6, 90, 100
COST, FUND_LONG, FUND_SHORT = 0.001, 0.0003, 0.0001
EXCLUDE = {"USDC", "USDT", "DAI", "TUSD", "FDUSD", "USDE", "PYUSD", "USDD", "BUSD", "EURC", "USD1", "RLUSD",
           "XAU", "XAUT", "PAXG"}
DAY = 86_400_000


def get(path, params):
    url = API + path + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "algorithmic-trading-ai-site/1"})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                j = json.load(r)
            if j.get("code") == "0":
                return j["data"]
            raise RuntimeError(f"{path}: {j.get('code')} {j.get('msg')}")
        except Exception:
            if attempt == 4:
                raise
            time.sleep(2 * (attempt + 1))


def fetch_market():
    """-> (closes {coin: {day_ms: close}}, turnover {coin: {day_ms: usdt}}, list_ms {coin: ms})"""
    inst = get("public/instruments", {"instType": "SWAP"})
    coins = {}
    for i in inst:
        base = i["instId"].split("-")[0]
        if (i.get("settleCcy") == "USDT" and i.get("state") == "live" and i["instId"].endswith("-USDT-SWAP")
                and base not in EXCLUDE and i.get("instCategory", "1") == "1"):
            coins[base] = int(i.get("listTime") or 0)
    closes, turn = {}, {}
    for base in sorted(coins):
        rows = get("market/candles", {"instId": f"{base}-USDT-SWAP", "bar": "1Dutc", "limit": 100})
        closes[base], turn[base] = {}, {}
        for r in rows:
            if r[8] == "1":
                ts = int(r[0]); closes[base][ts] = float(r[4]); turn[base][ts] = float(r[6]) * float(r[4])
        time.sleep(0.06)
    return closes, turn, coins


def day_ms(s):
    return int(calendar.timegm(time.strptime(s, "%Y-%m-%d")) * 1000)


def iso(ms):
    return time.strftime("%Y-%m-%d", time.gmtime(ms / 1000))


def target_weights(t, closes, turn, list_ms):
    cand = {}
    for c, cl in closes.items():
        if t not in cl or (t - L * DAY) not in cl:
            continue
        lm = list_ms.get(c) or min(cl)
        first = min(min(cl), lm) if lm else min(cl)
        if t - first < (MIN_CANDLES - 1) * DAY:
            continue
        tv = [turn[c][t - k * DAY] for k in range(30) if (t - k * DAY) in turn[c]]
        if len(tv) < 20:
            continue
        med = statistics.median(tv)
        if med < MIN_TURNOVER:
            continue
        cand[c] = (med, cl[t] / cl[t - L * DAY] - 1)
    uni = sorted(cand, key=lambda c: -cand[c][0])[:TOP]
    if len(uni) < 10:
        return {}
    q = max(1, round(Q * len(uni)))
    ranked = sorted(uni, key=lambda c: -cand[c][1])
    w = {c: 0.5 / q for c in ranked[:q]}
    w.update({c: -0.5 / q for c in ranked[-q:]})
    return w


def advance(state, closes, turn, list_ms, last_confirmed):
    start = day_ms(state["start"])
    t = day_ms(state["last_day"]) + DAY if state.get("last_day") else start
    w, eq = state["w"], state["equity"]
    state.pop("incomplete", None)
    while t <= last_confirmed:
        # A day is closed only when every coin held has its confirmed candle for t and t-1.
        # Otherwise the record stops at the last complete day and retries on the next run.
        missing = [c for c in w if c in list_ms and not (t in closes.get(c, {}) and (t - DAY) in closes.get(c, {}))]
        had_prev = [c for c, cl in closes.items() if (t - DAY) in cl]
        have_now = [c for c in had_prev if t in closes[c]]
        if missing or (had_prev and len(have_now) < 0.9 * len(had_prev)):
            state["incomplete"] = {"day": iso(t), "missing": sorted(missing)[:20],
                                   "coins_with_candle": len(have_now), "coins_expected": len(had_prev)}
            break
        # P&L of day t on weights held since the close of day t-1
        pnl = 0.0; rets = {}
        for c, wc in w.items():
            cl = closes.get(c, {})
            if c in list_ms:
                r = cl[t] / cl[t - DAY] - 1
            else:  # contract delisted while held: closed at its last known price
                r = 0.0
                state.setdefault("notes", []).append(f"{iso(t)}: {c} no longer listed, position closed at last price")
            rets[c] = r; pnl += wc * r
        fund = -(sum(x for x in w.values() if x > 0) * FUND_LONG + sum(-x for x in w.values() if x < 0) * FUND_SHORT)
        eq_new = eq * (1 + pnl + fund)
        w = {c: wc * (1 + rets[c]) * eq / eq_new for c, wc in w.items()}
        k = (t - start) // DAY
        if k % H == 0:
            nw = target_weights(t, closes, turn, list_ms)
            keys = set(w) | set(nw)
            traded = sum(abs(nw.get(c, 0) - w.get(c, 0)) for c in keys)
            eq_new *= 1 - COST * traded
            state["rebalances"].append({"day": iso(t), "long": sorted(c for c, x in nw.items() if x > 0),
                                        "short": sorted(c for c, x in nw.items() if x < 0),
                                        "traded": round(traded, 4)})
            w = nw
        eq = eq_new
        state["history"].append([iso(t), round(eq, 6)])
        state["last_day"] = iso(t)
        t += DAY
    state["w"], state["equity"] = {c: round(x, 8) for c, x in w.items()}, eq
    return state


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    state = json.loads(STATE.read_text()) if STATE.exists() else \
        {"start": START, "last_day": None, "equity": 1.0, "w": {}, "history": [], "rebalances": []}
    now = time.strftime("%Y-%m-%d %H:%M", time.gmtime())
    try:
        closes, turn, list_ms = fetch_market()
        last_confirmed = max(max(v) for v in closes.values() if v)
        state = advance(state, closes, turn, list_ms, last_confirmed)
    except Exception as e:  # keep the last good record, say that this update failed
        state["last_error"] = {"utc": now, "error": str(e)[:300]}
        STATE.write_text(json.dumps(state, indent=1))
        return 1
    state.pop("last_error", None)
    state["updated_utc"] = now
    state["rebalances"] = state["rebalances"][-400:]
    STATE.write_text(json.dumps(state, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
