# Review 004 — P07 verification of candidate ced493b

**Date:** 2026-12-19. **Reviewer:** ChatGPT (independent of implementer Claude).

**Selected source:** `ced493ba7a1f5a6abe53abc25d480d733b7ea052` (combined R11–R15; supersedes `2333536`).
**Selected image:** `ghcr.io/unnameddimka/noroshi@sha256:e30c5eeb26e91150d10b68be298100860a9da32333cbcc5cb9b1223ab40da5fe`.
**Disposition:** P07 NOT PASSED. Both findings are Open. Return to Implementation for corrections under the existing accepted contracts, as explicitly authorized by the developer. No new product amendment, deployment, or live operation is authorized.

## Independent evidence and boundaries

- Compared the 99 retrieved candidate files used for inspection/testing against their Git blob identities in the exact candidate tree. Reviewed the R11–R15 delta against the current intent, specification, plan and Amendment 018 (including its narrower pin-refusal classification). Prior Reviews 001–003 and verification of the deployed schema-4 baseline remain historical evidence.
- Executed `pytest -q -m 'not container'` locally on the exact candidate with the existing Python 3.12 test environment, discord.py 2.7.1 and temporary SQLite: **774 passed, 6 deselected**, one dependency deprecation warning. Ruff format/check and strict mypy passed (46 source files type-checked). Four independent regression tests retained from the preceding review workspace also passed; they are not included in the candidate's 774 tests.
- Independently inspected [CI 50467652261](https://github.com/unnameddimka/noroshi/actions/runs/50467652261), head equal to the selected source: 774 non-container tests, six container tests, lint/types, and publication of the exact digest above all succeeded. These are CI results, not independent local container execution.
- Source inspection and passing applicable regression cases support the nullable probability migration and informational-only semantics, source applicability, fixed chronological/name-ordered snapshots, actual Components V2 layout and row binding, strict HHMM/HH:MM extension, compact alerts, and ordinary automatic pin-refusal handling. No other correction requiring a product decision was identified. The entire acceptance map is not declared verified: in particular, A21/A22/A62 are blocked.
- Two additional deterministic independent contract scenarios below failed against `ced493b`. They use the candidate's real application, SQLite, discord.py and simulated Discord fixtures; the first also executes the real cleanup worker. Temporary reviewer tests were not committed. No real guild, credentials, catalog, infrastructure or deployed instance touched.
- Docker/Compose unavailable in the independent reviewer environment. The selected image was not independently pulled/executed here; the independent A36 exact-image sequential upgrade/refusal/restore/re-upgrade and bidirectional panel format-switch rehearsal remain pending. The implementer's own rehearsal and six CI container tests are not a substitute. Complete candidate-specific image/security/operational checks and all applicable P07 evidence mapping on recheck; preserve all P08 live/mobile/host/catalog approval and P09 user acceptance obligations.

## Findings

### REV-012 — Pending cleanup can delete a newly canonical panel

**Severity:** High (blocks P07; A62, related A21–A22/A42). **Status:** Open.

**Location:** [dashboard.py:155–192](https://github.com/unnameddimka/noroshi/blob/ced493ba7a1f5a6abe53abc25d480d733b7ea052/src/noroshi/discord_adapter/dashboard.py#L155-L192), [dashboard.py:194–217](https://github.com/unnameddimka/noroshi/blob/ced493ba7a1f5a6abe53abc25d480d733b7ea052/src/noroshi/discord_adapter/dashboard.py#L194-L217), [tracker.py:454–490](https://github.com/unnameddimka/noroshi/blob/ced493ba7a1f5a6abe53abc25d480d733b7ea052/src/noroshi/application/tracker.py#L454-L490), [scheduler.py:165–195](https://github.com/unnameddimka/noroshi/blob/ced493ba7a1f5a6abe53abc25d480d733b7ea052/src/noroshi/workers/scheduler.py#L165-L195).

**Mechanism:** When multiple interrupted replacements match the target generation, `_post` schedules the non-selected ones for ordinary feedback cleanup before the selected replacement is successfully pinned and activated. If the newest candidate subsequently disappears while the older leftover survives (cleanup delayed/retrying), the next refresh can select the older message via `_unfinished`. Its outstanding cleanup record survives activation. The worker deletes bot-owned feedback unconditionally, without a canonical identity check or coordination with activation. Both the old panel and the now-canonical replacement can therefore disappear even after a successful pin and database switch; the DB still points to a deleted panel until recovery. Timers/history are not erased; the dashboard is unavailable until a later refresh.

**Independent reproduction:** Temporary test in `tests/contract/`, on the actual candidate, using its fixtures; simulated lost send, duplicate attempt, temporary pin failure and disappearance of the selected message before retry. The first panel was successfully pinned and canonical; executing `sweep` then deleted it. Final assertion failed (both panel messages absent).

```python
from tests.contract.conftest import Bot
from tests.contract.test_panel_format import old, layouts, SEND, PIN
from tests.contract.test_direct_search import sweep
from tests.support import PANEL_CHANNEL

async def test_pending_cleanup_can_delete_new_canonical(bot: Bot, old: int):
    bot.discord.lost.append((*SEND, TimeoutError()))
    await bot.dashboard.publish()
    (first,) = layouts(bot)
    second = int(bot.discord._store(PANEL_CHANNEL, bot.discord.messages[first])["id"])
    bot.discord.fail(*PIN, TimeoutError())
    await bot.dashboard.publish()
    assert (await bot.rig.tracker.settings()).dashboard_message_id == old
    assert first in {c.message_id for c in await bot.rig.tracker.due_cleanups()}
    del bot.discord.messages[second]
    await bot.dashboard.publish()
    assert (await bot.rig.tracker.settings()).dashboard_message_id == first
    assert bot.discord.messages[first]["pinned"]
    await sweep(bot)
    assert first in bot.discord.messages
```

**Required correction:** A replacement eligible for activation must never remain eligible for deletion by pending or already in-flight obsolete-panel cleanup. Ensure the invariant under retries, restart, multiple interrupted candidates, relocation and concurrent cleanup; one possible approach is to exclude retired/queued-for-deletion candidates from reuse with durable coordination, and ensure deletion/activation cannot race. Merely cancelling a DB cleanup record after a worker has already read it is insufficient. Keep cleanup bounded and scoped to exact bot-owned obsolete messages; do not delete unrelated messages or pins, bypass pin-refusal classification or alter timers. Add deterministic regression cases, including delayed/in-flight cleanup and restart. The test may use a different replacement ID after the fix; assert the final canonical message exists, is pinned after successful pinning, remains usable after worker execution, and only obsolete copies are retired.

### REV-013 — Explicit panel command can activate a deleted replacement

**Severity:** Medium (correction required before the recheck; A21/A22/A62). **Status:** Open.

**Location:** [dashboard.py:219–251](https://github.com/unnameddimka/noroshi/blob/ced493ba7a1f5a6abe53abc25d480d733b7ea052/src/noroshi/discord_adapter/dashboard.py#L219-L251), especially lines 234–238. Compare automatic replacement's `failure.message_gone` check at lines 167–169.

**Mechanism:** The explicit administrator relocation path posts a replacement, attempts pinning, and unconditionally activates the replacement ID even if Discord returns Unknown Message (10008) because the replacement was deleted between creation and pin. It then retires the working old panel. This was already an inherited limitation explicitly noted by the implementer in R15's historical STATE entry; it is independently reproduced here, not claimed to be a new R15 regression.

**Contract distinction:** Amendment 018 point 3 and specification §3.2 preserve the administrator's ability to activate a *created, existing* unpinned panel even when the pin fails temporarily; a missing message is neither an unpinned existing panel nor a temporary pin failure. Do not apply the automatic path's restriction to permission/full-list/temporary pin failures on the explicit command, and do not change any approved product decision. Rejecting a definitely nonexistent replacement preserves the usable old panel.

**Independent reproduction:** Temporary contract test with deterministic asyncio barrier at the Discord pin request. Delete the replacement before releasing the pin; the settings ID became the deleted replacement ID instead of the old one. Final assertion failed. 

```python
import asyncio
from tests.contract.conftest import Bot
from tests.contract.test_panel_format import old, layouts, PIN
from tests.support import PANEL_CHANNEL

async def test_admin_relocation_deleted_before_pin(bot: Bot, old: int):
    pin = asyncio.Event()
    bot.discord.held.append((*PIN, pin))
    channel = bot.gateway.guild.get_channel(PANEL_CHANNEL)
    moving = asyncio.create_task(bot.dashboard.relocate(bot.rig.admin(), channel))
    async with asyncio.timeout(3):
        while not bot.discord.waiting:
            await asyncio.sleep(0.01)
    (replacement,) = layouts(bot)
    del bot.discord.messages[replacement]
    pin.set()
    await moving
    assert (await bot.rig.tracker.settings()).dashboard_message_id == old
```

**Required correction:** Do not switch or retire the working canonical panel when the new message is known to have disappeared. Explain the failed action to the administrator, with a safe retry or replacement; retain explicit-command activation and administrator warning for a genuinely existing unpinned replacement under the previously accepted rules. Add regression coverage through the command path (including both aliases), preserving old canonical identity/generation and controls on definite message disappearance, and proving the accepted temporary-failure/refusal behavior remains unchanged. If the fix reports a failure by exception, adapt the reproduction to assert that response, rather than requiring the internal method to return normally.

## Correction and recheck

| Finding | Severity | Status |
|---|---|---|
| REV-012 | High | Open |
| REV-013 | Medium | Open |

Claude may implement the scoped corrections, add tests and reconcile affected operational guidance within Implementation. Record per-finding response, evidence, exact corrected source and immutable published image/digest, and regression/CI results. Return to independent P07 verification only on the developer's subsequent explicit authorization. The reviewer alone marks findings Verified. Neither a green CI nor completion of the corrections authorizes deployment.

## Implementer response — 2026-12-19

Both findings are accepted and marked **Fixed** by the implementer (Claude); none is disputed. Both reproductions above were run unchanged on the code of `ced493b` first and failed as described. The independent findings and their status above are left as written; only the reviewer marks them Verified.

**Corrected candidate:** `dca4829b5709891e0a83cff1c60086ef4014a558`, image `ghcr.io/unnameddimka/noroshi@sha256:5e586f1f9955b54d71dbd3a3a5a905b9402551229a62e6d1de25adcc5883993d` (linux/amd64 and linux/arm64, schema 5), CI [50478234972](https://github.com/unnameddimka/noroshi/actions/runs/50478234972). It replaces `ced493b`.

### REV-012 — Fixed in `dca4829`

Recording a copy of the panel for deletion is now final. The recorded deletion in the database is the durable mark, so it also covers a restart, a postponed attempt and a worker that has already read the record.

- `Dashboard._unfinished` no longer returns a message that is recorded for deletion. The records are read before Discord is searched: a record disappears only after Discord confirmed that the message is gone, and records for panel copies are made only under the lock that the switch holds.
- `Tracker.replace_dashboard_message` and `set_dashboard` refuse, in the transaction of the switch, a message that is recorded for deletion.
- `Tracker.retire_panel_copy` records a copy and, in the same transaction, refuses the active panel.
- Found while correcting it: a copy discarded after a failed command or a lost switch was deleted directly, without a record. If that deletion failed or its answer was lost, the same race was possible. These copies are now recorded first. The same path could delete a panel that the database had just activated when the bot was shut down at that moment; it now leaves the active panel alone.

Cleanup stays limited to exactly recorded messages of the bot. The pin-refusal classification, permissions, timers and other messages are not affected.

### REV-013 — Fixed in `dca4829`

`Dashboard.relocate` stops if Discord answers the pin with Unknown Message (10008) or Unknown Channel (10003). Canonical message, channel, generation and audit stay unchanged and the old panel is neither edited nor unpinned. The administrator is told that the new panel was deleted, that nothing was switched and that the command can be used again. The refusal is raised as `PanelGoneError`, so the reproduction above now ends with that exception instead of a normal return. An existing replacement whose pin fails for any other reason is still activated with the warning (018, point 3).

### Evidence

- New `tests/contract/test_panel_copies.py`, 42 cases with the real cleanup worker: a recorded, a postponed and an already sent deletion; automatic refresh, `/パネル` and `/panel`; with and without a restart; repeated pin failures; a failed command; shutdown during activation; the refusal by the database. For REV-013: both commands, same and other channel, first panel, deleted channel, and every other pin failure through both commands as a control.
- On the code of `ced493b` 26 of them fail. Seven of these name a text or method that did not exist there, so they prove less than the reviewer's reproduction; the 16 others that pass there are the controls for unchanged behavior.
- In the first reproduction the panel after the switch is now a new message, not `first`, as foreseen above; the new cases assert that it exists, is pinned and works after the worker ran, and that only the recorded copy is gone.
- 816 tests pass locally, in CI and on SQLite 3.46.1; formatting, lint and types are clean. Six container tests pass on the published digest.
- Isolated drill with the published images: deployed image → candidate → refusal by the deployed image → restored pre-migration backup → candidate; data and integrity unchanged. Panel rehearsal in both directions with the code of `47efe6b` and simulated Discord passed. This is the implementer's evidence and does not replace the independent rehearsal.
- `doc/operations.md` describes both cases. The user guides are not affected. No schema, dependency or configuration change.
- CI of the commit that published this review failed, because Ruff also formats Python samples in Markdown. Ruff now formats code files only; the samples above are unchanged.

## Independent recheck — 2026-12-19

**Reviewer:** ChatGPT. **Selected source:** `dca4829b5709891e0a83cff1c60086ef4014a558`, image `ghcr.io/unnameddimka/noroshi@sha256:5e586f1f9955b54d71dbd3a3a5a905b9402551229a62e6d1de25adcc5883993d`.

| Finding | Independent status | Result |
|---|---|---|
| REV-012 | Verified | The durable retirement record excludes the copy from reuse, both transactional activation paths refuse a recorded copy, and retirement refuses the current panel. Independent reproduction passed with and without restart, including the actual cleanup worker; the final canonical panel remained pinned and obsolete copies disappeared. Candidate regressions include postponed and in-flight cleanup. |
| REV-013 | Verified | Independent deletion-before-pin reproduction now raises PanelGoneError, preserves exact old settings and pin, and leaves the old controls usable after cleanup. Candidate regressions cover both command aliases, other channel/first panel and existing unpinned replacement under the unchanged D24 rules. |

Fetched the changed source/test/build files by candidate identity and checked their blob hashes against Git; retained the previously checked unchanged source. Independent local regression: 816 passed, six deselected; Ruff format/check and strict mypy passed (46 source files). Three additional independent adapted reproductions passed. Independently inspected [CI 50478234972](https://github.com/unnameddimka/noroshi/actions/runs/50478234972): exact head, 816 non-container and six container tests passed, image digest published. No new implementation finding or upstream amendment identified. The independent image execution, A36 and cross-format rehearsal and applicable outstanding security/operational evidence remain required before closing P07. Developer authorized recorded recheck and bounded Hetzner rehearsal, followed by controlled deployment only on passing the gate. Host preflight: existing schema-4 service healthy; Docker and Compose available, time synchronized, free capacity adequate. Image pull and drill pending operator tool confirmation. No production modification or live operation performed by this recheck.

## Independent P07 gate and A36/A62 rehearsal — 2026-12-19

**Disposition: applicable non-live P07 gate passed for `dca4829` and the immutable digest above.** REV-012/013 Verified. No unresolved pre-deployment code blocker. The developer authorized controlled P08 deployment conditional on this gate passing; P08 commissioning and P09 remain open.

- Independent actual image pull and inspection on Hetzner: linux/amd64, OCI revision `dca4829b5709891e0a83cff1c60086ef4014a558`, source URL matches repository, digest matches CI, configured UID/GID 10001:10001. Exact Dockerfile, uv.lock, Compose and CI workflow identical to the previously independently reviewed baseline; retain Review 003 security/reproducibility evidence. Actual candidate reports SQLite 3.46.1, discord.py 2.7.1, libc6/libc-bin 2.41-12+deb13u6, libssl3t64/openssl 3.5.10-1~deb13u1, libzstd1 1.5.7+dfsg-1+deb13u1, passwd 1:4.17.5-0+deb13u1. Not a fresh complete vulnerability scan or arm64 execution claim.
- A36 independent sequential exact-image rehearsal in a unique temporary Compose project on the default local Docker context: guarded configuration on every operation, no network, no ports, UID/GID 10001, read-only filesystem, same resource restrictions, exclusively dedicated data/backup volumes and synthetic token in private temporary directory. Because sudo was unavailable, used an isolated named backup volume instead of the guide's bind mount (no privileged permission change). No production data/token/volume attached. Old selected deployed image schema 4 healthy with synthetic role value 4242. Candidate schema 5 healthy; preserved role, nullable probability column present; DB integrity and foreign keys clean. Pre-migration backup verified schema 4 and restored independently to a separate test file, verified value and integrity. Old image explicitly refused schema 5; stopped it and restored the rehearsal backup to original isolated path; old schema 4 healthy, role preserved; second upgrade then restart healthy on schema 5, same role, integrity/foreign keys OK. Guarded teardown completed and both project-labelled volumes removed. An initial guard argument error occurred before Docker resources were created; corrected and reran the guard. No live state changed. Full migration preservation is covered by candidate SQLite integration tests; the isolated image drill uses a synthetic role-only DB.
- A62 both directions independently exercised against simulated Discord: candidate `tests/contract/test_panel_format.py` and `test_panel_copies.py` cover legacy-to-V2 pin/refusal/replacement/restart/retry/re-upgrade and obsolete-generation rejection. Separate temporary test on actual source `47efe6b` simulated restored schema-4 settings after old panel deletion, newer V2 pin still present: old release recreated a single usable pinned legacy panel, rejected the stale V2 control, and the operator unpinned only the exact obsolete V2 message per guide. Test passed. Neither simulation proves live operation or iPhone preview.

### Acceptance evidence reconciliation

| Scope | Independent evidence / remaining gate |
|---|---|
| A01–A55 | Review 003 per-ID retained baseline mapping plus all 816 candidate non-container tests and existing named cases; affected A05/A21/A22/A32/A39/A41/A42/A51 and associated panel/selection/alert regressions rerun against changed candidate. A24/A25/A35/A36 image/Compose inspection, six CI container tests and actual isolated image exercise above. The prior P08 operational checks remain pending wherever actual guild/host/player/device evidence is required. A26 is exclusively P09. |
| A56–A57 | `integration/test_probability.py`, `test_reset_migration.py::test_a56_upgrade_from_schema_4_only_adds_unknown_probability`, `contract/test_reset_and_list.py::test_a56_probability_through_the_commands`, `test_views.py` probability rendering; known/unknown/source applicability, authority and timer/warning preservation. P08 live/catalog checks separated. |
| A58–A59 | `contract/test_views.py` window boundaries, midnight, empty result, pagination snapshot stability, name-order reference and every boss reachable, fresh requester-bound actions and stale controls; P08 real mobile/interaction checks outstanding. |
| A60 | `contract/test_gateway.py::test_a60_first_line_is_enough_for_a_preview`, `integration/test_probability.py::test_a56_a60_warning_carries_the_applicable_value`, outbox/reuse regressions; actual phone notification delivery/preview pending. |
| A61 | Time input and alias regression tests, both accepted forms and preserved validation/confirmation; P08 live help and input smoke pending. |
| A62 | Actual code and full regression, `test_panel_format.py`, `test_panel_copies.py`, three independent adapted REV-012/013 reproductions and separate old-release rollback simulation above; actual canonical pinned panel and mobile checks P08. |

OBS-009 arrived separately during this work. It records user clarifications of zero initial delays and desired lifetime of upcoming-list entry points, explicitly not a defect in the candidate under existing contracts. No amendment has been adopted or proposed as a blocking prerequisite. Preserve for separate Development Triage and exact operational delta approval; do not alter the product contract, catalog, delays, private controls or confirmation lifetime during deployment. No retrospective claim of user acceptance. P08 limited to authorized controlled update and safe read-only health/status checks; all coordinated live/permission/device/catalog changes remain separately gated.
