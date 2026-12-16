# BiasConcert 마스터 프롬프트

이 문서는 BiasConcert 프로젝트를 어떤 AI/개발자가 이어받아도 같은 방향으로
작업할 수 있게 만든 기준 문서다. 작업 시작 전에 이 문서를 먼저 읽는다.

## 1. 프로젝트 정의

- 서비스명: **BiasConcert** (bias = K-pop 팬덤에서 "최애")
- 한 줄 정의: 좋아하는 가수를 팔로우하면 그 가수의 전세계 공연 일정과
  티켓 오픈 정보를 한 캘린더에서 보고, 내 캘린더로 가져갈 수 있는 서비스
- 시작 범위: K-pop 아티스트 24팀, 대한민국 내 공연 + 세계공연(월드투어)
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

## 3. 아티스트 로스터 (24팀)

- 남자 그룹 13: BTS, SEVENTEEN, Stray Kids, ENHYPEN, TXT, NCT, EXO,
  ATEEZ, RIIZE, BOYNEXTDOOR, ZEROBASEONE, TREASURE, &TEAM
- 여자 그룹 9: BLACKPINK, TWICE, IVE, aespa, LE SSERAFIM, ITZY,
  (G)I-DLE, ILLIT, BABYMONSTER
- 솔로 2: IU, G-DRAGON

임시 선정 로스터다. 출시 전 데이터 기준 재선정을 검토한다.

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
- 모든 이벤트에 source와 sourceUrl(가능하면)을 남긴다.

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
