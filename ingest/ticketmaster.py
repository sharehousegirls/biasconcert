#!/usr/bin/env python3
"""Ticketmaster Discovery API 수집 골격 (해외 공연).

아티스트 키워드로 이벤트를 검색해 index.html의 이벤트 스키마(JSON)로 변환한다.
API 키는 환경변수 TICKETMASTER_API_KEY로만 읽는다. 키 발급/가입은 하지 않는다.

사용법:
  TICKETMASTER_API_KEY=... python3 ingest/ticketmaster.py --keyword "BTS" --country US --out events-tm.json
  TICKETMASTER_API_KEY=... python3 ingest/ticketmaster.py --all-roster --out events-tm.json

한계:
  - Ticketmaster가 판매하지 않는 공연(타 예매처 전용, 일본/한국 로컬 예매 등)은 잡히지 않는다.
  - 선예매는 sales.presales 중 가장 이른 시작, 일반예매는 sales.public.startDateTime을 쓴다.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.parse
import time
import urllib.error
import urllib.request

BASE = "https://app.ticketmaster.com/discovery/v2/events.json"

ROSTER_KEYWORDS = {
    "bts": "BTS", "blackpink": "BLACKPINK", "twice": "TWICE",
    "seventeen": "SEVENTEEN", "stray-kids": "Stray Kids", "enhypen": "ENHYPEN",
    "txt": "TOMORROW X TOGETHER", "ive": "IVE", "aespa": "aespa",
    "le-sserafim": "LE SSERAFIM", "nct-127": "NCT 127", "nct-dream": "NCT DREAM", "nct-wish": "NCT WISH", "exo": "EXO", "ateez": "ATEEZ",
    "itzy": "ITZY", "gidle": "(G)I-DLE", "riize": "RIIZE",
    "boynextdoor": "BOYNEXTDOOR", "zerobaseone": "ZEROBASEONE",
    "treasure": "TREASURE", "illit": "ILLIT", "babymonster": "BABYMONSTER",
    "andteam": "&TEAM", "iu": "IU", "gdragon": "G-DRAGON",
    "kickflip": "KickFlip", "alpha-drive-one": "ALPHA DRIVE ONE",
    "hearts2hearts": "Hearts2Hearts", "tws": "TWS", "kiiikiii": "KiiiKiii",
    "taeyeon": "TAEYEON", "taemin": "TAEMIN", "baekhyun": "BAEKHYUN",
    "lisa": "LISA",
    "jennie": "JENNIE",
    "rose": "ROSÉ",
    "jisoo": "JISOO",
    "allday-project": "ALLDAY PROJECT",
    "cortis": "CORTIS",
    "meovv": "MEOVV",
    "izna": "izna",
    "minho": "MINHO",
    "kai": "KAI",
    "jungkook": "JUNG KOOK",
    "jhope": "j-hope",
    "jimin": "JIMIN",
    "v": "V",
    "rm": "RM",
    "suga": "SUGA",
    "jin": "JIN",
    "do": "D.O.",
    "nayeon": "NAYEON",
    "jihyo": "JIHYO",
    "tzuyu": "TZUYU",
    "chaeyoung": "CHAEYOUNG",
    "the8": "THE 8",
    "jun": "JUN",
    "dino": "DINO",
    "yeonjun": "YEONJUN",
    "taeyong": "TAEYONG",
    "yuta": "YUTA",
    "doyoung": "DOYOUNG",
    "jaehyun": "JAEHYUN",
    "haechan": "HAECHAN",
    "ten": "TEN",
    "kun": "KUN",
    "xiaojun": "XIAOJUN",
    "renjun": "RENJUN",
    "chenle": "CHENLE",
    "suho": "SUHO",
    "xiumin": "XIUMIN",
    "lay": "LAY",
    "chen": "CHEN",
    "chanyeol": "CHANYEOL",
    "mingi": "MINGI",
    "yeji": "YEJI",
    "yuna": "YUNA",
    "chaeryeong": "CHAERYEONG",
    "miyeon": "MIYEON",
    "minnie": "MINNIE",
    "soyeon": "SOYEON",
    "yuqi": "YUQI",
    "sung-hanbin": "SUNG HAN BIN",
    "kim-jiwoong": "KIM JI WOONG",
    "leo": "LEO",
    "woochan": "WOOCHAN",
}


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "unknown"


def match_artist_id(event: dict, fallback_keyword: str) -> str:
    attractions = (event.get("_embedded") or {}).get("attractions") or []
    names = [a.get("name", "") for a in attractions]
    for artist_id, keyword in ROSTER_KEYWORDS.items():
        if any(keyword.lower() == n.lower() or keyword.lower() in n.lower() for n in names):
            return artist_id
    return slugify(fallback_keyword)


def parse_event(event: dict, fallback_keyword: str) -> dict:
    dates = event.get("dates") or {}
    start = dates.get("start") or {}
    venues = (event.get("_embedded") or {}).get("venues") or [{}]
    venue = venues[0]
    sales = event.get("sales") or {}
    presales = sales.get("presales") or []
    presale_at = min((p.get("startDateTime") for p in presales if p.get("startDateTime")),
                     default=None)
    return {
        "id": f"tm-{event.get('id', '')}",
        "artistId": match_artist_id(event, fallback_keyword),
        "title": event.get("name", ""),
        "date": start.get("localDate", ""),
        "time": (start.get("localTime") or "")[:5],
        "timezone": dates.get("timezone", "UTC"),
        "city": (venue.get("city") or {}).get("name", ""),
        "country": (venue.get("country") or {}).get("name", ""),
        "countryCode": (venue.get("country") or {}).get("countryCode", ""),
        "venue": venue.get("name", ""),
        "presaleAt": presale_at,
        "generalSaleAt": (sales.get("public") or {}).get("startDateTime"),
        "ticketSeller": "Ticketmaster",
        "source": "Ticketmaster",
        "sourceUrl": event.get("url"),
    }


def parse_payload(payload: dict, fallback_keyword: str) -> list[dict]:
    events = (payload.get("_embedded") or {}).get("events") or []
    return [parse_event(e, fallback_keyword) for e in events]


def fetch_events(key: str, keyword: str, country: str | None, size: int) -> list[dict]:
    params = {"apikey": key, "keyword": keyword, "classificationName": "Music",
              "size": size, "sort": "date,asc"}
    if country:
        params["countryCode"] = country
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
                raise
            last = e
            if i < 3:
                time.sleep(2 ** i * 2)
    else:
        raise last
    return parse_payload(payload, keyword)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Ticketmaster 공연 수집 (골격)")
    parser.add_argument("--keyword", help="아티스트 키워드")
    parser.add_argument("--all-roster", action="store_true", help="로스터 전체 키워드 순회")
    parser.add_argument("--country", default=None, help="국가코드 (예: US, GB, JP)")
    parser.add_argument("--size", type=int, default=50)
    parser.add_argument("--if-key", action="store_true", help="키가 없으면 오류 대신 건너뛰고 0으로 종료 (워크플로용)")
    parser.add_argument("--out", default="-", help="출력 JSON 경로 (기본: 표준출력)")
    args = parser.parse_args(argv)

    key = os.environ.get("TICKETMASTER_API_KEY", "").strip()
    if not key:
        if args.if_key:
            print("TICKETMASTER_API_KEY 없음: 승인 대기 중이라 건너뜁니다.", file=sys.stderr)
            return 0
        print("오류: 환경변수 TICKETMASTER_API_KEY가 없습니다. "
              "Ticketmaster Discovery API 키를 발급받아 환경변수로 넣어주세요. "
              "(이 스크립트는 키 발급/가입을 대신하지 않습니다.)", file=sys.stderr)
        return 2
    if not args.keyword and not args.all_roster:
        parser.error("--keyword 또는 --all-roster 중 하나가 필요합니다.")

    keywords = list(ROSTER_KEYWORDS.values()) if args.all_roster else [args.keyword]
    events: list[dict] = []
    seen: set[str] = set()
    for keyword in keywords:
        for event in fetch_events(key, keyword, args.country, args.size):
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
