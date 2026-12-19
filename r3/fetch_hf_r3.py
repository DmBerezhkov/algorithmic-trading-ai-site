#!/usr/bin/env python3
"""Step 2: download the small parts of Hugging Face rogerdehe/klines-okx needed for the check against the OKX API:
funding-rate files, futures 1d and spot 1d candles, README. Converts to three csv.gz files in OUT_DIR.
Usage: python3 fetch_hf_r3.py LISTING_JSON OUT_DIR"""
import io, json, os, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
import pandas as pd

L = json.load(open(sys.argv[1])); OUT = sys.argv[2]; os.makedirs(OUT, exist_ok=True)
BASE = "https://huggingface.co/datasets/rogerdehe/klines-okx/resolve/main/"


def get(path):
    url = BASE + urllib.parse.quote(path)
    for i in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-client"}), timeout=120) as r:
                return r.read()
        except Exception as e:  # noqa
            time.sleep(3 * (i + 1)); last = e
    print("FAILED", path, last, flush=True)
    return None


def pick(pred):
    return [x["path"] for x in L if x.get("type") == "file" and pred(x["path"])]


open(os.path.join(OUT, "hf_README.md"), "wb").write(get("README.md") or b"")
groups = {
    "hf_funding.csv.gz": pick(lambda p: p.endswith("-funding_rate.parquet")),
    "hf_futures_1d.csv.gz": pick(lambda p: p.startswith("futures/1d/") and p.endswith(".parquet") and "funding" not in p and "mark" not in p),
    "hf_spot_1d.csv.gz": pick(lambda p: p.startswith("spot/1d/") and p.endswith(".parquet")),
}
for out, paths in groups.items():
    def one(p):
        b = get(p)
        if not b:
            return None
        try:
            d = pd.read_parquet(io.BytesIO(b))
        except Exception as e:  # noqa
            print("bad parquet", p, e, flush=True); return None
        d.insert(0, "file", p.split("/")[-1])
        return d
    with ThreadPoolExecutor(8) as ex:
        parts = [d for d in ex.map(one, paths) if d is not None]
    df = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()
    df.to_csv(os.path.join(OUT, out), index=False, compression="gzip")
    print(out, "files", len(paths), "rows", len(df), "columns", list(df.columns), flush=True)
    if len(df):
        print(df.head(3).to_string(), flush=True)
