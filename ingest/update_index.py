#!/usr/bin/env python3
"""data/roster_events_kopis.json을 index.html의 EVENTS 블록에 반영한다."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
events = json.loads((ROOT / "data/roster_events_kopis.json").read_text())
curated_path = ROOT / "data/curated_events.json"
if curated_path.exists():
    events += json.loads(curated_path.read_text())
events.sort(key=lambda e: (e["date"], e["time"]))
block = "const EVENTS = [\n" + "\n".join(
    "  " + json.dumps(e, ensure_ascii=False) + "," for e in events).rstrip(",") + "\n];"
html = (ROOT / "index.html").read_text()
html, n = re.subn(r"const EVENTS = \[.*?\n\];", block, html, flags=re.S)
assert n == 1, "EVENTS 블록을 찾지 못했습니다"
(ROOT / "index.html").write_text(html)
print(f"index.html EVENTS {len(events)}건 반영")
