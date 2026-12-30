#!/usr/bin/env python3
"""이벤트 JSON에서 정적 .ics 파일(전체 + 아티스트별)을 만든다.

폰 브라우저에서 blob 다운로드는 미리보기가 안 열리는 경우가 많아,
서버에 올려둔 .ics 링크를 눌러 캘린더에 추가하는 방식으로 제공한다.
"""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
ARTIST_NAMES = {
    "bts": "BTS", "seventeen": "SEVENTEEN", "stray-kids": "Stray Kids",
    "enhypen": "ENHYPEN", "txt": "TXT", "nct-127": "NCT 127", "nct-dream": "NCT DREAM", "nct-wish": "NCT WISH", "exo": "EXO",
    "ateez": "ATEEZ", "riize": "RIIZE", "boynextdoor": "BOYNEXTDOOR",
    "zerobaseone": "ZEROBASEONE", "treasure": "TREASURE", "andteam": "&TEAM",
    "blackpink": "BLACKPINK", "twice": "TWICE", "ive": "IVE", "aespa": "aespa",
    "le-sserafim": "LE SSERAFIM", "itzy": "ITZY", "gidle": "(G)I-DLE",
    "illit": "ILLIT", "babymonster": "BABYMONSTER", "iu": "IU",
    "gdragon": "G-DRAGON", "kickflip": "KickFlip",
    "alpha-drive-one": "ALPHA DRIVE ONE", "hearts2hearts": "Hearts2Hearts",
    "tws": "TWS", "kiiikiii": "KiiiKiii", "taeyeon": "TAEYEON",
    "taemin": "TAEMIN", "baekhyun": "BAEKHYUN",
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


def esc(s):
    return str(s).replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def fold(line):
    out = []
    while len(line.encode()) > 73:
        cut = 73
        while len(line[:cut].encode()) > 73:
            cut -= 1
        out.append(line[:cut])
        line = " " + line[cut:]
    out.append(line)
    return out


def build(events, cal_name):
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0",
             "PRODID:-//biasconcert//kpop-concert-calendar//KO",
             "CALSCALE:GREGORIAN", "METHOD:PUBLISH",
             f"X-WR-CALNAME:{esc(cal_name)}"]
    for ev in events:
        fmt = lambda d: d.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        if ev["time"]:
            start = datetime.fromisoformat(f"{ev['date']}T{ev['time']}:00").replace(
                tzinfo=ZoneInfo(ev["timezone"]))
            when = [f"DTSTART:{fmt(start)}", f"DTEND:{fmt(start + timedelta(hours=3))}"]
        else:  # 시간 미정은 종일 일정
            day = datetime.fromisoformat(ev["date"])
            when = [f"DTSTART;VALUE=DATE:{day:%Y%m%d}",
                    f"DTEND;VALUE=DATE:{day + timedelta(days=1):%Y%m%d}"]
        desc = [f"아티스트: {ARTIST_NAMES.get(ev['artistId'], ev['artistId'])}",
                f"예매처: {ev['ticketSeller']}",
                f"데이터 출처: {ev['source']}"]
        if ev.get("sourceUrl"):
            desc.append(ev["sourceUrl"])
        for kind, at in [("선예매 오픈", ev.get("presaleAt")),
                         ("일반예매 오픈", ev.get("generalSaleAt"))]:
            if not at:
                continue
            open_dt = datetime.fromisoformat(at)
            lines += ["BEGIN:VEVENT",
                      f"UID:{ev['id']}-{'pre' if kind.startswith('선') else 'gen'}@biasconcert.com",
                      f"DTSTAMP:{stamp}", f"DTSTART:{fmt(open_dt)}",
                      f"DTEND:{fmt(open_dt + timedelta(minutes=30))}",
                      f"SUMMARY:{esc('[티켓팅] ' + kind + ' - ' + ev['title'])}",
                      f"DESCRIPTION:{esc(chr(10).join(desc))}",
                      "BEGIN:VALARM", "ACTION:DISPLAY",
                      f"DESCRIPTION:{esc(kind + ' 10분 전')}",
                      "TRIGGER:-PT10M", "END:VALARM", "END:VEVENT"]
        lines += ["BEGIN:VEVENT", f"UID:{ev['id']}@biasconcert.com",
                  f"DTSTAMP:{stamp}", *when,
                  f"SUMMARY:{esc(ev['title'])}",
                  f"LOCATION:{esc(ev['venue'] + ', ' + ev['city'] + ', ' + ev['country'])}",
                  f"DESCRIPTION:{esc(chr(10).join(desc))}", "END:VEVENT"]
    lines.append("END:VCALENDAR")
    return "\r\n".join(l for line in lines for l in fold(line)) + "\r\n"


def main():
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
    events = [e for e in events if e.get("kind") != "tribute"]
    events.sort(key=lambda e: (e["date"], e["time"] or ""))
    out = ROOT / "calendar"
    out.mkdir(exist_ok=True)
    unique = {}  # 합동 공연은 전체 캘린더에 한 번만
    for ev in events:
        unique.setdefault((ev["title"], ev["date"], ev["time"], ev["venue"]), ev)
    (out / "all.ics").write_text(build(list(unique.values()), "K-pop 공연 일정"), newline="")
    by_artist = {}
    for ev in events:
        by_artist.setdefault(ev["artistId"], []).append(ev)
    for artist_id, evs in by_artist.items():
        name = ARTIST_NAMES.get(artist_id, artist_id)
        (out / f"{artist_id}.ics").write_text(
            build(evs, f"{name} 공연 일정"), newline="")
    print(f"calendar/all.ics ({len(events)}건) + 아티스트별 {len(by_artist)}개 생성")


if __name__ == "__main__":
    main()
