# Review 005 — P07 verification of candidate 1e3aaa8

**Date:** 2026-12-20. **Reviewer:** ChatGPT (independent of implementer Claude).

**Selected source:** `1e3aaa897d27c7f7b7998d6ad238ba8ec2097051` (R16; Amendment 019).
**Selected image:** `ghcr.io/unnameddimka/noroshi@sha256:ae19611c9bb0732db17017d04ced295f307ad375f1dda5f9628941b463094591`.
**Deployed baseline:** `dca4829b5709891e0a83cff1c60086ef4014a558`, image `ghcr.io/unnameddimka/noroshi@sha256:5e586f1f9955b54d71dbd3a3a5a905b9402551229a62e6d1de25adcc5883993d`.
**Original disposition (superseded candidate):** P07 NOT PASSED. Two Open implementation defects block A63; return to Implementation explicitly authorized by the developer on 2026-12-20. No change to the governing product contracts or deployment authorization.
**Current disposition:** P07 PASSED for corrected candidate `512a2f3`; REV-014/015 Verified. See independent recheck below. P08 awaits explicit deployment authorization.

## Independent evidence and boundaries

- Cloned the repository, checked out the exact selected commit detached and installed dependencies with `uv sync --locked --all-groups` (Python 3.12.16, discord.py 2.7.1). Reviewed R16 against the deployed baseline, Amendment 019, specification D25/A63 and plan P07/R16, focusing on durable row identity, fresh card/dialog binding, mutation transaction and regression boundaries.
- Executed `pytest -q -m 'not container'`: **910 passed, 6 deselected**; one dependency deprecation warning (audioop). Ruff check and format check passed (83 files formatted); strict mypy passed (47 source files).
- Independently inspected [CI 50531622899](https://github.com/unnameddimka/noroshi/actions/runs/50531622899): 910 non-container and six container tests passed, lint/types passed and exact digest published. CI and implementer evidence are not independent image execution.
- Two additional deterministic tests failed on the exact candidate using its real application, SQLite, discord.py and simulated Discord contract fixtures. Temporary reviewer tests were removed, not committed. No production, credentials, live guild or host touched.
- Ordinary automatic advancement, catalog-only edits, personal and guild-scoped signed rows, restart behavior, existing confirmation expiry and paging limits are supported by the inspected code and passing regression cases. The design is appropriately localized, but the restoration cases below invalidate the guarantee of original occurrence identity.
- Docker/Podman unavailable locally. Independent exact-image A36 upgrade → rollback → re-upgrade on the same isolated schema-5 database remains pending. No restore is needed for that compatible image drill; the restore cases below independently test control safety. Actual Discord/iPhone behavior remains pending P08/P09.

## Findings

### REV-014 (R16-001) — A retained row can target a different boss after database restore

**Severity:** High (blocked the original candidate; A63, related A14/A15/A24). **Status:** Verified on `512a2f3`; see independent recheck below.

**Location:** [tracker.py:101–117](https://github.com/unnameddimka/noroshi/blob/1e3aaa897d27c7f7b7998d6ad238ba8ec2097051/src/noroshi/application/tracker.py#L101-L117), [flows.py:332–346](https://github.com/unnameddimka/noroshi/blob/1e3aaa897d27c7f7b7998d6ad238ba8ec2097051/src/noroshi/discord_adapter/flows.py#L332-L346), [initial schema](../../src/noroshi/storage/migrations/0001_initial.sql).

**Mechanism:** The signed row stores requester, boss and occurrence IDs, revisions and appearance instant. SQLite AUTOINCREMENT sequences and revisions rewind with the backup. A different subsequently registered boss can have the same IDs, revisions and instant. The lower-revision and instant checks cannot distinguish these two database histories. A valid MAC authenticates the old row but does not authenticate the identity of the new record.

**Independent reproduction:** Using the candidate's `Bot` fixture and functions in `tests/contract/test_upcoming_rows.py`, stop the rig, copy its SQLite file, restart rig and bot, then:
1. Register default boss タラキン (13:00 JST) and open the upcoming list.
2. Stop the rig, remove SQLite sidecars if present, restore the earlier file and restart rig and bot with the same synthetic token, preserving simulated Discord messages.
3. Register another boss 別のボス for the same default 13:00 instant. Assert that old and new `Binding` values and `expected_at` are equal.
4. Operate the old list's タラキン row. The returned card names 別のボス. Set fake time to 13:00:10 and click 今、討伐した.

**Expected:** The old row is rejected without offering or executing a mutation for another boss. **Observed:** Discord returned the success text `✅ 登録しました。`; new boss `last_defeat_at == 1797480010` (assertion that it remains None failed). This is an actual state change in the test database, not merely a display issue.

### REV-015 (R16-002) — Fixed card loses occurrence identity at the mutation boundary

**Severity:** High (blocked the original candidate; A63, related A14/A15/A24). **Status:** Verified on `512a2f3`; see independent recheck below.

**Location:** [flows.py:315–346](https://github.com/unnameddimka/noroshi/blob/1e3aaa897d27c7f7b7998d6ad238ba8ec2097051/src/noroshi/discord_adapter/flows.py#L315-L346), [ids.py:90–101](https://github.com/unnameddimka/noroshi/blob/1e3aaa897d27c7f7b7998d6ad238ba8ec2097051/src/noroshi/discord_adapter/ids.py#L90-L101), [flows.py:580–647](https://github.com/unnameddimka/noroshi/blob/1e3aaa897d27c7f7b7998d6ad238ba8ec2097051/src/noroshi/discord_adapter/flows.py#L580-L647), [tracker.py:750–789](https://github.com/unnameddimka/noroshi/blob/1e3aaa897d27c7f7b7998d6ad238ba8ec2097051/src/noroshi/application/tracker.py#L750-L789).

**Mechanism:** The row validates the original instant, but its fresh fixed card and modal carry only `Binding` and a fixed flag; the transaction compares revisions and current/basis cycle IDs without a restoration-safe identity. The row's check is lost across the row → card → action boundary. Even when the row correctly refuses a reused cycle ID with another instant, a previously opened card for that row can mutate it.

**Independent reproduction:** Using the same fixture and backup/restore method:
1. Register default boss and save its database. Correct its estimate to 13:30; open upcoming list and fixed card. Save its current binding.
2. Restore the backup, restart rig and bot, and correct the same boss to 13:45. Assert identical old/new bindings but different expected instants.
3. Press the original row and verify `refused(bot, shown)` succeeds (state only, no mutation).
4. Set fake time to 13:45:10 and press 今、討伐した on the already-open 13:30 card.

**Expected:** Reject stale action, no new defeat. **Observed:** Discord returned `✅ 登録しました。`; `last_defeat_at == 1797482710` (assertion that it remains None failed).

## Correction and recheck requirements

Use a restoration-safe identity throughout the durable row, fixed card, modal and transactional mutation path; preserve requester/guild checks, original occurrence, normal restart/update/rollback behavior, ordinary catalog edits, and existing confirmation semantics. A database generation changed on restore is a suggested common mechanism, not a mandated implementation; ensure it cannot silently rewind with a backup or lose validity at a downstream boundary. Account for official restore and compatible image movements, Discord custom_id size and existing controls. If a necessary correction conflicts with the governing contract or plan, raise the discrepancy before changing upstream artifacts.

Add regression tests for both reproductions, including actual attempted mutation and unchanged database on rejection. Cover the fixed card/dialog and transaction boundaries and retain existing A63 positive and negative cases. Produce a new exact candidate/image, then obtain explicit authorization for independent P07 recheck. Re-run applicable source/CI checks and complete the independent same-schema image rehearsal. P08 deployment is not authorized; previous deployed baseline and pending live/mobile commissioning and P09 acceptance remain unchanged.

## Independent recheck and P07 gate — 2026-12-20

**Corrected source:** `512a2f3aa1d58c89a58914a4c9375449212a750b`.
**Exact image:** `ghcr.io/unnameddimka/noroshi@sha256:970650073f26511a33e6cb97a731dd79ff02d3680b3f941dadee2df65463b509`.
**Current disposition:** P07 PASSED for the corrected candidate, applicable non-live gate only. REV-014 and REV-015 independently Verified. The human developer approved closing P07 after discussion of residual risk. Explicit P08 deployment authorization is still required. The failure recorded above remains historical for superseded `1e3aaa8`.

- Checked out the exact corrected source and installed the locked dependencies. Independent `pytest -q -m 'not container'`: 930 passed, 6 deselected, one dependency deprecation warning. Ruff lint/format (83 files) and mypy (47 source files) passed. Independently inspected [CI 50609206502](https://github.com/unnameddimka/noroshi/actions/runs/50609206502): 930 non-container and 6 container tests passed, lint/types passed, exact digest published.
- Re-ran two independent adapted reproductions against the corrected source (2 passed). REV-014: restore before registering another boss with equal boss ID and appearance instant; new occurrence ID differs; original row refuses; no defeat. REV-015: force counted IDs to reuse an occurrence number at a different instant after restore; old row and already-open card refuse; database unchanged. Reviewed the new identity allocation, retained instant in card/dialog, transaction recheck and passing author regressions for all four actions, dialogs and ordinary retention semantics.
- Independent exact-image sequential rehearsal on Hetzner using the documented guarded Compose configuration, unique temporary project/volume, no networking, synthetic guild/token and no production mounts. Both image revision labels and actual container image identities matched the selected commits; preflight found sufficient capacity. First baseline-only attempt stopped before upgrade due to the reviewer shell execution wrapper; it cleaned its own resources, and was not counted as a complete drill. A second fresh project completed the full sequence with exit 0: deployed `dca4829` → `512a2f3` → `dca4829` → `512a2f3`, every stage healthy. Each stage passed SQLite integrity and foreign-key checks, schema 5 unchanged, and logical data hashes matched across transitions except for intentional synthetic writes. The synthetic role 4242 persisted. A counted occurrence (1), a new randomized high occurrence and the old release's next counted occurrence (high ID + 1) were retained, proving compatible allocation on rollback and re-upgrade. No restore was needed for the same-schema sequence. Both temporary containers/volumes were removed, temporary directories cleaned; published images retained. Independent subsequent production check confirmed the same running deployed image, healthy, restart count zero, no production change.
- Residual limit: the new time-plus-30-bit-random identifier is probabilistic, not a mathematical uniqueness guarantee. A rollback **combined with restoring an earlier backup and running the old counted-ID code** can also reissue an identity in unusual circumstances, with equal instant/revisions/boss identity required for a stale row to be accepted. Neither is a blocker for the normal same-schema update and compatible rollback on the newest database. Do not routinely restore an older database on rollback. Any exceptional restore requires separate human authorization, accounting for lost mutations and deliberate handling of retained controls before resuming use; do not silently rewind. This limitation was disclosed before the developer approved P07 closure; no new amendment or broader authorization.
- Retain prior verification for unchanged areas (A01–A62) and the corrected A63 non-live evidence. Live Discord behavior, coordinated commissioning, actual iPhone retention/readability, catalog and direct-search approvals as applicable, and actual user acceptance remain outstanding under P08/P09. No live operation or deployment performed in this recheck.
