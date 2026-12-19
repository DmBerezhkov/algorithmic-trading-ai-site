#!/usr/bin/env python3
"""Rebuilds the public paper record for the site from OKX public candles.

Runs scripts/paper_registrar.py (the same file as on the server, unchanged) in a
temporary state folder whose record start is fixed to 2026-12-19 00:00 UTC, the
start of the server's record, then copies state.json and trades.csv to paper/data/.
No orders, no keys, no Telegram (the variables are not set here).
"""
import json, os, shutil, sqlite3, sys, tempfile, time, traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "paper" / "data"
START_MS = 1_797_638_400_000  # 2026-12-19 00:00 UTC

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    state_dir = Path(tempfile.mkdtemp())
    os.environ["STATE_DIRECTORY"] = str(state_dir)
    for k in ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"):
        os.environ.pop(k, None)
    sys.path.insert(0, str(ROOT / "scripts"))
    import paper_registrar as pr
    db = pr.open_store(state_dir / "candles.sqlite3")
    db.execute("INSERT OR REPLACE INTO meta VALUES ('start_ms', ?)", (str(START_MS),))
    db.commit(); db.close()
    try:
        pr.run()
    except Exception:
        (OUT / "status.json").write_text(json.dumps({"ok": False, "utc": time.strftime("%Y-%m-%d %H:%M", time.gmtime()),
                                                     "error": traceback.format_exc()[-1500:]}, indent=1))
        return 1
    shutil.copy(state_dir / "state.json", OUT / "state.json")
    shutil.copy(state_dir / "trades.csv", OUT / "trades.csv")
    (OUT / "status.json").write_text(json.dumps({"ok": True, "utc": time.strftime("%Y-%m-%d %H:%M", time.gmtime())}, indent=1))
    return 0

if __name__ == "__main__":
    sys.exit(main())
