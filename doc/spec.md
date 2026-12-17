# Noroshi (ノロシ) — Product and Technical Specification

**Date:** 2026-12-17  
**Product:** Noroshi (working name, pending Irina's feedback).  
**Game:** Lineage2M (リネージュ2M).  
**Authority:** [Approved product intent](intent.md), supplemented by the specification discussion on 2026-12-17.

## 1. Purpose, authority and scope

Noroshi is a Japanese-language Discord assistant that helps a Lineage2M player group gather for boss fights without maintaining timers or reminders manually. Players must be able to recover from missed or unsuccessful spawns without developer intervention.

The approved intent is the source of product requirements. The Chappie-generated Python bot supplied by Irina is a functional example, not an implementation baseline. Its commands, schema, permission model, scheduling algorithm and code are not authoritative. Noroshi is a new implementation. Reuse an idea only when it independently serves the intent.

The initial deployment serves one configured Discord guild and one configured game-server label (initially サイハ2). No game API, game scraping, automated game actions, numerical appearance-probability calculations, AI runtime, external web dashboard or multi-tenant operation is required. Do not hard-code deployment-specific values, boss data, channel IDs, roles or the game-server name. Provisional continuation of respawn timers as defined in the product intent is in scope; it is not a statistical prediction or observation of game events.

### 1.1 Agreed specification decisions

| ID | Decision | Rationale / provenance |
|---|---|---|
| D1 | Native slash commands, autocomplete, buttons/selects and a pinned, self-updating dashboard | Agreed with developer; routine actions should not require remembering commands or polling manually. |
| D2 | Players view and update timers; administrators add, edit and remove bosses and configure the bot | Agreed with developer; preserve group autonomy while preventing accidental changes to shared definitions. |
| D3 | Expected, possibly appeared, and explicitly did not appear states; manual recovery by defeat time or next expected appearance | Agreed with developer; an estimate is not a game event. |
| D4 | Optional notification role mention | Agreed with developer; actual preference for role mentions is unknown, so configure it rather than assume it. |
| D5 | One guild in v1; all concrete deployment/game data configurable | Agreed with developer; avoid unnecessary multi-tenancy and avoid deployment-specific code. |
| D6 | Hetzner hosting, continuous availability, Japanese UI and JST | Approved intent. |
| D7 | Noroshi as working name | Chosen by developer; Japanese user feedback still pending. |
| D8 | Continue provisional cycles when a defeat is not reported; default assumed defeat delay 30 seconds, overridable per boss | Useful estimates should continue without mandatory reporting, while actual defeat times may vary. Agreed with developer following user feedback. |
| D9 | Catch up mathematically after downtime; do not replay expired alerts | Agreed with developer; restore useful current tracking without operator intervention or stale notification spam. |
| D10 | Defeat reports default to the current time, with optional actual time; a reported defeat replaces provisional timing | Reaffirmed with developer; players already have the required correction mechanism. |
| D11 | Deploy Noroshi as one Docker Compose-managed application container on existing Hetzner infrastructure, with persistent data and external secrets | Approved by developer; isolate dependencies and workloads, simplify reproducible deployment, replacement and rollback, and preserve data independently of the application image. |
| D12 | Preserve pending player actions across automatic advancement of the same occurrence, but not across intervening human mutations or advancement beyond it | Approved by developer; the bot's own scheduling must not obstruct ordinary defeat reporting. |
| D13 | Accept short JST time input and compare manually entered defeat times at minute precision for confirmation decisions | Approved by developer; reduce typing on phones and avoid false early-defeat warnings caused by hidden seconds. |
| D14 | Keep public player-action success feedback temporary in the panel channel, but preserve other messages and audit | Approved by developer; keep the pinned interface easy to find, independently of notification channel configuration. |
| D15 | Register Japanese and English names for every logical slash command simultaneously | Approved by developer; allow English command input without changing the Japanese user experience. |
| D16 | Reuse a recorded successful warning after a manual correction only when its displayed JST date/minute and probable attribute remain unchanged and no suspended timer is recovered | Approved by developer; avoid repeated role pings for hidden-second adjustments while preserving meaningful changes in the certainty or availability of a timer. |
| D17 | Commission the single target instance in the authorized target Discord guild; retain it as production after successful checks | Approved by developer; avoid disproportionate staging infrastructure for a small single-guild bot without waiving verification, isolation, security or recovery. |

The remaining detailed contracts are engineering decisions derived from these requirements. They are subject to review and are not represented as explicit statements from Irina. Unknown motivations are not invented.

## 2. Domain model and time

A boss has a stable ID, display name, positive respawn interval, optional assumed-defeat-delay override and current tracking cycle. A cycle has a unique ID, boss ID, estimated appearance instant, source of estimate, independent uncertainty attribute (probable or not probable), effective assumed-defeat delay, creation time and optional explicit non-appearance report. A confirmed defeat is a user-reported event, not an automatic observation. An assumed defeat is a scheduling hypothesis and must be stored separately from reported events.

For a reported defeat at instant K and the boss's current respawn interval R:

```
next_expected_appearance = K + R
```

All instants are stored and calculated in UTC at second precision. All user-entered and displayed dates and times are JST (Asia/Tokyo), with explicit JST labels, independent of server and Discord client time zones. Accept manual timestamps in YYYY-MM-DD HH:MM or HH:MM (24-hour clock). Manual input has zero seconds. Resolve a short defeat time to the latest matching JST instant not later than the input-received instant; resolve a short expected appearance time to the earliest matching JST instant strictly later than the input-received instant. Thus short expected times can cross midnight; use the full form for arbitrary dates, including past estimated appearances. Resolve and freeze the full instant at input receipt, not at confirmation or retry; show the interpreted full date and time in confirmation (if required) and successful feedback, and explain both formats in help. For example, at 2026/12/17 00:15 JST, entering 23:50 means 2026/12/16 23:50 JST for a defeat and 2026/12/17 23:50 JST for an expected appearance. At exactly 20:00:00 JST, short defeat input 20:00 refers to today, whereas short expected appearance input 20:00 refers to tomorrow. For a defeat reported as now use the interaction-received UTC instant, not the later confirmation time. Display YYYY/MM/DD HH:MM JST. Keep seconds internally. Accept positive decimal respawn hours that resolve to whole seconds; reject invalid, non-finite, zero, negative and out-of-range values. Future defeat times are invalid; manual estimated appearance times may be in the past.

For an unconfirmed cycle with expected appearance T, effective assumed-defeat delay D and current respawn interval R, the assumed defeat is T + D and the next estimated appearance is T + D + R. The default D is 30 seconds; an administrator may override it per boss. The global default is a deployment setting; the per-boss override is a positive whole number of seconds, with a way to restore inheritance of the default. Reject invalid or overflowing values. Snapshot D for a cycle when that cycle is created; a later override/default change applies to subsequent cycles, not retroactively to the waiting deadline of an existing cycle. The current R is used for new calculations. This engineering rule preserves a stable deadline while allowing future adjustments.

### 2.1 States and transitions

| State | Japanese UI | Meaning |
|---|---|---|
| EXPECTED | 出現予定 | Current time is before estimated appearance; no explicit non-appearance report. |
| POSSIBLY_APPEARED | 出現の可能性あり・要確認 | Estimated time has arrived; the effective assumed-defeat deadline has not yet been processed and actual outcome is unknown. |
| NOT_APPEARED | 未出現（報告済み） | A player explicitly reports that the boss did not appear in the current cycle. |

EXPECTED and POSSIBLY_APPEARED are derived from the current clock and estimate; NOT_APPEARED is an explicit persisted report that suspends the boss's tracking progression. The separate probable attribute is true for estimates derived from assumed defeats and false for initial/manual estimates or estimates derived from a reported defeat. False means the estimate is not based on an unconfirmed defeat; it never guarantees that a boss will appear. Automatic progression may create new provisional estimates, but never records an assumed defeat as a confirmed event.

- Add: create first cycle with administrator-supplied estimate; derive state from time.
- Time reaches estimate T: EXPECTED becomes POSSIBLY_APPEARED.
- When the clock reaches T + D and the current occurrence has no reported defeat or explicit non-appearance, atomically supersede the cycle with a probable cycle at T + D + R. Record the assumed defeat time T + D, not the worker's execution time. Repeat for consecutive unconfirmed occurrences; the probable attribute remains true.
- Report non-appearance: allowed for an elapsed occurrence, with confirmation. Target the current elapsed cycle or the most recent elapsed occurrence that was automatically advanced and remains the basis of the provisional chain. Show the targeted JST occurrence time in the confirmation. Persist the report against that occurrence, invalidate the resulting active provisional schedule if applicable, enter NOT_APPEARED and cancel pending notifications. No automatic progression resumes until a reported defeat or explicit manual time correction. Older or ambiguous historical reports must not silently suspend an unrelated newer schedule; offer manual recovery.
- Report defeat now or at a known past time: create a new cycle using K + R; supersede the previous cycle and clear its non-appearance and probable attributes for the new cycle. A subsequent report after automatic advancement replaces the provisional schedule. If K + R is already overdue, normal provisional catch-up may make a later estimate probable again.
- Correct next estimate: create a new cycle with supplied estimate, clear the probable and non-appearance attributes, and do not invent a defeat time; supersede previous cycle. Apply normal catch-up if the corrected time is already overdue. Notification eligibility of a replacement cycle follows section 4; reusing a warning does not merge cycle identities or change scheduling.
- If the user confirms an explicit reset at an identical estimate, make a new cycle only when recovering an explicitly reported non-appearance or explicitly replacing a probable estimate with a manually supplied estimate; otherwise a same-value correction is a no-op. Retries of the same interaction never create an extra cycle.
- Edit name: preserve the cycle. Edit interval: applies to future calculations, not existing estimates; explain this and offer manual correction. Edit or clear assumed-defeat delay override: applies to newly created cycles, as defined in section 2.
- Remove boss: stop tracking, invalidate pending interactions and cancel pending delivery. Preserve audit history.
- If no reliable new time is known, continue probable cycles unless explicit non-appearance has suspended tracking. Suspended bosses remain independent of other bosses.

A new cycle may be immediately overdue, e.g. a past defeat plus a short interval. Reconcile it by the same catch-up rule below, not by adding R alone or by treating elapsed time as a confirmed defeat.

### 2.2 Deterministic catch-up and concurrency

On startup and every scheduler tick, advance eligible cycles through the current time N before selecting alerts or rendering an authoritative dashboard. For a current cycle T with snapshotted delay D0, if N < T + D0, do not advance it. Otherwise advance once to T1 = T + D0 + R. For subsequent cycles with the current effective delay D and interval R, let P = D + R. If N >= T1 + D, the number of additional transitions is floor((N - (T1 + D)) / P) + 1; otherwise it is zero. The active estimate is T1 plus that number times P. All arithmetic uses checked integer seconds. At exact deadline equality advance the cycle. This leaves an active future estimate or an elapsed estimate still within its waiting period. A suspended NOT_APPEARED boss is never advanced.

Use a bounded, atomic operation per boss rather than creating one DB row or sending one alert per missed occurrence. Store the resulting active cycle, the most recent elapsed assumed occurrence (time, assumed defeat time, stable reference), and a compact catch-up audit record with starting/ending times and count of advances; retain reported events separately. Use the same rule for a single transition. Repeated reconciliation at unchanged N is idempotent. Persist updates before any alert or UI publication. Mark previous pending alerts expired or superseded; never replay historical alerts. An active future warning inside its window remains eligible.

Worker and user mutations must share revision checks and transaction boundaries. A committed defeat or non-appearance report prevents an automatic transition for that occurrence; if advancement commits first, a subsequent actual report can replace the provisional schedule or suspend it as described in section 2.1. A pending player action may survive automatic advancement alone under the same-occurrence rules in section 3.4. Other stale actions are rejected with a fresh view and a chance to retry. Do not lose reports by silently overwriting them. Per-boss errors must not block other bosses. The default scheduler tick remains five seconds; the effective assumption timestamp is exact even if processing is delayed.

## 3. Discord experience

Use Japanese for player-facing feedback, labels, errors, help, dashboards and notifications. Japanese slash command names, parameter names and descriptions remain available; English aliases have English names, parameter names and descriptions as specified below. Operator-facing logs may be English; technical documentation follows the bilingual repository rules in AGENTS.md. Use neutral, concise Japanese; the product name is ノロシ / Noroshi. Notification copy must communicate uncertainty (出現予定) rather than promise a spawn. Every display of a probable estimate, including the nearest-boss command, list, dashboard, individual view, confirmations, successful action feedback and alerts, must additionally show the literal label 推定（討伐未確認）. Do not rely on color or icon alone. Help explains that unreported defeats lead to continued estimates and that a real report or manual correction replaces them.

### 3.1 Commands

Register both names for each of the 12 logical guild slash commands (24 command names), simultaneously and independently of Discord client locale. The following names and parameters are v1 contracts. Each English route has English parameter names and descriptions, each Japanese route retains Japanese parameter names and descriptions. English parameters correspond in order to the Japanese inputs; their required/optional status, types, units, defaults, autocomplete, validation and semantics are identical. Both routes use the same logical operation and authorization, confirmation, idempotency and side-effect rules; all responses remain Japanese. Japanese help documents both variants. Command registration and visibility do not replace server-side permission checks.

| Japanese command | English alias | Japanese inputs | English inputs (same order) | Access | Behavior |
|---|---|---|---|---|---|
| /次のボス | /next | none | — | Player | Earliest future EXPECTED boss, JST estimate and remaining time. If none, explain and point to unresolved bosses. |
| /一覧 | /list | optional page | `page` | Player | List all active bosses, estimates, intervals and states; future first and unresolved separately. Paginate. |
| /討伐 | /defeat | ボス, optional 討伐時刻 | `boss`, `defeat_time` | Player | Record defeat now or at entered JST time (full or short format, section 2); show interpreted time and new estimate. |
| /時刻修正 | /correct | ボス, 出現予定 | `boss`, `appearance_time` | Player | Set a new expected appearance using full or short JST input without fabricating a defeat; show the interpreted time. |
| /未出現 | /missed | ボス | `boss` | Player | Confirm the targeted elapsed occurrence and suspend automatic progression, including after provisional advancement. |
| /登録 | /add | 名前, リスポーン時間, 出現予定, optional 討伐待機秒数 | `name`, `respawn_hours`, `appearance_time`, `defeat_delay_seconds` | Admin | Add boss and first estimate using full or short JST input, optionally overriding the assumed-defeat delay; show the interpreted time. |
| /編集 | /edit | ボス, optional 名前, リスポーン時間, 討伐待機秒数, デフォルトに戻す | `boss`, `name`, `respawn_hours`, `defeat_delay_seconds`, `reset_delay` | Admin | Change boss definition; set or clear delay override (mutually exclusive); explain when interval and delay changes take effect. |
| /削除 | /remove | ボス | `boss` | Admin | Confirm and remove boss from active tracking. |
| /通知先 | /channel | チャンネル | `channel` | Admin | Set the notification channel after permission validation. |
| /通知ロール | /role | optional ロール | `role` | Admin | Set optional mention role; omission clears it. |
| /パネル | /panel | チャンネル | `channel` | Admin | Create or relocate the managed dashboard and pin its primary message. |
| /ヘルプ | /help | none | — | Player | Explain commands, dashboard, estimates, time input formats and recovery. |

Use slash commands over the Discord Gateway, not prefix commands. No Message Content Intent is necessary.

Boss selection uses stable IDs. Autocomplete ranks exact normalized matches first, then prefix and substring matches; normalize via Unicode NFKC and casefold for matching and uniqueness, preserve original display spelling. Limit boss names to 80 Unicode code points; reject empty, control-character and normalized duplicate names. Autocomplete returns at most 25 choices; users refine search if more exist. On ambiguous input, require explicit selection rather than guess. Handle deleted IDs and stale selections gracefully. Display name and stable ID are separate; do not identify a boss by its current row number.

### 3.2 Pinned dashboard

A designated Discord text channel contains a bot-owned, pinned primary status message. It shows the configured game server label, last update in JST, nearest future boss and remaining time, current estimates with probable labels, and unresolved/suspended statuses. The individual boss view also displays the effective delay and whether it inherits the default; during the waiting period it shows that a report is awaited before automatic provisional advancement. Use a selector to choose a boss, and buttons to initiate defeat registration, time correction, or non-appearance reporting. Allow users to open the full list and help from the panel. Actions must remain available via slash commands if panel permissions or messages fail.

Shared panel state must not be changed by one player's personal selection. Selection opens a user-specific ephemeral interaction with that boss's current state and actions. Pending selection, confirmation and manual-time modal input are scoped to that user, guild, boss, target occurrence and expected record revision; retain the human-mutation marker described in section 3.4. An automatic transition alone must not force a new selection while the same occurrence remains eligible. Refresh displayed state when needed and reject invalidated actions according to section 3.4. A persistent dashboard view must be re-registered at startup; its custom IDs must be stable and versioned.

Refresh after a successful change (coalesced), at state transitions and periodically (default 60 seconds). Do not edit messages when rendered content is unchanged. Show remaining time with minute-level precision; under one minute use 1分未満, never display negative remaining time. Render a bounded summary in the pinned message; for a large boss list, show omitted count and provide paginated /一覧 and searchable selection. Use pagination/refined search for dashboard selections beyond Discord's 25-option limit. Ensure controls, embeds and text fit Discord platform limits; never silently truncate a boss into an ambiguous selection.

Persist the primary channel/message IDs. On startup fetch and reconcile the existing message rather than post duplicates; if deleted, recreate and pin it. If pin or edit permission is missing, log a degraded dashboard, notify the administrator when possible and continue timers. Relocation creates a replacement before retiring the old message; disable old controls best effort and reject them server-side via dashboard generation. The bot never deletes unrelated messages or pins.

Prefer separate panel and notification channels. Their settings remain independent and may explicitly designate the same channel. Temporary feedback cleanup follows section 3.4; it does not remove alerts, administrator notices or the primary panel.

### 3.3 Roles and permissions

Only the configured guild is supported; reject DMs and all interactions from other guilds, including autocomplete and components. Players are members with access to the relevant Discord commands/channel. Administrators are members with Discord Manage Guild permission (including Administrator). Recheck authorization server-side at execution, including modal submissions and confirmations; Discord command visibility is not the security boundary.

Players can view all active bosses and register defeats, correct time and report non-appearance. Only admins can manage boss definitions and notification/dashboard settings. No extra identity system or game credentials.

Bot permissions follow least privilege: View Channel, Send Messages, Embed Links and Read Message History for managed channels, plus the Discord permission needed to pin messages in the dashboard channel. If a configured role is not mentionable by the bot, warn and permit unmentioned alerts. Do not require Administrator or grant broad permissions just to mention a role. Validate channels and roles belong to the configured guild.

### 3.4 Safe changes and feedback

Every mutation uses a revision-checked transaction. The expected revision normally must match the current record. For pending player selections, time input and confirmations only, a revision mismatch caused solely by automatic advancement is permitted if the originally bound occurrence is still the current cycle or the most recent automatically advanced occurrence retained as the basis of the current provisional chain. Do not silently retarget to a newer occurrence. Any intervening committed human mutation of the affected boss (including by the same player or an administrator), deletion, advancement beyond the bound occurrence, or loss of the applicable occurrence reference invalidates the action; reject it and show the latest state. An unchanged value/no-op that does not mutate the record is not an intervening mutation. The exception does not weaken dashboard generation checks, authorization, expiry, idempotency or ordinary administrative revision checks.

For an eligible pending action, re-read current state within the mutation transaction, validate the original occurrence and absence of intervening human changes, and use the current revision for compare-and-set. Recheck permissions and all confirmation conditions against current state; if an unconfirmed condition now applies or the proposed action's meaning has changed materially, show the current values and request a new confirmation before committing. Keep the originally resolved time and target occurrence; do not silently substitute a new time. If another mutation wins the race, re-evaluate eligibility under the same rules or reject; never blindly overwrite.

Confirmation is mandatory for deletion, non-appearance, manual correction of an existing estimate and a defeat reported before the current expected appearance or not later than the last known defeat. Show old and proposed values, explain why confirmation is needed, and allow cancel. A legitimate early or backdated defeat remains possible after confirmation. A normal late report for the most recent automatically advanced occurrence is not an early defeat merely because the provisional next estimate lies in the future: if K is at or after that occurrence's appearance and later than the last actual reported defeat (if any), do not require the early-defeat confirmation on that basis alone. Other existing confirmation conditions remain in force.

For manually entered defeat times (either input format), compare K, the applicable appearance instant (including the latest assumed occurrence for the late-report exception) and the last actual defeat instant by truncating each to its JST calendar minute for these confirmation comparisons only. Equal appearance minutes are not early; equal last-defeat minutes are not later and still require confirmation. For example, a manually entered 20:00 is not early relative to an expected 20:00:45 on the same date, but requires confirmation if the last actual defeat was 20:00:10 on that date. Now-reports use second precision for both comparisons. Future-time validation, stored timestamps, K + R and all other scheduling calculations retain second precision.

Bind confirmation to user, guild, boss, original occurrence, expected revision, human-mutation marker and proposed payload (including any resolved full timestamp); expire after 120 seconds; consume once. Duplicate Discord interaction IDs are idempotent and do not alter the timer again. Preserve the same expiry for an existing confirmation when allowing automatic-only advancement; do not extend it silently. For a second independently initiated defeat while a future cycle based on an actual report is active, require the early-defeat confirmation when its applicable time comparison indicates an early defeat; the late-report exception above applies only to a currently provisional chain. Never infer that all close defeat reports are invalid; players may correct legitimate events.

Use ephemeral responses for validation errors, confirmation, help and individual selection; successful timer changes should be visible to the group through the dashboard and concise Japanese action feedback in the interaction channel. Disable arbitrary user/role/everyone mentions in all ordinary output; sanitize names for Markdown and display. For long operations defer within Discord's interaction deadline and return a final success only after durable commit. A failed public response does not roll back a committed timer; the dashboard reconciles from the database.

Public success feedback for player actions is posted in the interaction channel. If that is the current panel channel when feedback is posted, register only the bot's own qualifying public success message for deletion after the configured lifetime from posting (default 300 seconds, section 6). Feedback in other channels remains. Alerts, administrator notices, the primary panel, pins and unrelated messages are never targets of this cleanup, including when both channel settings refer to the same channel. The audit record and committed timer state remain unchanged. No additional Discord permission is required for deleting the bot's own qualifying messages.

Persist pending deletion by message identity and due instant; resume outstanding work after restart, retry transient Discord failures with bounded work and backoff, and regard an already absent message as completed. Previously recorded cleanup remains applicable after panel relocation; never retarget it to another message. Cleanup failure must not roll back a timer, prevent alerts or stop the dashboard/worker. Log failures without repetitive spam; do not prune outstanding deletion records solely because of history retention. Never use channel-wide purge or deletion of unrecorded messages.

## 4. Notifications

For an EXPECTED cycle with appearance instant T, the warning becomes due at T - 300 seconds and expires at T. Only the current cycle is eligible. A correction that puts T inside the window is eligible immediately unless a recorded successful warning satisfies the replacement cycle under the manual-correction rule below. A restart during the window must attempt a warning if not already delivered. If the warning is late but still before T, use actual remaining time rather than claim five minutes. After T, never send a misleading five-minute alert for the elapsed occurrence. The separate reconciliation rule in section 2.2 advances eligible unconfirmed cycles; notifications use only the reconciled active cycle.

Example:

> 🔔 ボス出現予定のお知らせ  
> ボス：タラキン  
> 出現予定：2026/12/23 20:00 JST  
> サーバー：サイハ2  
> 残り：約5分

For a probable cycle, replace the example's appearance-time line with 出現予定：2026/12/23 20:00 JST — 推定（討伐未確認）. Send to the configured notification channel. Include the boss name, exact estimate with JST, game server label and the explicit probable label whenever applicable. Include an explicit optional role mention only if enabled and valid. Restrict allowed_mentions to that specific role; never permit @everyone, @here, unrelated roles or user mentions. Discord user settings ultimately determine whether a user receives a push alert.

- Use a resilient background worker with a default five-second tick; under healthy conditions initiate delivery within 15 seconds of the window opening. Actual network delivery time is not guaranteed.
- Record delivery state durably by cycle ID. Never resend a recorded successful warning after normal restart. A materially revised cycle has its own notification eligibility, subject to the normal warning window and current-cycle checks.
- Independently process due cycles; bound concurrency and respect Discord rate limits. Retry transient errors with backoff only while the cycle is current and the window open. Mark expired or superseded attempts accordingly.
- Validate current cycle, configured channel and expiry immediately before sending. Coordinate per-boss dispatch and mutations; an already in-flight network operation may still finish after a correction. The dashboard and correction feedback are authoritative.
- Missing channel, deleted role, missing permissions or unavailable Discord must not stop the worker. Log diagnostics without repetitive spam; allow a message without role if the role is invalid. If no notification channel is configured, keep tracking and dashboard functioning; a later valid configuration can recover outstanding in-window alerts.
- After a full-window outage do not replay stale alerts. Record expired/missed outcomes for diagnosis (a compact catch-up record is sufficient for skipped occurrences), continue from the reconciled probable schedule and allow authorized players, including administrators, to correct the timer manually.

### 4.1 Warning eligibility after manual correction

For a manual correction that creates a replacement cycle under section 2.1, the change is material for notification purposes if any of the following is true:

- The full displayed JST calendar date and minute of the appearance estimate changes.
- The probable/unconfirmed attribute changes, including clearing it by manual correction.
- A suspended/non-appearance timer becomes active.

For a material change, do not treat delivery to the superseded cycle as delivery to the replacement cycle. The replacement is independently eligible under the existing warning-window, current-cycle, expiry, retry and deduplication rules. No notification outside the window is implied.

If none of these material changes occurs, reuse the superseded cycle's durably recorded successful warning to satisfy the replacement cycle and prevent a repeat warning solely for hidden-second adjustments. Retain the delivery history of the old cycle and record the inherited satisfaction durably for the replacement cycle using the existing delivery model. If there is no recorded success, the replacement remains independently eligible; never inherit a pending, failed or expired attempt as a successful delivery. The existing limitation on network requests already in flight remains unchanged.

For example, correcting an ordinary estimate of 14:00:10 to ordinary 14:00:00 on the same JST date reuses an existing successful warning. Correcting a probable 14:00:00 estimate to ordinary 14:00:00, recovering a suspended timer at the same displayed minute, or correcting to 14:01 creates independent warning eligibility. Compare the full date and minute, not just HH:MM. Exact same-value no-ops, actual defeat reports and automatic progression retain their existing cycle rules. All stored timestamps, scheduling, window checks and expiry calculations remain at second precision. The rule is limited to manual corrections, not a general equivalence of cycle identities by minute.

Delivery semantics: Discord and SQLite do not share a transaction. Persist pending delivery before the network call and success/message ID after it. An abrupt crash or ambiguous network result between these operations can cause a rare duplicate on retry. Do not promise exactly-once external delivery. Prefer bounded retry of still-useful alerts over silent loss; normal operation and graceful restarts must not duplicate alerts.

## 5. Architecture

Use a single long-running Python process with a supported Python version (baseline 3.12+), discord.py 2.x and SQLite. Pin resolved dependency versions after checking compatibility. Use asyncio for Gateway, scheduling and Discord interactions; use standard zoneinfo and structured logging. Use an asynchronous storage adapter or a dedicated serialized SQLite worker so DB I/O does not block the Gateway event loop. No inbound listener, web server, AI API, separate DB server, distributed queue or microservices.

Rationale: one small guild, low traffic, inexpensive maintenance, durable local state and easy deployment on existing infrastructure. These choices do not depend on the reference implementation.

Logical boundaries:
- Domain: pure state transitions, validation, time calculation, name normalization, notification eligibility.
- Application: use cases, authorization, concurrency control, transaction boundaries, ports for clock/repository/Discord delivery.
- Storage: schema, migrations, repository, audit/idempotency, delivery persistence and durable feedback cleanup records.
- Discord adapter: Japanese/English command registration and shared logical handlers, autocomplete, persistent views, ephemeral controls, Japanese presentation and permissions.
- Workers: provisional cycle advancement/catch-up, notification scheduling, dashboard reconciliation, durable feedback cleanup and health tracking.
- Runtime: settings, dependency wiring, logging, lifecycle and shutdown.

Inject a controllable clock for deterministic tests; never make core domain tests depend on real time or Discord network. Keep game-specific deployment data separate from code. Register guild commands during controlled initialization, not on every reconnect. Background workers start once, recover from reconnect and isolate exceptions; fatal failures cause nonzero exit so the container runtime can restart the application according to the configured restart policy.

## 6. Persistence and configuration

Use schema-versioned SQLite with foreign keys, WAL, busy timeout, short transactions, uniqueness constraints and checked migration failures. Use explicit transaction rollback on failure. Enable durable synchronization appropriate to the persistent data; use one active bot process per DB. Prefer SQL parameter binding. No data migration from reference is required because no live reference bot exists.

Logical schema (physical names may be refined in the plan):
- guild_settings: guild ID, game-server label, notification channel ID, optional role ID, dashboard channel/message IDs and generation.
- bosses: stable ID, guild ID, display name, normalized unique name, respawn seconds, nullable assumed-defeat-delay override in seconds, current cycle ID, last actual reported defeat instant, suspension state and targeted occurrence reference, revision, durable human-mutation marker (or equivalent evidence distinguishing automatic-only advancement from intervening human mutations), created/updated timestamps, active/deleted flag.
- cycles: stable ID, boss ID, estimated UTC instant, source (initial, reported defeat, manual estimate, assumed defeat), probable flag, snapshotted effective assumed-defeat delay, separate optional reported and assumed defeat instants, most recent assumed occurrence reference/time, optional non-appearance instant/actor and target reference, created timestamp, supersession data. Preserve the active provisional chain's latest occurrence reference even when pruning history. Preserve sufficient bounded metadata to validate section 3.4 without replaying audit history; a compact catch-up must not make an older skipped occurrence eligible.
- notification_delivery: unique cycle ID, status (pending/sent/expired/superseded), attempts, next retry, last error category, Discord message ID and sent timestamp.
- feedback_cleanup: durable identity of a recorded bot-owned qualifying success message (guild/channel/message IDs), due instant, pending/retry state and sufficient retry metadata; completion including already absent messages. Keep outstanding records across restart and panel relocation.
- action_audit: actor Discord ID for user actions or system actor for automatic advancement, operation, boss/cycle IDs, before/after relevant values, timestamp and optional interaction ID; for catch-up include first/last occurrence, effective parameters and number of advances.
- processed_interactions: unique interaction ID, outcome and timestamps; transactional with the mutation, retention bounded.
- schema_migrations: applied versions.

Use a soft delete or equivalent durable history so audit entries are not destroyed by boss removal. Do not store chat message contents. Store Discord IDs losslessly (text or sufficiently wide integers); store canonical UTC epoch seconds. Keep settings updates atomic. Maintain database migrations from a clean database and backup before incompatible migrations. Retain active cycle history and operational audit with configurable retention (initial engineering default 90 days for superseded history/audit and 7 days for processed interaction IDs; never remove current state or current-cycle deduplication records). Bound maintenance work and document retention.

Configuration is validated at startup and contains only generic defaults in source:
- Required: bot token supplied securely outside Git; allowed Discord guild ID; persistent DB path; configured game-server label supplied during installation.
- Default Japanese localization and Asia/Tokyo timezone; five-minute notice required by intent; global assumed-defeat-delay default 30 seconds; scheduler tick five seconds; dashboard refresh 60 seconds.
- Panel success-feedback lifetime is a deployment setting, default 300 seconds, valid whole seconds 10–86400 inclusive. Reject invalid values at startup; no disable setting in v1.
- Guild settings (channels, role, dashboard references) and per-boss delay overrides are managed durably through administrator commands. The global delay default is validated as a positive whole number of seconds in deployment configuration.
- Environment/site settings may control logging, storage location, health path, backup policy and retention. Never silently reset persisted guild settings on redeploy.

No credentials, real Discord IDs, infrastructure IPs, SSH data, or production database content belong in this public repository. Example configuration must use placeholders only.

## 7. Deployment, security and operations

Run on existing Hetzner infrastructure as one long-running Noroshi application container managed by Docker Compose. Package Python, the application and pinned dependencies in a reproducibly built Docker image; do not install application-specific Python packages or a separate Noroshi systemd service on the host. Include a Dockerfile, Compose definition and non-secret configuration example in the implementation. Use a dedicated non-root runtime UID/GID with no privileged mode, no host network mode, no Docker socket mount and no unnecessary Linux capabilities; enable no-new-privileges. Prefer a read-only root filesystem with explicitly writable data/temporary paths. Set bounded CPU, memory and log usage suitable for the shared host; determine concrete limits during planning and deployment after checking available resources.

Use a dedicated persistent volume or host bind mount for SQLite (including its WAL/SHM files), durable settings and required runtime state, independent of the image and container lifecycle. Keep backup storage separately accessible to the operator and outside the disposable container filesystem. Do not mount unrelated host directories. Compose project and mount paths must be isolated from other workloads. Container replacement, image upgrade and routine Compose stop/start must preserve data; never remove persistent volumes as part of normal deployment or rollback. Prevent simultaneous Noroshi instances from using the same database.

No published ports, inbound listener or new externally exposed service. Use outbound Discord HTTPS/Gateway and DNS via the normal container network; host time must be synchronized, and the application converts timestamps to JST. Use a restart policy such as unless-stopped to recover from process failure and host reboot, while respecting intentional operator stops.

Prefer Irina owning the Discord application (organizational proposal in intent, not a confirmed fact). Operator deploys with a token supplied from a protected host-side secret file or equivalent credential mechanism, mounted read-only into the container (for example via Compose secrets). Restrict access to the runtime identity and authorized operators; never bake the token into the image or build arguments, commit it, log it or echo it. Keep production configuration outside Git; do not expose secrets to unrelated containers. Token rotation must not destroy data. Use the bot and applications.commands installation scopes and only required permissions. Message Content Intent is not needed.

The container runtime restarts the application on failure according to the restart policy; avoid rapid restart loops through startup/retry backoff and observable failure diagnostics. The application handles SIGTERM gracefully, closes connections and completes or safely leaves retryable work within the configured stop grace period. Startup validates config, migrates DB, checks guild/channel/role/dashboard availability and reconciles overdue cycles before due alerts. Invalid token or unusable database fails clearly; absent optional channel/dashboard configuration is a recoverable degraded state.

Log startup, connectivity, failed interactions, migrations, delivery attempts and dashboard repair without secrets. Expose a local health status (e.g. atomic JSON file readable by operator) including last successful Gateway/worker heartbeat, DB status, oldest in-window pending warning, notification configuration and dashboard degradation. Provide a container-local healthcheck that evaluates the local health status and worker liveness without opening a port. A Docker unhealthy status is diagnostic and does not by itself restart a container; fatal unrecoverable application failures must exit so the restart policy can act. Keep transient Discord outages retryable. Integrate container status, health, resource usage and backups with the existing daily infrastructure audit; do not rely on daily audit alone for process restart. Document Compose status/log inspection and manual recovery. Use bounded container log rotation and no public health endpoint.

Back up the live SQLite database using SQLite's online backup API (not a raw copy of the active WAL database); retain daily backups for at least seven days by default, protect access and verify integrity. Test restoration to a separate path before production acceptance. Backups and operator config remain outside Git. Run backup operations through the same application image or an operator-invoked maintenance command with access only to Noroshi data and backup storage; no second continuously running application container is required. Deployment must preserve DB/settings, take a pre-upgrade backup before migrations and retain an identifiable previous image version (immutable tag or digest) for rollback. Stop the previous application instance before starting its replacement. Roll back to a compatible image or perform the documented backup restore when schema compatibility requires it; never silently roll back data. Image build, registry and deployment automation details remain for the separately authorized plan. The service must not affect other Hetzner workloads or expose their credentials.

### 7.1 Controlled commissioning of the target instance

Deploy the approved image as one Noroshi application instance using the actual authorized Discord application and target guild. A separate staging instance, test application/token or test guild is not required. Complete the pre-deployment checks described in section 8 and obtain deployment authorization before starting the target instance.

During controlled commissioning, perform the required live Discord smoke test and target-host operational verification on the deployed instance before unrestricted routine use and handover. Coordinate authorized test actions that send alerts or modify guild configuration. Use clearly identified temporary data as necessary and remove it through supported procedures without deleting genuine user data or audit history.

Preserve the backup, restore, upgrade and rollback requirements, including A36. Where isolated operational evidence is needed, use temporary data and bounded sequential maintenance/test procedures instead of a second continuously running staging service. Do not share an active database between instances, perform destructive drills on live player data, or claim that a first installation demonstrates an upgrade. Test restoration to a separate path before production acceptance as required above.

After successful commissioning, retain the same deployed instance, application, guild and persistent data as production; a second deployment merely to change its designation is unnecessary. If a readiness-blocking defect is found, stop or restrict affected operation, preserve data and evidence and return to the applicable correction or amendment cycle with human direction. Record actual verification evidence and outstanding blockers. Irina's user acceptance remains a separate decision.

## 8. Acceptance and verification

Tests use a fake clock and Discord test adapter for deterministic scenarios. Cover domain, storage transactions/migrations, application interactions, worker failure recovery, Japanese presentation and deployment. Before deployment, complete candidate identity and applicable automated evidence checks, independent code review, outstanding dependency/image/security review and acceptance traceability. Explicitly identify live and operational checks pending commissioning; do not record them as passed. Perform live Discord and remaining target-host operational verification during controlled commissioning under section 7.1, before unrestricted use and handover. Retain all acceptance requirements below. The following acceptance cases trace back to the intent and agreed decisions.

| ID | Acceptance case | Expected result |
|---|---|---|
| A01 | Install and configure authorized guild | Bot usable without a player's computer; Japanese help available. |
| A02 | Admin adds valid boss with JST timestamp and fractional hours | Stored UTC/seconds, exact JST display, durable first cycle. |
| A03 | Invalid time, zero/negative/non-finite interval or normalized duplicate | Clear Japanese error, no mutation. |
| A04 | Partial Japanese name or more than 25 bosses | Correct stable selection, pagination/refinement; no guessing. |
| A05 | List includes overdue and future bosses | Correct future nearest; overdue independent; no negative countdown. |
| A06 | Player records defeat now | K + R, new cycle and visible confirmation. |
| A07 | Player records past defeat | Calculation uses entered JST instant, not current time. |
| A08 | Expected instant reached without a reported outcome | Waiting/uncertain state until the effective assumed-defeat deadline; never claim an observed spawn or actual defeat. |
| A09 | Explicit non-appearance, before or after provisional advancement | Targeted occurrence recorded; NOT_APPEARED persists, provisional schedule invalidated, no automatic progression or pending alert until manual recovery. |
| A10 | Manual recovery after missed defeat/non-appearance | New estimate and independent notification cycle. |
| A11 | Consecutive unreported defeats | Continue probable cycles; do not silently clear the flag. Suspended bosses stay suspended and other bosses are unaffected. |
| A12 | Admin edits interval or name | Name/interval updated; existing estimate not silently shifted. |
| A13 | Player attempts boss definition/configuration mutation | Denied; admin permitted, including component checks. |
| A14 | Confirmation cancel/expiry/invalidated revision | No mutation; clear recovery message; automatic-only same-occurrence exception covered by A37. |
| A15 | Duplicate delivery of Discord interaction / concurrent reports | One committed interaction; stale human mutation rejected; no silent double reset. |
| A16 | Healthy five-minute alert | Japanese message with exact estimate; attempt within 15 seconds. |
| A17 | Optional role off/on/invalid | No mention / only configured role / degraded unmentioned alert. |
| A18 | Restart before, during and after warning window | Reconcile current cycle, recover eligible unsent alert, never repeat sent alerts or replay expired alerts. |
| A19 | Transient failure, permanent permission error and simultaneous bosses | Retry within window; worker remains alive; other eligible bosses continue. |
| A20 | Correction or deletion during delivery | Pending obsolete warning cancelled; in-flight exception documented; current state authoritative. |
| A21 | Dashboard setup, refresh, large lists, personal actions | Pinned summary, state changes reflected, no shared-selection interference or platform limit errors; temporary success feedback follows A41–A43. |
| A22 | Dashboard deleted, restart or relocation | Recover a single active panel, old controls rejected, timers unaffected; recorded feedback cleanup survives restart and relocation (A42). |
| A23 | DM, other guild, injected mentions or malicious text | No unauthorized access, no unintended mentions, parameterized DB operations. |
| A24 | Graceful restart, container replacement, migrations, backup and restore | External data/settings survive; integrity and restore demonstrated. |
| A25 | Application crash, host restart and Discord reconnect | Container restart policy recovers the application unless intentionally stopped; workers resume once; health reports failure/recovery. |
| A26 | User acceptance | Irina can install/use Japanese bot, manage and recover timers with group, understand probable estimates, no daily developer involvement. |
| A27 | Default assumption at T + 30 seconds; worker runs late | No advance before deadline; at/after deadline exactly T + 30 + R, probable, assumed time separate from actual events. |
| A28 | Admin sets, changes and clears per-boss delay; invalid value or player attempts modification | Valid override persists and applies to newly created cycles; existing deadline is stable; clearing inherits global default; unauthorized/invalid changes rejected. |
| A29 | Downtime spanning several cycles, including deadline equality and a waiting-period restart | Bounded deterministic catch-up matches repeated T + D + R, uses snapshotted first delay, retains probable flag, no stale alerts or fabricated actual defeats; suspended boss unchanged. |
| A30 | Late actual defeat reported after provisional advancement, default now or manual JST time | Normal report replaces probable estimate with K + R, no early warning solely because provisional next T is future; other confirmation checks remain. |
| A31 | Explicit manual correction, including equal probable estimate | Clears probable and suspension attributes; past correction catches up normally; no fabricated actual event. |
| A32 | Every UI surface and notification for a probable cycle | Explicit 推定（討伐未確認） label, Japanese help explains it; no suggestion that an ordinary estimate guarantees spawn. |
| A33 | Automatic progression races user report, correction or non-appearance; restart at same timestamp | Atomic revision-checked transitions, no duplicate advancement, no lost committed report; late report recoverable. |
| A34 | Long downtime with very short cycle interval | Checked bounded arithmetic and compact history, no per-missed-cycle row/message explosion; latest assumed occurrence still reportable. |
| A35 | Inspect built image and running Compose deployment | One non-root application container; no published ports, privileged mode, host network, Docker socket or baked-in secrets; restricted mounts, resource/log bounds, read-only secret injection and local healthcheck. |
| A36 | Upgrade and roll back using identifiable images | Previous instance stops before replacement; persisted DB/settings survive; pre-migration backup and compatible rollback or explicit restore demonstrated; unrelated host workloads remain unaffected. |
| A37 | Pending player selection, time modal or confirmation spans automatic advancement of its bound occurrence | Action remains eligible while that occurrence is current or the latest automatically advanced occurrence; atomic current-revision write, original target/time preserved, newly applicable conditions require confirmation; unchanged expiry, authorization and idempotency. Cover defeat, correction and non-appearance with applicable preconditions. |
| A38 | Pending action after intervening human mutation, deletion, further advancement, or catch-up beyond its bound occurrence | Reject with current state and retry guidance; no silent retarget, lost report or duplicate mutation. Cover same-player/admin changes, compact catch-up and concurrent races. |
| A39 | Full and short JST inputs for defeat, correction and registration, including midnight and exact-minute boundaries | Correct past/nonfuture defeat or strictly future short appearance; full form permits past estimates; invalid inputs rejected; date frozen at receipt across midnight/confirmation, displayed in full and used in calculation. |
| A40 | Manually entered defeat in same minute as expected appearance or latest assumed occurrence; same minute as last actual defeat; now-report at second boundaries | Manual comparisons use calendar minutes only for confirmation decisions; equal appearance minute not early, equal last-defeat minute requires confirmation; now comparisons and scheduling retain seconds. |
| A41 | Public successful player action in panel channel and another channel, with separate or shared notification channel | Only recorded bot-owned qualifying feedback in the panel channel is deleted at or after configured lifetime; default 300 seconds, valid 10–86400; other feedback, alerts, administrator notices, primary panel, pins and unrelated messages retained; audit and timer unchanged. |
| A42 | Pending feedback deletion across restart, transient Discord failure, already absent message and relocation | Durable due time and original message identity preserved, bounded retry, already absent completes; no early deletion, wrong-message deletion or interruption of timers/alerts/dashboard. |
| A43 | Configure feedback lifetime at boundaries or with invalid values; inspect bot permissions | Valid whole seconds accepted, invalid values rejected at startup; no disable setting, no broad deletion permission required; no purge or deletion of unrecorded messages. |
| A44 | Register commands with Japanese and English client locales; inspect names, parameters, descriptions and help | All 24 names available simultaneously in either locale, corresponding input names and semantics; Japanese help lists both; all feedback, errors and UI remain Japanese. |
| A45 | Exercise both aliases of every operation, with valid/invalid input and player/admin/foreign guild or DM contexts as applicable | Equivalent authorization, validation, autocomplete, confirmation, idempotency, persistent changes and feedback; no duplicate mutation or permission bypass; unchanged Japanese routes and component contracts. |
| A46 | Manual correction creating a replacement cycle, with hidden-second changes in the same displayed JST date/minute, changed date or minute, probable-to-ordinary change at the same instant, suspended-to-active recovery; with and without a recorded successful prior warning; window boundaries and restart | Reuse a recorded successful warning only for a non-material correction; material changes or absence of recorded success retain independent eligibility under the ordinary window and deduplication rules. Never inherit pending/failed/expired attempts as success or send outside the window. Preserve exact-second scheduling, old delivery history, new cycle identity, no-op behavior and the documented in-flight exception. |

Independent review must verify traceability to intent, correctness of time/state transitions, role enforcement, security, retry/idempotency, recovery after outages and Japanese UX. Report findings with severity and evidence; fix blocking defects before release. Do not claim user acceptance before Irina actually confirms the working product. Review the equivalence of both command paths and the identity, persistence, retry and permission boundaries of feedback cleanup. Verify materiality and durable warning reuse after manual correction, including A46.

## 9. Remaining inputs and change control

No known requirement blocks planning. Deployment requires actual Discord application/token, authorized guild ID, game-server label, target channels, initial boss data, optional role choice and authorized access to the target guild for commissioning. Naming remains provisional until Irina's feedback. Hosting credentials, production paths and existing service configuration must be checked during implementation/deployment; this specification is not a claim that the infrastructure has already been configured.

This specification describes the current agreed product and technical design, including all applicable requirements from the product intent. Plan and implementation remain separate stages requiring authorization. If later feedback changes product needs, amend intent when appropriate and propagate to spec and plan. Keep known rationales alongside significant decisions. Do not treat implementation constraints as product intent without justification. Build and deployment follow an approved plan; this document does not itself authorize code or infrastructure changes.
