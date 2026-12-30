#!/usr/bin/env python3
"""SeatGeek Platform API 수집 골격 (북미 공연) — 2026-12-30 승인 후 준비본.

승인 메일(2026-12-30 03:58 KST, tech-architecture@seatgeek.com) 기준:
  - Catalog API는 이미지·개별 리스팅·가격을 반환하지 않는다.
    BiasConcert 스키마는 가격/이미지가 필요 없으므로 일정·장소·링크만 쓴다.
  - 앱/client_id 등록: https://seatgeek.com/account/develop (SeatGeek.com 계정 필요)
  - 개발자 포털 계정 확인: developer.seatgeek.com/register

client_id는 환경변수 SEATGEEK_CLIENT_ID로만 읽는다. 키 발급/가입은 하지 않는다.

사용법:
  SEATGEEK_CLIENT_ID=... python3 ingest/seatgeek.py --keyword "BTS" --out events-sg.json
  SEATGEEK_CLIENT_ID=... python3 ingest/seatgeek.py --all-roster --out events-sg.json

한계:
  - SeatGeek에 올라오지 않은 공연(타 예매처 전용 등)은 잡히지 않는다.
  - 예매 오픈 시각(presale/general sale)은 API가 주지 않아 null로 둔다.
    티켓 오픈 정보는 Ticketmaster 승인 후 그쪽이 채운다.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = "https://api.seatgeek.com/2/events"

try:  # 같은 ingest/ 폴더에 놓이면 로스터를 Ticketmaster 수집기와 공유한다
    from ticketmaster import ROSTER_KEYWORDS
except ImportError:  # 단독 실행/검수용 최소 로스터
    ROSTER_KEYWORDS = {"bts": "BTS", "blackpink": "BLACKPINK", "lisa": "LISA"}


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "unknown"


def match_artist_id(event: dict, fallback_keyword: str) -> str:
    names = [p.get("name", "") for p in event.get("performers") or []]
    for artist_id, keyword in ROSTER_KEYWORDS.items():
        if any(keyword.lower() == n.lower() for n in names):
            return artist_id
    return slugify(fallback_keyword)


TZ_MAP = {
    "US/Eastern": "America/New_York", "US/Central": "America/Chicago",
    "US/Mountain": "America/Denver", "US/Pacific": "America/Los_Angeles",
    "US/Alaska": "America/Anchorage", "US/Hawaii": "Pacific/Honolulu",
    "US/Arizona": "America/Phoenix", "Canada/Eastern": "America/Toronto",
    "Canada/Central": "America/Winnipeg", "Canada/Mountain": "America/Edmonton",
    "Canada/Pacific": "America/Vancouver", "Canada/Atlantic": "America/Halifax",
}

def parse_event(event: dict, fallback_keyword: str) -> dict:
    venue = event.get("venue") or {}
    local = event.get("datetime_local") or ""  # 예: 2027-05-01T19:30:00
    date, _, time_part = local.partition("T")
    return {
        "id": f"sg-{event.get('id', '')}",
        "artistId": match_artist_id(event, fallback_keyword),
        "title": event.get("title", ""),
        "date": date,
        "time": time_part[:5],
        "timezone": TZ_MAP.get(venue.get("timezone") or "", venue.get("timezone") or "UTC"),
        "city": venue.get("city", ""),
        "country": venue.get("country", ""),
        "countryCode": venue.get("country", ""),
        "venue": venue.get("name", ""),
        "presaleAt": None,
        "generalSaleAt": None,
        "ticketSeller": "SeatGeek",
        "source": "SeatGeek",
        "sourceUrl": event.get("url"),
        "kind": "concert",
    }


def parse_payload(payload: dict, fallback_keyword: str) -> list[dict]:
    out = []
    for e in payload.get("events") or []:
        names = [p.get("name", "").lower() for p in e.get("performers") or []]
        if any(k.lower() in names for k in ROSTER_KEYWORDS.values()):
            out.append(parse_event(e, fallback_keyword))
    return out


def fetch_events(client_id: str, keyword: str, per_page: int) -> list[dict]:
    params = {"client_id": client_id, "q": keyword,
              "taxonomies.name": "concert", "per_page": per_page,
              "sort": "datetime_local.asc"}
    secret = os.environ.get("SEATGEEK_CLIENT_SECRET", "").strip()
    if secret:
        params["client_secret"] = secret
    url = f"{BASE}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"User-Agent": "kpop-concert-calendar/0.1"})
    last = None
    for i in range(4):
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
            break
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            code = getattr(e, "code", None)
            if code is not None and code < 500 and code != 429:
                body = ""
                try:
                    body = e.read().decode("utf-8", "replace")[:500]
                except Exception:
                    pass
                raise RuntimeError(f"SeatGeek HTTP {code}: {body}") from e
            last = e
            if i < 3:
                time.sleep(2 ** i * 2)
    else:
        raise last
    return parse_payload(payload, keyword)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="SeatGeek 공연 수집 (골격)")
    parser.add_argument("--keyword", help="아티스트 키워드")
    parser.add_argument("--all-roster", action="store_true", help="로스터 전체 키워드 순회")
    parser.add_argument("--per-page", type=int, default=50)
    parser.add_argument("--if-key", action="store_true",
                        help="키가 없으면 오류 대신 건너뛰고 0으로 종료 (워크플로용)")
    parser.add_argument("--out", default="-", help="출력 JSON 경로 (기본: 표준출력)")
    args = parser.parse_args(argv)

    client_id = os.environ.get("SEATGEEK_CLIENT_ID", "").strip()
    if not client_id:
        if args.if_key:
            print("SEATGEEK_CLIENT_ID 없음: 앱 등록 전이라 건너뜁니다.", file=sys.stderr)
            return 0
        print("오류: 환경변수 SEATGEEK_CLIENT_ID가 없습니다. "
              "https://seatgeek.com/account/develop 에서 앱을 등록해 client_id를 발급받아 "
              "환경변수로 넣어주세요. (이 스크립트는 가입/발급을 대신하지 않습니다.)",
              file=sys.stderr)
        return 2
    if not args.keyword and not args.all_roster:
        parser.error("--keyword 또는 --all-roster 중 하나가 필요합니다.")

    keywords = list(ROSTER_KEYWORDS.values()) if args.all_roster else [args.keyword]
    events: list[dict] = []
    seen: set[str] = set()
    for keyword in keywords:
        for event in fetch_events(client_id, keyword, args.per_page):
            if event["id"] not in seen:
                seen.add(event["id"])
                events.append(event)

    payload = json.dumps(events, ensure_ascii=False, indent=2)
    if args.out == "-":
        print(payload)
    else:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(payload + "\n")
        print(f"{len(events)}건 저장: {args.out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
