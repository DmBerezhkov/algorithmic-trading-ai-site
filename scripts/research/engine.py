"""Backtest engine for the December 2026 strategy search (see research/protocol-2026-12.md)."""
import gzip, json, math
from pathlib import Path
import numpy as np, pandas as pd

FEE, SLIP, FUND = 0.0005, 0.0005, 0.0003
TUNE = ("2021-01-01", "2023-12-31")
TEST_START = "2024-01-01"
U22_CUTOFF = pd.Timestamp("2022-01-01")


def load(folder, cutoff=None):
    o, h, l, c = {}, {}, {}, {}
    for f in sorted(Path(folder).glob("*.csv.gz")):
        d = pd.read_csv(f)
        if len(d) < 120:
            continue
        idx = pd.to_datetime(d.ts_ms, unit="ms").dt.normalize()
        if cutoff is not None and idx.iloc[0] > cutoff:
            continue
        name = f.name.split("-")[0]
        for m, col in ((o, "open"), (h, "high"), (l, "low"), (c, "close")):
            m[name] = pd.Series(d[col].values, index=idx)
    P = {k: pd.DataFrame(v).sort_index() for k, v in (("open", o), ("high", h), ("low", l), ("close", c))}
    return P


def atr(P, n=14):
    c, h, l = P["close"], P["high"], P["low"]
    pc = c.shift(1)
    tr = np.maximum(np.maximum(h - l, (h - pc).abs()), (l - pc).abs())
    return tr.ewm(alpha=1 / n, adjust=False, min_periods=n).mean()


def eligible(P, warm=60):
    have = P["close"].notna()
    age = have.cumsum()
    return have & (age > warm)


# ------------------------------------------------------------------ family A
def trend_trades(P, A, N, both, cost_mult=1.0, coins=None):
    """Per-coin daily channel trend. Signal on close t, entry at open t+1."""
    out = []
    fee = (FEE + SLIP) * cost_mult
    fund = FUND * cost_mult
    elig = eligible(P)
    for coin in (coins or P["close"].columns):
        o, h, l, c = (P[k][coin].values for k in ("open", "high", "low", "close")); a = A[coin].values
        e = elig[coin].values
        idx = P["close"].index
        hi = pd.Series(h).shift(1).rolling(N, min_periods=N).max().values
        lo = pd.Series(l).shift(1).rolling(N, min_periods=N).min().values
        hx = pd.Series(h).shift(1).rolling(N // 2, min_periods=N // 2).max().values
        lx = pd.Series(l).shift(1).rolling(N // 2, min_periods=N // 2).min().values
        pos = None
        T = len(c)
        for t in range(T - 1):
            if pos is None:
                if not e[t] or np.isnan(c[t]) or np.isnan(hi[t]) or np.isnan(a[t]) or np.isnan(o[t + 1]):
                    continue
                side = 1 if c[t] > hi[t] else (-1 if both and c[t] < lo[t] else 0)
                if side:
                    entry = o[t + 1]; risk = 2 * a[t]
                    pos = dict(side=side, entry=entry, stop=entry - side * risk, risk=risk, t_in=t + 1)
                continue
            # position open: day t is a holding day (t >= t_in)
            if t < pos["t_in"]:
                continue
            s = pos["side"]; exit_px = None
            if s == 1 and l[t] <= pos["stop"]:
                exit_px = min(o[t], pos["stop"])
            elif s == -1 and h[t] >= pos["stop"]:
                exit_px = max(o[t], pos["stop"])
            elif (s == 1 and c[t] < lx[t]) or (s == -1 and c[t] > hx[t]):
                exit_px = o[t + 1]; t_exit = t + 1
            if exit_px is not None:
                t_exit = t if (s == 1 and l[t] <= pos["stop"]) or (s == -1 and h[t] >= pos["stop"]) else t + 1
                days = max(1, t_exit - pos["t_in"])
                gross = s * (exit_px - pos["entry"])
                cost = fee * (pos["entry"] + exit_px) + fund * days * pos["entry"]
                out.append((idx[t_exit], coin, s, (gross - cost) / pos["risk"]))
                pos = None
    return pd.DataFrame(out, columns=["date", "coin", "side", "R"])


# ------------------------------------------------------------- portfolios
def run_portfolio(P, A, weights_fn, rebalance, cost_mult=1.0, exclude=()):
    """weights_fn(t_index) -> pd.Series of target weights decided on close t, held from t+1.
    rebalance: 'daily' or 'weekly' (decide on Sunday close = Monday 00:00 UTC)."""
    c = P["close"].drop(columns=[x for x in exclude if x in P["close"].columns])
    r = c.pct_change().fillna(0.0)
    dates = c.index
    w = pd.Series(0.0, index=c.columns)
    rows, contrib = [], pd.Series(0.0, index=c.columns)
    fee = (FEE + SLIP) * cost_mult; fund = FUND * cost_mult
    for k in range(1, len(dates)):
        t_prev = dates[k - 1]
        decide = rebalance == "daily" or t_prev.weekday() == 6
        cost = 0.0
        if decide:
            nw = weights_fn(t_prev, exclude).reindex(c.columns).fillna(0.0)
            cost = fee * (nw - w).abs().sum()
            w = nw
        day = r.iloc[k]
        pnl = (w * day)
        if dates[k] >= pd.Timestamp(TEST_START):
            contrib += pnl
        ret = pnl.sum() - cost - fund * w.abs().sum()
        rows.append((dates[k], ret))
    s = pd.Series(dict(rows))
    return s, contrib


def inv_vol(cands, A, t):
    v = (A.loc[t, cands] / 1).replace(0, np.nan)
    return 1 / v


def make_xsmom(P, A, L, longshort, elig):
    c = P["close"]
    past = c.shift(1) / c.shift(1 + L) - 1  # skip the last day
    def fn(t, exclude):
        ok = elig.loc[t] & past.loc[t].notna() & A.loc[t].notna()
        ok[list(set(exclude) & set(ok.index))] = False
        x = past.loc[t][ok]
        if len(x) < 10:
            return pd.Series(dtype=float)
        k = max(1, int(len(x) * 0.2))
        top = x.nlargest(k).index; bot = x.nsmallest(k).index
        atrp = A.loc[t] / c.loc[t]
        wl = (1 / atrp[top]); wl = wl / wl.sum()
        if not longshort:
            return wl
        ws = (1 / atrp[bot]); ws = ws / ws.sum()
        return pd.concat([0.5 * wl, -0.5 * ws])
    return fn


def make_regime(P, A, L, S, elig, btc="BTC"):
    c = P["close"]
    past = c / c.shift(L) - 1
    sma = c[btc].rolling(S, min_periods=S).mean()
    held = {"w": pd.Series(dtype=float)}
    def fn(t, exclude):
        if t.weekday() == 6:
            ok = elig.loc[t] & past.loc[t].notna() & A.loc[t].notna()
            ok[list(set(exclude) & set(ok.index))] = False
            x = past.loc[t][ok]
            if len(x) >= 5:
                top = x.nlargest(5).index
                atrp = A.loc[t] / c.loc[t]
                wl = 1 / atrp[top]; held["w"] = wl / wl.sum()
            else:
                held["w"] = pd.Series(dtype=float)
        if not (c.loc[t, btc] > sma.loc[t]):
            return pd.Series(dtype=float)
        return held["w"]
    return fn


def make_reversal(P, A, L, elig):
    c = P["close"]
    past = c / c.shift(L) - 1
    def fn(t, exclude):
        ok = elig.loc[t] & past.loc[t].notna() & A.loc[t].notna()
        ok[list(set(exclude) & set(ok.index))] = False
        x = past.loc[t][ok]
        if len(x) < 10:
            return pd.Series(dtype=float)
        k = max(1, int(len(x) * 0.2))
        losers = x.nsmallest(k).index; winners = x.nlargest(k).index
        atrp = A.loc[t] / c.loc[t]
        wl = 1 / atrp[losers]; wl = wl / wl.sum()
        ws = 1 / atrp[winners]; ws = ws / ws.sum()
        return pd.concat([0.5 * wl, -0.5 * ws])
    return fn


# ------------------------------------------------------------------ stats
def tstat(x):
    x = np.asarray(x, float); x = x[~np.isnan(x)]
    if len(x) < 3 or x.std(ddof=1) == 0:
        return float("nan")
    return x.mean() / (x.std(ddof=1) / math.sqrt(len(x)))


def pval_one_sided(t, n):
    from math import erf, sqrt
    # normal approximation (n is large in every case here)
    return 0.5 * (1 - erf(t / sqrt(2)))


def maxdd(cum):
    cum = np.asarray(cum, float)
    peak = np.maximum.accumulate(np.concatenate([[0], cum]))[1:]
    return float((peak - cum).max()) if len(cum) else 0.0


def trade_stats(df, start, end=None):
    d = df[(df.date >= start) & ((df.date <= end) if end else True)].sort_values("date")
    if d.empty:
        return dict(n=0)
    cum = d.R.cumsum().values
    years = (d.date.max() - d.date.min()).days / 365.25 or 1
    return dict(n=len(d), mean=d.R.mean(), t=tstat(d.R), sumR=d.R.sum(), dd=maxdd(cum),
                ann_over_dd=(d.R.sum() / years) / max(maxdd(cum), 1e-9),
                by_year=d.groupby(d.date.dt.year).R.sum().round(1).to_dict())


def port_stats(s, start, end=None):
    s = s[(s.index >= start) & ((s.index <= end) if end else True)]
    wk = s.resample("W-SUN").sum()
    cum = s.cumsum().values
    years = len(s) / 365.25
    return dict(n_weeks=len(wk), mean_wk=wk.mean(), t=tstat(wk.values), total=s.sum(), dd=maxdd(cum),
                ann=s.sum() / years, ann_over_dd=(s.sum() / years) / max(maxdd(cum), 1e-9),
                by_year=s.groupby(s.index.year).sum().round(4).to_dict())
