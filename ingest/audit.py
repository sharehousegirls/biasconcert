#!/usr/bin/env python3
"""수집 점검(3번)을 코드로 자동화한다.

점검 항목:
- 일정 파일별 건수, 지난 일정/예정 일정 구분
- 중복 id, 같은 아티스트·날짜·장소 중복 의심
- 출처 URL, 예매 오픈 일시(선예매/일반예매) 누락
- 로스터 대비 일정 있는 아티스트 수, 일정 0건 아티스트 목록
- 날짜 형식 오류, 필수 필드 누락

사용: python3 ingest/audit.py [--json]
종료 코드: 문제(중복·형식 오류·필수 누락)가 있으면 1, 없으면 0.
예매 오픈 일시 누락과 일정 0건 아티스트는 경고로만 보고한다(점검 실패 아님).
"""
from __future__ import annotations

import argparse
import collections
import datetime
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "ingest"))

EVENT_FILES = {
    "큐레이션": "data/curated_events.json",
    "KOPIS": "data/roster_events_kopis.json",
    "SeatGeek": "data/roster_events_seatgeek.json",
    "Ticketmaster": "data/roster_events_ticketmaster.json",
}
REQUIRED = ["id", "artistId", "date", "title", "venue", "sourceUrl"]


def load_roster() -> dict:
    # 로스터 원본은 index.html의 ARTISTS 배열(87팀). kopis.py ROSTER는 매칭용 부분집합이다.
    import re
    html = (ROOT / "index.html").read_text()
    m = re.search(r"ARTISTS\s*=\s*\[(.*?)\];", html, re.S)
    if m:
        return {i: [] for i in re.findall(r'\bid\s*:\s*"([^"]+)"', m.group(1))}
    try:
        from kopis import ROSTER
        return ROSTER
    except Exception:
        return {}


def audit(today: datetime.date) -> dict:
    report: dict = {"date": str(today), "files": {}, "problems": [], "warnings": []}
    events: list[dict] = []
    for name, rel in EVENT_FILES.items():
        path = ROOT / rel
        if not path.exists():
            report["files"][name] = {"exists": False, "count": 0}
            continue
        data = json.loads(path.read_text())
        past = sum(1 for e in data if str(e.get("date", ""))[:10] < str(today))
        report["files"][name] = {
            "exists": True, "count": len(data),
            "past": past, "upcoming": len(data) - past,
        }
        for e in data:
            e["_file"] = name
        events.extend(data)

    report["total"] = len(events)
    ids = [e.get("id") for e in events]
    dup_ids = [i for i, c in collections.Counter(ids).items() if c > 1]
    if dup_ids:
        report["problems"].append(f"중복 id {len(dup_ids)}건: {dup_ids[:10]}")

    key = lambda e: (e.get("artistId"), str(e.get("date", ""))[:10], e.get("venue"))
    dup_keys = {k: c for k, c in collections.Counter(map(key, events)).items() if c > 1}
    report["duplicate_suspects"] = [
        {"artistId": k[0], "date": k[1], "venue": k[2], "count": c}
        for k, c in sorted(dup_keys.items(), key=lambda x: str(x[0]))
    ]
    if dup_keys:
        report["problems"].append(f"같은 아티스트·날짜·장소 중복 의심 {sum(c - 1 for c in dup_keys.values())}건")

    for e in events:
        missing = [f for f in REQUIRED if not e.get(f)]
        if missing:
            report["problems"].append(f"{e.get('id')} 필수 필드 누락: {missing}")
        try:
            datetime.date.fromisoformat(str(e.get("date", ""))[:10])
        except ValueError:
            report["problems"].append(f"{e.get('id')} 날짜 형식 오류: {e.get('date')}")

    no_sale = sum(1 for e in events if not e.get("presaleAt") and not e.get("generalSaleAt"))
    report["no_sale_date"] = no_sale
    if no_sale:
        report["warnings"].append(f"예매 오픈 일시 없는 일정 {no_sale}/{len(events)}건")

    roster = load_roster()
    with_events = sorted({e.get("artistId") for e in events})
    report["artists_with_events"] = len(with_events)
    report["roster_size"] = len(roster)
    zero = sorted(set(roster) - set(with_events))
    report["artists_zero_events"] = zero
    if zero:
        report["warnings"].append(
            f"일정 0건 아티스트 {len(zero)}/{len(roster)}팀 (공연 없음/수집 누락/출처 미지원 구분 필요)"
        )
    unknown = sorted(set(with_events) - set(roster))
    if unknown:
        report["warnings"].append(f"로스터에 없는 artistId: {unknown}")
    return report


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    report = audit(datetime.date.today())
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"수집 점검 {report['date']}")
        for name, f in report["files"].items():
            if f["exists"]:
                print(f"- {name}: {f['count']}건 (지난 {f['past']}, 예정 {f['upcoming']})")
            else:
                print(f"- {name}: 파일 없음")
        print(f"- 합계 {report['total']}건, 일정 있는 아티스트 {report['artists_with_events']}/{report['roster_size']}팀")
        for p in report["problems"]:
            print(f"[문제] {p}")
        for w in report["warnings"]:
            print(f"[경고] {w}")
        if not report["problems"]:
            print("문제 없음")
    return 1 if report["problems"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
