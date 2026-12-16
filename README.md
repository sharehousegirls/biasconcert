# K-pop 공연 일정 캘린더 — MVP 프로토타입 v0.1

개인플랜 아이디어 1. K-pop 아티스트의 대한민국 내 공연과 세계공연(월드투어)을
아티스트별로 팔로우하고, 월간 캘린더/목록으로 보고, 내 캘린더 파일(.ics)로
내보내는 웹 프로토타입이다. 추후 전세계 가수로 확장 가능한 구조(로스터 배열 +
국가/시간대 필드)를 갖췄다.

## 실행법

- 가장 간단: `index.html`을 브라우저로 바로 연다 (외부 CDN 없음, 단일 파일).
- 또는 로컬 서버: `python3 -m http.server 8000` 후 `http://localhost:8000`
- 팔로우 상태는 브라우저 `localStorage`(`kpop-calendar-follows-v1`)에 저장된다.

## 데이터: 예시 데이터 안내 (중요)

현재 화면의 일정 20건은 **전부 가상의 예시 데이터**다. 실제 공연 일정이 아니며
예매처 이름도 예시다. UI 상단 배너와 각 일정 제목·출처에 그렇게 표시했다.
필터·캘린더·시간대 변환·iCal 생성을 실제로 검증할 수 있도록 한국/일본/미국/
유럽/동남아/호주 등 여러 나라, 선예매·일반예매 일정을 포함해 구성했다.

데이터는 별도 `events.json`이 아니라 `index.html`에 내장했다. 이유: 파일 하나로
열어도 동작하게 하기 위해서다. 수집 스크립트 출력(JSON)을 같은 스키마로 맞춰
뒀으므로, 실데이터 연동 시 내장 배열을 교체하거나 fetch로 바꾸면 된다.

### 이벤트 스키마

```json
{
  "id": "ex-001", "artistId": "bts", "title": "...",
  "date": "2027-03-13", "time": "19:00", "timezone": "Asia/Seoul",
  "city": "서울", "country": "대한민국", "countryCode": "KR", "venue": "...",
  "presaleAt": "2026-12-22T20:00:00+09:00",
  "generalSaleAt": "2026-12-24T20:00:00+09:00",
  "ticketSeller": "...", "source": "예시 데이터", "sourceUrl": null
}
```

`date`/`time`은 공연 현지 기준, `timezone`은 IANA 시간대다. 화면에서는 현지시간과
한국시간을 병기하고, iCal은 UTC(`DTSTART:...Z`)로 내보낸다.

## 데이터 출처 계획과 수집 스크립트

| 범위 | 출처 | 스크립트 | 필요한 키 |
|---|---|---|---|
| 국내 공연 | KOPIS(공연예술통합전산망) OpenAPI | `ingest/kopis.py` | 환경변수 `KOPIS_SERVICE_KEY` |
| 해외 공연 | Ticketmaster Discovery API | `ingest/ticketmaster.py` | 환경변수 `TICKETMASTER_API_KEY` |

```bash
KOPIS_SERVICE_KEY=... python3 ingest/kopis.py --from 20270101 --to 20270131 --out events-kopis.json
TICKETMASTER_API_KEY=... python3 ingest/ticketmaster.py --all-roster --out events-tm.json
```

키가 없으면 스크립트는 명확한 오류 메시지와 함께 종료 코드 2로 끝난다.
키 발급/가입은 스크립트가 대신하지 않는다.

## 한계 (v0.1)

- 실데이터 미연동: API 키가 없어 수집 스크립트는 파서 단위 테스트만 거쳤다.
  실제 API 응답으로 검증하지 못했다.
- KOPIS에는 티켓 오픈일(선예매/일반예매)이 없어 국내 공연의 해당 필드는
  `null`이 된다. 예매처별 데이터 확보 방식은 별도 검증이 필요하다.
- KOPIS 출연진은 텍스트라 아티스트 매칭은 이름/별칭 부분일치 수준이다.
  동명이인·그룹 멤버 표기 오매칭 가능성이 있다.
- Ticketmaster가 판매하지 않는 공연(일본·한국 로컬 예매 전용 등)은 잡히지 않는다.
- 알림(푸시/이메일), 계정, 서버 저장 없음. 팔로우는 기기 로컬 저장뿐이다.
- PWA 설치(manifest/service worker)는 아직 없다. 웹/PWA 방향의 화면 골격 단계다.

## 테스트

```bash
node tests/test_core.mjs                    # 필터·시간대·iCal·데이터 정직성 35개
python3 -m unittest discover -s tests -v    # 수집 파서·키 부재 동작 5개
```

브라우저 상호작용(팔로우 저장/복원, 뷰 전환, 검색, 상세, .ics 다운로드)은
헤드리스 크롬으로 검증했고, 스크린샷은 `screenshots/desktop.png`,
`screenshots/mobile.png`에 있다.

## 다음 단계 후보

1. KOPIS 서비스키·Ticketmaster API 키 발급 후 실데이터 수집·매칭률 실측
2. 국내 티켓 오픈 일정 데이터 확보 방식 검증 (병목)
3. 수집 결과를 내장 데이터와 교체하고 출처 표기 유지
4. 사용자 재검증 → 등록 승인 후에만 등록/게시

## GitHub Actions 자동 수집

매일 06:00 KST에 `.github/workflows/collect-kopis.yml`이 KOPIS에서 로스터 공연을 수집해
`data/roster_events_kopis.json`과 `index.html`을 갱신하고 커밋한다.

필요한 설정 (저장소 관리자 1회):
1. 저장소 Settings > Secrets and variables > Actions에 `KOPIS_API_KEY` 시크릿 등록
   (KOPIS 인증키. 코드·커밋에 키를 넣지 않는다)
2. Actions 탭에서 워크플로 활성화, 필요하면 "Run workflow"로 수동 실행해 확인

로컬 실행: `python3 ingest/kopis_roster.py && python3 ingest/update_index.py`
