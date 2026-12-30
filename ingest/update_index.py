#!/usr/bin/env python3
"""data/roster_events_kopis.json을 index.html의 EVENTS 블록에 반영한다."""
import json
import re
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
events = json.loads((ROOT / "data/roster_events_kopis.json").read_text())
curated_path = ROOT / "data/curated_events.json"
if curated_path.exists():
    events += json.loads(curated_path.read_text())
tm_path = ROOT / "data/roster_events_ticketmaster.json"
if tm_path.exists():
    events += json.loads(tm_path.read_text())
sg_path = ROOT / "data/roster_events_seatgeek.json"
if sg_path.exists():
    events += json.loads(sg_path.read_text())
# 소스 간 중복 병합: 같은 아티스트·날짜·도시는 예매 정보가 더 많은 쪽을 남긴다
def richness(e):
    return sum(1 for k in ("presaleAt", "generalSaleAt", "sourceUrl") if e.get(k))
merged = {}
for e in events:
    key = (e["artistId"], e["date"], e["time"], e["city"])
    if key not in merged or richness(e) > richness(merged[key]):
        merged[key] = e
events = sorted(merged.values(), key=lambda e: (e["date"], e["time"] or ""))
block = "const EVENTS = [\n" + "\n".join(
    "  " + json.dumps(e, ensure_ascii=False) + "," for e in events).rstrip(",") + "\n];"
html = (ROOT / "index.html").read_text()
html, n = re.subn(r"const EVENTS = \[.*?\n\];", block, html, flags=re.S)
assert n == 1, "EVENTS 블록을 찾지 못했습니다"
today = datetime.now(ZoneInfo("Asia/Seoul")).date().isoformat()
html = re.sub(r"이 화면 반영 \d{4}-\d{2}-\d{2}", f"이 화면 반영 {today}", html, count=1)
(ROOT / "index.html").write_text(html)
print(f"index.html EVENTS {len(events)}건 반영")
