#!/usr/bin/env python3
"""수집 스크립트 파서/키 부재 동작 검증. 실행: python3 -m unittest discover -s tests -v"""
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "ingest"))
import kopis  # noqa: E402
import ticketmaster  # noqa: E402

KOPIS_SAMPLE = """<?xml version="1.0" encoding="UTF-8"?>
<dbs><db>
<mt20id>PF000001</mt20id><prfnm>BTS WORLD TOUR</prfnm>
<prfpdfrom>2027.03.13</prfpdfrom><prfpdto>2027.03.14</prfpdto>
<fcltynm>고척스카이돔</fcltynm><area>서울특별시</area>
<prfcast>BTS, 방탄소년단</prfcast><dtguidance>토요일 19시</dtguidance>
<relates><relate><relatenm>예매처A</relatenm><relateurl>https://example.com/a</relateurl></relate></relates>
</db></dbs>"""

TM_SAMPLE = {"_embedded": {"events": [{
    "id": "abc123", "name": "BTS World Tour", "url": "https://example.com/tm/abc123",
    "dates": {"timezone": "America/Los_Angeles",
              "start": {"localDate": "2027-04-10", "localTime": "19:30:00"}},
    "sales": {"public": {"startDateTime": "2027-01-15T18:00:00Z"},
              "presales": [{"startDateTime": "2027-01-13T18:00:00Z"},
                           {"startDateTime": "2027-01-12T18:00:00Z"}]},
    "_embedded": {
        "venues": [{"name": "SoFi Stadium", "city": {"name": "Inglewood"},
                    "country": {"name": "United States Of America", "countryCode": "US"}}],
        "attractions": [{"name": "BTS"}],
    },
}]}}


class KopisTest(unittest.TestCase):
    def test_parse_detail(self):
        ev = kopis.parse_detail_xml(KOPIS_SAMPLE)
        self.assertIsNotNone(ev)
        self.assertEqual(ev["artistId"], "bts")
        self.assertEqual(ev["date"], "2027-03-13")
        self.assertEqual(ev["timezone"], "Asia/Seoul")
        self.assertEqual(ev["ticketSeller"], "예매처A")
        self.assertIsNone(ev["presaleAt"])  # KOPIS에 없는 필드
        self.assertEqual(ev["source"], "KOPIS")

    def test_no_match_returns_none(self):
        xml = KOPIS_SAMPLE.replace("BTS WORLD TOUR", "무명 연극").replace("BTS, 방탄소년단", "홍길동")
        self.assertIsNone(kopis.parse_detail_xml(xml))

    def test_missing_key_errors(self):
        env = dict(os.environ)
        env.pop("KOPIS_SERVICE_KEY", None)
        old = os.environ.pop("KOPIS_SERVICE_KEY", None)
        try:
            self.assertEqual(kopis.main(["--from", "20270101", "--to", "20270131"]), 2)
        finally:
            if old is not None:
                os.environ["KOPIS_SERVICE_KEY"] = old


class TicketmasterTest(unittest.TestCase):
    def test_parse_payload(self):
        events = ticketmaster.parse_payload(TM_SAMPLE, "BTS")
        self.assertEqual(len(events), 1)
        ev = events[0]
        self.assertEqual(ev["artistId"], "bts")
        self.assertEqual(ev["date"], "2027-04-10")
        self.assertEqual(ev["time"], "19:30")
        self.assertEqual(ev["timezone"], "America/Los_Angeles")
        self.assertEqual(ev["countryCode"], "US")
        self.assertEqual(ev["presaleAt"], "2027-01-12T18:00:00Z")  # 가장 이른 선예매
        self.assertEqual(ev["generalSaleAt"], "2027-01-15T18:00:00Z")
        self.assertEqual(ev["source"], "Ticketmaster")

    def test_missing_key_errors(self):
        old = os.environ.pop("TICKETMASTER_API_KEY", None)
        try:
            self.assertEqual(ticketmaster.main(["--keyword", "BTS"]), 2)
        finally:
            if old is not None:
                os.environ["TICKETMASTER_API_KEY"] = old


class RosterMatchTest(unittest.TestCase):
    """일반 단어와 겹치는 한글 별칭이 엉뚱한 공연을 잡지 않아야 한다."""

    def match(self, title):
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ingest"))
        import kopis_roster
        return kopis_roster.match_artist(title)

    def test_false_positives(self):
        for t in ["아이들을 위한 크리스마스 콘서트", "아이들 크리스마스 콘서트",
                  "그래도 봄은 있지 콘서트", "있지 않은 노래들",
                  "선라이즈 페스티벌", "라이즈업 콘서트", "엑소시스트 OST 콘서트",
                  "트레저헌터 키즈 콘서트", "아이브로우 콘서트", "에스파냐 음악의 밤"]:
            with self.subTest(t):
                self.assertIsNone(self.match(t))

    def test_true_positives(self):
        for t, want in [("(여자)아이들 콘서트 [서울]", "gidle"), ("i-dle WORLD TOUR", "gidle"),
                        ("ITZY 3RD WORLD TOUR", "itzy"), ("라이즈 콘서트 [서울]", "riize"),
                        ("RIIZE CONCERT TOUR", "riize"), ("엑소 콘서트", "exo"),
                        ("EXO-KASE Fancon Tour", "exo"), ("트레저 콘서트 [대구]", "treasure"),
                        ("아이브 월드투어", "ive"), ("에스파 콘서트", "aespa"),
                        ("2027 아이유 콘서트", "iu"), ("NCT WISH 2nd CONCERT", "nct")]:
            with self.subTest(t):
                self.assertEqual(self.match(t), want)


if __name__ == "__main__":
    unittest.main()
