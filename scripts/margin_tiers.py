#!/usr/bin/env python3
"""market/data/margin.json: maintenance margin steps of the Market page coins, for the calculator's liquidation estimate.

{"updated_utc": ..., "coins": {"BTC": {"step": size step in coins, "min": smallest size in coins,
                                "tiers": [[largest size in coins, maintenance margin %, highest leverage], ...]}}}
OKX public endpoints only: no keys, no orders. A coin that fails keeps its last good steps.
"""
import json, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from market_site import COINS, OUT, get  # noqa: E402


def steps(rows, coins_per_contract):
    out = []
    for r in sorted(rows, key=lambda r: float(r["maxSz"])):
        row = [float(f"{float(r['maxSz']) * coins_per_contract:.10g}"), round(100 * float(r["mmr"]), 4), float(r["maxLever"])]
        if not (row[0] > 0 and 0 < row[1] < 100 and row[2] >= 1):
            raise ValueError(f"unexpected step {r}")
        out.append(row)
    if not out or any(a[1] > b[1] for a, b in zip(out, out[1:])):
        raise ValueError("steps are missing or out of order")
    return out[:12]


def coin(c):
    i = get("public/instruments", {"instType": "SWAP", "instId": f"{c}-USDT-SWAP"})[0]
    rows = get("public/position-tiers", {"instType": "SWAP", "tdMode": "isolated", "instFamily": f"{c}-USDT"})
    per = float(i["ctVal"]) * float(i.get("ctMult") or 1)                  # coins in one contract
    step, least = (float(f"{float(i[k]) * per:.10g}") for k in ("lotSz", "minSz"))
    if not (step > 0 and least > 0 and i.get("ctValCcy", c) == c):
        raise ValueError(f"unexpected contract {i.get('ctValCcy')} {step} {least}")
    return {"step": step, "min": least, "tiers": steps(rows, per)}


def main():
    path = OUT / "margin.json"
    coins = json.loads(path.read_text())["coins"] if path.exists() else {}
    fresh = 0
    for c in COINS:
        try:
            coins[c] = coin(c)
            fresh += 1
        except Exception as e:  # the calculator works without this file, the visitor types the rate
            print(f"margin steps, {c}: {e}", file=sys.stderr)
        time.sleep(0.25)
    if fresh:
        path.write_text(json.dumps({"updated_utc": time.strftime("%Y-%m-%d %H:%M", time.gmtime()), "source": "OKX public API", "coins": coins}, separators=(",", ":")))
    return 0 if fresh else 1


if __name__ == "__main__":
    sys.exit(main())
