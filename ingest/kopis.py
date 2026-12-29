#!/usr/bin/env python3
"""KOPIS(공연예술통합전산망) OpenAPI 수집 골격.

국내 공연 목록/상세를 가져와 index.html의 이벤트 스키마(JSON)로 변환한다.
API 키는 환경변수 KOPIS_SERVICE_KEY로만 읽는다. 키 발급/가입은 하지 않는다.

사용법:
  KOPIS_SERVICE_KEY=... python3 ingest/kopis.py --from 20270101 --to 20270131 --out events-kopis.json

한계:
  - KOPIS에는 티켓 오픈일(선예매/일반예매)이 없어 presaleAt/generalSaleAt은 null로 둔다.
  - 출연진(prfcast)은 텍스트라 아티스트 매칭은 이름/별칭 부분일치로만 시도한다.
  - 공연 시작일~종료일 범위만 있어 회차별 시간은 상세의 공연시간 안내(dtguidance)를 그대로 메모로 남긴다.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

BASE = "http://www.kopis.or.kr/openApi/restful"

# index.html 로스터와 맞춘 매칭용 이름/별칭 (부분일치)
ROSTER = {
    "bts": ["BTS", "방탄소년단"],
    "blackpink": ["BLACKPINK", "블랙핑크"],
    "twice": ["TWICE", "트와이스"],
    "seventeen": ["SEVENTEEN", "세븐틴"],
    "stray-kids": ["Stray Kids", "스트레이 키즈"],
    "enhypen": ["ENHYPEN", "엔하이픈"],
    "txt": ["TOMORROW X TOGETHER", "투모로우바이투게더"],
    "ive": ["IVE", "아이브"],
    "aespa": ["aespa", "에스파"],
    "le-sserafim": ["LE SSERAFIM", "르세라핌"],
    "nct-127": ["NCT 127"], "nct-dream": ["NCT DREAM"], "nct-wish": ["NCT WISH"],
    "exo": ["EXO", "엑소"],
    "ateez": ["ATEEZ", "에이티즈"],
    "itzy": ["ITZY", "있지"],
    "gidle": ["(G)I-DLE", "여자아이들", "i-dle"],
    "riize": ["RIIZE", "라이즈"],
    "boynextdoor": ["BOYNEXTDOOR", "보이넥스트도어"],
    "zerobaseone": ["ZEROBASEONE", "제로베이스원"],
    "treasure": ["TREASURE", "트레저"],
    "illit": ["ILLIT", "아일릿"],
    "babymonster": ["BABYMONSTER", "베이비몬스터"],
    "andteam": ["&TEAM", "앤팀"],
    "iu": ["IU", "아이유"],
    "gdragon": ["G-DRAGON", "지드래곤"],
    "kickflip": ["KickFlip", "킥플립"],
    "alpha-drive-one": ["ALPHA DRIVE ONE", "알파드라이브원"],
    "hearts2hearts": ["Hearts2Hearts", "하츠투하츠"],
    "tws": ["TWS", "투어스"], "kiiikiii": ["KiiiKiii", "키키"],
    "taeyeon": ["TAEYEON", "태연"], "taemin": ["TAEMIN", "태민"],
    "baekhyun": ["BAEKHYUN", "백현"],
    "lisa": ["LISA", "리사"],
    "jennie": ["JENNIE", "제니"],
    "rose": ["ROSÉ", "로제"],
    "jisoo": ["JISOO", "지수"],
    "allday-project": ["ALLDAY PROJECT", "올데이프로젝트"],
    "cortis": ["CORTIS", "코르티스"],
    "meovv": ["MEOVV", "미야오"],
    "izna": ["izna", "이즈나"],
    "minho": ["MINHO", "민호"],
    "kai": ["KAI", "카이"],
    "jungkook": ["JUNG KOOK", "정국"],
    "jhope": ["j-hope", "제이홉"],
    "jimin": ["JIMIN", "지민"],
    "v": ["뷔"],
    "rm": ["김남준"],
    "suga": ["SUGA", "슈가", "Agust D"],
    "jin": ["김석진"],
    "do": ["D.O.", "도경수"],
}


def match_artist(text: str) -> str | None:
    hay = (text or "").lower()
    for artist_id, names in ROSTER.items():
        if any(name.lower() in hay for name in names):
            return artist_id
    return None


def _text(el: ET.Element, tag: str) -> str:
    child = el.find(tag)
    return (child.text or "").strip() if child is not None and child.text else ""


def parse_detail_xml(xml_text: str) -> dict | None:
    """공연 상세 XML 1건을 이벤트 스키마로 변환. 아티스트 매칭 실패 시 None."""
    root = ET.fromstring(xml_text)
    db = root.find("db")
    if db is None:
        return None
    title = _text(db, "prfnm")
    cast = _text(db, "prfcast")
    artist_id = match_artist(f"{title} {cast}")
    if artist_id is None:
        return None
    relates = db.find("relates")
    seller, seller_url = "", None
    if relates is not None:
        first = relates.find("relate")
        if first is not None:
            seller = _text(first, "relatenm")
            seller_url = _text(first, "relateurl") or None
    return {
        "id": f"kopis-{_text(db, 'mt20id')}",
        "artistId": artist_id,
        "title": title,
        "date": _text(db, "prfpdfrom").replace(".", "-"),
        "endDate": _text(db, "prfpdto").replace(".", "-"),
        "time": "",  # 회차별 시간은 dtguidance 안내문 참조
        "timeGuide": _text(db, "dtguidance"),
        "timezone": "Asia/Seoul",
        "city": _text(db, "area"),
        "country": "대한민국",
        "countryCode": "KR",
        "venue": _text(db, "fcltynm"),
        "presaleAt": None,       # KOPIS에 없는 필드
        "generalSaleAt": None,   # KOPIS에 없는 필드
        "ticketSeller": seller,
        "source": "KOPIS",
        "sourceUrl": seller_url,
    }


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "kpop-concert-calendar/0.1"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8", errors="replace")


def list_performance_ids(key: str, start: str, end: str, genre_code: str | None) -> list[str]:
    ids: list[str] = []
    page = 1
    while True:
        params = {"service": key, "stdate": start, "eddate": end,
                  "cpage": page, "rows": 100, "prfstate": "01"}  # 01: 공연예정
        if genre_code:
            params["shcate"] = genre_code
        xml_text = fetch(f"{BASE}/pblprfr?{urllib.parse.urlencode(params)}")
        root = ET.fromstring(xml_text)
        batch = [_text(db, "mt20id") for db in root.findall("db")]
        batch = [b for b in batch if b]
        ids.extend(batch)
        if len(batch) < 100:
            return ids
        page += 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="KOPIS 공연 수집 (골격)")
    parser.add_argument("--from", dest="start", required=True, help="시작일 YYYYMMDD (최대 31일 범위)")
    parser.add_argument("--to", dest="end", required=True, help="종료일 YYYYMMDD")
    parser.add_argument("--genre-code", default=None, help="KOPIS 장르코드 (선택, 예: 대중음악 코드)")
    parser.add_argument("--out", default="-", help="출력 JSON 경로 (기본: 표준출력)")
    args = parser.parse_args(argv)

    key = os.environ.get("KOPIS_SERVICE_KEY", "").strip()
    if not key:
        print("오류: 환경변수 KOPIS_SERVICE_KEY가 없습니다. "
              "KOPIS OpenAPI 서비스키를 발급받아 환경변수로 넣어주세요. "
              "(이 스크립트는 키 발급/가입을 대신하지 않습니다.)", file=sys.stderr)
        return 2

    events = []
    for pid in list_performance_ids(key, args.start, args.end, args.genre_code):
        detail_url = f"{BASE}/pblprfr/{urllib.parse.quote(pid)}?service={urllib.parse.quote(key)}"
        event = parse_detail_xml(fetch(detail_url))
        if event:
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
