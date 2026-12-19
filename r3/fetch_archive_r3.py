#!/usr/bin/env python3
"""Round-3 archive download for strategy research (research-data branch only).
Public files only, no keys. Writes to OUT_DIR:
  hf_listing.json            file list of the Hugging Face dataset rogerdehe/klines-okx (step 1: listing only)
  binance_symbols.json       USDT-M futures symbols found in the Binance public archive (incl. delisted)
  binance_funding.csv.gz     symbol,calc_time_ms,interval_h,funding_rate
  binance_klines_1d.csv.gz   symbol,date,open,high,low,close,quote_volume
  binance_spot_1d.csv.gz     symbol,date,close (spot, for basis)
  log.txt
Usage: python3 fetch_archive_r3.py OUT_DIR
"""
import csv, gzip, io, json, os, re, sys, time, urllib.parse, urllib.request, urllib.error, zipfile
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "log.txt"), "a")


def log(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    LOG.write(s + "\n"); LOG.flush()


def get(url, tries=5):
    url = urllib.parse.quote(url, safe=":/?&=%")
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "research-client"})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            time.sleep(2 * (i + 1))
        except OSError:
            time.sleep(2 * (i + 1))
    log("FAILED", url)
    return None


# ---- 1. Hugging Face listing (no data download in this step) ----
def hf_listing():
    files, url = [], "https://huggingface.co/api/datasets/rogerdehe/klines-okx/tree/main?recursive=true&expand=false"
    while url:
        req = urllib.request.Request(url, headers={"User-Agent": "research-client"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                files += json.loads(r.read().decode())
                link = r.headers.get("Link", "")
        except Exception as e:  # noqa
            log("hf listing error", e); break
        m = re.search(r'<([^>]+)>;\s*rel="next"', link)
        url = m.group(1) if m else None
    json.dump([{"path": f.get("path"), "size": f.get("size"), "type": f.get("type")} for f in files],
              open(os.path.join(OUT, "hf_listing.json"), "w"), indent=0)
    tot = sum(f.get("size") or 0 for f in files)
    log("hf files", len(files), "total bytes", tot)
    tops = {}
    for f in files:
        p = (f.get("path") or "").split("/")
        k = "/".join(p[:2]) if len(p) > 2 else p[0]
        tops.setdefault(k, [0, 0]); tops[k][0] += 1; tops[k][1] += f.get("size") or 0
    for k, v in sorted(tops.items())[:60]:
        log("hf dir", k, v[0], v[1])


# ---- 2. Binance USDT-M archive ----
S3 = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
DL = "https://data.binance.vision/"


def s3_list(prefix, delimiter=True):
    keys, prefixes, marker = [], [], ""
    while True:
        q = {"prefix": prefix, "marker": marker}
        if delimiter:
            q["delimiter"] = "/"
        b = get(S3 + "?" + urllib.parse.urlencode(q))
        if b is None:
            break
        root = ET.fromstring(b)
        ns = {"s": root.tag.split("}")[0].strip("{")} if "}" in root.tag else {}
        p = "s:" if ns else ""
        keys += [k.text for k in root.findall(f".//{p}Contents/{p}Key", ns)]
        prefixes += [k.text for k in root.findall(f".//{p}CommonPrefixes/{p}Prefix", ns)]
        trunc = root.find(f"{p}IsTruncated", ns)
        if trunc is None or trunc.text != "true":
            break
        marker = (keys or prefixes)[-1]
    return keys, prefixes


def read_zip_csv(b):
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        name = z.namelist()[0]
        rows = list(csv.reader(z.read(name).decode("utf-8", "replace").splitlines()))
    if rows and rows[0] and not rows[0][0].replace(".", "").isdigit():
        rows = rows[1:]  # header
    return rows


def binance():
    _, pre = s3_list("data/futures/um/monthly/fundingRate/")
    syms = sorted({p.rstrip("/").split("/")[-1] for p in pre if p.rstrip("/").split("/")[-1].endswith("USDT") and p.isascii()})
    _, pre2 = s3_list("data/futures/um/monthly/klines/")
    syms_k = sorted({p.rstrip("/").split("/")[-1] for p in pre2 if p.rstrip("/").split("/")[-1].endswith("USDT") and p.isascii()})
    json.dump({"funding": syms, "klines": syms_k}, open(os.path.join(OUT, "binance_symbols.json"), "w"))
    log("binance symbols funding", len(syms), "klines", len(syms_k))

    def keys_for(path):
        k, _ = s3_list(path, delimiter=False)
        return [x for x in k if x.endswith(".zip")]

    fz = gzip.open(os.path.join(OUT, "binance_funding.csv.gz"), "wt", newline="")
    fw = csv.writer(fz); fw.writerow(["symbol", "calc_time_ms", "interval_h", "funding_rate"])
    kz = gzip.open(os.path.join(OUT, "binance_klines_1d.csv.gz"), "wt", newline="")
    kw = csv.writer(kz); kw.writerow(["symbol", "date", "open", "high", "low", "close", "quote_volume"])

    def fund(sym):
        out = []
        for key in keys_for(f"data/futures/um/monthly/fundingRate/{sym}/"):
            b = get(DL + key)
            if b:
                for r in read_zip_csv(b):
                    if len(r) >= 3:
                        out.append((sym, r[0], r[1], r[2]))
        return out

    def kl(sym):
        out = []
        for key in keys_for(f"data/futures/um/monthly/klines/{sym}/1d/"):
            b = get(DL + key)
            if b:
                for r in read_zip_csv(b):
                    if len(r) >= 8:
                        t = int(r[0]); t = t // 1000 if t > 10**14 else t  # micro → milli
                        d = time.strftime("%Y-%m-%d", time.gmtime(t / 1000))
                        out.append((sym, d, r[1], r[2], r[3], r[4], r[7]))
        return out

    sz = gzip.open(os.path.join(OUT, "binance_spot_1d.csv.gz"), "wt", newline="")
    sw = csv.writer(sz); sw.writerow(["symbol", "date", "close"])

    def spot(sym):
        out = []
        for key in keys_for(f"data/spot/monthly/klines/{sym}/1d/"):
            b = get(DL + key)
            if b:
                for r in read_zip_csv(b):
                    if len(r) >= 5:
                        t = int(r[0]); t = t // 1000 if t > 10**14 else t
                        out.append((sym, time.strftime("%Y-%m-%d", time.gmtime(t / 1000)), r[4]))
        return out

    with ThreadPoolExecutor(16) as ex:
        for i, rows in enumerate(ex.map(fund, syms)):
            fw.writerows(rows)
            if i % 50 == 0:
                log("funding", i, len(syms))
        for i, rows in enumerate(ex.map(kl, syms_k)):
            kw.writerows(rows)
            if i % 50 == 0:
                log("klines", i, len(syms_k))
        for i, rows in enumerate(ex.map(spot, syms_k)):
            sw.writerows(rows)
            if i % 50 == 0:
                log("spot", i, len(syms_k))
    fz.close(); kz.close(); sz.close()
    log("binance done")


if __name__ == "__main__":
    hf_listing()
    try:
        binance()
    except Exception as e:  # keep what was written so far
        log("binance error", repr(e))
