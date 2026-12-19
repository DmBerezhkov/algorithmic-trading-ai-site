#!/usr/bin/env python3
"""Downloads full daily candle history for every live OKX USDT perpetual swap.

Writes data/daily/<INST>.csv.gz (ts_ms,open,high,low,close,vol_ccy) and
data/instruments.json. Public endpoints only, no keys. Used by the
research-data workflow, which commits the files to the research-data branch.
"""
import csv, gzip, json, sys, time, urllib.parse, urllib.request
from pathlib import Path

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "data")
API = "https://www.okx.com/api/v5/"
STABLE = {"USDC", "USDT", "DAI", "TUSD", "FDUSD", "USDE", "PYUSD", "USDD", "BUSD", "EURC", "USD1", "RLUSD"}
BAR = sys.argv[2] if len(sys.argv) > 2 else "1Dutc"
START_MS = int(time.mktime(time.strptime(sys.argv[3], "%Y-%m-%d")) * 1000) if len(sys.argv) > 3 else 0
ONLY = set(json.loads(Path(sys.argv[4]).read_text())) if len(sys.argv) > 4 else None


def get(path, params):
    url = API + path + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "algorithmic-trading-ai-research/1"})
    for attempt in range(6):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                j = json.load(r)
            if j.get("code") == "0":
                return j["data"]
            if j.get("code") == "50011":  # rate limit
                time.sleep(2)
                continue
            raise RuntimeError(f"{path} {params}: {j.get('code')} {j.get('msg')}")
        except Exception:
            if attempt == 5:
                raise
            time.sleep(1.5 * (attempt + 1))


def history(inst):
    rows, after = {}, ""
    while True:
        p = {"instId": inst, "bar": BAR, "limit": 100}
        if after:
            p["after"] = after
        data = get("market/history-candles", p)
        if not data:
            break
        for r in data:
            if r[8] == "1":
                rows[int(r[0])] = (int(r[0]), r[1], r[2], r[3], r[4], r[6])
        after = data[-1][0]
        if len(data) < 100 or int(after) < START_MS:
            break
        time.sleep(0.12)
    return [rows[k] for k in sorted(rows)]


def main():
    d = OUT / ("daily" if BAR == "1Dutc" else BAR.lower())
    d.mkdir(parents=True, exist_ok=True)
    inst = get("public/instruments", {"instType": "SWAP"})
    keep = [i for i in inst if i.get("settleCcy") == "USDT" and i.get("state") == "live"
            and i.get("ctType") == "linear" and i["instId"].endswith("-USDT-SWAP")
            and i["instId"].split("-")[0] not in STABLE and i.get("instCategory", "1") == "1"]
    meta, errors = [], []
    if ONLY is not None:
        keep = [i for i in keep if i["instId"].split("-")[0] in ONLY]
    for k, i in enumerate(sorted(keep, key=lambda x: x["instId"])):
        try:
            rows = [r for r in history(i["instId"]) if r[0] >= START_MS]
        except Exception as e:
            errors.append(f"{i['instId']}: {e}"[:200]); continue
        if not rows:
            continue
        with gzip.open(d / f"{i['instId']}.csv.gz", "wt", newline="") as fh:
            w = csv.writer(fh); w.writerow(["ts_ms", "open", "high", "low", "close", "vol_ccy"]); w.writerows(rows)
        meta.append({"instId": i["instId"], "listTime": i.get("listTime"), "first_ts": rows[0][0], "rows": len(rows),
                     "instCategory": i.get("instCategory")})
        print(k, i["instId"], len(rows), flush=True)
    (OUT / f"instruments_{BAR}.json").write_text(json.dumps({"downloaded_utc": time.strftime("%Y-%m-%d %H:%M", time.gmtime()),
                                                    "bar": BAR, "instruments": meta, "errors": errors}, indent=1))


if __name__ == "__main__":
    main()
