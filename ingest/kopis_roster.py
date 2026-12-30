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
import time
import urllib.error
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
    "nct-127": ["NCT 127"], "nct-dream": ["NCT DREAM"], "nct-wish": ["NCT WISH"], "exo": ["EXO", "엑소"], "ateez": ["ATEEZ", "에이티즈"],
    "riize": ["RIIZE", "라이즈"], "boynextdoor": ["BOYNEXTDOOR", "보이넥스트도어"],
    "zerobaseone": ["ZEROBASEONE", "제로베이스원"],
    "treasure": ["TREASURE", "트레저"], "andteam": ["&TEAM", "앤팀"],
    "blackpink": ["BLACKPINK", "블랙핑크"], "twice": ["TWICE", "트와이스"],
    "ive": ["IVE", "아이브"], "aespa": ["aespa", "에스파"],
    "le-sserafim": ["LE SSERAFIM", "르세라핌"], "itzy": ["ITZY"],  # "있지"는 일반 단어라 별칭에서 제외
    "gidle": ["(G)I-DLE", "i-dle", "(여자)아이들", "여자아이들"],  # 단독 "아이들"은 일반 단어라 제외
    "illit": ["ILLIT", "아일릿"],
    "babymonster": ["BABYMONSTER", "베이비몬스터"],
    "iu": ["아이유"], "gdragon": ["G-DRAGON", "지드래곤", "권지용"],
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
    "nayeon": ["NAYEON", "나연"],
    "jihyo": ["JIHYO", "지효"],
    "tzuyu": ["TZUYU", "쯔위"],
    "chaeyoung": ["CHAEYOUNG", "채영"],
    "the8": ["THE 8", "디에잇"],
    "jun": ["세븐틴 준"],
    "dino": ["DINO", "디노"],
    "yeonjun": ["YEONJUN", "연준"],
    "taeyong": ["TAEYONG", "태용"],
    "yuta": ["YUTA", "유타"],
    "doyoung": ["DOYOUNG", "도영"],
    "jaehyun": ["JAEHYUN", "재현"],
    "haechan": ["HAECHAN", "해찬"],
    "ten": ["텐"],
    "kun": ["쿤"],
    "xiaojun": ["XIAOJUN", "샤오쥔"],
    "renjun": ["RENJUN", "런쥔"],
    "chenle": ["CHENLE", "천러"],
    "suho": ["SUHO", "수호"],
    "xiumin": ["XIUMIN", "시우민"],
    "lay": ["레이"],
    "chen": ["첸"],
    "chanyeol": ["CHANYEOL", "찬열"],
    "mingi": ["MINGI", "민기"],
    "yeji": ["YEJI", "예지"],
    "yuna": ["유나"],
    "chaeryeong": ["CHAERYEONG", "채령"],
    "miyeon": ["MIYEON", "미연"],
    "minnie": ["MINNIE", "민니"],
    "soyeon": ["SOYEON", "소연"],
    "yuqi": ["YUQI", "우기"],
    "sung-hanbin": ["SUNG HAN BIN", "성한빈"],
    "kim-jiwoong": ["KIM JI WOONG", "김지웅"],
    "leo": ["리오"],
    "woochan": ["WOOCHAN", "우찬"],
}
WEEKDAY_KO = ["월요일", "화요일", "수요일", "목요일", "금요일", "토요일", "일요일"]
AREA_CITY = {"서울특별시": ("서울", "대한민국", "KR", "Asia/Seoul"),
             "인천광역시": ("인천", "대한민국", "KR", "Asia/Seoul"),
             "부산광역시": ("부산", "대한민국", "KR", "Asia/Seoul"),
             "대구광역시": ("대구", "대한민국", "KR", "Asia/Seoul"),
             "경기도": ("경기", "대한민국", "KR", "Asia/Seoul")}


def _alias_in(alias, text):
    if alias.isascii():
        return re.search(r"(?<![A-Za-z])" + re.escape(alias) + r"(?![A-Za-z])", text, re.I)
    # 한글 별칭은 앞뒤에 한글이 붙으면 다른 단어다 (선라이즈, 엑소시스트)
    return re.search(r"(?<![가-힣])" + re.escape(alias) + r"(?![가-힣])", text)


def match_artists(title):
    """공연명에 나오는 로스터 아티스트 전부 (합동 공연 대응)."""
    return [artist_id for artist_id, aliases in ALIASES.items()
            if any(_alias_in(a, title) for a in aliases)]


def match_artist(title):
    found = match_artists(title)
    return found[0] if found else None


TRIBUTE_RE = re.compile(r"트리뷰트|헌정|커버|(?<![A-Za-z])(tribute|cover)(?![A-Za-z])", re.I)
SUSPECT_RE = re.compile(r"재즈|7080|트로트|디너쇼|내한|(?<![A-Za-z])jazz(?![A-Za-z])", re.I)


def classify(artist_id, title, cast):
    """'concert' | 'tribute' | 'review'. 출연진에 본인이 있으면 헌정 공연도 정상 일정."""
    in_cast = any(_alias_in(a, cast or "") for a in ALIASES[artist_id])
    if TRIBUTE_RE.search(title):
        return "concert" if in_cast else "tribute"
    if SUSPECT_RE.search(title):
        return "review"  # 이름만 같은 다른 팀일 수 있어 자동 등록하지 않는다
    return "concert"


def urlopen_retry(req, timeout=30, attempts=4):
    """일시적 timeout/5xx는 지수 백오프로 재시도한다 (2026-12-29 timeout 실패 대응)."""
    last = None
    for i in range(attempts):
        try:
            return urllib.request.urlopen(req, timeout=timeout)
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            code = getattr(e, "code", None)
            if code is not None and code < 500:
                raise
            last = e
            if i < attempts - 1:
                time.sleep(2 ** i * 2)
    raise last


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
    root = ET.fromstring(urlopen_retry(req).read())
    return [{c.tag: (c.text or "").strip() for c in db} for db in root.iter("db")]


def fetch_detail(mt20id):
    url = url_with_surrogate_query_param(
        f"https://kopis.or.kr/openApi/restful/pblprfr/{mt20id}",
        "custom.kopis", allowed_hosts=["kopis.or.kr"])
    req = urllib.request.Request(url, headers={"User-Agent": "kpop-concert-calendar/0.2"})
    root = ET.fromstring(read_response_body(urlopen_retry(req)))
    for db in root.iter("db"):
        d = {c.tag: (c.text or "").strip() for c in db}
        d["relates"] = [{c.tag: (c.text or "").strip() for c in r}
                        for r in db.iter("relate")]
        return d
    return {}


# HOL 시간을 적용할 공휴일. 2028년 전에 갱신 필요.
KR_HOLIDAYS = set("""
2026-12-25 2027-01-01 2027-02-06 2027-02-07 2027-02-08 2027-02-09 2027-03-01
2027-05-05 2027-05-13 2027-06-06 2027-08-15 2027-08-16 2027-09-14 2027-09-15
2027-09-16 2027-10-03 2027-10-04 2027-10-09 2027-10-11 2027-12-25 2027-12-27
""".split())


def parse_times(dtguidance):
    """'화요일 ~ 금요일(20:00), 토요일(14:00,19:00)' -> {1:['20:00'], ..., 5:['14:00','19:00']}"""
    times = {}
    day = r"(?:[월화수목금토일]요일|HOL)"
    for m in re.finditer(rf"({day}(?:\s*[~,·]\s*{day})*)\s*\(([^)]*)\)", dtguidance):
        clock = [f"{int(h):02d}:{mi}" for h, mi in re.findall(r"(\d{1,2}):(\d{2})", m.group(2))]
        if not clock:
            continue
        keys = []
        for chunk in re.split(r"[,·]", m.group(1)):
            names = re.findall(day, chunk)
            idx = ["HOL" if n == "HOL" else WEEKDAY_KO.index(n) for n in names]
            if "~" in chunk and len(idx) == 2 and "HOL" not in idx:
                a, b = idx
                keys += [(a + k) % 7 for k in range((b - a) % 7 + 1)]
            else:
                keys += idx
        for k in keys:
            times[k] = sorted(set(times.get(k, []) + clock))
    return times


def expand_shows(d0, d1, times):
    """(날짜, 시간) 회차 목록. 시간을 모르면 None, 시간표에 없는 요일은 만들지 않는다."""
    shows, d = [], d0
    while d <= d1:
        if not times:
            shows.append((d, None))
        else:
            slot = times.get(d.weekday())
            if d.isoformat() in KR_HOLIDAYS and "HOL" in times:
                slot = times["HOL"]
            shows += [(d, t) for t in slot or []]
        d += timedelta(days=1)
    if times and not shows:  # 시간표와 기간이 안 맞으면 공연을 잃지 말고 시간 미정으로
        return expand_shows(d0, d1, {})
    return shows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=92)
    args = ap.parse_args()

    listings = fetch_listings(args.days)
    matched = [(match_artists(i["prfnm"]), i) for i in listings]
    matched = [(a, i) for a, i in matched if a]
    print(f"대중음악 {len(listings)}건 중 로스터 매칭 {len(matched)}개 공연")

    events, review = [], []
    for artist_ids, item in matched:
        try:
            detail = fetch_detail(item["mt20id"])
        except Exception as e:  # 상세 1건 실패로 전체 수집이 죽지 않게
            print(f"상세 조회 실패 건너뜀 {item['mt20id']}: {e}", file=sys.stderr)
            continue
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
        shows = expand_shows(d0, d1, times)
        for k, artist_id in enumerate(artist_ids):
          kind = classify(artist_id, item["prfnm"], detail.get("prfcast", ""))
          if kind == "review":
            review.append({"artistId": artist_id, "mt20id": item["mt20id"],
                           "title": item["prfnm"], "prfcast": detail.get("prfcast", ""),
                           "reason": "이름만 같은 다른 팀 가능성"})
            continue
          suffix = "" if k == 0 else f"-{artist_id}"
          for n, (d, t) in enumerate(shows, 1):
            events.append({
                "id": f"kopis-{item['mt20id']}-{n}{suffix}", "artistId": artist_id,
                "kind": kind,
                "title": item["prfnm"], "date": d.isoformat(),
                "time": t,
                "timezone": tz, "city": city, "country": country,
                "countryCode": cc, "venue": venue,
                "presaleAt": None, "generalSaleAt": None,
                "ticketSeller": seller, "source": "KOPIS 공연예술통합전산망",
                "sourceUrl": url,
            })

    events.sort(key=lambda e: (e["date"], e["time"] or ""))
    (ROOT / "data" / "roster_review.json").write_text(
        json.dumps(review, ensure_ascii=False, indent=1))
    out = ROOT / "data" / "roster_events_kopis.json"
    out.parent.mkdir(exist_ok=True)
    if out.exists():  # 0건이면 낡은 정상 데이터를 지우지 않고 중단
        old = json.loads(out.read_text())
        if old and len(events) == 0:
            raise SystemExit(f"수집 건수 급감({len(old)}->{len(events)}): 기존 데이터 보존하고 중단")
    out.write_text(json.dumps(events, ensure_ascii=False, indent=1))
    print(f"회차 이벤트 {len(events)}건 -> {out}")
    for e in events:
        print(e["date"], e["time"] or "시간 미정", e["title"], "|", e["venue"])


if __name__ == "__main__":
    main()
