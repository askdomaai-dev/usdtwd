#!/usr/bin/env python3
"""Run scrape.py and upsert the result into data/rates.json (one row per 30-minute slot, last 60 days kept)."""
import json, subprocess, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

DATA = Path(__file__).parent / "data" / "rates.json"
KEEP_DAYS = 60

out = subprocess.run([sys.executable, str(Path(__file__).parent / "scrape.py")], capture_output=True, text=True)
print(out.stdout, out.stderr, sep="\n")
if not out.stdout.strip():
    sys.exit("scrape produced no output")
row = json.loads(out.stdout)
if not row["banks"]:
    sys.exit("all banks failed; nothing written")

rows = json.loads(DATA.read_text()) if DATA.exists() else []
rows = [r for r in rows if r.get("id") != row["id"]] + [row]
cutoff = datetime.now(timezone.utc) - timedelta(days=KEEP_DAYS)
rows = [r for r in rows if datetime.fromisoformat(r["ts"]) >= cutoff]
rows.sort(key=lambda r: r["ts"])
DATA.parent.mkdir(exist_ok=True)
DATA.write_text(json.dumps(rows, ensure_ascii=False, separators=(",", ":")))
print(f"wrote {row['id']}: {len(row['banks'])} banks, errors={row['errors']}; {len(rows)} rows total")
