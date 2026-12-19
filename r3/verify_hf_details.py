#!/usr/bin/env python3
"""All Hugging Face vs OKX API discrepancies on the common period. Usage: python3 -I verify_hf_details.py RAW_DIR OKX_DATA_DIR"""
import glob, json, os, sys
import pandas as pd
raw, okx = sys.argv[1], sys.argv[2]
out = {}
def norm(f, swap=True):
    b = f.replace(".parquet", "").replace("-funding_rate", "")
    return b.replace("_USDT_USDT", "-USDT-SWAP") if swap else b.replace("_USDT", "-USDT-SWAP")
for kind, fn, ref_fn, col in (("futures_1d", "hf_futures_1d.csv.gz", "candles_1Dutc.csv", "close"),
                              ("spot_1d", "hf_spot_1d.csv.gz", "spot_1Dutc.csv", "spot_close")):
    h = pd.read_csv(os.path.join(raw, fn))
    h["inst"] = h.file.map(lambda f: norm(f, kind == "futures_1d"))
    h["date"] = pd.to_datetime(h.date, utc=True).dt.strftime("%Y-%m-%d")
    o = pd.read_csv(os.path.join(okx, ref_fn))[["date", "inst", col]].rename(columns={col: "close_okx"})
    common = sorted(set(h.inst) & set(o.inst))
    h, o = h[h.inst.isin(common)], o[o.inst.isin(common)]
    j = h.merge(o, on=["inst", "date"], how="outer", indicator=True)
    both = j[j._merge == "both"].copy()
    both["rel"] = (both.close / both.close_okx - 1).abs()
    lo = j[j._merge == "left_only"]; ro = j[j._merge == "right_only"]
    # only days inside the other source's own range count as gaps
    rng_o = o.groupby("inst").date.agg(["min", "max"]); rng_h = h.groupby("inst").date.agg(["min", "max"])
    lo_in = lo[lo.apply(lambda r: rng_o.loc[r.inst, "min"] <= r.date <= rng_o.loc[r.inst, "max"], axis=1)] if len(lo) else lo
    ro_in = ro[ro.apply(lambda r: rng_h.loc[r.inst, "min"] <= r.date <= rng_h.loc[r.inst, "max"], axis=1)] if len(ro) else ro
    bad = both[both.rel > 0.001].sort_values("rel", ascending=False)
    out[kind] = {"common_coins": len(common), "matched_days": int(len(both)),
                 "days_with_any_difference": int((both.rel > 0).sum()), "days_diff_gt_0.1pct": int(len(bad)),
                 "max_rel_diff": float(both.rel.max()),
                 "worst": bad.head(10)[["inst", "date", "close", "close_okx", "rel"]].to_dict("records"),
                 "hf_days_missing_in_okx_within_okx_range": int(len(lo_in)),
                 "okx_days_missing_in_hf_within_hf_range": int(len(ro_in)),
                 "examples_missing_in_hf": ro_in.head(10)[["inst", "date"]].to_dict("records"),
                 "examples_missing_in_okx": lo_in.head(10)[["inst", "date"]].to_dict("records"),
                 "hf_last_date": h.date.max(), "okx_last_date": o.date.max()}
f = pd.read_csv(os.path.join(raw, "hf_funding.csv.gz")); f["t"] = pd.to_datetime(f.date, utc=True)
arc_end = max(pd.read_csv(x, usecols=["funding_time_ms"]).funding_time_ms.max() for x in glob.glob(os.path.join(okx, "swaprate", "*.csv")))
api = pd.read_csv(os.path.join(okx, "funding_api.csv"))
out["funding"] = {"hf_range": [str(f.t.min()), str(f.t.max())],
                  "okx_archive_end": str(pd.to_datetime(arc_end, unit="ms", utc=True)),
                  "okx_api_range": [str(pd.to_datetime(api.funding_time_ms.min(), unit="ms", utc=True)), str(pd.to_datetime(api.funding_time_ms.max(), unit="ms", utc=True))],
                  "common_settlements": 0}
print(json.dumps(out, indent=1, default=str, ensure_ascii=False))
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", "hf_verification_details.json"), "w"), indent=1, default=str)
