# BiasConcert 마스터 프롬프트

이 문서는 BiasConcert 프로젝트를 어떤 AI/개발자가 이어받아도 같은 방향으로
작업할 수 있게 만든 기준 문서다. 작업 시작 전에 이 문서를 먼저 읽는다.

## 1. 프로젝트 정의

- 서비스명: **BiasConcert** (bias = K-pop 팬덤에서 "최애")
- 한 줄 정의: 좋아하는 가수를 팔로우하면 그 가수의 전세계 공연 일정과
  티켓 오픈 정보를 한 캘린더에서 보고, 내 캘린더로 가져갈 수 있는 서비스
- 시작 범위: K-pop 아티스트 87팀, 대한민국 내 공연 + 세계공연(월드투어)
- 확장 방향: 전세계 가수로 로스터 확장
- 도메인: biasconcert.com (Cloudflare Registrar, 연 US$11.17, 자동 갱신)
- 연락 이메일: contact@biasconcert.com (Cloudflare Email Routing → Gmail 전달)
- 저장소: github.com/sharehousegirls/biasconcert (공개)
- 라이브 미리보기: sharehousegirls.github.io/biasconcert (GitHub Pages)
- 운영 주체 표기: Sharehouse Sister (하숙집누나), 대구

## 2. 작업 흐름 (반드시 지킬 것)

개인플랜 흐름을 따른다.

1. 사용자가 아이디어를 제시한다.
2. 개발 전에 사업 가능성과 필요한 데이터를 구할 수 있는지 먼저 검토한다.
3. 선택된 아이디어를 개발하고 1차 검증한다.
4. 사용자가 전체 결과물을 다시 검증한다.
5. 사용자가 상품 등록/공개를 승인한다.
6. 승인받은 것만 등록/공개한다.

- 사용자 재검증과 승인 전에는 상품을 등록하지 않는다.
- 지출은 사전 승인이 필요하다.
- 미통과·미완성은 부풀리지 말고 먼저 말한다.
- 가짜 데이터로 실제인 것처럼 꾸미지 않는다. 예시 데이터는 예시라고 명시한다.
- 사용자의 실사용 판단을 AI 점수보다 우선한다.

### 1차 검증 평가 기준

사용성, 디자인, 가독성, 정확도, 신뢰도, 실사용, 가격대별 점수.
평가자는 자체 평가자, Gemini, ChatGPT 각각. 아이디어마다 열=평가 기준,
행=평가자, 총합점수 열을 둔 표로 발표한다.

## 3. 아티스트 로스터 (87팀)

- 남자 그룹 19: BTS, SEVENTEEN, Stray Kids, ENHYPEN, TXT, NCT 127,
  NCT DREAM, NCT WISH, EXO, ATEEZ, RIIZE, BOYNEXTDOOR, ZEROBASEONE,
  TREASURE, &TEAM, KickFlip, ALPHA DRIVE ONE, TWS, CORTIS
- 여자 그룹 14: BLACKPINK, TWICE, IVE, aespa, LE SSERAFIM, ITZY,
  (G)I-DLE, ILLIT, BABYMONSTER, Hearts2Hearts, KiiiKiii,
  ALLDAY PROJECT, MEOVV, izna
- 솔로 54: IU, G-DRAGON, 태연, 태민, 백현, LISA, JENNIE, ROSÉ, JISOO,
  민호, 카이, 정국, 제이홉, 지민, 뷔, RM, 슈가, 진, 도경수, 나연, 지효,
  쯔위, 채영, 디에잇, 준, 디노, 연준, 태용, 유타, 도영, 재현, 해찬, 텐,
  쿤, 샤오쥔, 런쥔, 천러, 수호, 시우민, 레이, 첸, 찬열, 민기, 예지, 유나,
  채령, 미연, 민니, 소연, 우기, 성한빈, 김지웅, 리오, 우찬

2026-12-30 사용자 승인으로 24→32팀(신생 5+솔로 3), 이어서 2차 후보
10팀·그룹 멤버 솔로 8명 추가와 NCT 유닛 분리(127/DREAM/WISH)로
52팀이 됐고, 같은 날 현 멤버 중 솔로 앨범 발매나 솔로 콘서트 전적이
있는 35명을 추가해 87팀이 됐다. 전 멤버와 유닛은 등록하지 않는다.

## 4. 대륙별 데이터 전략

| 지역 | 수집 방식 | 상태 |
|---|---|---|
| 한국 | KOPIS OpenAPI 자동 수집 | 완료, 매일 자동 갱신 |
| 일본 | KOPIS 해외 등록분 + 공식 공지 큐레이션 | BTS 9회 등록 완료 |
| 북미 | Ticketmaster Discovery API + SeatGeek API | 둘 다 승인 대기 |
| 유럽·호주 | Ticketmaster (승인 시 함께 열림) | 승인 대기 |
| 동남아·대만·홍콩 | 공식 공지 큐레이션 | 감시 가동 중 |
| 남미 | 공식 공지 큐레이션 | 감시 목록 추가 완료 |
| 중앙아시아 | 공식 공지 큐레이션 | 감시 목록 추가 완료 |

### KOPIS (국내)

- 인증키: 이메일 신청 발급, 유효기간 1년, 3개월 미사용 시 승인 취소 가능
- 데이터 사용 시 "KOPIS 공연예술통합전산망" 출처 명시 필수
- 장르 코드: 대중음악 = `CCCD` (주의: `GGGA`는 뮤지컬)
- 목록 조회는 한 번에 최대 31일, 월 단위로 나눠 수집
- 상세 조회 `GET /openApi/restful/pblprfr/{mt20id}`:
  요일별 공연 시간(dtguidance, HOL=공휴일), 출연진, 가격,
  예매처(relate: relatenm/relateurl) 제공
- 한계: 예매 오픈일·선예매 일정이 없다. 국내 대형 공연 일부는
  등록이 늦거나 없을 수 있다. 해외 공연도 일부 등록된다.

### Ticketmaster (북미·유럽·호주)

- 개발자 계정 신청 제출 완료 (2026-12-16). 회사 이메일 필수,
  Gmail은 승인 불가라고 명시돼 있어 biasconcert.com 도메인을 만들었다.
- 신청 정보: Hyunsu Lim / Sharehouse Sister / https://biasconcert.com /
  contact@biasconcert.com
- 활성화 메일 대기 중. 승인 시 앱 등록 후 Consumer Key 발급.
- 장점: 공연 일정 + 선예매·일반예매 오픈 일시까지 포함.

### SeatGeek (북미 보조)

- 개발자 신청 제출 완료 (2026-12-16). 이메일 인증 + 수동 승인(주간 검토) 대기.
- 미국·캐나다 중심. 선예매 정보는 기대하기 어렵다.

### 큐레이션 (동남아·남미·중앙아시아·일본 보완)

- 감지: 아티스트별 Google News RSS 검색("팀명 + 월드투어/콘서트")에서
  제목에 대상 도시가 있고 최근 14일 이내인 기사만 후보로 수집
- 후보는 자동 등록하지 않는다. 공식 공지(Weverse, 소속사)와 현지
  예매처로 날짜·시간·공연장을 교차 검증한 뒤에만 등록한다.
- 대상 도시: 방콕, 싱가포르, 마닐라, 자카르타, 쿠알라룸푸르, 타이베이,
  홍콩, 도쿄, 오사카, 상파울루, 산티아고, 부에노스아이레스, 보고타,
  리마, 알마티, 타슈켄트
- 현지 예매처 예: ThaiTicketMajor, SISTIC, SM Tickets, Loket,
  Ticket2U, Tixcraft, HK Ticketing, eplus
- 팬 계정·비공식 정보는 근거로 쓰지 않는다.

### 쓰지 않기로 한 것

- Bandsintown API: 아티스트·파트너 전용
- Songkick API: 신규 키 발급 중단, 라이선스 고가
- Eventbrite 공개 검색 API: 종료됨
- 예매처 사이트 무단 스크래핑: 약관·차단 리스크

## 5. 기술 구조

- 프론트: 단일 `index.html` (외부 CDN 없음, 한국어 UI, 모바일 반응형)
  - 아티스트 팔로우 토글 + localStorage 저장
  - 월간 캘린더 / 목록 뷰, 국가 필터, 한글 별칭 검색, 팔로우만 보기
  - 이벤트 상세: 현지시간 + IANA 시간대 + 한국시간 병기, 예매처, 출처
  - 캘린더 추가: 정적 .ics 링크 (전체 + 아티스트별).
    폰 브라우저에서 blob 다운로드는 미리보기가 안 열리므로 쓰지 않는다.
- 데이터 파일
  - `data/roster_events_kopis.json`: KOPIS 자동 수집 결과
  - `data/curated_events.json`: 검증 완료 큐레이션 이벤트
  - `data/curation_candidates.json`: 검증 대기 후보
  - `calendar/*.ics`: 전체/아티스트별 캘린더 파일 (자동 생성)
- 수집 스크립트 (`ingest/`)
  - `kopis_roster.py`: KOPIS 대중음악 수집 → 로스터 매칭 → 회차 이벤트 생성
  - `curation_monitor.py`: 뉴스 RSS 후보 감시
  - `generate_ics.py`: .ics 파일 생성
  - `update_index.py`: 이벤트를 index.html에 내장
- 자동화: GitHub Actions `collect-kopis.yml`
  - 매일 06:00 KST 실행: KOPIS 수집 → 큐레이션 감시 → .ics 생성 →
    화면 반영 → 테스트 → 변경 시 자동 커밋
  - 시크릿: 저장소 시크릿 `KOPIS`에 KOPIS 인증키. 코드에 키를 넣지 않는다.
- 테스트: `node tests/test_core.mjs` (로직 35개), `tests/test_ingest.py`

### 이벤트 스키마

```json
{
  "id": "kopis-PF308489-1", "artistId": "stray-kids",
  "title": "Stray Kids World Tour: RUN IT SEOUL SPECIAL",
  "date": "2027-01-01", "time": "18:00", "timezone": "Asia/Seoul",
  "city": "서울", "country": "대한민국", "countryCode": "KR",
  "venue": "고척스카이돔",
  "presaleAt": null, "generalSaleAt": null,
  "ticketSeller": "놀유니버스",
  "source": "KOPIS 공연예술통합전산망", "sourceUrl": "https://..."
}
```

- date/time은 공연 현지 기준, timezone은 IANA 시간대
- 모르는 값은 지어내지 말고 null로 두고 화면에 "미정"으로 표시한다.
- 모든 이벤트에 source와 sourceUrl(가능하면)을 남긴다. 상세 화면에는 "관련 URL"로 표시되며, sourceUrl은 뉴스 기사나 소속사 공식 발표 링크를 우선한다(2026-12-30 사용자 지시).

## 6. 현재 상태 (2026-12-16 기준)

- 국내 실데이터 가동: 로스터 5개 공연·12회차 (르세라핌 오사카,
  스트레이키즈 고척, EXO-KASE 서울, NCT WISH 고척, ATEEZ 인천)
- 큐레이션 등록: BTS 일본 9회 (삿포로 2, 도쿄 7)
- GitHub 자동 수집 가동 확인, GitHub Pages 공개 완료
- biasconcert.com은 소개 페이지 상태. 사용자 재검증 후 서비스 연결 결정
- Ticketmaster·SeatGeek 승인 대기 (활성화 메일 시간마다 확인 중)

## 7. 다음 단계

1. Ticketmaster/SeatGeek 승인 시 북미·유럽 수집 스크립트 추가
2. 큐레이션 후보 검증·등록을 주기 운영으로 정착
3. biasconcert.com에 서비스 연결 (사용자 승인 후)
4. 캘린더 구독(webcal) 방식 검토: .ics 가져오기는 자동 갱신이 안 된다
5. 예매 오픈 알림, 계정/서버 저장, 유료화는 검증 후 단계에서 결정
6. 자체·Gemini·ChatGPT 1차 검증 표 작성

## 8. 수익화 가설 (미검증)

- 단순 일정 캘린더는 무료 대체재(타임스프레드, Bandsintown, Songkick,
  예매처 알림)가 많아 유료화가 어렵다.
- 차별점은 여러 예매처에 흩어진 일정을 가수 기준으로 통합하고
  선예매·일반예매 오픈을 놓치지 않게 하는 것이다.
- 가격대별 점수는 시장 평균가 기준으로 1차 검증에서 평가한다.

## 9. 확장 설계 방향 (2026-12-17 검토 반영)

외부 기획안을 검토해 채택/보류/기각을 나눴다. 채택 항목만 설계에 반영한다.

### 채택

- **티켓팅 일정 우선**: 선예매/일반예매 오픈을 공연 일정과 별도 이벤트로
  캘린더에 등록하고 오픈 10분 전 알림을 붙인다. 메모에 공식 예매처
  직링크와 공연장 정보를 넣는다. (핵심 차별점)
- **지역 프리셋 필터**: 대한민국 전체 / 수도권 / 비수도권 거점 /
  아시아 근거리 원정(일본·대만·홍콩) / 월드투어 전체.
  월드투어 전체 일정으로 캘린더가 도배되는 것을 막는다.
- **사실 정보만 저장**: 공연명·일시·공연장·도시·국가·공식 예매 링크만
  저장한다. 예매처 소개글·후기는 복제하지 않는다.
- **이미지 원천 차단**: 포스터는 파싱 직후 폐기, 서버에 저장·노출 금지.
  아티스트 이미지는 공식 API CDN URL 참조만 허용한다.
- **크롤링 매너**: robots.txt 준수, 요청 간 지연, 대상 서버 부하 금지.
- **시간 저장 원칙**: UTC 기준 시각과 현지 타임존(IANA)을 함께 저장한다.
- **출처 표기**: 국내 데이터는
  "자료제공: (재)예술경영지원센터 공연예술통합전산망(www.kopis.or.kr)" 표기.
- **Google Calendar 최소 권한**: 전체 캘린더 권한을 요청하지 않는다.
  전용 서브 캘린더용 `calendar.app.created` 스코프만 사용하고,
  연동 해제 시 Refresh Token을 즉시 영구 삭제한다.
  단, Google 앱 검증(verification) 절차와 비용을 먼저 확인한 뒤 착수한다.
  그 전까지는 .ics 파일/구독 방식으로 제공한다.
- **Schema.org JSON-LD 파싱**: 아티스트 공식 /tour 페이지와 공연장
  페이지의 MusicEvent 구조화 데이터를 큐레이션 보조 수집원으로 쓴다.
- **동기화 매핑 테이블**: 사용자별 캘린더 이벤트 ID를 매핑해
  일정 변경·취소 시 수정/삭제할 수 있게 한다.

### 보류 (조건 확인 후 결정)

- **Spotify Artist ID를 마스터 키로**: 아티스트 식별 통합에는 좋지만
  외부 서비스 의존과 K-pop 별칭(한/영/일) 매칭 문제가 있다.
  내부 artist_id를 PK로 유지하고 spotify_id는 유니크 보조 키로 둔다.
  Spotify 팔로우 목록 연동은 가입 전환 효과가 확인되면 추가한다.
- **JamBase API**: 무료 티어는 비상업용, 상업용은 월 $600 수준이라
  수익화 전에는 쓰지 않는다. Ticketmaster/SeatGeek 승인 결과를 먼저 본다.
- **국내 3대 예매처 티켓오픈 공지 수집**: 예매 오픈 시간 보완에
  가장 가치가 크지만, 각 사 약관과 robots.txt 확인이 선행돼야 한다.
  스크래핑이 막히면 공식 공지 큐레이션으로 대체한다.
- **AI 포스터/공지 파싱 제보**: 사각지대 보완 가치는 있으나
  허위 제보 검수, 이미지 폐기 보장, 운영 비용 설계가 먼저다.
  후보 수집(RSS) + 공식 검증 구조가 자리 잡은 뒤 검토한다.
- **어필리에이트 피드**: 수익화 단계에서 검토. 초기에는 넣지 않는다.

### 기각 / 후순위

- 셋리스트 예습 플레이리스트, 동행 매칭: 핵심 가치(티켓팅 일정)와
  거리가 멀고 운영 부담이 커서 MVP 범위에서 제외한다.

### DB 스키마 초안 (PostgreSQL/Supabase, 서버 도입 시)

- `users`: id, google_refresh_token_encrypted, google_sub_calendar_id,
  region_preset, created_at
- `artists`: artist_id PK, spotify_id UNIQUE NULL, name_en, name_ko,
  aliases JSONB, image_url, external_url
- `user_follows`: (user_id, artist_id) PK, ticket_open_alert bool,
  region_override
- `concerts`: concert_id PK, artist_id FK,
  source_type (KOPIS|TICKETMASTER|SEATGEEK|CURATION|JSON_LD|AI_OCR),
  external_event_id, event_type (CONCERT|TICKET_OPEN_PRE|TICKET_OPEN_GEN),
  title, venue_name, city, country_code, start_datetime_utc,
  local_timezone, ticket_url, status (SCHEDULED|CANCELLED|POSTPONED),
  source_attribution, created_at, updated_at,
  UNIQUE(source_type, external_event_id, event_type)
- `user_calendar_sync`: sync_id PK, user_id FK, concert_id FK,
  google_event_id, synced_at

주의: 서로 다른 소스가 같은 공연을 중복 수집할 수 있으므로
(artist_id, date, city) 기준 중복 병합 규칙을 별도로 둔다.
