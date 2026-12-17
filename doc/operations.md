# Noroshi operations guide

This guide is for the operator who installs and maintains Noroshi, and for developers who run its checks. Players and Discord administrators find their instructions in the bot itself with `/ヘルプ` or `/help`. Product behavior is defined in the [specification](spec.md).

All paths, identifiers and digests below are placeholders. Keep the real ones, and above all the bot token, outside this public repository.

## 1. What runs

- One container with one process. It opens no ports and only makes outgoing connections to Discord (HTTPS and Gateway) and DNS.
- It runs as UID/GID 10001 with a read-only root file system, no Linux capabilities, and limits for memory, CPU, processes and logs (see `compose.yaml`).
- The host needs Docker with Compose and a synchronized clock. No Python or systemd service is installed on the host.

| Location in the container | Content | Storage |
|---|---|---|
| `/data` | SQLite database `noroshi.sqlite3` with its WAL files, lock file | Named volume `noroshi_data` |
| `/backups` | Verified backups | Host directory of your choice |
| `/run/secrets/noroshi_token` | Bot token, read-only | Protected host file |
| `/tmp/health.json` | Health report | Temporary memory |

## 2. Prepare Discord

1. In the Discord Developer Portal, create an application with a bot. One is enough: there is no separate test instance (see Commissioning in section 3). Never run two instances with the same token.
2. Leave all privileged intents off, including Message Content. Turn off "Public Bot" if only the owner should be able to invite it.
3. Invite the bot with the scopes `bot` and `applications.commands` and these permissions: View Channels, Send Messages, Embed Links, Read Message History, Pin Messages. Administrator is not needed.
4. Make sure that the bot has these permissions in the notification channel and the panel channel as well. Pin Messages is needed only in the panel channel. Separate channels are recommended, so that alerts do not push the panel out of sight; using one channel for both also works.
5. For role mentions, enable "Allow anyone to @mention this role" on the notification role. Without it, alerts are sent without a mention.
6. Copy the server ID (developer mode, right-click the server).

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
| `/登録` `名前` `リスポーン時間` `出現予定` [`討伐待機秒数`] | `/add` `name` `respawn_hours` `appearance_time` [`defeat_delay_seconds`] | Administrators |
| `/編集` `ボス` [`名前`] [`リスポーン時間`] [`討伐待機秒数`] [`デフォルトに戻す`] | `/edit` `boss` [`name`] [`respawn_hours`] [`defeat_delay_seconds`] [`reset_delay`] | Administrators |
| `/削除` `ボス` | `/remove` `boss` | Administrators |
| `/通知先` `チャンネル` | `/channel` `channel` | Administrators |
| `/通知ロール` [`ロール`] | `/role` [`role`] | Administrators |
| `/パネル` `チャンネル` | `/panel` `channel` | Administrators |
| `/ヘルプ` | `/help` | Everyone |

Times are Japan time, as `21:30` or `2026-12-31 21:30`. `/missed` means that the boss did not appear, not that the group missed it: it pauses the timer and the alerts of that boss until a defeat or a new time is entered.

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
| `NOROSHI_HISTORY_DAYS` | 90 | Retention of replaced cycles and the audit log |
| `NOROSHI_BACKUP_DAYS` | 14 | Retention of daily backups, at least 7 |
| `NOROSHI_LOG_LEVEL` | INFO | DEBUG, INFO, WARNING or ERROR |

The application accepts a few more settings for unusual installations; they are validated in `src/noroshi/runtime/config.py`. Apply a change with `docker compose up --detach`.

**Changing the token.** Replace the content of the token file, keeping its owner and mode, then run `docker compose up --detach --force-recreate`. Data is not affected. If a token may have leaked, reset it in the Developer Portal first.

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
- the database is not usable, or
- Discord has not been reachable for 5 minutes.

"Unhealthy" is a diagnosis; Docker does not restart the container because of it. After a fatal failure, such as a rejected token or a database that stays unusable for two minutes, the process waits 30 seconds, exits with an error, and Docker starts it again. Short Discord outages are handled without a restart.

| Field in `health.json` | Meaning |
|---|---|
| `worker_at`, `gateway_at` | Last completed scheduler round; last time Discord was connected (UTC epoch seconds) |
| `oldest_pending_warning_at` | Start of the oldest alert window that has no delivered alert yet |
| `notifications_configured`, `dashboard_configured` | Whether `/通知先` (`/channel`) and `/パネル` (`/panel`) have been used |
| `dashboard_problem` | Why the panel cannot be updated; `null` when it is fine |
| `commands_registered` | Whether the slash commands were accepted by Discord |
| `last_backup_at`, `backup_problem` | Latest daily backup and the last failure |

### Common problems

| Sign | Cause and remedy |
|---|---|
| `configuration error` in the log, container restarts | The message names the setting. For the token file, also check owner 10001 and mode 0400 |
| `login was refused` | Invalid token. Replace it as described above |
| `commands cannot be registered` | The bot is not on the configured server or was invited without `applications.commands`. Invite it again; it registers by itself |
| `another Noroshi process is using this database` | A second container uses the same volume. Stop one |
| `setup problem` | Missing channel, role or permission. Fix it in Discord; no restart needed |
| Alerts arrive without a mention | The role cannot be mentioned, see section 2 |
| Panel does not update, or is not pinned | Check the bot's permissions in the panel channel, then wait a minute. Otherwise use `/パネル` or `/panel` again. Commands and alerts work meanwhile |
| `temporary message not deleted` | Discord refused to delete an old result in the panel channel or was not reachable. The bot keeps trying. If the log shows `http_403`, let the bot see that channel again |
| `the database file system does not support WAL mode` | `/data` is on a network file system. Use a local volume |
| `backup failed` | Usually ownership or free space of the backup directory |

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

A restore returns the timers to the time of the backup; everything reported later is lost. Nothing is overwritten: the current files are moved aside first.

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

To roll back, set the previous digest and run `docker compose up --detach`. If the log then says that the database schema is newer than the application, the update had changed the database: restore the `pre-migration` backup with the previous image.

Never use `docker compose down --volumes` and never delete the volume `noroshi_data`: it holds all timers and settings.

### Rehearse an update and a rollback

The rehearsal uses two published images, temporary data, a made-up token and no network. It neither reaches Discord nor touches the installed bot, and it needs only a few minutes. Choose the image to be installed and an older one, preferably with an older database schema, so that the restore is rehearsed as well.

**A copy of `compose.yaml` in another directory still uses the real volume `noroshi_data`.** Only the project name in the `.env` below separates the rehearsal from the real data. Never copy the real `.env` or the real token.

```bash
# In a new directory that belongs only to the rehearsal, with compose.yaml copied there
printf 'not-a-real-token' > token
cat > .env <<'END'
COMPOSE_PROJECT_NAME=noroshi-drill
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

# Must print both "network_mode: none" and "name: noroshi-drill_data". Otherwise stop here.
docker compose config | grep -E 'network_mode|_data'
```

1. Start the older image and store a recognizable value. `healthy` appears after a few seconds; without a network it turns into a problem after five minutes, which does not matter here.

   ```bash
   docker compose up --detach
   docker compose exec noroshi python -m noroshi healthcheck
   docker compose exec noroshi python -c "import sqlite3; c = sqlite3.connect('/data/noroshi.sqlite3'); c.execute('UPDATE guild_settings SET notification_role_id = 4242'); c.commit()"
   ```

2. Update: set `NOROSHI_IMAGE` in this `.env` to the image to be installed. The value must still be there, as `[(4242,)]`. If the schema has changed, there is also a `pre-migration` backup.

   ```bash
   docker compose up --detach
   docker compose exec noroshi python -m noroshi healthcheck
   docker compose exec noroshi python -c "import sqlite3; print(sqlite3.connect('/data/noroshi.sqlite3').execute('SELECT notification_role_id FROM guild_settings').fetchall())"
   docker compose exec noroshi ls /backups
   ```

3. Roll back: set `NOROSHI_IMAGE` to the older image again and run `docker compose up --detach`. If `docker compose logs noroshi` says that the database schema is newer than the application, restore the `pre-migration` backup in this directory as described in section 6. Then repeat the health check and the query for the value.
4. Clean up, then delete the directory (with `sudo`, because the backups belong to the bot's user). The volume is named explicitly so that no other one can be affected.

   ```bash
   docker compose down
   docker volume rm noroshi-drill_data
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
- A restart expires open confirmations (valid for 120 seconds). The player simply starts again; panel buttons and time dialogs keep working.
- Results of defeats, time corrections and non-appearance reports in the panel channel disappear after five minutes (`NOROSHI_PANEL_FEEDBACK_SECONDS`) so that the panel stays visible. Everything else remains: alerts, administrator notices and results, the panel itself, messages of other people, and all messages in other channels. The history in the database is not affected.
- A deletion that is due while the bot or Discord is down happens afterwards, also after the panel has moved. Failed deletions are repeated after 30 seconds at first and then ever more rarely, at least once an hour, until the message is gone. If the process is killed between posting a result and recording it, that message stays; delete it by hand.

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
