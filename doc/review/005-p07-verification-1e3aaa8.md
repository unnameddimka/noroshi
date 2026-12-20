# Review 005 — P07 verification of candidate 1e3aaa8

**Date:** 2026-12-20. **Reviewer:** ChatGPT (independent of implementer Claude).

**Selected source:** `1e3aaa897d27c7f7b7998d6ad238ba8ec2097051` (R16; Amendment 019).
**Selected image:** `ghcr.io/unnameddimka/noroshi@sha256:ae19611c9bb0732db17017d04ced295f307ad375f1dda5f9628941b463094591`.
**Deployed baseline:** `dca4829b5709891e0a83cff1c60086ef4014a558`, image `ghcr.io/unnameddimka/noroshi@sha256:5e586f1f9955b54d71dbd3a3a5a905b9402551229a62e6d1de25adcc5883993d`.
**Disposition:** P07 NOT PASSED. Two Open implementation defects block A63; return to Implementation explicitly authorized by the developer on 2026-12-20. No change to the governing product contracts or deployment authorization.

## Independent evidence and boundaries

- Cloned the repository, checked out the exact selected commit detached and installed dependencies with `uv sync --locked --all-groups` (Python 3.12.16, discord.py 2.7.1). Reviewed R16 against the deployed baseline, Amendment 019, specification D25/A63 and plan P07/R16, focusing on durable row identity, fresh card/dialog binding, mutation transaction and regression boundaries.
- Executed `pytest -q -m 'not container'`: **910 passed, 6 deselected**; one dependency deprecation warning (audioop). Ruff check and format check passed (83 files formatted); strict mypy passed (47 source files).
- Independently inspected [CI 50531622899](https://github.com/unnameddimka/noroshi/actions/runs/50531622899): 910 non-container and six container tests passed, lint/types passed and exact digest published. CI and implementer evidence are not independent image execution.
- Two additional deterministic tests failed on the exact candidate using its real application, SQLite, discord.py and simulated Discord contract fixtures. Temporary reviewer tests were removed, not committed. No production, credentials, live guild or host touched.
- Ordinary automatic advancement, catalog-only edits, personal and guild-scoped signed rows, restart behavior, existing confirmation expiry and paging limits are supported by the inspected code and passing regression cases. The design is appropriately localized, but the restoration cases below invalidate the guarantee of original occurrence identity.
- Docker/Podman unavailable locally. Independent exact-image A36 upgrade → rollback → re-upgrade on the same isolated schema-5 database remains pending. No restore is needed for that compatible image drill; the restore cases below independently test control safety. Actual Discord/iPhone behavior remains pending P08/P09.

## Findings

### REV-014 (R16-001) — A retained row can target a different boss after database restore

**Severity:** High (blocks P07; A63, related A14/A15/A24). **Status:** Open.

**Location:** [tracker.py:101–117](https://github.com/unnameddimka/noroshi/blob/1e3aaa897d27c7f7b7998d6ad238ba8ec2097051/src/noroshi/application/tracker.py#L101-L117), [flows.py:332–346](https://github.com/unnameddimka/noroshi/blob/1e3aaa897d27c7f7b7998d6ad238ba8ec2097051/src/noroshi/discord_adapter/flows.py#L332-L346), [initial schema](../../src/noroshi/storage/migrations/0001_initial.sql).

**Mechanism:** The signed row stores requester, boss and occurrence IDs, revisions and appearance instant. SQLite AUTOINCREMENT sequences and revisions rewind with the backup. A different subsequently registered boss can have the same IDs, revisions and instant. The lower-revision and instant checks cannot distinguish these two database histories. A valid MAC authenticates the old row but does not authenticate the identity of the new record.

**Independent reproduction:** Using the candidate's `Bot` fixture and functions in `tests/contract/test_upcoming_rows.py`, stop the rig, copy its SQLite file, restart rig and bot, then:
1. Register default boss タラキン (13:00 JST) and open the upcoming list.
2. Stop the rig, remove SQLite sidecars if present, restore the earlier file and restart rig and bot with the same synthetic token, preserving simulated Discord messages.
3. Register another boss 別のボス for the same default 13:00 instant. Assert that old and new `Binding` values and `expected_at` are equal.
4. Operate the old list's タラキン row. The returned card names 別のボス. Set fake time to 13:00:10 and click 今、討伐した.

**Expected:** The old row is rejected without offering or executing a mutation for another boss. **Observed:** Discord returned the success text `✅ 登録しました。`; new boss `last_defeat_at == 1797480010` (assertion that it remains None failed). This is an actual state change in the test database, not merely a display issue.

### REV-015 (R16-002) — Fixed card loses occurrence identity at the mutation boundary

**Severity:** High (blocks P07; A63, related A14/A15/A24). **Status:** Open.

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
