#!/usr/bin/env python3
"""공식 /tour·공연장 페이지의 Schema.org MusicEvent JSON-LD를 파싱한다.

robots.txt를 확인하고, 사실 정보(공연명·일시·공연장·도시·예매 링크)만 추출한다.
사용: python3 ingest/jsonld.py <URL> [--artist-id bts]
"""
import argparse
import json
import re
import sys
import urllib.request
import urllib.robotparser
from urllib.parse import urlparse

UA = "BiasConcert/0.2 (+https://biasconcert.com)"


def robots_allowed(url):
    p = urlparse(url)
    rp = urllib.robotparser.RobotFileParser()
    rp.set_url(f"{p.scheme}://{p.netloc}/robots.txt")
    try:
        rp.read()
    except Exception:
        return True
    return rp.can_fetch(UA, url)


def extract_music_events(html):
    events = []
    for block in re.findall(
            r'<script[^>]+type="application/ld\+json"[^>]*>(.*?)</script>',
            html, re.S | re.I):
        try:
            data = json.loads(block)
        except json.JSONDecodeError:
            continue
        stack = data if isinstance(data, list) else [data]
        while stack:
            node = stack.pop()
            if isinstance(node, dict):
                if node.get("@type") in ("MusicEvent", "Event"):
                    events.append(node)
                stack.extend(v for v in node.values()
                             if isinstance(v, (dict, list)))
            elif isinstance(node, list):
                stack.extend(node)
    return events


def to_event(node, artist_id, source_url):
    loc = node.get("location") or {}
    addr = loc.get("address") or {}
    offers = node.get("offers") or {}
    if isinstance(offers, list):
        offers = offers[0] if offers else {}
    start = node.get("startDate") or ""
    date, _, rest = start.partition("T")
    return {
        "id": f"jsonld-{abs(hash((node.get('name'), start))) % 10**10}",
        "artistId": artist_id, "title": node.get("name", ""),
        "date": date, "time": rest[:5] or "19:00",
        "timezone": "Asia/Seoul",  # 오프셋 포함 startDate면 검증 단계에서 보정
        "city": addr.get("addressLocality", ""),
        "country": addr.get("addressCountry", ""), "countryCode": "",
        "venue": loc.get("name", ""),
        "presaleAt": None, "generalSaleAt": offers.get("validFrom"),
        "ticketSeller": "공식 페이지 참조",
        "source": "공식 페이지 JSON-LD (검증 대기)",
        "sourceUrl": offers.get("url") or source_url,
        "_startDateRaw": start,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("--artist-id", default="")
    args = ap.parse_args()
    if not robots_allowed(args.url):
        print("robots.txt가 수집을 허용하지 않습니다", file=sys.stderr)
        return 1
    req = urllib.request.Request(args.url, headers={"User-Agent": UA})
    html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
    events = [to_event(n, args.artist_id, args.url)
              for n in extract_music_events(html)]
    print(json.dumps(events, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
