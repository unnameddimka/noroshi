# Noroshi (ノロシ) — User guide

[日本語](ja/user-guide.md)

Noroshi helps a Lineage2M group share boss respawn estimates in Discord and gather for the next fight. It reminds the group before expected appearances and recalculates timers from player reports.

**Noroshi does not read the game itself.** All appearance times are estimates, not guarantees. Reporting actual defeats and correcting inaccurate times helps everyone.

## 1. Getting started

If Noroshi is already set up on your Discord server, open the channel with the pinned **ノロシ｜ボス出現予定** panel. You can also type `/help` or `/ヘルプ` in a channel where the bot is available.

Both Japanese and English slash command names are available at the same time and perform the same operations. Choose Noroshi's command from Discord's command menu, then fill in the displayed fields. The bot's replies and panel are in Japanese regardless of your Discord language.

No separate Noroshi account or registration is needed. Players can view and correct shared timers; server administrators manage the boss list and notification settings.

## 2. Using the panel

The pinned panel updates automatically. Bosses are listed by their next expected appearance, the nearest first and marked ⏰. Bosses whose time has passed without a report, and paused bosses or bosses without a first estimate after maintenance, are shown in their own groups below. Select a boss in **ボスを選んで登録・修正** to see its details and available actions.

| Button | What it does |
|---|---|
| 今、討伐した | Report a defeat now. |
| 討伐時刻を入力 | Report a defeat at a known earlier time. |
| 出現予定を修正 | Enter a corrected next appearance time. |
| 出現しなかった | Report that the boss did not appear. This pauses its timer and alerts. |
| 一覧 | Show the full boss list. |
| ヘルプ | Open the built-in help. |

If the boss is not in the main selector, use **ほかのボスを探す** when available, then browse the list or choose **名前で検索** to search by part of its name. Slash commands also offer boss-name suggestions.

If your server has enabled direct search, you can also type just the boss name (or a part of at least two characters) as a message in the panel channel. Noroshi replies with an open button or a short choice that only you can use, for 120 seconds. When you open the boss, your message and the reply are removed automatically. Names you do not open stay in the channel, and typing a name never changes a timer.

When a confirmation appears, check the boss, date, time and proposed change. Select **確定する** to proceed or **キャンセル** to leave the timer unchanged. Confirmations expire after 120 seconds. If the panel has moved or another player's change makes your action outdated, open the current panel and try again.

## 3. Everyday player commands

Square brackets indicate optional fields; do not type the brackets themselves.

| Japanese command | English command | Purpose |
|---|---|---|
| `/次のボス` | `/next` | Show the next boss and time remaining. |
| `/一覧 [ページ]` | `/list [page]` | Show all bosses and their states. |
| `/討伐 ボス [討伐時刻]` | `/defeat boss [defeat_time]` | Report an actual defeat. Omit the time to use now. |
| `/時刻修正 ボス 出現予定` | `/correct boss appearance_time` | Correct the next expected appearance. |
| `/未出現 ボス` | `/missed boss` | Report that the boss did not appear. |
| `/ヘルプ` | `/help` | Show help. |

### Which action should I use?

- **We just defeated the boss:** choose 今、討伐した or use `/defeat` without a time.
- **We defeated it earlier:** report the actual defeat time with `/defeat`. The next estimate is calculated from that time and the registered respawn interval.
- **Someone knows the next appearance time:** use `/correct`. This changes the estimate without inventing a defeat record.
- **We checked and it did not appear:** use `/missed` and confirm the occurrence. Automatic updates and notifications for this boss stop until a defeat or a new appearance time is reported.
- **We simply missed the fight or do not know what happened:** do not use `/missed`. Let Noroshi continue its provisional estimates, or correct the timer when reliable information becomes available.

## 4. Times and respawn estimates

All input and displayed times use **Japan Standard Time (JST, UTC+9)** and the 24-hour clock.

| Input | Interpretation |
|---|---|
| `21:30` as a defeat time | The most recent 21:30 JST that is not in the future. |
| `21:30` as a next appearance | The next 21:30 JST strictly in the future, possibly tomorrow. |
| `2026-12-31 21:30` | The explicitly specified date and time in JST. |

Use the full date when reporting an older defeat or correcting an appearance to a past time. Future defeat times are not accepted. Check the full interpreted date shown in the response, especially around midnight.

### What the status labels mean

| Japanese label | Meaning |
|---|---|
| 出現予定 | The estimated appearance is in the future. |
| 出現の可能性あり・要確認 | The estimated time has arrived; the actual outcome is not known. |
| 推定（討伐未確認） | The estimate is based on an assumed, not reported, defeat. This label can accompany an appearance estimate. |
| 未出現（報告済み） | A player reported non-appearance. Tracking is paused for this boss. |
| 初回出現時刻未設定 | After a maintenance, the first appearance of this boss is unknown. It has no alerts until someone reports a defeat or corrects the time. |

If nobody reports the outcome, Noroshi waits for the configured assumed-defeat delay (normally 30 seconds after the estimate), assumes the boss was defeated at that deadline, and calculates the next estimate.

For example, with a four-hour respawn interval and an expected appearance at 20:00 JST, no report results in a provisional next appearance at 00:00:30 the following day. The panel displays the date and minute, 00:00, with 推定（討伐未確認）. If the actual defeat was at 20:07, reporting that time recalculates the next estimate to 00:07.

The assumption is not a record of an actual defeat. Noroshi can continue provisional estimates across multiple unreported cycles or downtime. A reliable defeat report or time correction replaces the provisional estimate; if that estimate is already overdue, automatic advancement may make it provisional again.

## 5. Notifications and shared messages

Noroshi sends an alert around five minutes before an expected appearance, or later if the estimate is corrected into the five-minute window. It does not send alerts for occurrences whose window has already expired. Alerts include the boss, expected JST time, game server and the provisional label when applicable.

If administrators configure a notification role, the bot mentions that role when permitted. Whether you receive a push notification also depends on your Discord notification settings.

Normally there is one alert per occurrence. A meaningful correction can trigger another alert within the warning window. Adjusting only hidden seconds within the same date and minute, without changing the provisional status or resuming a paused timer, does not repeat a successfully delivered alert. Rare duplicate alerts are possible after an interrupted delivery.

Successful player reports made in the panel channel disappear automatically after a short time (normally five minutes), keeping the channel uncluttered. This removes only the bot's corresponding feedback message, not the recorded change. Alerts, the panel, administrator notices, other users' messages and feedback in other channels are not removed by this cleanup.

## 6. For Discord server administrators

### Invite and configure Noroshi

You need Discord's **Manage Server** permission (or Administrator) to configure Noroshi. The bot itself does not need Administrator permission.

1. Open the installation link supplied by the operator, select the intended Discord server, and authorize the installation. If asked, send the server ID to the operator: enable Developer Mode in Discord, then right-click the server icon and choose Copy Server ID. The operator must configure and start Noroshi for that server before its commands work.
2. Choose a text channel for the panel and one for alerts. Separate channels are recommended, but they may be the same.
3. Ensure Noroshi has View Channels, Send Messages, Embed Links and Read Message History in the relevant channels. It also needs Pin Messages in the panel channel, and, only if direct search is enabled by the operator, Manage Messages in the panel channel and nowhere else. Members need access to the channel and permission to use application commands.
4. Use `/channel` (通知先) to select the alert channel, `/panel` (パネル) to create the pinned panel, and optionally `/role` (通知ロール) to select a notification role. If role mentions are wanted, make that role mentionable. Do not grant Administrator just to enable mentions.
5. Add the bosses with their known respawn intervals and initial appearance estimates. Coordinate initial test actions with the operator before relying on the bot for normal play.

### Administrator commands

| Japanese command | English command | Purpose |
|---|---|---|
| `/登録 名前 リスポーン時間 出現予定 [討伐待機秒数] [初回出現時間] [リセット対象]` | `/add name respawn_hours appearance_time [defeat_delay_seconds] [initial_delay_hours] [maintenance_included]` | Add a boss. |
| `/編集 ボス [名前] [リスポーン時間] [討伐待機秒数] [デフォルトに戻す] [初回出現時間] [初回時間を未設定に] [リセット対象]` | `/edit boss [name] [respawn_hours] [defeat_delay_seconds] [reset_delay] [initial_delay_hours] [clear_initial_delay] [maintenance_included]` | Change boss settings. |
| `/削除 ボス` | `/remove boss` | Stop tracking a boss and remove it from the list; confirmation required. |
| `/通知先 チャンネル` | `/channel channel` | Select the alert channel. |
| `/通知ロール [ロール]` | `/role [role]` | Set a notification role; omit the role to clear it. |
| `/パネル チャンネル` | `/panel channel` | Create or move the pinned panel. |
| `/リセット メンテ終了日時` | `/reset maintenance_end` | Set first estimates for all included bosses after a game maintenance; confirmation required. |

For registration, use a distinct boss name (up to 80 characters, without line breaks or control characters), a positive respawn interval in hours up to 8760, and the initial expected appearance in JST. Decimal hours are allowed if they convert to whole seconds: `1.5` means 90 minutes. The optional delay is an integer from 1 to 86400 seconds. If omitted, the bot uses the global setting (normally 30 seconds).

Example: select `/add` and fill in name = テスト1, respawn_hours = 4, appearance_time = 21:30. This is an illustrative test boss, not real game data.

Changing the respawn interval affects future calculations, not the current appearance estimate. Use `/correct` if the existing estimate also needs to change. Changing the delay affects new cycles, not the current waiting deadline. Set reset_delay to true to return to the global delay; do not specify a new delay at the same time.

The initial delay is the time in hours from the end of a game maintenance to the boss's first appearance; 0 means it appears when maintenance ends. Leave it unset if it is not known. Set maintenance_included to false for a boss that is not affected by maintenance. Both settings are used by the next maintenance reset; they do not move a running timer. Setting the initial delay of a boss shown as 初回出現時刻未設定 gives it its first estimate right away. Use clear_initial_delay to make a known delay unknown again.

### After a game maintenance

Use `/reset` or the panel button メンテナンスリセット, and enter the actual end of the maintenance with its date, for example `2026-12-23 15:00` (JST). Noroshi first shows what will change: which bosses get "maintenance end + initial delay", which get no first estimate, and which stay unchanged because they are excluded or a defeat after the maintenance was already reported. Check the list and confirm within 120 seconds. Entering the same end again changes nothing. A reset cannot be undone as a whole; correct individual bosses with `/correct` if needed.

Removing a boss stops its timer and notifications. Moving the panel creates a new active panel and retires the old one; use the new panel. The operator can help with global settings such as the default delay or temporary feedback lifetime. Channel, role, boss and timer settings persist across normal restarts.

## 7. Troubleshooting

| Problem | What to do |
|---|---|
| Noroshi is offline or its commands do not appear | Check that it is installed on the correct server, and that you can use application commands. Ask the operator to check the bot if needed. |
| The panel is missing, outdated or not pinned | Use slash commands meanwhile. An administrator should check channel permissions and, if needed, use /panel again. |
| A confirmation expired or an action became outdated | Reopen the current boss and retry only after checking its latest state. |
| An alert appears without a role mention | Ask an administrator to check the configured role and whether it is mentionable. |
| A timer is paused | Report an actual defeat or correct the next appearance when reliable information is available. |
| Typing a boss name in the panel channel gets no reply | Direct search may be off on this server, or the name does not match (a part of a name needs at least two characters). Use the panel selector or `/defeat` and the other commands instead. |
| A timer or feedback seems incorrect | Check /list and the full JST date before submitting another change. Contact the operator if the problem persists. |

When reporting a problem, include the boss name, command or button used, relevant JST date/time, and a screenshot of the response if possible. Never share a bot token or other credentials.

For server hosting, backups, updates and recovery, see the separate [operations guide](operations.md).
