#!/usr/bin/env python3
"""Fit and check the 24-hour range forecast. Rules: research/protocol-2026-12-next-24h.md
Usage: calibrate.py <folder with <COIN>-USDT-SWAP.csv.gz hourly candles> [model.json]"""
import glob, json, os, sys
import numpy as np, pandas as pd

PAGE = ["BTC", "ETH", "SOL", "XRP", "BNB", "DOGE", "ADA", "LTC", "LINK", "AVAX", "SUI", "NEAR"]
H = 3_600_000
rows = []
for f in sorted(glob.glob(os.path.join(sys.argv[1], "*.csv.gz"))):
    c = os.path.basename(f).split("-")[0]
    d = pd.read_csv(f).drop_duplicates("ts_ms").set_index("ts_ms").sort_index()
    d = d.reindex(range(d.index[0], d.index[-1] + H, H))
    o, h, l, cl = (d[k].to_numpy() for k in ("open", "high", "low", "close"))
    r2 = np.r_[np.nan, np.diff(np.log(cl)) ** 2]
    rv = pd.Series(r2).rolling(24).sum().to_numpy()                 # variance of the 24 hours ending with candle i
    lv = np.log(np.where(rv > 0, rv, np.nan))
    # ATR on 24-hour blocks ending with candle i, simple mean of 14
    hi, lo = pd.Series(h).rolling(24).max().to_numpy(), pd.Series(l).rolling(24).min().to_numpy()
    for i in range(24 * 22 + 1, len(d) - 25):
        t = int(d.index[i])
        day, hour = t // (24 * H), t // H % 24
        if hour != day * 7 % 24:
            continue
        w = slice(i + 2, i + 26)                                     # one hour skipped, then 24 hours
        if np.isnan(o[w]).any() or len(o[w]) < 24:
            continue
        x = lv[[i - 24 * k for k in range(22)]]
        if np.isnan(x).any():
            continue
        b = [i - 24 * k for k in range(14)]
        pc = cl[[j - 24 for j in b]]
        atr = np.mean(np.maximum(hi[b], pc) - np.minimum(lo[b], pc)) / cl[i]
        p = o[i + 2]
        rows.append((c, t, x[0], x[:5].mean(), x.mean(), np.nansum(r2[w]), (h[w].max() - l[w].min()) / p,
                     (p - l[w].min()) / p, (h[w].max() - p) / p, atr))
D = pd.DataFrame(rows, columns="coin t d1 d5 d22 rv range long short atr".split())
D["year"] = pd.to_datetime(D.t, unit="ms").dt.year
D = D[D.rv > 0]
fit, test = D[D.year < 2024].copy(), D[D.year >= 2024].copy()
X = lambda d: np.c_[np.ones(len(d)), d.d1, d.d5, d.d22]
w = np.linalg.lstsq(X(fit), np.log(fit.rv), rcond=None)[0]
print("windows: fit", len(fit), "test", len(test), "coins", D.coin.nunique(), "weights", w.round(4))


def report(name, scale):
    q = {k: (fit[k] / scale(fit)).quantile(p) for k, p in (("range", [.1, .5, .9]), ("long", .9), ("short", .9))}
    s = scale(test)
    inside = (test.range >= q["range"][.1] * s) & (test.range <= q["range"][.9] * s)
    hit = {k: test[k] >= q[k] * s for k in ("long", "short")}
    level = pd.qcut((s / s.groupby(test.coin).transform("median")), 5, labels=False)
    page = test.coin.isin(PAGE)
    pc = lambda v: [round(100 * float(a), 1) for a in v]
    print(f"\n{name}: quantiles", {k: (v.round(3).tolist() if hasattr(v, "tolist") and k == 'range' else round(float(v), 3)) for k, v in q.items()})
    print("  range in band %", pc([inside.mean()]), "by year", pc(inside.groupby(test.year).mean()), "by fifth", pc(inside.groupby(level).mean()),
          "page coins", pc([inside[page].mean()]), test[page].coin.nunique())
    for k in hit:
        print(f"  one in ten, against a {k} %", pc([hit[k].mean()]), "by year", pc(hit[k].groupby(test.year).mean()),
              "by fifth", pc(hit[k].groupby(level).mean()), "page coins", pc([hit[k][page].mean()]))
    band = (q["range"][.9] - q["range"][.1]) * s
    print("  mean width of the band %.2f %%, mean distance long %.2f %% short %.2f %%, below median %.1f %%, typical miss of the median %.1f %%"
          % (100 * band.mean(), 100 * (q["long"] * s).mean(), 100 * (q["short"] * s).mean(), 100 * (test.range < q["range"][.5] * s).mean(),
             100 * (np.exp(np.abs(np.log(test.range / (q["range"][.5] * s))).median()) - 1)))
    print("  per page coin in band", {c: round(100 * float(inside[test.coin == c].mean()), 1) for c in PAGE if (test.coin == c).any()})
    return q, inside, hit


q, inside, hit = report("HAR forecast", lambda d: pd.Series(np.sqrt(np.exp(X(d) @ w)), index=d.index))
report("ATR(14)", lambda d: d.atr)
if len(sys.argv) > 2:
    json.dump({"weights": [round(float(a), 6) for a in w],
               "range": [round(float(q["range"][p]), 5) for p in (.1, .5, .9)],
               "long": round(float(q["long"]), 5), "short": round(float(q["short"]), 5),
               "fitted_on": "2021-2023, 63 OKX perpetual swaps",
               "checked": {"from": "2024-01-01", "to": "2026-12-19", "windows": int(len(test)), "coins": int(test.coin.nunique()),
                           "in_band_pct": round(100 * float(inside.mean()), 1),
                           "long_pct": round(100 * float(hit["long"].mean()), 1), "short_pct": round(100 * float(hit["short"].mean()), 1)}},
              open(sys.argv[2], "w"), indent=1)
if len(sys.argv) > 3:                                    # per coin, for the page; other data: calibrate.py <folder> - <out> <model.json>
    if len(sys.argv) > 4:
        m = json.load(open(sys.argv[4]))
        s = pd.Series(np.sqrt(np.exp(X(test) @ np.array(m["weights"]))), index=test.index)
        inside = (test.range >= m["range"][0] * s) & (test.range <= m["range"][2] * s)
        hit = {k: test[k] >= m[k] * s for k in ("long", "short")}
    json.dump({c: {"in_band_pct": round(100 * float(inside[test.coin == c].mean()), 1),
                   "long_pct": round(100 * float(hit["long"][test.coin == c].mean()), 1),
                   "short_pct": round(100 * float(hit["short"][test.coin == c].mean()), 1),
                   "days": int((test.coin == c).sum())} for c in PAGE if (test.coin == c).any()}, open(sys.argv[3], "w"))
