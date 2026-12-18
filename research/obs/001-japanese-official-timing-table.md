# ROBS-001 — First-party Japanese Reserve-world timing table

**Date:** 2026-12-18
**Questions:** Q1, Q2, Q3, Q4.  
**Finding:** Directly inspected Japanese, historically applicable evidence replaces the prior assumption that only a Korean official timing table was available.

## Provenance

- **JP25 (direct, primary):** NCSOFT Japan [May 28, 2025 Reserve-world update notes](https://lineage2m.ncsoft.jp/board/update/view?articleId=6836033e3a6e0b00caf61c76), posted May 27 at 21:00:17, with May 28 banner correction. Section concerning changes to boss appearances and intervals distinguishes bosses on the home server from those in other content. The home-server table provides the initial delay and recurring interval as separate fields. The notice explicitly includes Eden and Saiha in Reserve; the target Saiha 2 is understood from the product context to be a server of the latter. The contemporaneous [publisher press release](https://prtimes.jp/main/html/rd/p/000002785.000001868.html) directly links to this specific Eden/Saiha update. Search extraction returned the page title and shell but no body; the full rendered Japanese page was opened successfully in a browser and the 42 home-server rows were read directly, including via the table's rendered cells.
- **KR25 (direct, primary, external):** NCSOFT Korea [May 28, 2025 Eden/Elmoraden/Saiha patch notes](https://lounge.plaync.com/feed/33438?country=KR&locale=ko-KR), posted May 27; section on boss interval and first delay. The corresponding sequence of fields was directly inspected. Every row below has matching timing values (or the same dash) in the two notices when aligned by territory and name/row context. This is cross-region agreement for this patch and these fields, not independent present-day verification. Same publisher, same patch date. In particular, the Japanese Mutant Cruma label and the shorter Korean Cruma label are a tentative correspondence based on territory, order, timing and the other local Cruma row; do not merge identities based on timing alone.
- **P2/P3 (target-reported via summary):** inherited [OBS-002.1/2.5](https://github.com/unnameddimka/noroshi/blob/2ee82048f410d52a7aafa42712b974ee73de370d/doc/obs/002-acceptance-maintenance-and-search.md) and [OBS-003.1](https://github.com/unnameddimka/noroshi/blob/2ee82048f410d52a7aafa42712b974ee73de370d/doc/obs/003-acceptance-boss-data-list-and-purple.md). These summarize the initial spreadsheet, newer player reports and another clan's table. Raw spreadsheets, images, journal records and production catalog were not in the research branch; this pass did not retrieve them. Do not treat the summarized comparator as directly inspected or its source as independent of JP25/KR25.

## Normalized timing evidence

Units: hours (0.5 = 30 minutes). A numeric JP25 value is **historically applicable official evidence**, corroborated by KR25 and not verified on the live target server in December 2026. A dash in both notices is represented below as **unknown**, never 0. Neither table explains the dash or establishes the maintenance anchor in its heading alone. These are selected changes in a patch, not an exhaustive roster, current catalog, or import payload. Japanese names are the publisher's names; Korean names are cross-reference labels, not additional bosses. The last column indicates evidence additional to JP25/KR25: P2 candidate = identified as a missing initial-delay candidate in OBS-002; P3 = direct player report in OBS-003; P3 alias = spelling discussion, not tracked membership proof.

| Region | Japanese boss name | Korean reference | First delay (h) | Interval (h) | Project evidence |
|---|---|---|---:|---:|---|
| Gludio | クイーン アント | 여왕개미 | 14 | 6 | — |
| Gludio | チェルトゥバ | 체르투바 | unknown (dash) | 3 | — |
| Gludio | ケルソス | 켈소스 | 6 | 6 | — |
| Gludio | バシラ | 바실라 | unknown (dash) | 2.5 | — |
| Gludio | サヴァン | 사반 | 6 | 12 | — |
| Gludio | トロンバ | 트롬바 | unknown (dash) | 4.5 | — |
| Dion | コア サセプタ | 코어 수스켑터 | 14 | 12 | — |
| Dion | ミュータント クルマ | 크루마 | 6 | 8 | — |
| Dion | フェリス | 펠리스 | unknown (dash) | 2 | — |
| Dion | パン ドライド | 판 드라이드 | unknown (dash) | 8 | — |
| Dion | 汚染したクルマ | 오염된 크루마 | 6 | 8 | — |
| Dion | カタン | 카탄 | 6 | 8 | — |
| Dion | エンクラ | 엔쿠라 | unknown (dash) | 3.5 | — |
| Dion | テンペスト | 템페스트 | unknown (dash) | 3.5 | — |
| Dion | サルカ | 사르카 | unknown (dash) | 7 | — |
| Dion | ティミトリス | 티미트리스 | unknown (dash) | 5 | — |
| Dion | スタン | 스탄 | unknown (dash) | 4 | — |
| Dion | タラキン | 탈라킨 | unknown (dash) | 7 | — |
| Dion | ガレス | 가레스 | 6 | 6 | — |
| Giran | ドラゴン ビースト | 드래곤 비스트 | 14 | 12 | — |
| Giran | ブラック リリー | 블랙 릴리 | 10 | 12 | — |
| Giran | パン ナロード | 판 나로드 | unknown (dash) | 3 | P3 alias |
| Giran | マトゥラ | 마투라 | unknown (dash) | 4 | — |
| Giran | ブレカ | 브래카 | unknown (dash) | 4 | — |
| Giran | メデューサ | 메두사 | unknown (dash) | 7 | P3 |
| Giran | ベヒモス | 베히모스 | 6 | 6 | P2 candidate; P3 |
| Oren | バルボ | 발보 | 6 | 8 | P2 candidate |
| Oren | タルキン | 탈킨 | unknown (dash) | 5 | — |
| Oren | セル | 셀루 | unknown (dash) | 7.5 | — |
| Oren | オルフェン | 오르펜 | 14 | 24 | P2 candidate |
| Oren | コルーン | 코룬 | 6 | 10 | P3 |
| Oren | ティミニエル | 티미니엘 | 6 | 8 | P2 candidate |
| Oren | サミュエル | 사무엘 | 10 | 12 | P2 candidate |
| Oren | レピロ | 레피로 | unknown (dash) | 5 | — |
| Aden | ヒシルローメ | 히실로메 | 6 | 6 | P2 candidate |
| Aden | 忘却の鏡 | 망각의 거울 | 10 | 12 | P2 candidate |
| Aden | ランドール | 란도르 | 10 | 8 | P2 candidate |
| Aden | グラーキ | 글라키 | 14 | 8 | P2 candidate |
| Aden | フリント | 플린트 | 10 | 8 | P2 candidate |
| Aden | カブリオ | 카브리오 | 10 | 12 | P2 candidate |
| Aden | アンドラス | 안드라스 | 10 | 12 | P2 candidate |
| Aden | ハーフ | 하프 | 10 | 24 | P2 candidate |

**Transcription check:** 42 distinct Japanese names, 42 numeric ordinary intervals, 24 explicit numeric first delays and 18 dash/unknown first delays. No explicit zero. Ordinary intervals and numeric first delays match the inspected KR25 counterpart; matching dash is not proof of any numeric value. This check compares the published settings, not live defeat/appearance behavior. Probability column intentionally excluded per the intent.

## Local cross-check and conflicts

| Boss | Initial spreadsheet interval (P3 summary) | New Saiha 2 report: first / subsequent | JP25 first / interval | Other clan interval (P3 summary) | Assessment |
|---|---:|---|---|---:|---|
| コルーン | 12 h | 6 / 10 h | 6 / 10 h | 10 h | Both target-reported values agree with official historical Japanese and Korean data. Prefer the newer report over initial spreadsheet. |
| ベヒモス | 9 h | 6 / 6 h | 6 / 6 h | 6 h | Both target-reported values agree with official historical Japanese and Korean data. Prefer the newer report over initial spreadsheet. |
| メデューサ | 10 h | 7 h / unknown | dash / 7 h | 7 h | Local first delay (7 h) is reported but not supplied numerically by either official table. 7 h ordinary interval is strong dated official evidence, corroborated by the reported comparator, but not directly locally confirmed. Do not infer the ordinary value from the initial-delay report or derive zero from the dash. |

For the other 12 P2 candidates (Behemoth now directly reported), historical official Japanese timing data are now available for both fields. Local measurements and raw spreadsheet comparators are still unexplored. The remaining rows may correspond to tracked bosses but their membership in Irina's catalog is unestablished. JP25 confirms the actual Japanese name パン ナロード, supporting one record rather than a Pan Marod/Narod split if the same boss is being discussed.

## Scope of applicability

This is stronger than extrapolating from a foreign world: JP25 is an explicit official policy notice for the Japanese target world group as of the patch. It is not a current full roster, does not exclude subsequent adjustments, does not assert that every current maintenance restart uses precisely the same anchor, and does not specify whether a failed appearance starts a new interval. The local reports corroborate four numeric fields in two bosses; they do not prove all rows unchanged. An observed date/time for a missed or actual spawn is not the same as a configured interval. See [ROBS-002](002-applicability-and-triage.md) for search coverage and decisions.
