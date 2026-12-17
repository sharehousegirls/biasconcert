#!/usr/bin/env python3
"""KOPIS 대중음악(CCCD)에서 로스터 24팀 공연을 수집해 회차 단위 이벤트 JSON으로 만든다.

사용: python3 ingest/kopis_roster.py [--days 92]
출력: data/roster_events_kopis.json (index.html EVENTS 스키마와 동일)
인증키는 custom.kopis 커넥터가 주입한다. 키 값은 파일·로그에 남지 않는다.
"""
import argparse
import json
import re
import subprocess
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date, timedelta
from pathlib import Path

import os
try:
    sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
    from dynamic_credentials import read_response_body, url_with_surrogate_query_param
except ImportError:  # GitHub Actions 등 커넥터 없는 환경
    read_response_body = lambda r: r.read()
    def url_with_surrogate_query_param(url, *_a, **_k):
        key = os.environ.get("KOPIS_API_KEY", "")
        return url + ("&" if "?" in url else "?") + "service=" + key

ROOT = Path(__file__).resolve().parent.parent
HELPER = Path.home() / "workspace/custom-connectors/custom.kopis/bin/kopis_search.py"

ALIASES = {
    "bts": ["BTS", "방탄소년단"], "seventeen": ["SEVENTEEN", "세븐틴"],
    "stray-kids": ["Stray Kids", "스트레이 키즈", "스트레이키즈"],
    "enhypen": ["ENHYPEN", "엔하이픈"],
    "txt": ["TOMORROW X TOGETHER", "투모로우바이투게더"],
    "nct": ["NCT"], "exo": ["EXO", "엑소"], "ateez": ["ATEEZ", "에이티즈"],
    "riize": ["RIIZE", "라이즈"], "boynextdoor": ["BOYNEXTDOOR", "보이넥스트도어"],
    "zerobaseone": ["ZEROBASEONE", "제로베이스원"],
    "treasure": ["TREASURE", "트레저"], "andteam": ["&TEAM", "앤팀"],
    "blackpink": ["BLACKPINK", "블랙핑크"], "twice": ["TWICE", "트와이스"],
    "ive": ["IVE", "아이브"], "aespa": ["aespa", "에스파"],
    "le-sserafim": ["LE SSERAFIM", "르세라핌"], "itzy": ["ITZY"],  # "있지"는 일반 단어라 별칭에서 제외
    "gidle": ["(G)I-DLE", "i-dle", "(여자)아이들", "여자아이들"],  # 단독 "아이들"은 일반 단어 "illit": ["ILLIT", "아일릿"],
    "babymonster": ["BABYMONSTER", "베이비몬스터"],
    "iu": ["아이유"], "gdragon": ["G-DRAGON", "지드래곤", "권지용"],
}
WEEKDAY_KO = ["월요일", "화요일", "수요일", "목요일", "금요일", "토요일", "일요일"]
AREA_CITY = {"서울특별시": ("서울", "대한민국", "KR", "Asia/Seoul"),
             "인천광역시": ("인천", "대한민국", "KR", "Asia/Seoul"),
             "부산광역시": ("부산", "대한민국", "KR", "Asia/Seoul"),
             "대구광역시": ("대구", "대한민국", "KR", "Asia/Seoul"),
             "경기도": ("경기", "대한민국", "KR", "Asia/Seoul")}


def match_artist(title):
    for artist_id, aliases in ALIASES.items():
        for a in aliases:
            if a.isascii():
                if re.search(r"(?<![A-Za-z])" + re.escape(a) + r"(?![A-Za-z])", title, re.I):
                    return artist_id
            # 한글 별칭은 앞뒤에 한글이 붙으면 다른 단어다 (선라이즈, 엑소시스트)
            elif re.search(r"(?<![가-힣])" + re.escape(a) + r"(?![가-힣])", title):
                return artist_id
    return None


def fetch_listings(days):
    items, start = {}, date.today()
    end = start + timedelta(days=days)
    cur = start
    while cur < end:
        nxt = min(cur + timedelta(days=30), end)
        page = 1
        while True:
            if os.environ.get("KOPIS_API_KEY"):
                batch = fetch_listings_direct(cur, nxt, page)
            else:
                out = subprocess.check_output(
                    ["python3", str(HELPER), "--from", cur.strftime("%Y%m%d"),
                     "--to", nxt.strftime("%Y%m%d"), "--rows", "100",
                     "--page", str(page), "--genre", "CCCD"])
                batch = json.loads(out).get("items", [])
            for i in batch:
                items[i["mt20id"]] = i
            if len(batch) < 100:
                break
            page += 1
        cur = nxt + timedelta(days=1)
    return list(items.values())


def fetch_listings_direct(cur, nxt, page):
    import urllib.parse
    params = {"stdate": cur.strftime("%Y%m%d"), "eddate": nxt.strftime("%Y%m%d"),
              "cpage": str(page), "rows": "100", "shcate": "CCCD",
              "service": os.environ["KOPIS_API_KEY"]}
    url = "https://kopis.or.kr/openApi/restful/pblprfr?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "biasconcert/0.2"})
    root = ET.fromstring(urllib.request.urlopen(req, timeout=30).read())
    return [{c.tag: (c.text or "").strip() for c in db} for db in root.iter("db")]


def fetch_detail(mt20id):
    url = url_with_surrogate_query_param(
        f"https://kopis.or.kr/openApi/restful/pblprfr/{mt20id}",
        "custom.kopis", allowed_hosts=["kopis.or.kr"])
    req = urllib.request.Request(url, headers={"User-Agent": "kpop-concert-calendar/0.2"})
    root = ET.fromstring(read_response_body(urllib.request.urlopen(req, timeout=30)))
    for db in root.iter("db"):
        d = {c.tag: (c.text or "").strip() for c in db}
        d["relates"] = [{c.tag: (c.text or "").strip() for c in r}
                        for r in db.iter("relate")]
        return d
    return {}


def parse_times(dtguidance):
    """'금요일(19:00), 토요일(18:00)' -> {4:'19:00', 5:'18:00'}, HOL은 공휴일용."""
    times = {}
    for part in dtguidance.split(","):
        m = re.search(r"([월화수목금토일]요일|HOL)\((\d{1,2}:\d{2})\)", part.strip())
        if m:
            key = "HOL" if m.group(1) == "HOL" else WEEKDAY_KO.index(m.group(1))
            times[key] = m.group(2)
    return times


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=92)
    args = ap.parse_args()

    listings = fetch_listings(args.days)
    matched = [(match_artist(i["prfnm"]), i) for i in listings]
    matched = [(a, i) for a, i in matched if a]
    print(f"대중음악 {len(listings)}건 중 로스터 매칭 {len(matched)}개 공연")

    events = []
    for artist_id, item in matched:
        detail = fetch_detail(item["mt20id"])
        times = parse_times(detail.get("dtguidance", ""))
        seller = detail["relates"][0]["relatenm"] if detail.get("relates") else "미정"
        url = detail["relates"][0]["relateurl"] if detail.get("relates") else None
        venue = re.sub(r"\s*\(.*\)\s*$", "", item["fcltynm"]).strip()
        if item["area"] == "해외":
            city = "오사카" if "오사카" in item["prfnm"] else "해외"
            country, cc, tz = ("일본", "JP", "Asia/Tokyo") if city == "오사카" else ("해외", "XX", "Asia/Seoul")
        else:
            city, country, cc, tz = AREA_CITY.get(
                item["area"], (item["area"], "대한민국", "KR", "Asia/Seoul"))
        d0 = date.fromisoformat(item["prfpdfrom"].replace(".", "-"))
        d1 = date.fromisoformat(item["prfpdto"].replace(".", "-"))
        n = 0
        d = d0
        while d <= d1:
            n += 1
            events.append({
                "id": f"kopis-{item['mt20id']}-{n}", "artistId": artist_id,
                "title": item["prfnm"], "date": d.isoformat(),
                "time": times.get(d.weekday()) or times.get("HOL") or "19:00",
                "timezone": tz, "city": city, "country": country,
                "countryCode": cc, "venue": venue,
                "presaleAt": None, "generalSaleAt": None,
                "ticketSeller": seller, "source": "KOPIS 공연예술통합전산망",
                "sourceUrl": url,
            })
            d += timedelta(days=1)

    events.sort(key=lambda e: (e["date"], e["time"]))
    out = ROOT / "data" / "roster_events_kopis.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(events, ensure_ascii=False, indent=1))
    print(f"회차 이벤트 {len(events)}건 -> {out}")
    for e in events:
        print(e["date"], e["time"], e["title"], "|", e["venue"])


if __name__ == "__main__":
    main()
