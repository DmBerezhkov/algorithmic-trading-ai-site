"""Round 2 (hourly) engine and runner: python3 hourly.py <hourly_dir> <out.json>
See research/protocol-2026-12-hourly.md."""
import json, math, sys
from pathlib import Path
import numpy as np, pandas as pd

FEE, SLIP, FUND_DAY = 0.0005, 0.0005, 0.0003
T0, T1, S = "2021-01-01", "2023-12-31", "2024-01-01"


def load(folder):
    out = {}
    for f in sorted(Path(folder).glob("*.csv.gz")):
        d = pd.read_csv(f)
        if len(d) < 24 * 90:
            continue
        d.index = pd.to_datetime(d.ts_ms, unit="ms")
        d = d[["open", "high", "low", "close"]].astype(float)
        d = d.iloc[24 * 60:]  # 60-day warm-up after the first candle
        out[f.name.split("-")[0]] = d
    return out


def tstat(x):
    x = np.asarray(x, float)
    if len(x) < 3 or x.std(ddof=1) == 0:
        return float("nan")
    return x.mean() / (x.std(ddof=1) / math.sqrt(len(x)))


def p1(t):
    return 0.5 * (1 - math.erf(t / math.sqrt(2))) if not np.isnan(t) else 1.0


def maxdd(cum):
    cum = np.asarray(cum, float)
    if not len(cum):
        return 0.0
    peak = np.maximum.accumulate(np.concatenate([[0], cum]))[1:]
    return float((peak - cum).max())


# ------------------------------------------------------------------ E
def intraday_momentum(D, H, both, cm=1.0):
    rows = []
    fee = (FEE + SLIP) * cm
    for coin, d in D.items():
        day = d.index.normalize()
        g = d.groupby(day)
        for dt, x in g:
            if len(x) < 24:
                continue
            o0 = x["open"].iloc[0]
            cH = x["close"].iloc[H - 1]  # close of hour H-1 = price at H:00
            entry = x["open"].iloc[H]
            exit_ = x["close"].iloc[23]
            sig = cH / o0 - 1
            side = 1 if sig > 0 else (-1 if both and sig < 0 else 0)
            if not side:
                continue
            ret = side * (exit_ / entry - 1) - fee * (1 + exit_ / entry) - FUND_DAY * cm * (24 - H) / 24
            rows.append((dt, coin, ret))
    return pd.DataFrame(rows, columns=["date", "coin", "ret"])


# ------------------------------------------------------------------ F
def vol_breakout(D, k, both, cm=1.0):
    rows = []
    fee = (FEE + SLIP) * cm
    for coin, d in D.items():
        day = d.index.normalize()
        days = list(d.groupby(day))
        for (dprev, xp), (dt, x) in zip(days[:-1], days[1:]):
            if len(x) < 24 or len(xp) < 24:
                continue
            rng = xp["high"].max() - xp["low"].min()
            o0 = x["open"].iloc[0]
            up, dn = o0 + k * rng, o0 - k * rng
            hi, lo, op = x["high"].values, x["low"].values, x["open"].values
            exit_ = x["close"].iloc[23]
            for h in range(24):
                side = 0
                if hi[h] >= up:
                    side, entry = 1, max(up, op[h])
                elif both and lo[h] <= dn:
                    side, entry = -1, min(dn, op[h])
                if side:
                    ret = side * (exit_ / entry - 1) - fee * (1 + exit_ / entry) - FUND_DAY * cm * (24 - h) / 24
                    rows.append((dt, coin, ret))
                    break
    return pd.DataFrame(rows, columns=["date", "coin", "ret"])


# ------------------------------------------------------------------ G
def basket_returns(D):
    r = pd.DataFrame({c: d["close"].pct_change() for c, d in D.items()})
    return r.mean(axis=1, skipna=True).dropna()


def seasonality(bret, variant, cm=1.0):
    tune = bret[(bret.index >= T0) & (bret.index <= T1 + " 23:59")]
    fee = (FEE + SLIP) * cm
    if variant in (1, 2):
        by = tune.groupby(tune.index.hour).mean()
        top = set(by.nlargest(4).index); bot = set(by.nsmallest(4).index)
        pos = pd.Series(0.0, index=bret.index)
        pos[bret.index.hour.isin(top)] = 1.0
        if variant == 2:
            pos[bret.index.hour.isin(bot)] = -1.0
        label = f"hours long {sorted(top)}" + (f", short {sorted(bot)}" if variant == 2 else "")
    else:
        by = tune.groupby(tune.index.dayofweek).mean()
        top = set(by.nlargest(2).index)
        pos = pd.Series(0.0, index=bret.index)
        pos[bret.index.dayofweek.isin(top)] = 1.0
        label = f"weekdays long {sorted(top)} (0=Mon)"
    turn = pos.diff().abs().fillna(pos.abs())
    hourly = pos * bret - fee * turn - FUND_DAY * cm / 24 * pos.abs()
    return hourly.groupby(hourly.index.normalize()).sum(), label


# ------------------------------------------------------------------ stats
def trade_stats(df, a, b=None):
    d = df[(df.date >= a) & ((df.date <= b) if b else True)].sort_values("date")
    if d.empty:
        return dict(n=0, t=float("nan"))
    daily = d.groupby("date").ret.mean()  # equal capital split across that day's trades
    cum = daily.cumsum().values
    yrs = max((d.date.max() - d.date.min()).days / 365.25, 0.5)
    return dict(n=len(d), mean=d.ret.mean(), t=tstat(d.ret), total=daily.sum(), dd=maxdd(cum),
                ann_over_dd=(daily.sum() / yrs) / max(maxdd(cum), 1e-9),
                by_year=daily.groupby(daily.index.year).sum().round(4).to_dict())


def day_stats(s, a, b=None):
    s = s[(s.index >= a) & ((s.index <= b + " 23:59") if b else True)]
    cum = s.cumsum().values; yrs = len(s) / 365.25
    return dict(n=len(s), mean=s.mean(), t=tstat(s.values), total=s.sum(), dd=maxdd(cum),
                ann_over_dd=(s.sum() / yrs) / max(maxdd(cum), 1e-9),
                by_year=s.groupby(s.index.year).sum().round(4).to_dict())


def main(folder, out_path):
    D = load(folder)
    print("coins", len(D), flush=True)
    res = []
    for H in (6, 12, 18):
        for both in (True, False):
            res.append(("E", f"E H={H} {'long+short' if both else 'long only'}", dict(H=H, both=both)))
    for k in (0.3, 0.5, 0.8):
        for both in (False, True):
            res.append(("F", f"F k={k} {'long+short' if both else 'long only'}", dict(k=k, both=both)))
    res += [("G", "G top-4 hours long", dict(v=1)), ("G", "G top-4 long / bottom-4 short", dict(v=2)),
            ("G", "G best 2 weekdays long", dict(v=3))]
    bret = basket_returns(D)

    def run(fam, p, cm=1.0, Dx=None):
        Dx = Dx or D
        if fam == "E":
            return intraday_momentum(Dx, p["H"], p["both"], cm)
        if fam == "F":
            return vol_breakout(Dx, p["k"], p["both"], cm)
        return seasonality(bret if Dx is D else basket_returns(Dx), p["v"], cm)[0]

    def st(fam, r, a, b=None):
        return trade_stats(r, a, b) if fam in "EF" else day_stats(r, a, b)

    out = []
    for fam, name, p in res:
        r = run(fam, p)
        tu, te = st(fam, r, T0, T1), st(fam, r, S)
        extra = seasonality(bret, p["v"])[1] if fam == "G" else None
        out.append(dict(family=fam, name=name, params=p, label=extra, tune=tu, test=te, _r=r))
        print(name, extra or "", "| tune t=%.2f | test t=%.2f" % (tu["t"], te["t"]), flush=True)
    chosen = {f: max([o for o in out if o["family"] == f and not np.isnan(o["tune"]["t"])], key=lambda o: o["tune"]["t"]) for f in "EFG"}
    ps = {f: p1(o["test"]["t"]) for f, o in chosen.items()}
    order = sorted(ps, key=ps.get); holm = {f: False for f in ps}
    for i, f in enumerate(order):
        if ps[f] <= 0.05 / (len(order) - i):
            holm[f] = True
        else:
            break
    checks = {}
    for f, o in chosen.items():
        te = o["test"]
        dbl = st(f, run(f, o["params"], 2.0), S)
        if f in "EF":
            dd = o["_r"]; dd = dd[dd.date >= S]
            top2 = list(dd.groupby("coin").ret.sum().nlargest(2).index)
            wo = st(f, run(f, o["params"], 1.0, {c: v for c, v in D.items() if c not in top2}), S)
        else:
            top2, wo = [], te
        checks[f] = dict(name=o["name"], p_one_sided=ps[f], holm_significant=holm[f],
                         every_year_positive=all(v > 0 for v in te["by_year"].values()),
                         doubled=dbl["total"], doubled_positive=dbl["total"] > 0,
                         top2_removed=top2, without_top2=wo["total"], without_top2_positive=wo["total"] > 0,
                         ann_over_dd=te["ann_over_dd"], ann_over_dd_ok=te["ann_over_dd"] >= 1,
                         trades_ok=te["n"] >= 180)
        checks[f]["PASS"] = all(checks[f][k] for k in ("holm_significant", "every_year_positive", "doubled_positive",
                                                       "without_top2_positive", "ann_over_dd_ok", "trades_ok"))

    def clean(x):
        if isinstance(x, dict):
            return {str(k): clean(v) for k, v in x.items() if k != "_r"}
        if isinstance(x, list):
            return [clean(v) for v in x]
        if isinstance(x, (float, np.floating)):
            return None if np.isnan(x) else round(float(x), 6)
        if isinstance(x, (np.integer,)):
            return int(x)
        if isinstance(x, (np.bool_,)):
            return bool(x)
        return x
    json.dump(clean(dict(coins=len(D), variants=out, chosen={f: o["name"] for f, o in chosen.items()}, checks=checks)),
              open(out_path, "w"), indent=1)
    print(json.dumps(clean(checks), indent=1))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
