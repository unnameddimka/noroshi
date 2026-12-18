# OBS-004 — Official Japanese Reserve-world boss timing data

**Date:** 2026-12-18. **Origin:** Research Triage of [research/boss-timing-data](https://github.com/unnameddimka/noroshi/tree/22dfbadbb9db5fce28828955146d79dbff1abe3a) (evidence revision `22dfbadbb9db5fce28828955146d79dbff1abe3a`).  
**Status:** Research completed; human developer approved publishing and transferring this observation to development. Awaiting Development Triage. No catalog changes, product amendment or implementation/deployment authorization.

## Finding and provenance

The [May 28, 2025 official Japanese Reserve-world update notes](https://lineage2m.ncsoft.jp/board/update/view?articleId=6836033e3a6e0b00caf61c76) explicitly include Eden and Saiha. The rendered home-server boss table was directly inspected. It is the relevant historical Japanese source for the target group on サイハ2, not merely a foreign-world analogy. The source distinguishes first-appearance delay and ordinary appearance interval, documenting 42 ordinary intervals and 24 numeric first delays; 18 first-delay entries are dashes, with no explicit zero. The same-date [official Korean Eden/Elmoraden/Saiha notes](https://lounge.plaync.com/feed/33438?country=KR&locale=ko-KR) agree for all 42 corresponding timing rows, including dashes, subject to the identity mapping limitations described in the research. This strengthens the dated evidence, but the two notices share a publisher and date and do not independently verify current behavior.

No later directly applicable replacement table was identified during bounded Japanese/Korean desk research. This does not establish that the values remained unchanged through December 2026; search coverage was not exhaustive. The actual current catalog, original spreadsheets, screenshot and game journals were not inspected in this cycle; local and other-clan observations are taken from [OBS-002](002-acceptance-maintenance-and-search.md) and [OBS-003](003-acceptance-boss-data-list-and-purple.md). No account access, automation, production data changes or live experiment occurred.

Detailed immutable research evidence: [ROBS-001 — timing matrix and provenance](https://github.com/unnameddimka/noroshi/blob/22dfbadbb9db5fce28828955146d79dbff1abe3a/research/obs/001-japanese-official-timing-table.md), [ROBS-002 — applicability and triage](https://github.com/unnameddimka/noroshi/blob/22dfbadbb9db5fce28828955146d79dbff1abe3a/research/obs/002-applicability-and-triage.md). The [publisher's release](https://prtimes.jp/main/html/rd/p/000002785.000001868.html) of the same date links specifically to this Eden/Saiha Japanese patch.

## Timing candidates for catalog review

Normalized historical Japanese official settings, in hours. These are patch-change rows, not a complete roster or current verified catalog. `unknown` denotes a source dash, not a verified zero or the ordinary interval. Keep the two fields distinct.

| Territory | Japanese boss name | Initial delay (h) | Ordinary interval (h) |
|---|---|---:|---:|
| Gludio | クイーン アント | 14 | 6 |
| Gludio | チェルトゥバ | unknown | 3 |
| Gludio | ケルソス | 6 | 6 |
| Gludio | バシラ | unknown | 2.5 |
| Gludio | サヴァン | 6 | 12 |
| Gludio | トロンバ | unknown | 4.5 |
| Dion | コア サセプタ | 14 | 12 |
| Dion | ミュータント クルマ | 6 | 8 |
| Dion | フェリス | unknown | 2 |
| Dion | パン ドライド | unknown | 8 |
| Dion | 汚染したクルマ | 6 | 8 |
| Dion | カタン | 6 | 8 |
| Dion | エンクラ | unknown | 3.5 |
| Dion | テンペスト | unknown | 3.5 |
| Dion | サルカ | unknown | 7 |
| Dion | ティミトリス | unknown | 5 |
| Dion | スタン | unknown | 4 |
| Dion | タラキン | unknown | 7 |
| Dion | ガレス | 6 | 6 |
| Giran | ドラゴン ビースト | 14 | 12 |
| Giran | ブラック リリー | 10 | 12 |
| Giran | パン ナロード | unknown | 3 |
| Giran | マトゥラ | unknown | 4 |
| Giran | ブレカ | unknown | 4 |
| Giran | メデューサ | unknown | 7 |
| Giran | ベヒモス | 6 | 6 |
| Oren | バルボ | 6 | 8 |
| Oren | タルキン | unknown | 5 |
| Oren | セル | unknown | 7.5 |
| Oren | オルフェン | 14 | 24 |
| Oren | コルーン | 6 | 10 |
| Oren | ティミニエル | 6 | 8 |
| Oren | サミュエル | 10 | 12 |
| Oren | レピロ | unknown | 5 |
| Aden | ヒシルローメ | 6 | 6 |
| Aden | 忘却の鏡 | 10 | 12 |
| Aden | ランドール | 10 | 8 |
| Aden | グラーキ | 14 | 8 |
| Aden | フリント | 10 | 8 |
| Aden | カブリオ | 10 | 12 |
| Aden | アンドラス | 10 | 12 |
| Aden | ハーフ | 10 | 24 |

### Local reports and discrepancies

| Boss | Initial spreadsheet interval (OBS-003.1) | New Saiha 2 report (first / ordinary, h) | Japanese official 2025 (first / ordinary, h) | Other clan interval (OBS-003.1) |
|---|---:|---|---|---:|
| コルーン | 12 | 6 / 10 | 6 / 10 | 10 |
| ベヒモス | 9 | 6 / 6 | 6 / 6 | 6 |
| メデューサ | 10 | 7 / unknown | unknown / 7 | 7 |

- Coroon and Behemoth: prefer newer target reports agreeing with both dated official sources rather than the original spreadsheet. Medusa: the reported first delay is separate from the ordinary interval; 7 h is a strong *historical* ordinary-interval candidate, but has not been confirmed locally, and neither official table establishes Medusa's first delay numerically.
- For the other 12 missing-delay candidates in OBS-002.5 (excluding Behemoth), both fields now have explicit historical Japanese values. The rest of the 42 rows are not necessarily in Irina's actual roster.
- The official Japanese name is パン ナロード. Retain one record for genuine spelling aliases (Pan Marod/Narod); identify boss and variant by name and game context, not a shared substring or identical timing.

## Impact on Noroshi and alternatives for Development Triage

The goal is reliable useful estimates without unnecessary manual timer maintenance. This evidence reinforces [Amendment 008](../amend/008-maintenance-reset.md) and the [revised intent](../intent.md), which already distinguish first delay from the interval after a defeat, known zero from unknown, and provide recovery. The table does not define the precise maintenance-end anchor for every boss or the next appearance after a failed spawn. Other game content (dungeon, contest and invasion variants) has different scheduling mechanisms; the official field-boss table is not evidence that these other modes should be added to Noroshi. No new change in scheduling semantics is proposed on present evidence.

- **Recommended:** use the Japanese official table as the dated baseline when the authorized operator reconciles the actual tracked catalog; keep recent credible target-server values where they disagree. Compare by exact identity and context, flag differences and record evidence/uncertainty per field. Do not bulk replace the roster, infer zeros, or silently overwrite credible local values.
- **Alternative:** wait for targeted target-server confirmation before applying conflicting/unconfirmed values; this reduces reliance on older evidence but delays the benefit and increases player effort. When useful, prioritize Medusa's ordinary interval using an actual defeat followed by the next observed appearance without intervening maintenance. At the next normal maintenance, optionally compare the actual reopening time (JST) and observed first appearances of a small sample of tracked bosses, covering 6/10/14 h and a dash row where practical. Unobserved or missed events are not zero-delay evidence. Avoid re-verifying the already corroborated Coroon/Behemoth values absent contradiction.
- Research completion does not imply field confirmation or authorize an import. Development Triage should assess relevance to the current product, decide any separate catalog work and retain independent development gates. It need not block the already accepted safe reset design. If later observations establish different scheduling behavior, consider them in the ordinary triage procedure.
