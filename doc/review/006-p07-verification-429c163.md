# Review 006 — P07 verification of R17–R20 candidate 429c163

**Date:** 2026-12-22. **Reviewer:** ChatGPT, independent of the implementer.
**Candidate:** `429c16317db0ca833322f5d4a71334d8a6707ba4`, image recorded by implementer as `ghcr.io/unnameddimka/noroshi@sha256:c109ee38b3779ce3a76325f56e45241002a923987f33713c44e6a82def7f092a`.
**Baseline:** `512a2f3aa1d58c89a58914a4c9375449212a750b`; reviewed delta R17–R20, including OBS-012 and amendments 020–021. Governing intent, specification and plan at P07 marker `1db722d66706eb7496abd5b75233ba8e41c3c02e`.
**Verdict:** P07 NOT PASSED. Original nonce correction approved in code review; three open findings in accompanying functionality. Developer authorized publishing this review; no implementation, stage transition or deployment is authorized by publication.

## Findings

### REV-016 — High — Announcement retry after an ambiguous lower-layer attempt

**Status:** Open. **Contract:** Specification §4.3 / A65; Plan R19.
**Location:** `src/noroshi/workers/announcement.py` (_send), `src/noroshi/domain/delivery.py` (not_accepted), `src/noroshi/discord_adapter/gateway.py` (announce_release).

The announcement worker treats a final refusal (e.g. 403/404) as proof the request was never accepted and retries for an hour. The pinned [discord.py 2.7.1 HTTP implementation](https://github.com/Rapptz/discord.py/blob/v2.7.1/discord/http.py) internally retries some 5xx responses and connection resets before surfacing a final exception. For example, an initial request may have produced a message but returned an ambiguous failure; a subsequent internal attempt may receive 403. The worker observes only 403 and may retry after the nonce's bounded deduplication interval, e.g. after permissions recover. This permits another announcement for the same release. Stable nonce mitigates immediate library retries but is not a guarantee for the worker's longer retry period. Existing fake gateway tests classify only the final exception and do not model this sequence.

**Evidence:** Static review of the actual pinned dependency and candidate control flow; no live reproduction or claim that a duplicate has occurred.

**Required correction:** Treat an unproven delivery outcome conservatively as announced, or establish that every lower-layer attempt was definitely not accepted before scheduling another attempt beyond the deduplication period. Preserve durable pre-attempt marking, no mentions, independent warning delivery and the existing policy that missing an announcement is preferable to repeating it. Add a regression modeling ambiguous first lower-layer attempt followed by final refusal and later retry opportunity; retain definite-refusal tests. Any unavoidable conflict with the retry contract requires explicit developer decision; do not silently weaken the contract.

### REV-017 — Medium — Stale last_error misclassifies an uncompleted retry

**Status:** Open. **Contract:** Specification §4.2 / A64; Plan R18.
**Location:** `src/noroshi/storage/repository.py:391–423`, `src/noroshi/application/alerts.py` (begin).

`start_attempt` increments attempts and updates the retry and update timestamps but does not clear or distinguish the previous attempt's `last_error`. If another attempt begins and the process stops with no recorded result, that previous refusal is still interpreted by `warnings_failing` as the outcome of the last attempt after the window ends. There may be only two last-attempt refusals and one unknown outcome, yet the degraded threshold is reached.

**Evidence:** Independently executed the candidate repository methods and error classifier against an in-memory SQLite database with synthetic rows. Three completed refusals returned true; starting a second attempt for the third row without recording a result left `last_error=http_400_50035`, and after expiry `warnings_failing` still returned true. This is a targeted SQL/method reproduction, not a full application restart test.

**Required correction:** Make the outcome of the most recent attempt distinguishable from the earlier refusal, without disrupting durable retry or delivery history, and cover restart/expiry after an unrecorded retry. Retain the distinction between definite refusal and unknown/transient outcomes.

### REV-018 — Medium — Retention clears degradation without a successful delivery

**Status:** Open. **Contract:** Specification §4.2 / A64; Plan R18.
**Location:** `src/noroshi/storage/repository.py` (warnings_failing, prune), `workers/maintenance.py`.

The failing state depends solely on retained cycles/delivery records. Once relevant history is pruned, it can clear without a successful warning or channel removal. The implementer explicitly disclosed this limitation in STATE.md; it is not an approved exception to the agreed recovery condition. The impact is a false recovery signal after a sufficiently long idle interval.

**Evidence:** Static inspection of the bounded retention deletion and independently executed candidate query against synthetic SQLite rows: after deleting the three qualifying cycles/delivery rows, the result changed from true to false with no success. This simulated the loss of retained evidence, not a full scheduled retention run.

**Required disposition:** Preserve the evidence/state necessary for the agreed recovery condition, or obtain an explicit developer decision about an exception for retention and reconcile the governing contracts through the appropriate stage. Add a regression for loss/retention of old records while no delivery succeeds. Do not alter ordinary timer/history behavior without authorization.

## Reviewed changes and evidence

- **R17:** nonce now contains the complete decimal occurrence ID, without the eight-character prefix. Maximum signed SQLite integer is 19 decimal digits (within Discord's 25-character limit). Same ID produces the same nonce; different IDs produce different nonces. The contract test inspects the actual serialized payload and asserts `enforce_nonce=True`; tests cover short, long and maximum IDs, retries and rejected open/expired warnings. No issue identified with the primary fix. Actual Discord delivery remains a P08 requirement.
- **R18:** query-derived degradation, healthcheck and panel line; the concerns above remain. The implementer's disclosed treatment of unexpected application errors as refusals is broader than literal §4.2; resolve its intended meaning in the applicable correction discussion rather than treating this note as a new accepted requirement.
- **R19:** durable record, release identity and announcement payload inspected; REV-016 remains.
- **R20:** no documentation issue identified in this review; this is not a completed independent bilingual equivalence or live-link/iPhone gate.
- Independently inspected [CI run 51126292123](https://github.com/unnameddimka/noroshi/actions/runs/51126292123) for the exact candidate: lint/format, mypy (50 source files), 1020 non-container tests passed, 6 deselected; container job 6 passed, 1020 deselected. Publish job reported success. These are CI results, not independently rerun tests.
- Independent targeted SQLite checks described above. Full local test suite, independent exact-image identity/pull and upgrade/rollback/re-upgrade rehearsal, complete acceptance mapping and remaining P07 checks not yet complete. Local Git fetch encountered a certificate verification error; no verification bypass used. No live host, credentials, data, messages or deployment accessed or modified for this review.

**Next:** Await human authorization for the applicable correction/triage stage. Recheck all three dispositions and remaining P07 evidence on the corrected exact candidate before closing P07. P08 observation of a real warning and coordinated iPhone commissioning, and P09 actual acceptance remain open.
