#!/usr/bin/env python3
"""Check Hugging Face rogerdehe/klines-okx against OKX (PREREGISTRATION_R3_RECHECK.md).
Usage: python3 -I verify_hf.py RAW_DIR OKX_DATA_DIR"""
import glob, json, os, sys
import numpy as np, pandas as pd
raw, okx = sys.argv[1], sys.argv[2]
inst = lambda f: f.replace(".parquet", "").replace("-funding_rate", "").replace("_USDT_USDT", "-USDT-SWAP")
res = {}
# funding
hf = pd.read_csv(os.path.join(raw, "hf_funding.csv.gz"))
hf["inst"] = hf.file.map(inst); hf["t"] = pd.to_datetime(hf.date, utc=True); hf["rate"] = hf.open
res["hf_funding_range"] = [str(hf.t.min()), str(hf.t.max())]
res["hf_funding_by_coin_first"] = hf.groupby("inst").t.min().describe().astype(str).to_dict()
arc = pd.concat(pd.read_csv(f) for f in glob.glob(os.path.join(okx, "swaprate", "*.csv")))
api = pd.read_csv(os.path.join(okx, "funding_api.csv"))
for nm, ref in (("archive_2021_2025", arc), ("api_2026", api)):
    ref = ref.copy(); ref["t"] = pd.to_datetime(ref.funding_time_ms, unit="ms", utc=True)
    j = hf.merge(ref, on=["inst", "t"])
    diff = (j.rate - j.real_funding_rate).abs()
    diff_pred = (j.rate - j.funding_rate).abs()
    res[f"funding_vs_{nm}"] = {"matched": int(len(j)), "coins": int(j.inst.nunique()),
                               "share_le_1e-6_real": float((diff <= 1e-6).mean()) if len(j) else None,
                               "share_le_1e-6_predicted": float((diff_pred <= 1e-6).mean()) if len(j) else None}
gap = hf[(hf.t >= "2025-09-08") & (hf.t < "2026-09-15")]
res["hf_funding_rows_in_gap_2025-09-08_2026-09-14"] = int(len(gap))
# daily candles
c = pd.read_csv(os.path.join(raw, "hf_futures_1d.csv.gz"))
c["inst"] = c.file.map(inst); c["date"] = pd.to_datetime(c.date, utc=True).dt.strftime("%Y-%m-%d")
o = pd.read_csv(os.path.join(okx, "candles_1Dutc.csv"), usecols=["date", "inst", "close"])
j = c.merge(o, on=["inst", "date"], suffixes=("_hf", "_okx"))
rel = (j.close_hf / j.close_okx - 1).abs()
res["candles_vs_okx"] = {"matched_coin_days": int(len(j)), "coins": int(j.inst.nunique()),
                         "share_le_0.1pct": float((rel <= 0.001).mean()), "median_abs_rel": float(rel.median())}
live = set(o.inst.unique()); hf_coins = set(c.inst.unique())
res["hf_coins_not_live_on_okx"] = sorted(hf_coins - live)[:80]
res["hf_coins_not_live_on_okx_count"] = len(hf_coins - live)
print(json.dumps(res, indent=1, ensure_ascii=False))
json.dump(res, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", "hf_verification.json"), "w"), indent=1)
