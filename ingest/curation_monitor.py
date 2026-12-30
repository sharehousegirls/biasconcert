#!/usr/bin/env python3
"""동남아·일본 등 API가 없는 지역의 공식 공지 큐레이션 감시.

방식: 아티스트별 공식 투어 발표를 뉴스 RSS(Google News)로 감지해 후보를 모은다.
후보가 뜨면 사람이(또는 에이전트가) 공식 공지와 현지 예매처로 교차 검증한 뒤
data/curated_events.json에 등록한다. 이 스크립트는 후보 수집까지만 한다.

사용: python3 ingest/curation_monitor.py [--state data/curation_state.json]
출력: 새 후보를 data/curation_candidates.json에 누적하고 콘솔에 표시.
"""
import argparse
import json
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# 로스터 87팀: 검색어(공식 발표 감지용)와 소속사
ARTISTS = [
    ("bts", "BTS", "HYBE"), ("seventeen", "SEVENTEEN", "HYBE"),
    ("stray-kids", "Stray Kids", "JYP"), ("enhypen", "ENHYPEN", "HYBE"),
    ("txt", "TOMORROW X TOGETHER", "HYBE"), ("nct-127", "NCT 127", "SM"), ("nct-dream", "NCT DREAM", "SM"), ("nct-wish", "NCT WISH", "SM"),
    ("exo", "EXO", "SM"), ("ateez", "ATEEZ", "KQ"),
    ("riize", "RIIZE", "SM"), ("boynextdoor", "BOYNEXTDOOR", "HYBE"),
    ("zerobaseone", "ZEROBASEONE", "WAKEONE"), ("treasure", "TREASURE", "YG"),
    ("andteam", "&TEAM", "HYBE"), ("blackpink", "BLACKPINK", "YG"),
    ("twice", "TWICE", "JYP"), ("ive", "IVE", "Starship"),
    ("aespa", "aespa", "SM"), ("le-sserafim", "LE SSERAFIM", "HYBE"),
    ("itzy", "ITZY", "JYP"), ("gidle", "(G)I-DLE", "Cube"),
    ("illit", "ILLIT", "HYBE"), ("babymonster", "BABYMONSTER", "YG"),
    ("iu", "IU 아이유", "EDAM"), ("gdragon", "G-DRAGON", "Galaxy"),
    ("kickflip", "KickFlip 킥플립", "JYP"),
    ("alpha-drive-one", "ALPHA DRIVE ONE 알파드라이브원", "WAKEONE"),
    ("hearts2hearts", "Hearts2Hearts 하츠투하츠", "SM"),
    ("tws", "TWS 투어스", "HYBE"), ("kiiikiii", "KiiiKiii 키키", "Starship"),
    ("taeyeon", "TAEYEON 태연", "SM"), ("taemin", "TAEMIN 태민", "Galaxy"),
    ("baekhyun", "BAEKHYUN 백현", "INB100"),
    ("lisa", "LISA 리사", "LLOUD"),
    ("jennie", "JENNIE 제니", "OA"),
    ("rose", "ROSÉ 로제", "THEBLACKLABEL"),
    ("jisoo", "JISOO 지수", "BLISSOO"),
    ("allday-project", "ALLDAY PROJECT 올데이프로젝트", "THEBLACKLABEL"),
    ("cortis", "CORTIS 코르티스", "HYBE"),
    ("meovv", "MEOVV 미야오", "THEBLACKLABEL"),
    ("izna", "izna 이즈나", "WAKEONE"),
    ("minho", "MINHO 민호", "SM"),
    ("kai", "KAI 카이", "SM"),
    ("jungkook", "JUNG KOOK 정국", "HYBE"),
    ("jhope", "j-hope 제이홉", "HYBE"),
    ("jimin", "JIMIN 지민", "HYBE"),
    ("v", "V 뷔", "HYBE"),
    ("rm", "RM RM", "HYBE"),
    ("suga", "SUGA 슈가", "HYBE"),
    ("jin", "JIN 진", "HYBE"),
    ("do", "D.O. 도경수", "BLITZWAY"),
    ("nayeon", "NAYEON 나연", "JYP"),
    ("jihyo", "JIHYO 지효", "JYP"),
    ("tzuyu", "TZUYU 쯔위", "JYP"),
    ("chaeyoung", "CHAEYOUNG 채영", "JYP"),
    ("the8", "THE 8 디에잇", "HYBE"),
    ("jun", "JUN 준", "HYBE"),
    ("dino", "DINO 디노", "HYBE"),
    ("yeonjun", "YEONJUN 연준", "HYBE"),
    ("taeyong", "TAEYONG 태용", "SM"),
    ("yuta", "YUTA 유타", "SM"),
    ("doyoung", "DOYOUNG 도영", "SM"),
    ("jaehyun", "JAEHYUN 재현", "SM"),
    ("haechan", "HAECHAN 해찬", "SM"),
    ("ten", "TEN 텐", "SM"),
    ("kun", "KUN 쿤", "SM"),
    ("xiaojun", "XIAOJUN 샤오쥔", "SM"),
    ("renjun", "RENJUN 런쥔", "SM"),
    ("chenle", "CHENLE 천러", "SM"),
    ("suho", "SUHO 수호", "SM"),
    ("xiumin", "XIUMIN 시우민", "INB100"),
    ("lay", "LAY 레이", "Chromosome"),
    ("chen", "CHEN 첸", "INB100"),
    ("chanyeol", "CHANYEOL 찬열", "SM"),
    ("mingi", "MINGI 민기", "KQ"),
    ("yeji", "YEJI 예지", "JYP"),
    ("yuna", "YUNA 유나", "JYP"),
    ("chaeryeong", "CHAERYEONG 채령", "JYP"),
    ("miyeon", "MIYEON 미연", "Cube"),
    ("minnie", "MINNIE 민니", "Cube"),
    ("soyeon", "SOYEON 소연", "Cube"),
    ("yuqi", "YUQI 우기", "Cube"),
    ("sung-hanbin", "SUNG HAN BIN 성한빈", "WAKEONE"),
    ("kim-jiwoong", "KIM JI WOONG 김지웅", "WAKEONE"),
    ("leo", "LEO 리오", "WAKEONE"),
    ("woochan", "WOOCHAN 우찬", "THEBLACKLABEL"),
]

# 큐레이션 대상 지역(동남아·대만·홍콩·일본)과 현지 예매처(교차 검증용)
REGIONS = {
    "방콕/Bangkok": "ThaiTicketMajor", "싱가포르/Singapore": "SISTIC",
    "마닐라/Manila": "SM Tickets", "자카르타/Jakarta": "Loket",
    "쿠알라룸푸르/Kuala Lumpur": "Ticket2U", "타이베이/Taipei": "Tixcraft",
    "홍콩/Hong Kong": "HK Ticketing", "도쿄/Tokyo": "eplus",
    "오사카/Osaka": "eplus",
    # 남미
    "상파울루/Sao Paulo": "Ticketmaster BR", "산티아고/Santiago": "Puntoticket",
    "부에노스아이레스/Buenos Aires": "Ticketek AR", "보고타/Bogota": "TuBoleta",
    "리마/Lima": "Teleticket",
    # 중앙아시아
    "알마티/Almaty": "Ticketon", "타슈켄트/Tashkent": "iTicket",
}
CITY_WORDS = ["bangkok", "방콕", "singapore", "싱가포르", "manila", "마닐라",
              "jakarta", "자카르타", "kuala lumpur", "쿠알라룸푸르",
              "taipei", "타이베이", "hong kong", "홍콩", "tokyo", "도쿄",
              "osaka", "오사카", "asia", "아시아",
              "sao paulo", "são paulo", "상파울루", "santiago", "산티아고",
              "buenos aires", "부에노스아이레스", "bogota", "bogotá", "보고타",
              "lima", "리마", "almaty", "알마티", "tashkent", "타슈켄트",
              "south america", "남미", "latin america"]
TOUR_WORDS = ["world tour", "월드투어", "concert", "콘서트", "tour", "투어",
              "fan concert", "팬콘", "fan meeting", "팬미팅"]


def fetch_rss(query):
    url = ("https://news.google.com/rss/search?q="
           + urllib.parse.quote(query) + "&hl=ko&gl=KR&ceid=KR:ko")
    req = urllib.request.Request(url, headers={"User-Agent": "biasconcert-curation/0.1"})
    root = ET.fromstring(urllib.request.urlopen(req, timeout=30).read())
    items = []
    for item in root.iter("item"):
        items.append({
            "title": (item.findtext("title") or "").strip(),
            "link": (item.findtext("link") or "").strip(),
            "pubDate": (item.findtext("pubDate") or "").strip(),
            "source": (item.findtext("source") or "").strip(),
        })
    return items


def is_candidate(title):
    t = title.lower()
    return (any(w in t for w in TOUR_WORDS)
            and any(w in t for w in CITY_WORDS))


def is_recent(pub_date, days=14):
    try:
        dt = parsedate_to_datetime(pub_date)
    except Exception:
        return False
    return dt >= datetime.now(timezone.utc) - timedelta(days=days)


def title_key(title):
    # 언론사 꼬리표와 기호를 지운 제목으로 중복 기사를 묶는다
    t = re.sub(r"\s*-\s*[^-]+$", "", title)
    return re.sub(r"[^0-9a-z가-힣]", "", t.lower())[:60]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", default=str(ROOT / "data/curation_state.json"))
    ap.add_argument("--limit", type=int, default=24, help="확인할 아티스트 수")
    args = ap.parse_args()

    state_path = Path(args.state)
    state = json.loads(state_path.read_text()) if state_path.exists() else {"seen": []}
    seen = set(state["seen"])

    cand_path = ROOT / "data/curation_candidates.json"
    candidates = json.loads(cand_path.read_text()) if cand_path.exists() else []

    new = []
    for artist_id, name, agency in ARTISTS[:args.limit]:
        try:
            items = fetch_rss(f'"{name}" (월드투어 OR 콘서트 OR "world tour")')
        except Exception as e:
            print(f"  ! {name} 조회 실패: {e}")
            continue
        hits = []
        keys = {title_key(c["title"]) for c in candidates}
        for i in items:
            if (is_candidate(i["title"]) and is_recent(i["pubDate"])
                    and i["link"] not in seen and title_key(i["title"]) not in keys):
                hits.append(i)
                keys.add(title_key(i["title"]))
        for h in hits:
            seen.add(h["link"])
            cand = {"artistId": artist_id, "artist": name, "agency": agency,
                    "detectedAt": datetime.now(timezone.utc).isoformat(),
                    "status": "검증 대기", **h}
            candidates.append(cand)
            new.append(cand)
        print(f"{name}: 기사 {len(items)}건, 새 후보 {len(hits)}건")
        time.sleep(2)  # RSS 요청 간격 (429 방지)

    state_path.parent.mkdir(exist_ok=True)
    state_path.write_text(json.dumps({"seen": sorted(seen)}, ensure_ascii=False))
    cand_path.write_text(json.dumps(candidates, ensure_ascii=False, indent=1))
    print(f"\n새 후보 {len(new)}건 (누적 {len(candidates)}건) -> {cand_path}")
    for c in new[:20]:
        print(f"- [{c['artist']}] {c['title']} ({c['source']}, {c['pubDate']})")


if __name__ == "__main__":
    main()
