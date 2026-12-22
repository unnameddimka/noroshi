# Noroshi operations guide

This guide is for the operator who installs and maintains Noroshi, and for developers who run its checks. Players and Discord administrators find their instructions in the bot itself with `/ヘルプ` or `/help`. Product behavior is defined in the [specification](spec.md).

All paths, identifiers and digests below are placeholders. Keep the real ones, and above all the bot token, outside this public repository.

## 1. What runs

- One container with one process. It opens no ports and only makes outgoing connections to Discord (HTTPS and Gateway) and DNS.
- It runs as UID/GID 10001 with a read-only root file system, no Linux capabilities, and limits for memory, CPU, processes and logs (see `compose.yaml`).
- The host needs Docker with Compose and a synchronized clock. No Python or systemd service is installed on the host.

| Location in the container | Content | Storage |
|---|---|---|
| `/data` | SQLite database `noroshi.sqlite3` with its WAL files, lock file; `announcement.json`, which remembers the announced update | Named volume `noroshi_data` |
| `/backups` | Verified backups | Host directory of your choice |
| `/run/secrets/noroshi_token` | Bot token, read-only | Protected host file |
| `/tmp/health.json` | Health report | Temporary memory |

## 2. Prepare Discord

1. In the Discord Developer Portal, create an application with a bot. One is enough: there is no separate test instance (see Commissioning in section 3). Never run two instances with the same token.
2. Leave all privileged intents off. The only exception is Message Content for the optional direct search (below). Turn off "Public Bot" if only the owner should be able to invite it.
3. Invite the bot with the scopes `bot` and `applications.commands` and these permissions: View Channels, Send Messages, Embed Links, Read Message History, Pin Messages. Administrator is not needed.
4. Make sure that the bot has these permissions in the notification channel and the panel channel as well. Pin Messages is needed only in the panel channel. Separate channels are recommended, so that alerts do not push the panel out of sight; using one channel for both also works.
5. For role mentions, enable "Allow anyone to @mention this role" on the notification role. Without it, alerts are sent without a mention.
6. Copy the server ID (developer mode, right-click the server).

**Optional: direct search.** Members can then type a boss name in the panel channel instead of using the selector (specification §3.5). It is off by default; enable it only when authorized and in this order:

1. In the Developer Portal, under Bot, enable the privileged **Message Content Intent**.
2. In the panel channel only, allow the bot **Manage Messages** with a channel permission override. Never grant it for the whole server. Without it, search stays off and the setup check reports `direct search lacks permissions: manage_messages`.
3. Set `NOROSHI_DIRECT_SEARCH=true` (section 4) and run `docker compose up --detach`.

The bot then receives new messages from every channel it can see, but looks only at short plain messages of members in the current panel channel. It never stores or logs their text. It deletes a member's name message only after that member opened the boss from its reply. To turn search off, set `NOROSHI_DIRECT_SEARCH=false` and restart, then disable the intent and remove the override. If Discord refuses the intent, the bot logs this once, turns search off and keeps running without it until the setting is corrected.

## 3. Install

Choose an image digest that has passed review. The CI run of each commit on `main` lists the digest in its summary; the image is also tagged `sha-<full commit SHA>`. Publication is not an approval for production.

```bash
# In a new directory that belongs only to Noroshi, with compose.yaml and .env.example copied there
cp .env.example .env            # then replace every placeholder
sudo install -d -o 10001 -g 10001 -m 0700 /path/to/noroshi-backups
sudo install -o 10001 -g 10001 -m 0400 /dev/null /path/to/noroshi-token
sudo nano /path/to/noroshi-token    # paste the token, nothing else

docker compose config --quiet   # reports missing settings without printing anything
docker compose pull
docker compose run --rm noroshi check-config
docker compose up --detach
docker compose ps               # healthy after about a minute
```

Then a Discord administrator (permission "Manage Server") configures the bot in Discord:

1. `/通知先` or `/channel` — channel for the five-minute alerts.
2. `/通知ロール` or `/role` — optional role to mention.
3. `/パネル` or `/panel` — channel for the pinned panel.
4. `/登録` or `/add` — one boss at a time.

These settings are stored in the database and survive restarts and updates.

### Commissioning

The installed bot is checked on the real Discord server before the group starts to rely on it. Afterwards the same installation simply stays in use; nothing is installed again. The [specification](spec.md) (section 7.1) and the [plan](plan.md) (P08) define what has to be checked.

1. Before the installation, rehearse an update and a rollback (section 7).
2. Agree on a time with the administrators of the server: the checks post alerts and may mention a role.
3. Start with channels that only the people involved can see, and set the notification role only for the check of mentions.
4. Give temporary bosses names that nobody can mistake, such as `テスト1`. For quick checks use a short respawn time, for example `0.1` hours (6 minutes). Alerts are posted up to five minutes before an appearance.
5. Create a backup, check it, and practice a restore (section 6).
6. Finish by removing the temporary bosses with `/削除` or `/remove`, and only those. Then set the final role and channels. The old panel message remains with a note that the panel has moved; it and the test alerts can be deleted by hand. The history of the checks stays in the database until its retention ends. Never edit or delete data in the database itself.

If a check fails in a way that rules out normal use, run `docker compose stop`. All data and logs are kept, and the bot stays off until `docker compose up --detach`. Save the output of `docker compose logs noroshi` before the container is replaced.

### Commands

Every command has a Japanese and an English name. Both are always available, whatever the language of the Discord client, and do exactly the same; the bot always answers in Japanese. Parameters in brackets are optional.

| Japanese | English | Who |
|---|---|---|
| `/次のボス` | `/next` | Everyone |
| `/一覧` [`ページ`] | `/list` [`page`] | Everyone |
| `/討伐` `ボス` [`討伐時刻`] | `/defeat` `boss` [`defeat_time`] | Everyone |
| `/時刻修正` `ボス` `出現予定` | `/correct` `boss` `appearance_time` | Everyone |
| `/未出現` `ボス` | `/missed` `boss` | Everyone |
| `/登録` `名前` `リスポーン時間` `出現予定` [`討伐待機秒数`] [`初回出現時間`] [`リセット対象`] [`通常出現確率`] | `/add` `name` `respawn_hours` `appearance_time` [`defeat_delay_seconds`] [`initial_delay_hours`] [`maintenance_included`] [`appearance_probability_percent`] | Administrators |
| `/編集` `ボス` [`名前`] [`リスポーン時間`] [`討伐待機秒数`] [`デフォルトに戻す`] [`初回出現時間`] [`初回時間を未設定に`] [`リセット対象`] [`通常出現確率`] [`出現確率を未設定に`] | `/edit` `boss` [`name`] [`respawn_hours`] [`defeat_delay_seconds`] [`reset_delay`] [`initial_delay_hours`] [`clear_initial_delay`] [`maintenance_included`] [`appearance_probability_percent`] [`clear_appearance_probability`] | Administrators |
| `/削除` `ボス` | `/remove` `boss` | Administrators |
| `/通知先` `チャンネル` | `/channel` `channel` | Administrators |
| `/通知ロール` [`ロール`] | `/role` [`role`] | Administrators |
| `/パネル` `チャンネル` | `/panel` `channel` | Administrators |
| `/リセット` `メンテ終了日時` | `/reset` `maintenance_end` | Administrators |
| `/ヘルプ` | `/help` | Everyone |

Times are Japan time, as `21:30`, `2130`, `2026-12-31 21:30` or `2026-12-31 2130`; without the colon exactly four digits are needed. The maintenance end always needs the date.

`/next` shows the bosses expected within two hours from the moment it was opened. `/list` is ordered by name. Both, and the panel's 全予定 and 一覧 buttons, open a private view that works for 15 minutes and is forgotten on restart; members simply open it again. The row buttons of `/next` are the exception: they have no time limit and survive restarts, updates and token-preserving moves, because each one carries its requester, boss and occurrence, protected against changes by a key derived from the bot token. Nothing is stored for them. A row works while its occurrence is the current one or the latest one that was advanced automatically; after a report, a correction, a non-appearance report, a reset or a second advancement it only shows the current state. Its page buttons still expire. Discord removes private messages by itself after some time or when its app restarts; that is not a fault of the bot, and the pinned panel remains. `/missed` means that the boss did not appear, not that the group missed it: it pauses the timer and the alerts of that boss until a defeat or a new time is entered.

`/reset` (also the panel button メンテナンスリセット) takes the actual end of a game maintenance with its full date, never in the future. After a preview and a confirmation, every included boss gets the first estimate "maintenance end + initial delay" in one step. An initial delay of 0 is valid. A boss without a known initial delay shows 初回出現時刻未設定 and gets no alerts until a defeat, a correction or its initial delay is entered. Excluded bosses, and bosses with a defeat reported after the maintenance end, stay unchanged. Repeating the same end changes nothing, and an end before the last applied one is refused.

### Catalog reconciliation

Boss data (names, intervals, initial delays, inclusion in resets, ordinary appearance probabilities) is changed only through the administrator commands; there is no import and no direct database editing. For a one-off reconciliation against an external source, such as an official timing table:

1. Agree on the source, its date and the game server. Do the comparison in a protected place, not in this repository or in CI.
2. Compare the current state, from `/list` and each boss's card in the panel, per boss and per field. A dash or a missing value in the source means unknown, never 0. This holds for initial delays and probabilities alike: 0 is a real value, an unset one is unknown, and neither is guessed from other bosses.
3. Write the delta as a reviewable list: boss, field, current value, proposed value, source and reason. Mark explicitly what stays unchanged or unknown, and keep better confirmed local values.
4. Have the delta approved. Then take and check a backup (section 6).
5. Apply only the approved changes, one boss at a time, with `/edit` (and `/add` or `/remove` for agreed roster changes). Changing an interval, initial delay or inclusion does not move a running timer; only the next reset uses initial delay and inclusion. A probability is a whole percentage that is only displayed; setting or clearing it changes no timer and no alert. A source with fractions needs a decision before it is entered; the bot does not round.
6. Check the result against the delta with `/list` and the cards. Do not run `/reset` only because data changed.

If anything differs from the expected starting state, stop and ask before continuing. Every change is in the audit history; to undo one, apply the previous value the same way.

## 4. Settings

Compose reads these from `.env`. An empty optional value means the default.

| Setting | Default | Meaning |
|---|---|---|
| `NOROSHI_IMAGE` | required | Image reference with digest |
| `NOROSHI_GUILD_ID` | required | The only Discord server the bot serves |
| `NOROSHI_SERVER_LABEL` | required | Game server name shown in alerts and the panel |
| `NOROSHI_HOST_TOKEN_FILE` | required | Host path of the token file |
| `NOROSHI_HOST_BACKUP_DIR` | required | Existing host directory for backups |
| `NOROSHI_DEFAULT_DELAY_SECONDS` | 30 | Global wait before a defeat is assumed. Applies to new cycles only |
| `NOROSHI_PANEL_FEEDBACK_SECONDS` | 300 | Seconds until the bot deletes the result of a player action in the panel channel. Whole number from 10 to 86400; with any other value the bot refuses to start. It cannot be turned off |
| `NOROSHI_HISTORY_DAYS` | 90 | Retention of replaced cycles and the audit log. Up to three older alerts are kept if they show whether alerts work |
| `NOROSHI_BACKUP_DAYS` | 14 | Retention of daily backups, at least 7 |
| `NOROSHI_LOG_LEVEL` | INFO | DEBUG, INFO, WARNING or ERROR |
| `NOROSHI_DIRECT_SEARCH` | false | `true` turns on direct search in the panel channel. Requires the Message Content intent and Manage Messages in the panel channel (section 2). Any value other than true/false, 1/0, yes/no or on/off stops the start |

The application accepts a few more settings for unusual installations; they are validated in `src/noroshi/runtime/config.py`. Apply a change with `docker compose up --detach`.

**Changing the token.** Replace the content of the token file, keeping its owner and mode, then run `docker compose up --detach --force-recreate`. Data is not affected. Row buttons of `/next` lists that were opened before ask the member to open the list again; panel buttons keep working. If a token may have leaked, reset it in the Developer Portal first.

## 5. Health and logs

```bash
docker compose ps
docker compose exec noroshi python -m noroshi healthcheck
docker compose exec noroshi cat /tmp/health.json
docker compose logs --since 1h noroshi
docker stats --no-stream
```

Logs are one JSON object per line and never contain the token. The healthcheck reports a problem when

- the scheduler has not completed its work for 60 seconds or the report is that old,
- the database is not usable,
- Discord has not been reachable for 5 minutes, or
- the last three alerts were all refused (see "Alerts are not delivered" below).

"Unhealthy" is a diagnosis; Docker does not restart the container because of it. After a fatal failure, such as a rejected token or a database that stays unusable for two minutes, the process waits 30 seconds, exits with an error, and Docker starts it again. Short Discord outages are handled without a restart.

| Field in `health.json` | Meaning |
|---|---|
| `worker_at`, `gateway_at` | Last completed scheduler round; last time Discord was connected (UTC epoch seconds) |
| `oldest_pending_warning_at` | Start of the oldest alert window that has no delivered alert yet |
| `notifications_configured`, `dashboard_configured` | Whether `/通知先` (`/channel`) and `/パネル` (`/panel`) have been used |
| `notifications_failing` | Whether the last alerts were all refused |
| `dashboard_problem` | Why the panel cannot be updated; `null` when it is fine |
| `commands_registered` | Whether the slash commands were accepted by Discord |
| `last_backup_at`, `backup_problem` | Latest daily backup and the last failure |
| `direct_search` | `disabled`, `active`, `missing_permissions` (search is off until the bot has the permissions in the panel channel) or `intent_denied` (Discord refused Message Content). A degraded search does not make the bot unhealthy |

### Alerts are not delivered

The bot counts an alert as failed when its five-minute window ended and Discord had refused the last attempt, for example because of a missing permission, a deleted channel or an invalid request. After three failed alerts in a row

- the healthcheck reports `warnings are not being delivered`, also while no alert is due,
- the panel shows `⚠️ 通知を送信できていません。…` to everyone, and
- the log has one `ERROR` line `warnings are not being delivered`.

The next alert that arrives ends this state by itself, with the log line `warnings are delivered again`. Neither a restart nor the retention of history ends it: the few records it is based on are kept until then. Lost connections, faults on Discord's side, alerts that were never attempted or whose last attempt has no known result, and alerts replaced by a report in time do not count.

The reason is in the line `alert not delivered`. For a refusal it is logged once, not on every attempt, and again when it changes or after an alert got through. `error` is `http_<status>_<Discord code>`; `fields` names the rejected parts of the request with Discord's reason, never their content:

| Reason | Remedy |
|---|---|
| `http_403_50013`, `http_403_50001` | Let the bot see the alert channel and send messages there |
| `http_404_10003` | The channel is gone. Set another with `/通知先` or `/channel` |
| `http_400_50035` with `fields` | The bot sent something Discord does not accept. This is a defect: keep the log lines and report them. A rollback helps only if the older release did not have it |
| `unexpected_…` | A defect of the bot as well |

### Common problems

| Sign | Cause and remedy |
|---|---|
| `configuration error` in the log, container restarts | The message names the setting. For the token file, also check owner 10001 and mode 0400 |
| `login was refused` | Invalid token. Replace it as described above |
| `commands cannot be registered` | The bot is not on the configured server or was invited without `applications.commands`. Invite it again; it registers by itself |
| `another Noroshi process is using this database` | A second container uses the same volume. Stop one |
| `setup problem` | Missing channel, role or permission. Fix it in Discord; no restart needed |
| `announcement refused; trying again` / `update not announced` | The message about an update could not be sent. The bot tries again for an hour and then gives up. Nothing else is affected |
| `result of the announcement is unknown` | The message about an update may or may not have arrived, for example after `unconfirmed_…`: one of several requests had no clear answer. It is not sent again, so that it cannot appear twice |
| Alerts arrive without a mention | The role cannot be mentioned, see section 2 |
| Panel does not update, or is not pinned | Check the bot's permissions in the panel channel, then wait a minute. Otherwise use `/パネル` or `/panel` again. Commands and alerts work meanwhile. `dashboard_problem` is `pin` if the panel is up to date and only the pin is missing: grant Pin Messages there, or remove an old pin if the channel has reached Discord's limit |
| Two pinned panels | Only one is active; the buttons of the other answer that it is no longer used. See "The panel after an update or rollback" in section 7 |
| `temporary message not deleted` | Discord refused to delete an old result in the panel channel or was not reachable. The bot keeps trying. If the log shows `http_403`, let the bot see that channel again |
| `the database file system does not support WAL mode` | `/data` is on a network file system. Use a local volume |
| `backup failed` | Usually ownership or free space of the backup directory |
| `Discord refused the Message Content intent` | `NOROSHI_DIRECT_SEARCH` is true, but the intent is not enabled in the Developer Portal. Search is off; everything else works. Enable the intent and restart, or set the switch to false |
| `direct search lacks permissions` / `direct search is unavailable in the panel channel` | The bot lacks Manage Messages (or another listed permission) in the panel channel. Grant it there only |
| `selected query left in place` | A member's name message was not deleted because it was edited, pinned, the panel moved, or deletion kept failing (after 10 attempts). Nothing else is affected |

## 6. Backups

The bot creates a verified backup every day, and another one before each database migration. Daily backups are deleted after the configured number of days; manual and pre-migration backups are kept until you delete them. Never copy `noroshi.sqlite3` itself while the bot is running: recent changes may be missing from the copy.

```bash
# Extra backup, safe while the bot is running
docker compose exec noroshi python -m noroshi backup

# Check a backup
docker compose run --rm noroshi verify-backup /backups/<file>
```

Backups contain Discord user, channel and role IDs and the history of actions. Protect the directory, and copy backups to another machine if the loss of this host matters.

### Restore

`announcement.json` is not part of a backup and stays where it is, so a restore does not announce an update again. Do not delete it.

A restore returns the timers to the time of the backup; everything reported later is lost. Buttons in private messages that were opened before the restore do not act on an appearance or a boss that the backup does not know; members open the list or the panel again. Nothing is overwritten: the current files are moved aside first.

```bash
docker compose down             # never add --volumes
docker compose run --rm --entrypoint sh noroshi -c \
  'mkdir /data/before-restore && mv /data/noroshi.sqlite3* /data/before-restore/'
docker compose run --rm noroshi restore /backups/<file> /data/noroshi.sqlite3
docker compose up --detach
```

Delete `/data/before-restore` once the restored state is confirmed. To practice, restore to another path while the bot is running. This does not touch the live data:

```bash
docker compose run --rm noroshi restore /backups/<file> /data/drill.sqlite3
docker compose run --rm noroshi verify-backup /data/drill.sqlite3
docker compose exec noroshi rm /data/drill.sqlite3
```

## 7. Update and rollback

1. Note the current value of `NOROSHI_IMAGE`; it is the rollback target. Do not prune that image.
2. Create an extra backup (section 6).
3. Set `NOROSHI_IMAGE` to the reviewed digest, then run `docker compose pull` and `docker compose up --detach`. Compose stops the old container before it starts the new one.
4. Check health and logs, then the panel and `/一覧` or `/list` in Discord.
5. **Wait for an ordinary alert of the new release and see it in the alert channel.** Until then the update is not complete, even if everything is healthy. This also applies after a rollback. Do not send test alerts to the group; `/next` shows when one is due. The log line is `alert sent`.

To roll back, set the previous digest and run `docker compose up --detach`. If the log then says that the database schema is newer than the application, the update had changed the database: restore the `pre-migration` backup with the previous image.

The release with maintenance reset and direct search adds database migrations 3 and 4. They keep all bosses, timers, alerts and history; existing bosses become included in resets with an unknown initial delay. Images before this release refuse the migrated database, so a rollback past it needs the `pre-migration` backup, and anything recorded after the update is lost.

The release with appearance probabilities adds database migration 5 (schema 5). It adds one empty column: every boss starts with an unknown probability and nothing else changes. The same rule applies: an image with schema 4 refuses the migrated database and logs that the schema is newer. **Rolling back means restoring the `pre-migration` backup, which loses every defeat, correction, setting and probability recorded since the update.** Decide on a rollback early, write down what was reported meanwhile and enter it again afterwards. If keeping the newer data matters more, leave the new image stopped or running as it is and ask for a fix instead. Never edit the schema version or the tables by hand.

The release of 2026-12-22 corrects the alerts, which Discord had refused since the release of 2026-12-20. It does not change the database (schema 5), and the previous image can be started again without a restore. **But a rollback stops the alerts again:** neither the release of 2026-12-20 nor the one before it can deliver alerts for the appearances that are now in the database. Prefer a corrected newer release, and roll back only if the new one damages timers or data or cannot run. Because the old failures are in the database, the bot is unhealthy and the panel shows the warning line until the first alert arrives.

### The announcement of an update

When a release with new notes for players starts for the first time, the bot posts one message with a link to the Japanese release notes in the alert channel. It mentions nobody. Restarts, rollbacks, a return to a release that was announced and restored databases do not repeat it. A new installation, and a release that starts while no alert channel is set, announce nothing.

`announcement.json` next to the database remembers this. If it is damaged, the bot writes it anew and announces nothing. If it cannot be written, for example on a full disk, nothing is announced either. After a crash in the moment of sending, the message may be missing; it is not repeated. Images before this release ignore the file.

**Releasing with notes.** Add `<date>.md` to `doc/release-notes/` and `doc/ja/release-notes/`, with `-2`, `-3` and so on for further releases on the same day, and set `RELEASE_NOTES` in `src/noroshi/release.py` to the same name; a test compares them. The notes must be on `main` no later than the commit the image is built from. Never rename or delete published notes: the messages link to them. A release without news for players keeps the old value and is not announced.

### The panel after an update or rollback

The release with a button per boss uses another message format (Components V2) than the releases before it. Discord cannot convert such a message back, so the bot changes the format with a new message:

- **Update.** At the first refresh the bot posts the new panel in the same channel, pins it and only then makes it the active one. The old message keeps working until that moment and is deleted right afterwards. Nothing has to be done. Channels, roles, timers and alerts are not touched.
- **Interrupted update.** If Discord or the bot fails on the way, the old panel stays active and the next refresh (about a minute later, or after a restart) continues with the message that was already posted. The bot recognizes it by its own authorship and the panel number in its buttons, searches only the pins and the latest 100 messages of the panel channel, and touches nothing else there. If several attempts left more than one message, it continues with the newest and deletes the others. A message that is recorded for deletion is never used as the panel again, even if it could not be deleted yet.
- **Posting not allowed.** The old panel stays and administrators get one notice in the notification channel. Give the bot the permission; the next refresh continues.
- **Pin refused.** If Discord answers that the bot may not pin, or that the channel has no room for another pin (250 at the time of writing), the new panel becomes active without a pin, with the same notice, and `dashboard_problem` is `pin`. Players can use it normally. Grant Pin Messages in the panel channel, or remove a pin that is no longer needed; a refresh then pins the panel by itself and `dashboard_problem` becomes `null`. This alone is no reason for a rollback, but commissioning is not complete until the panel is pinned.
- **Pinning fails for any other reason,** for example an outage, or somebody deleted the new message at that moment. The old panel stays active and in place, `dashboard_problem` shows the error, and every refresh tries again with the same new message, or with another one if it is gone.
- **`/パネル` or `/panel` by an administrator.** The new panel becomes active even if it cannot be pinned, with a warning in the answer. Only if the new message (or its channel) was deleted before it could be pinned, nothing is switched: the answer says so, the old panel and the settings stay as they were, and the command can simply be used again.
- **Rollback.** With the restored backup the older release looks for its own panel. That message was deleted, so it posts and pins a new one by itself. If it does not, use `/パネル` or `/panel`. The newer panel stays in the channel, but its buttons only answer that it is no longer used: unpin or delete that one message by hand, after comparing it with the panel that works.
- **Update again.** If the newer panel was left in place, the bot takes it over instead of posting another one.

Slash commands work in all these cases.

After each of these, check that exactly one panel is pinned and that 操作 in one row opens the right boss.

### Checks on a phone

Text and buttons are laid out by the Discord app, so a check on a computer is not enough. On an iPhone, with the people involved: the pinned panel and its buttons, `/next` and `/list` including page changes, one boss opened from a row, and the preview of a real alert on the lock screen. How much of an alert a preview shows is decided by Discord, iOS and the user's settings. Keep the evidence outside this repository.

Never use `docker compose down --volumes` and never delete the volume `noroshi_data`: it holds all timers and settings.

### Rehearse an update and a rollback

The rehearsal uses two published images, temporary data, a made-up token and a container with networking disabled. Pulling the images still uses the host's network. Choose the image to be installed and an older reviewed image, preferably with an older database schema. This is a bounded sequential maintenance drill, not a staging service.

**Never copy the production .env or token, or use an unqualified `docker compose` command in the rehearsal.** Compose interpolation gives shell environment variables precedence over .env. A copied Compose file alone can still select the live project, volume, backup directory or token file.

Use a dedicated Bash session on the intended local Docker host (the default local Docker context). The guard below uses the operator's Python 3 standard library, not a new runtime dependency of Noroshi. Confirm these tools are available before starting; stop on any error. Start in the directory containing the reviewed compose.yaml. Create a fresh directory and unique project name, not a reused drill directory.

```bash
umask 077
DRILL_DIR=$(mktemp -d /tmp/noroshi-drill.XXXXXXXX) || exit 1
cp compose.yaml "$DRILL_DIR/compose.yaml" || exit 1
cd "$DRILL_DIR" || exit 1
DRILL_DIR=$(pwd -P)
DRILL_PROJECT="noroshi-drill-$(printf '%s' "${DRILL_DIR##*.}" | tr '[:upper:]' '[:lower:]')"
printf 'not-a-real-token' > token
cat > .env <<'END'
NOROSHI_IMAGE=ghcr.io/unnameddimka/noroshi@sha256:digest-of-the-older-image
NOROSHI_GUILD_ID=1
NOROSHI_SERVER_LABEL=drill
NOROSHI_HOST_TOKEN_FILE=./token
NOROSHI_HOST_BACKUP_DIR=./backups
END
cat > compose.override.yaml <<'END'
services:
  noroshi:
    network_mode: none
END
mkdir backups
sudo chown 10001:10001 token backups
sudo chmod 0400 token
```

Replace the older-image placeholder in the new .env with the chosen full immutable digest. The commands below intentionally clear inherited environment variables, select the local Docker context and explicitly specify the project name, directory, environment file and both Compose files. The guard validates the actual resolved project, volume, backup and token paths, network and synthetic guild before every Compose operation. It fails closed if the rendered configuration is unexpected. Do not bypass it.

```bash
drill_docker() {
  env -i PATH="$PATH" HOME="$HOME" docker --context default "$@"
}
drill_raw() {
  drill_docker compose --project-directory "$DRILL_DIR" \
    --env-file "$DRILL_DIR/.env" -p "$DRILL_PROJECT" \
    -f "$DRILL_DIR/compose.yaml" -f "$DRILL_DIR/compose.override.yaml" "$@"
}
drill_guard() {
  local config
  config=$(drill_raw config --format json) || return 1
  printf '%s\n' "$config" | env -i PATH="$PATH" python3 -c '
import json, os, re, sys
root, project = sys.argv[1:]
d = json.load(sys.stdin)
s = d["services"]["noroshi"]
m = {x["target"]: x for x in s["volumes"]}
v = d["volumes"]["data"]
t = d["secrets"]["noroshi_token"]
e = s.get("environment", {})
ok = (
    re.fullmatch(r"/tmp/noroshi-drill\.[A-Za-z0-9]+", root)
    and os.path.realpath(root) == root
    and project == "noroshi-drill-" + root.rsplit(".", 1)[1].lower()
    and d["name"] == project
    and set(d["services"]) == {"noroshi"}
    and s.get("network_mode") == "none"
    and not s.get("ports") and not s.get("privileged")
    and str(e.get("NOROSHI_GUILD_ID")) == "1"
    and e.get("NOROSHI_SERVER_LABEL") == "drill"
    and re.fullmatch(r"ghcr\.io/unnameddimka/noroshi@sha256:[0-9a-f]{64}", s["image"])
    and len(s["volumes"]) == 2 and set(m) == {"/data", "/backups"}
    and m["/data"]["type"] == "volume" and m["/data"]["source"] == "data"
    and set(d["volumes"]) == {"data"} and not v.get("external") and not v.get("driver_opts")
    and v.get("driver", "local") == "local"
    and v["name"] == project + "_data"
    and m["/backups"]["type"] == "bind"
    and os.path.realpath(m["/backups"]["source"]) == root + "/backups"
    and set(d["secrets"]) == {"noroshi_token"}
    and len(s["secrets"]) == 1
    and s["secrets"][0]["source"] == "noroshi_token"
    and os.path.realpath(t["file"]) == root + "/token"
    and not os.path.islink(root + "/token")
    and not os.path.islink(root + "/backups")
)
if not ok:
    sys.exit("Unsafe rehearsal configuration; stop.")
print("Rehearsal isolation confirmed.", file=sys.stderr)
' "$DRILL_DIR" "$DRILL_PROJECT"
}
drill() {
  drill_guard || return 1
  drill_raw "$@"
}

drill_guard || exit 1
existing=$(drill_docker volume ls --filter "name=${DRILL_PROJECT}_data" --format '{{.Name}}') || exit 1
[ -z "$existing" ] || { echo "Rehearsal volume already exists; stop."; exit 1; }
existing=$(drill_docker ps -a --filter "label=com.docker.compose.project=$DRILL_PROJECT" --format '{{.ID}}') || exit 1
[ -z "$existing" ] || { echo "Rehearsal project already exists; stop."; exit 1; }
```

1. Start the older image and store a recognizable value. Wait for the health check to become ready; without a network, the expected Discord connectivity problem appears after five minutes. If the initial health check has not become ready, wait and repeat it before continuing.

```bash
drill pull
drill up --detach
drill exec noroshi python -m noroshi healthcheck
drill exec noroshi python -c "import sqlite3; c = sqlite3.connect('/data/noroshi.sqlite3'); c.execute('UPDATE guild_settings SET notification_role_id = 4242'); c.commit()"
```

2. Update: edit only NOROSHI_IMAGE in the drill .env to the reviewed image to be installed. The query must return `[(4242,)]`. If the schema changed, there must also be a pre-migration backup. Wait for the health check as above.

```bash
drill pull
drill up --detach
drill exec noroshi python -m noroshi healthcheck
drill exec noroshi python -c "import sqlite3; print(sqlite3.connect('/data/noroshi.sqlite3').execute('SELECT notification_role_id FROM guild_settings').fetchall())"
drill exec noroshi ls /backups
```

3. Roll back: edit NOROSHI_IMAGE back to the older digest and run `drill up --detach`. Inspect `drill logs noroshi`. If the older image refuses the newer schema, stop and restore the drill's own pre-migration backup, substituting its actual filename in the command below. Do not use the bare Compose commands from section 6. Repeat the health check and the query for 4242.

```bash
drill down
drill run --rm --entrypoint sh noroshi -c \
  'mkdir /data/before-restore && mv /data/noroshi.sqlite3* /data/before-restore/'
drill run --rm noroshi restore /backups/REPLACE_WITH_PRE_MIGRATION_FILENAME /data/noroshi.sqlite3
drill up --detach
```

4. Clean up only the drill. Verify the volume's Compose project label before deleting it. Keep the evidence; then remove the unique temporary directory when it is no longer needed, using sudo for files owned by UID 10001. Never remove the production volume or backup directory.

```bash
drill down || exit 1
volume="${DRILL_PROJECT}_data"
owner=$(drill_docker volume inspect --format '{{ index .Labels "com.docker.compose.project" }}' "$volume") || exit 1
[ "$owner" = "$DRILL_PROJECT" ] || { echo "Unexpected volume owner; stop."; exit 1; }
drill_docker volume rm "$volume"
```

## 8. Daily audit

Suggested read-only checks for an existing infrastructure audit:

- container state, health and restart count: `docker inspect --format '{{.State.Health.Status}} {{.RestartCount}}' noroshi-noroshi-1`
- age of the newest `noroshi-daily-*.sqlite3` file: below 26 hours
- free disk space for Docker volumes and the backup directory
- `WARNING`, `ERROR` and `CRITICAL` lines of the last day
- time synchronization of the host

The audit does not replace the restart policy.

## 9. Known limits

- Discord and the database cannot be updated in one step. If the process is killed between sending an alert and recording it, that alert can arrive twice. Normal restarts do not cause this.
- After an outage that covers the whole five-minute window, the missed alert is not sent late.
- A restart expires open confirmations (valid for 120 seconds). The player simply starts again; panel buttons and time dialogs keep working. Private schedule and list pages (valid for 15 minutes) also expire on restart; buttons of cards that were opened from them and the rows of `/next` do not.
- Results of defeats, time corrections and non-appearance reports in the panel channel disappear after five minutes (`NOROSHI_PANEL_FEEDBACK_SECONDS`) so that the panel stays visible. Everything else remains: alerts, administrator notices and results, the panel itself, messages of other people, and all messages in other channels. The history in the database is not affected.
- A deletion that is due while the bot or Discord is down happens afterwards, also after the panel has moved. Failed deletions are repeated after 30 seconds at first and then ever more rarely, at least once an hour, until the message is gone. If the process is killed between posting a result and recording it, that message stays; delete it by hand.
- The panel shows about ten bosses, because Discord allows 40 components in one message and every row with a button takes three. The remaining bosses are counted on the panel and listed completely under 全予定.
- A maintenance reset cannot recall an alert that is already being sent for a boss it changes. Defeats before a boss's last reset are refused. A reset does not undo itself; correct individual bosses afterwards.
- Direct search: a reply and its buttons are valid for 120 seconds and expire on restart or when the panel moves; the member then types the name again. A name message is deleted only after its author opened the boss, and only if it is still the same unedited, unpinned message in the current panel channel. Discord has no conditional deletion, so an edit or pin in the moment between the final check and the deletion cannot be excluded. Name messages that were not opened stay.

## 10. Development

Requirements: [uv](https://docs.astral.sh/uv/), and Docker for the container tests. Tests use a fake clock and a fake Discord; they need no token and send nothing.

```bash
uv sync --locked
uv run ruff format --check . && uv run ruff check . && uv run mypy
uv run pytest -m "not container"

docker build --tag noroshi:test .
NOROSHI_TEST_IMAGE=noroshi:test uv run pytest -m container
```

CI runs the same checks for every push and pull request. On `main` it then publishes the image for linux/amd64 and linux/arm64 to the GitHub Container Registry. It has no access to any host and deploys nothing. The package is public, so hosts can pull it without logging in.

**Dependencies.** `uv lock --upgrade` updates the locked packages. Base images in the `Dockerfile` and actions in `.github/workflows/ci.yml` are pinned by digest or commit; update the pin together with its version comment or tag.

**Database changes.** Add a new numbered file to `src/noroshi/storage/migrations/`. Never edit a published one: the application detects this and refuses to start.
