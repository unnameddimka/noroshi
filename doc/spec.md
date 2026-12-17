# Noroshi (ノロシ) — Product and Technical Specification

**Status:** Specification for review; implementation not yet authorized.  
**Date:** 2026-12-17  
**Product:** Noroshi (working name, pending Irina's feedback).  
**Game:** Lineage2M (リネージュ2M).  
**Authority:** [Approved product intent](intent.md), supplemented by the specification discussion on 2026-12-17.

## 1. Purpose, authority and scope

Noroshi is a Japanese-language Discord assistant that helps a Lineage2M player group gather for boss fights without maintaining timers or reminders manually. Players must be able to recover from missed or unsuccessful spawns without developer intervention.

The approved intent is the source of product requirements. The Chappie-generated Python bot supplied by Irina is a functional example, not an implementation baseline. Its commands, schema, permission model, scheduling algorithm and code are not authoritative. Noroshi is a new implementation. Reuse an idea only when it independently serves the intent.

The initial deployment serves one configured Discord guild and one configured game-server label (initially サイハ2). No game API, game scraping, automated game actions, probability calculations, speculative respawn cycles, AI runtime, external web dashboard or multi-tenant operation is required. Do not hard-code deployment-specific values, boss data, channel IDs, roles or the game-server name.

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

The remaining detailed contracts are engineering decisions derived from these requirements. They are subject to review and are not represented as explicit statements from Irina. Unknown motivations are not invented.

## 2. Domain model and time

A boss has a stable ID, display name, positive respawn interval and current tracking cycle. A cycle has a unique ID, boss ID, estimated appearance instant, source of estimate, creation time and optional explicit non-appearance report. A confirmed defeat is a user-reported event, not an automatic observation.

For a reported defeat at instant K and the boss's current respawn interval R:

```
next_expected_appearance = K + R
```

All instants are stored and calculated in UTC at second precision. All user-entered and displayed dates and times are JST (Asia/Tokyo), with explicit JST labels, independent of server and Discord client time zones. Accept manual timestamps in YYYY-MM-DD HH:MM; for a defeat reported as now use the interaction-received UTC instant, not the later confirmation time. Display YYYY/MM/DD HH:MM JST. Keep seconds internally. Accept positive decimal respawn hours that resolve to whole seconds; reject invalid, non-finite, zero, negative and out-of-range values. Future defeat times are invalid; manual estimated appearance times may be in the past.

### 2.1 States and transitions

| State | Japanese UI | Meaning |
|---|---|---|
| EXPECTED | 出現予定 | Current time is before estimated appearance; no explicit non-appearance report. |
| POSSIBLY_APPEARED | 出現の可能性あり・要確認 | Estimated time has arrived or passed; actual outcome is unknown. |
| NOT_APPEARED | 未出現（報告済み） | A player explicitly reports that the boss did not appear in the current cycle. |

EXPECTED and POSSIBLY_APPEARED are derived from the current clock and estimate; NOT_APPEARED is an explicit persisted fact about that cycle. No automatic transition ever records a defeat or creates a new estimate. The bot does not claim that a boss actually spawned merely because the estimate elapsed.

- Add: create first cycle with administrator-supplied estimate; derive state from time.
- Time reaches estimate: EXPECTED becomes POSSIBLY_APPEARED.
- Report non-appearance: allowed after the estimated instant, with confirmation; persist report on current cycle and stop any pending notification. It does not create another cycle.
- Report defeat now or at a known past time: create a new cycle using K + R; supersede the previous cycle and clear its non-appearance state for the new cycle.
- Correct next estimate: create a new cycle with supplied estimate, no invented defeat time; supersede previous cycle.
- If the user confirms an explicit reset at an identical estimate, make a new cycle only when recovering an explicitly reported non-appearance; otherwise a same-value correction is a no-op. Retries of the same interaction never create an extra cycle.
- Edit name: preserve the cycle. Edit interval: applies to future calculations, not existing estimates; explain this and offer manual correction.
- Remove boss: stop tracking, invalidate pending interactions and cancel pending delivery. Preserve audit history.
- If no reliable new time is known, retain the unresolved state indefinitely. It must not impede other bosses.

A new cycle is allowed to be immediately overdue, e.g. a past defeat plus a short interval. Never add R repeatedly to catch up.

## 3. Discord experience

Use Japanese for all player-facing commands, options, feedback, labels, errors, help, dashboards and notifications. Operator-facing logs and technical documentation may be English. Use neutral, concise Japanese; the product name is ノロシ / Noroshi. Notification copy must communicate uncertainty (出現予定) rather than promise a spawn.

### 3.1 Commands

The following command names and parameters are implementation contracts for v1. Japanese descriptions and parameter names must be registered with Discord; the labels below are the intended user-visible names.

| Command | Inputs | Access | Behavior |
|---|---|---|---|
| /次のボス | none | Player | Earliest future EXPECTED boss, JST estimate and remaining time. If none, explain and point to unresolved bosses. |
| /一覧 | optional page | Player | List all active bosses, estimates, intervals and states; future first and unresolved separately. Paginate. |
| /討伐 | ボス, optional 討伐時刻 | Player | Record defeat now or at entered JST time; show new estimate. |
| /時刻修正 | ボス, 出現予定 | Player | Set a new expected appearance without fabricating a defeat. |
| /未出現 | ボス | Player | Confirm and record non-appearance for the elapsed cycle. |
| /登録 | 名前, リスポーン時間, 出現予定 | Admin | Add boss and first estimate. |
| /編集 | ボス, optional 名前 and リスポーン時間 | Admin | Change boss definition; explain interval effect. |
| /削除 | ボス | Admin | Confirm and remove boss from active tracking. |
| /通知先 | チャンネル | Admin | Set the notification channel after permission validation. |
| /通知ロール | optional ロール | Admin | Set optional mention role; omission clears it. |
| /パネル | チャンネル | Admin | Create or relocate the managed dashboard and pin its primary message. |
| /ヘルプ | none | Player | Explain commands, dashboard, estimates and recovery. |

Use slash commands over the Discord Gateway, not prefix commands. No Message Content Intent is necessary.

Boss selection uses stable IDs. Autocomplete ranks exact normalized matches first, then prefix and substring matches; normalize via Unicode NFKC and casefold for matching and uniqueness, preserve original display spelling. Limit boss names to 80 Unicode code points; reject empty, control-character and normalized duplicate names. Autocomplete returns at most 25 choices; users refine search if more exist. On ambiguous input, require explicit selection rather than guess. Handle deleted IDs and stale selections gracefully. Display name and stable ID are separate; do not identify a boss by its current row number.

### 3.2 Pinned dashboard

A designated Discord text channel contains a bot-owned, pinned primary status message. It shows the configured game server label, last update in JST, nearest future boss and remaining time, current estimates, and unresolved statuses. Use a selector to choose a boss, and buttons to initiate defeat registration, time correction, or non-appearance reporting. Allow users to open the full list and help from the panel. Actions must remain available via slash commands if panel permissions or messages fail.

Shared panel state must not be changed by one player's personal selection. Selection opens a user-specific ephemeral interaction with that boss's current state and actions. Confirmation and manual-time modal input are scoped to that user, guild, boss and expected record revision. Refresh stale data before allowing changes. A persistent dashboard view must be re-registered at startup; its custom IDs must be stable and versioned.

Refresh after a successful change (coalesced), at state transitions and periodically (default 60 seconds). Do not edit messages when rendered content is unchanged. Show remaining time with minute-level precision; under one minute use 1分未満, never display negative remaining time. Render a bounded summary in the pinned message; for a large boss list, show omitted count and provide paginated /一覧 and searchable selection. Use pagination/refined search for dashboard selections beyond Discord's 25-option limit. Ensure controls, embeds and text fit Discord platform limits; never silently truncate a boss into an ambiguous selection.

Persist the primary channel/message IDs. On startup fetch and reconcile the existing message rather than post duplicates; if deleted, recreate and pin it. If pin or edit permission is missing, log a degraded dashboard, notify the administrator when possible and continue timers. Relocation creates a replacement before retiring the old message; disable old controls best effort and reject them server-side via dashboard generation. The bot never deletes unrelated messages or pins.

### 3.3 Roles and permissions

Only the configured guild is supported; reject DMs and all interactions from other guilds, including autocomplete and components. Players are members with access to the relevant Discord commands/channel. Administrators are members with Discord Manage Guild permission (including Administrator). Recheck authorization server-side at execution, including modal submissions and confirmations; Discord command visibility is not the security boundary.

Players can view all active bosses and register defeats, correct time and report non-appearance. Only admins can manage boss definitions and notification/dashboard settings. No extra identity system or game credentials.

Bot permissions follow least privilege: View Channel, Send Messages, Embed Links and Read Message History for managed channels, plus the Discord permission needed to pin messages in the dashboard channel. If a configured role is not mentionable by the bot, warn and permit unmentioned alerts. Do not require Administrator or grant broad permissions just to mention a role. Validate channels and roles belong to the configured guild.

### 3.4 Safe changes and feedback

Every mutation uses an expected record revision in a transaction. If a concurrent action changes the record, reject the stale operation and display the latest state. Never overwrite another player's action silently. Confirmation is mandatory for deletion, non-appearance, manual correction of an existing estimate and a defeat reported before the current expected appearance or not later than the last known defeat. Show old and proposed values, explain why confirmation is needed, and allow cancel. A legitimate early or backdated defeat remains possible after confirmation.

Bind confirmation to user, guild, boss, revision and proposed payload; expire after 120 seconds; consume once. Duplicate Discord interaction IDs are idempotent and do not alter the timer again. For a second independently initiated defeat while a future cycle is active, require the early-defeat confirmation. Never infer that all close defeat reports are invalid; players may correct legitimate events.

Use ephemeral responses for validation errors, confirmation, help and individual selection; successful timer changes should be visible to the group through the dashboard and concise Japanese action feedback in the interaction channel. Disable arbitrary user/role/everyone mentions in all ordinary output; sanitize names for Markdown and display. For long operations defer within Discord's interaction deadline and return a final success only after durable commit. A failed public response does not roll back a committed timer; the dashboard reconciles from the database.

## 4. Notifications

For an EXPECTED cycle with appearance instant T, the warning becomes due at T - 300 seconds and expires at T. Only the current cycle is eligible. A correction that puts T inside the window is eligible immediately. A restart during the window must attempt a warning if not already delivered. If the warning is late but still before T, use actual remaining time rather than claim five minutes. After T, never send a misleading five-minute alert or synthesize another cycle.

Example:

> 🔔 ボス出現予定のお知らせ  
> ボス：タラキン  
> 出現予定：2026/12/23 20:00 JST  
> サーバー：サイハ2  
> 残り：約5分

Send to the configured notification channel. Include the boss name, exact estimate with JST, and game server label. Include an explicit optional role mention only if enabled and valid. Restrict allowed_mentions to that specific role; never permit @everyone, @here, unrelated roles or user mentions. Discord user settings ultimately determine whether a user receives a push alert.

- Use a resilient background worker with a default five-second tick; under healthy conditions initiate delivery within 15 seconds of the window opening. Actual network delivery time is not guaranteed.
- Record delivery state durably by cycle ID. Never resend a recorded successful warning after normal restart. A materially revised cycle has its own notification.
- Independently process due cycles; bound concurrency and respect Discord rate limits. Retry transient errors with backoff only while the cycle is current and the window open. Mark expired or superseded attempts accordingly.
- Validate current cycle, configured channel and expiry immediately before sending. Coordinate per-boss dispatch and mutations; an already in-flight network operation may still finish after a correction. The dashboard and correction feedback are authoritative.
- Missing channel, deleted role, missing permissions or unavailable Discord must not stop the worker. Log diagnostics without repetitive spam; allow a message without role if the role is invalid. If no notification channel is configured, keep tracking and dashboard functioning; a later valid configuration can recover outstanding in-window alerts.
- After a full-window outage do not replay stale alerts. Record the expired/missed outcome for diagnosis and allow players to recover the timer manually.

Delivery semantics: Discord and SQLite do not share a transaction. Persist pending delivery before the network call and success/message ID after it. An abrupt crash or ambiguous network result between these operations can cause a rare duplicate on retry. Do not promise exactly-once external delivery. Prefer bounded retry of still-useful alerts over silent loss; normal operation and graceful restarts must not duplicate alerts.

## 5. Architecture

Use a single long-running Python process with a supported Python version (baseline 3.12+), discord.py 2.x and SQLite. Pin resolved dependency versions after checking compatibility. Use asyncio for Gateway, scheduling and Discord interactions; use standard zoneinfo and structured logging. Use an asynchronous storage adapter or a dedicated serialized SQLite worker so DB I/O does not block the Gateway event loop. No inbound listener, web server, AI API, separate DB server, distributed queue or microservices.

Rationale: one small guild, low traffic, inexpensive maintenance, durable local state and easy deployment on existing infrastructure. These choices do not depend on the reference implementation.

Logical boundaries:
- Domain: pure state transitions, validation, time calculation, name normalization, notification eligibility.
- Application: use cases, authorization, concurrency control, transaction boundaries, ports for clock/repository/Discord delivery.
- Storage: schema, migrations, repository, audit/idempotency and delivery persistence.
- Discord adapter: localized commands, autocomplete, persistent views, ephemeral controls, presentation and permissions.
- Workers: notification scheduling, dashboard reconciliation, health tracking.
- Runtime: settings, dependency wiring, logging, lifecycle and shutdown.

Inject a controllable clock for deterministic tests; never make core domain tests depend on real time or Discord network. Keep game-specific deployment data separate from code. Register guild commands during controlled initialization, not on every reconnect. Background workers start once, recover from reconnect and isolate exceptions; fatal failures cause nonzero exit so the service manager can restart.

## 6. Persistence and configuration

Use schema-versioned SQLite with foreign keys, WAL, busy timeout, short transactions, uniqueness constraints and checked migration failures. Use explicit transaction rollback on failure. Enable durable synchronization appropriate to the persistent data; use one active bot process per DB. Prefer SQL parameter binding. No data migration from reference is required because no live reference bot exists.

Logical schema (physical names may be refined in the plan):
- guild_settings: guild ID, game-server label, notification channel ID, optional role ID, dashboard channel/message IDs and generation.
- bosses: stable ID, guild ID, display name, normalized unique name, respawn seconds, current cycle ID, revision, created/updated timestamps, active/deleted flag.
- cycles: stable ID, boss ID, estimated UTC instant, source (initial, defeat, manual estimate), optional reported defeat instant, optional non-appearance instant/actor, created timestamp, supersession data.
- notification_delivery: unique cycle ID, status (pending/sent/expired/superseded), attempts, next retry, last error category, Discord message ID and sent timestamp.
- action_audit: actor Discord ID, operation, boss/cycle IDs, before/after relevant values, timestamp and interaction ID.
- processed_interactions: unique interaction ID, outcome and timestamps; transactional with the mutation, retention bounded.
- schema_migrations: applied versions.

Use a soft delete or equivalent durable history so audit entries are not destroyed by boss removal. Do not store chat message contents. Store Discord IDs losslessly (text or sufficiently wide integers); store canonical UTC epoch seconds. Keep settings updates atomic. Maintain database migrations from a clean database and backup before incompatible migrations. Retain active cycle history and operational audit with configurable retention (initial engineering default 90 days for superseded history/audit and 7 days for processed interaction IDs; never remove current state or current-cycle deduplication records). Bound maintenance work and document retention.

Configuration is validated at startup and contains only generic defaults in source:
- Required: bot token supplied securely outside Git; allowed Discord guild ID; persistent DB path; configured game-server label supplied during installation.
- Default Japanese localization and Asia/Tokyo timezone; five-minute notice required by intent; scheduler tick five seconds; dashboard refresh 60 seconds.
- Guild settings (channels, role, dashboard references) are managed durably through administrator commands.
- Environment/site settings may control logging, storage location, health path, backup policy and retention. Never silently reset persisted guild settings on redeploy.

No credentials, real Discord IDs, infrastructure IPs, SSH data, or production database content belong in this public repository. Example configuration must use placeholders only.

## 7. Deployment, security and operations

Run on existing Hetzner infrastructure as a dedicated unprivileged service account using systemd, a private virtual environment and a persistent writable data directory outside the release directory. No inbound port or new externally exposed service. Use outbound Discord HTTPS/Gateway and normal DNS/time synchronization. Host time should be synchronized; JST conversion is performed by the application.

Prefer Irina owning the Discord application (organizational proposal in intent, not a confirmed fact). Operator deploys with a token supplied through a secure local secret file/credential mechanism; restrict access to the service account and authorized operator; never commit, log or echo the token. Token rotation must not destroy data. Use the bot and applications.commands installation scopes and only required permissions. Message Content Intent is not needed.

Service restarts on failure with rate limiting; handles termination gracefully, closes connections and completes or safely leaves retryable work. Startup validates config, migrates DB, checks guild/channel/role/dashboard availability and reconciles due alerts. Invalid token or unusable database fails clearly; absent optional channel/dashboard configuration is a recoverable degraded state.

Log startup, connectivity, failed interactions, migrations, delivery attempts and dashboard repair without secrets. Expose a local health status (e.g. atomic JSON file readable by operator) including last successful Gateway/worker heartbeat, DB status, oldest in-window pending warning, notification configuration and dashboard degradation. Integrate with existing daily infrastructure audit; do not rely on daily audit alone for process restart. Document how to inspect service health and recover manually. Use bounded log rotation and no public health endpoint.

Back up the live SQLite database using SQLite's online backup API (not a raw copy of the active WAL database); retain daily backups for at least seven days by default, protect access and verify integrity. Test restoration to a separate path before production acceptance. Backups and operator config remain outside Git. Deployment must preserve DB/settings, take a pre-upgrade backup before migrations and support rollback to a compatible release or documented restore. The service must not affect other Hetzner workloads or expose their credentials.

## 8. Acceptance and verification

Tests use a fake clock and Discord test adapter for deterministic scenarios; perform a live smoke test in an authorized test guild before production. Cover domain, storage transactions/migrations, application interactions, worker failure recovery, Japanese presentation and deployment. The following acceptance cases trace back to the intent and agreed decisions.

| ID | Acceptance case | Expected result |
|---|---|---|
| A01 | Install and configure authorized guild | Bot usable without a player's computer; Japanese help available. |
| A02 | Admin adds valid boss with JST timestamp and fractional hours | Stored UTC/seconds, exact JST display, durable first cycle. |
| A03 | Invalid time, zero/negative/non-finite interval or normalized duplicate | Clear Japanese error, no mutation. |
| A04 | Partial Japanese name or more than 25 bosses | Correct stable selection, pagination/refinement; no guessing. |
| A05 | List includes overdue and future bosses | Correct future nearest; overdue independent; no negative countdown. |
| A06 | Player records defeat now | K + R, new cycle and visible confirmation. |
| A07 | Player records past defeat | Calculation uses entered JST instant, not current time. |
| A08 | No spawn at expected time | Uncertain state, no fabricated defeat or recurrence. |
| A09 | Explicit non-appearance | Persisted NOT_APPEARED, no new estimate. |
| A10 | Manual recovery after missed defeat/non-appearance | New estimate and independent notification cycle. |
| A11 | No known timing information | Unresolved state retained, other bosses unaffected. |
| A12 | Admin edits interval or name | Name/interval updated; existing estimate not silently shifted. |
| A13 | Player attempts boss definition/configuration mutation | Denied; admin permitted, including component checks. |
| A14 | Confirmation cancel/expiry/stale revision | No mutation; clear recovery message. |
| A15 | Duplicate delivery of Discord interaction / concurrent reports | One committed interaction; stale write rejected; no silent double reset. |
| A16 | Healthy five-minute alert | Japanese message with exact estimate; attempt within 15 seconds. |
| A17 | Optional role off/on/invalid | No mention / only configured role / degraded unmentioned alert. |
| A18 | Restart before, during and after warning window | Persisted state; timely unsent alert recovered, sent not repeated, expired not replayed. |
| A19 | Transient failure, permanent permission error and simultaneous bosses | Retry within window; worker remains alive; other eligible bosses continue. |
| A20 | Correction or deletion during delivery | Pending obsolete warning cancelled; in-flight exception documented; current state authoritative. |
| A21 | Dashboard setup, refresh, large lists, personal actions | Pinned summary, state changes reflected, no shared-selection interference or platform limit errors. |
| A22 | Dashboard deleted, restart or relocation | Recover a single active panel, old controls rejected, timers unaffected. |
| A23 | DM, other guild, injected mentions or malicious text | No unauthorized access, no unintended mentions, parameterized DB operations. |
| A24 | Graceful restart, migrations, backup and restore | Data/settings survive; integrity and restore demonstrated. |
| A25 | Service crash and Discord reconnect | Controlled restart/reconnect; workers resume once; health reports failure/recovery. |
| A26 | User acceptance | Irina can install/use Japanese bot, manage and recover timers with group, no daily developer involvement. |

Independent review must verify traceability to intent, correctness of time/state transitions, role enforcement, security, retry/idempotency, recovery after outages and Japanese UX. Report findings with severity and evidence; fix blocking defects before release. Do not claim user acceptance before Irina actually confirms the working product.

## 9. Remaining inputs and change control

No known requirement blocks planning. Deployment requires actual Discord application/token, authorized guild ID, game-server label, target channels, initial boss data, optional role choice and access to a test guild. Naming remains provisional until Irina's feedback. Hosting credentials, production paths and existing service configuration must be checked during implementation/deployment; this specification is not a claim that the infrastructure has already been configured.

The five discussion decisions and working name are recorded here, without rewriting the approved intent. If later feedback changes product needs, amend intent when appropriate and propagate to spec and plan. Keep known rationales alongside significant decisions. Do not treat implementation constraints as product intent without justification. Build and deployment follow an approved plan; this document does not itself authorize code or infrastructure changes.
