"""Runs the pre-registered search: python3 run_search.py <daily_dir> <out.json>"""
import json, sys
import numpy as np, pandas as pd
import engine as E

folder, out_path = sys.argv[1], sys.argv[2]
universe = sys.argv[3] if len(sys.argv) > 3 else "U22"
P = E.load(folder, cutoff=E.U22_CUTOFF if universe == "U22" else None)
A = E.atr(P); el = E.eligible(P)
T0, T1 = E.TUNE; S = E.TEST_START
print(universe, "coins:", P["close"].shape[1], "days:", P["close"].shape[0], P["close"].index[0].date(), "→", P["close"].index[-1].date(), flush=True)

variants = []
for N in (20, 55, 100):
    for both in (False, True):
        variants.append(("A", f"A N={N} {'long+short' if both else 'long only'}", dict(N=N, both=both)))
for L in (7, 30, 90):
    for ls in (True, False):
        variants.append(("B", f"B L={L} {'long/short' if ls else 'long only'}", dict(L=L, ls=ls)))
for L in (14, 30):
    for Sm in (50, 100, 200):
        variants.append(("C", f"C L={L} BTC>SMA{Sm}", dict(L=L, S=Sm)))
variants += [("D", "D L=1 daily", dict(L=1, reb="daily")), ("D", "D L=3 daily", dict(L=3, reb="daily")),
             ("D", "D L=7 weekly", dict(L=7, reb="weekly"))]


def run(fam, p, cost_mult=1.0, exclude=()):
    if fam == "A":
        coins = [c for c in P["close"].columns if c not in exclude]
        return E.trend_trades(P, A, p["N"], p["both"], cost_mult, coins)
    if fam == "B":
        fn, reb = E.make_xsmom(P, A, p["L"], p["ls"], el), "weekly"
    elif fam == "C":
        fn, reb = E.make_regime(P, A, p["L"], p["S"], el), "weekly"
    else:
        fn, reb = E.make_reversal(P, A, p["L"], el), p["reb"]
    return E.run_portfolio(P, A, fn, reb, cost_mult, exclude)


def stats(fam, res, start, end=None):
    return E.trade_stats(res, start, end) if fam == "A" else E.port_stats(res[0], start, end)


results = []
for fam, name, p in variants:
    res = run(fam, p)
    tune = stats(fam, res, T0, T1); test = stats(fam, res, S)
    results.append(dict(family=fam, name=name, params=p, tune=tune, test=test, _res=res))
    print(name, "| tune t=%.2f" % tune.get("t", float("nan")), "| test t=%.2f" % test.get("t", float("nan")), flush=True)

chosen = {}
for fam in "ABCD":
    fr = [r for r in results if r["family"] == fam and not np.isnan(r["tune"].get("t", np.nan))]
    chosen[fam] = max(fr, key=lambda r: r["tune"]["t"])

# Holm over the four chosen variants, one-sided p on the test period
ps = {fam: E.pval_one_sided(r["test"]["t"], 0) if not np.isnan(r["test"]["t"]) else 1.0 for fam, r in chosen.items()}
order = sorted(ps, key=ps.get); holm = {}
for i, fam in enumerate(order):
    holm[fam] = ps[fam] <= 0.05 / (len(order) - i)
    if not holm[fam]:
        for f2 in order[i + 1:]:
            holm[f2] = False
        break

checks = {}
for fam, r in chosen.items():
    p = r["params"]; res = r["_res"]
    test = r["test"]
    dbl = stats(fam, run(fam, p, 2.0), S)
    if fam == "A":
        d = res[res.date >= S]
        top2 = list(d.groupby("coin").R.sum().nlargest(2).index)
    else:
        s, contrib0 = res  # contributions accumulated over the test period only
        top2 = list(contrib0.nlargest(2).index)
    ex = stats(fam, run(fam, p, 1.0, tuple(top2)), S)
    byy = test.get("by_year", {})
    key_total = "sumR" if fam == "A" else "total"
    checks[fam] = dict(
        name=r["name"], p_one_sided=ps[fam], holm_significant=holm[fam],
        every_year_positive=all(v > 0 for v in byy.values()) if byy else False,
        doubled_costs=dbl.get(key_total), doubled_positive=(dbl.get(key_total) or 0) > 0,
        top2_removed=top2, without_top2=ex.get(key_total), without_top2_positive=(ex.get(key_total) or 0) > 0,
        ann_over_dd=test.get("ann_over_dd"), ann_over_dd_ok=(test.get("ann_over_dd") or 0) >= 1,
        trades_ok=(test.get("n", 0) >= 180) if fam == "A" else True)
    checks[fam]["PASS"] = all(checks[fam][k] for k in ("holm_significant", "every_year_positive", "doubled_positive",
                                                       "without_top2_positive", "ann_over_dd_ok", "trades_ok"))

def clean(o):
    if isinstance(o, dict):
        return {str(k): clean(v) for k, v in o.items() if k != "_res"}
    if isinstance(o, list):
        return [clean(v) for v in o]
    if isinstance(o, (np.floating, float)):
        return None if np.isnan(o) else round(float(o), 5)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    return o

json.dump(clean(dict(universe=universe, coins=int(P["close"].shape[1]), variants=results,
                     chosen={f: r["name"] for f, r in chosen.items()}, checks=checks)), open(out_path, "w"), indent=1)
print(json.dumps(clean(checks), indent=1))
