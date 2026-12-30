// index.html의 CORE 구간을 추출해 실제 로직을 검증한다. 실행: node tests/test_core.mjs
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

const here = dirname(fileURLToPath(import.meta.url));
const html = readFileSync(join(here, "..", "index.html"), "utf8");
const core = html.split("/* CORE START */")[1].split("/* CORE END */")[0];
const api = new Function(core + `
  return {ARTISTS, EVENTS, ARTIST_BY_ID, toggleFollow, filterEvents,
          zonedTimeToUtc, formatInZone, dualTimeLabel, buildIcs, eventInstant};`)();
// 끝난 공연은 실데이터에서 사라지므로 로직 검증은 고정 데이터로 한다.
const EVENTS = JSON.parse(readFileSync(join(here, "fixture_events.json"), "utf8"));
const {ARTISTS, toggleFollow, filterEvents, zonedTimeToUtc, dualTimeLabel, buildIcs} = api;

let passed = 0, failed = 0;
function check(name, cond, extra = "") {
  if (cond) { passed++; console.log(`  ok - ${name}`); }
  else { failed++; console.log(`FAIL - ${name} ${extra}`); }
}
function eq(name, got, want) { check(name, got === want, `(got ${JSON.stringify(got)}, want ${JSON.stringify(want)})`); }

console.log("[데이터 정직성/규모]");
eq("아티스트 로스터 87팀", ARTISTS.length, 87);
check("KOPIS 실데이터 이벤트 존재", EVENTS.length >= 1, `(${EVENTS.length}건)`);
check("실데이터 아티스트 존재", new Set(EVENTS.map(e => e.artistId)).size >= 1);
check("모든 이벤트 출처 표기 (KOPIS 또는 공식 공지)", EVENTS.every(e => (e.source.includes("KOPIS") || e.source.includes("공식 공지")) && !e.title.includes("예시")));
check("스키마 필드 존재", EVENTS.every(e =>
  ["source", "sourceUrl", "ticketSeller", "presaleAt", "generalSaleAt", "timezone"]
    .every(k => k in e)));
check("예매 오픈 미정(null) 정직 표기", EVENTS.every(e => e.presaleAt === null && e.generalSaleAt === null));
check("한국·일본 포함", new Set(EVENTS.map(e => e.countryCode)).size >= 2);
check("한국 공연 포함", EVENTS.some(e => e.countryCode === "KR"));
check("해외 공연 포함", EVENTS.some(e => e.countryCode !== "KR"));

console.log("[팔로우 토글]");
let f = new Set();
f = toggleFollow(f, "bts"); check("팔로우 추가", f.has("bts"));
f = toggleFollow(f, "bts"); check("팔로우 해제", !f.has("bts"));
f = toggleFollow(toggleFollow(f, "iu"), "aespa");
eq("복수 팔로우", f.size, 2);

console.log("[필터/검색]");
eq("국가 필터 KR", filterEvents(EVENTS, {countryCode: "KR"}).length,
   EVENTS.filter(e => e.countryCode === "KR").length);
check("국가 필터 결과 전부 KR",
  filterEvents(EVENTS, {countryCode: "KR"}).every(e => e.countryCode === "KR"));
check("팔로우만 보기",
  filterEvents(EVENTS, {followOnly: true, follows: new Set(["ateez"])}).every(e => e.artistId === "ateez"));
eq("팔로우만 보기 건수",
   filterEvents(EVENTS, {followOnly: true, follows: new Set(["ateez"])}).length, 3);
check("검색: 한글 별칭", filterEvents(EVENTS, {query: "에이티즈"}).length === 3);
check("검색: 도시", filterEvents(EVENTS, {query: "오사카"}).length === 2);
check("검색: 없는 단어 0건", filterEvents(EVENTS, {query: "존재하지않는검색어"}).length === 0);
check("정렬: 날짜 오름차순", (() => {
  const r = filterEvents(EVENTS, {});
  return r.every((e, i) => i === 0 || r[i - 1].date <= e.date);
})());

console.log("[시간대 변환]");
eq("서울 19:00 = 10:00Z",
   zonedTimeToUtc("2027-03-13", "19:00", "Asia/Seoul").toISOString(), "2027-03-13T10:00:00.000Z");
eq("도쿄 18:00 = 09:00Z (KST와 동일 오프셋)",
   zonedTimeToUtc("2027-02-20", "18:00", "Asia/Tokyo").toISOString(), "2027-02-20T09:00:00.000Z");
eq("LA 4월 19:30 PDT(UTC-7) = 다음날 02:30Z",
   zonedTimeToUtc("2027-04-10", "19:30", "America/Los_Angeles").toISOString(), "2027-04-11T02:30:00.000Z");
eq("런던 4월 19:00 BST(UTC+1) = 18:00Z (서머타임)",
   zonedTimeToUtc("2027-04-17", "19:00", "Europe/London").toISOString(), "2027-04-17T18:00:00.000Z");
eq("뉴욕 4월 19:30 EDT(UTC-4) = 23:30Z",
   zonedTimeToUtc("2027-04-24", "19:30", "America/New_York").toISOString(), "2027-04-24T23:30:00.000Z");
const la = EVENTS.find(e => e.id === "kopis-PF302861-1");
check("KST 병기 라벨에 현지/한국시간 둘 다", dualTimeLabel(la).includes("현지") && dualTimeLabel(la).includes("한국시간"));
const seoul = EVENTS.find(e => e.id === "kopis-PF308489-1");
check("서울 공연은 한국시간만 표기", dualTimeLabel(seoul).startsWith("한국시간"));

console.log("[iCal 생성]");
const ics = buildIcs(EVENTS.filter(e => e.artistId === "ateez"), new Date("2026-12-16T00:00:00Z"));
check("VCALENDAR 시작/끝", ics.startsWith("BEGIN:VCALENDAR") && ics.trimEnd().endsWith("END:VCALENDAR"));
eq("VEVENT 개수 = 팔로우 일정 수", (ics.match(/BEGIN:VEVENT/g) || []).length, 3);
check("DTSTART UTC 표기 (인천 19:00 KST)", ics.includes("DTSTART:20270122T100000Z"));
check("DTSTART UTC 표기 (인천 일요일 16:00 KST)", ics.includes("DTSTART:20270124T070000Z"));
check("UID 존재", ics.includes("UID:kopis-PF308031-1@biasconcert.com"));
check("KOPIS 출처 문구 포함", ics.includes("KOPIS 공연예술통합전산망"));
check("CRLF 줄바꿈", ics.includes("\r\n"));
check("75자 초과 줄 없음 (폴딩)", ics.split("\r\n").every(l => l.length <= 75));

console.log("[지역 프리셋]");
check("대한민국 전체는 KR만", filterEvents(EVENTS, {regionPreset: "kr"})
  .every(e => e.countryCode === "KR"));
check("수도권은 서울/경기/인천만", filterEvents(EVENTS, {regionPreset: "capital"})
  .every(e => ["서울","경기","인천"].some(c => e.city.includes(c))));
check("아시아 근거리 원정은 JP/TW/HK만", filterEvents(EVENTS, {regionPreset: "asia-near"})
  .every(e => ["JP","TW","HK"].includes(e.countryCode)));
check("월드투어 전체 = 전체", filterEvents(EVENTS, {regionPreset: "world", showTribute: true}).length === EVENTS.length);
check("국가별 선택 = 해당 국가만", filterEvents(EVENTS, {regionPreset: "country:JP", showTribute: true}).every(e => e.countryCode === "JP"));

console.log(`\n결과: ${passed} passed, ${failed} failed`);
process.exit(failed ? 1 : 0);
