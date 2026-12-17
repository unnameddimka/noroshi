# ノロシ運用ガイド

このガイドは、ノロシを導入・保守する運用担当者と、テストを実行する開発者を対象とする。プレイヤーとDiscord管理者向けの説明は、Bot自体の`/ヘルプ`または`/help`で確認できる。製品の動作は[仕様書](spec.md)で定める。

以下のパス、識別子、ダイジェストはすべて仮の値である。実際の値、とりわけBotトークンは、この公開リポジトリの外で管理する。

## 1. 動作するもの

- 1つのコンテナで1つのプロセスが動作する。ポートは開かず、Discord（HTTPSとGateway）およびDNSへの外向きの通信だけを行う。
- UID/GID 10001で動作し、ルートファイルシステムは読み取り専用、Linuxケーパビリティはなし。メモリ、CPU、プロセス数、ログ量に上限がある（`compose.yaml`を参照）。
- ホストには、Composeを含むDockerと、同期された時計が必要である。ホストにPythonやsystemdサービスは導入しない。

| コンテナ内の場所 | 内容 | 保存先 |
|---|---|---|
| `/data` | SQLiteデータベース`noroshi.sqlite3`とWALファイル、ロックファイル | 名前付きボリューム`noroshi_data` |
| `/backups` | 検証済みバックアップ | 任意のホストディレクトリ |
| `/run/secrets/noroshi_token` | Botトークン（読み取り専用） | 保護されたホスト上のファイル |
| `/tmp/health.json` | 稼働状態の報告 | 一時メモリ |

## 2. Discordの準備

1. Discord Developer Portalで、Botを含むアプリケーションを作成する。1つで足りる。別のテスト用インスタンスは設けない（3章の「稼働開始時の検証」を参照）。同じトークンで2つのインスタンスを動かしてはならない。
2. Message Contentを含む特権インテントは、すべて無効のままにする。所有者だけがBotを招待できるようにする場合は、「Public Bot」を無効にする。
3. スコープ`bot`と`applications.commands`、および次の権限を指定してBotを招待する：チャンネルを見る、メッセージを送信、埋め込みリンク、メッセージ履歴を読む、メッセージをピン留め。管理者権限は不要である。
4. 通知用チャンネルとパネル用チャンネルでも、Botにこれらの権限があることを確認する。「メッセージをピン留め」が必要なのはパネル用チャンネルだけである。通知でパネルが流れないように、チャンネルを分けることを推奨する。同じチャンネルを両方に使うこともできる。
5. ロールへメンションする場合は、通知用ロールの「このロールに対して@mentionを許可する」を有効にする。無効の場合、通知はメンションなしで送信される。
6. サーバーIDをコピーする（開発者モードでサーバーを右クリック）。

## 3. 導入

レビュー済みのイメージダイジェストを選ぶ。`main`の各コミットのCI実行結果の概要にダイジェストが記載される。イメージには`sha-<完全なコミットSHA>`のタグも付く。公開されたことは、本番利用の承認を意味しない。

```bash
# ノロシ専用の新しいディレクトリに compose.yaml と .env.example をコピーしておく
cp .env.example .env            # その後、仮の値をすべて置き換える
sudo install -d -o 10001 -g 10001 -m 0700 /path/to/noroshi-backups
sudo install -o 10001 -g 10001 -m 0400 /dev/null /path/to/noroshi-token
sudo nano /path/to/noroshi-token    # トークンだけを貼り付ける

docker compose config --quiet   # 設定の不足だけを報告し、内容は表示しない
docker compose pull
docker compose run --rm noroshi check-config
docker compose up --detach
docker compose ps               # 約1分後にhealthyになる
```

続いて、Discordの管理者（「サーバー管理」権限）がDiscord上でBotを設定する。

1. `/通知先`または`/channel` — 5分前の通知を送るチャンネル
2. `/通知ロール`または`/role` — メンションするロール（任意）
3. `/パネル`または`/panel` — ピン留めパネルを置くチャンネル
4. `/登録`または`/add` — ボスを1体ずつ登録

これらの設定はデータベースに保存され、再起動や更新の後も維持される。

### 稼働開始時の検証

導入したBotは、グループが本格的に使い始める前に、実際のDiscordサーバーで検証する。検証後も同じ環境をそのまま使い続け、導入し直すことはない。検証項目は[仕様書](spec.md)（第7.1節）と[計画](plan.md)（P08）で定める。

1. 導入の前に、更新とロールバックのリハーサルを行う（7章）。
2. サーバーの管理者と時間を調整する。検証では通知が投稿され、ロールへのメンションが行われることがある。
3. 最初は関係者だけが見られるチャンネルを使用し、通知ロールはメンションを検証するときだけ設定する。
4. 一時的なボスには、`テスト1`のように見間違えない名前を付ける。短時間で検証するには、`0.1`時間（6分）などの短いリスポーン時間を使う。通知は出現の5分前以降に投稿される。
5. バックアップを作成して確認し、復元を練習する（6章）。
6. 最後に、`/削除`または`/remove`で一時的なボスだけを削除する。その後、最終的なロールとチャンネルを設定する。古いパネルのメッセージは、移動した旨の表示に変わって残る。このメッセージとテスト中の通知は手動で削除できる。検証中の操作履歴は、保存期間が終わるまでデータベースに残る。データベース内のデータを直接編集・削除してはならない。

通常の利用に支障がある問題が見つかった場合は、`docker compose stop`を実行する。データとログはすべて残り、`docker compose up --detach`を実行するまでBotは停止したままになる。コンテナを置き換える前に、`docker compose logs noroshi`の出力を保存する。

### コマンド

すべてのコマンドに日本語名と英語名がある。Discordクライアントの言語にかかわらず両方を常に使用でき、動作はまったく同じである。Botの応答は常に日本語である。角括弧内のパラメーターは省略できる。

| 日本語 | 英語 | 使用できる人 |
|---|---|---|
| `/次のボス` | `/next` | 全員 |
| `/一覧` [`ページ`] | `/list` [`page`] | 全員 |
| `/討伐` `ボス` [`討伐時刻`] | `/defeat` `boss` [`defeat_time`] | 全員 |
| `/時刻修正` `ボス` `出現予定` | `/correct` `boss` `appearance_time` | 全員 |
| `/未出現` `ボス` | `/missed` `boss` | 全員 |
| `/登録` `名前` `リスポーン時間` `出現予定` [`討伐待機秒数`] | `/add` `name` `respawn_hours` `appearance_time` [`defeat_delay_seconds`] | 管理者 |
| `/編集` `ボス` [`名前`] [`リスポーン時間`] [`討伐待機秒数`] [`デフォルトに戻す`] | `/edit` `boss` [`name`] [`respawn_hours`] [`defeat_delay_seconds`] [`reset_delay`] | 管理者 |
| `/削除` `ボス` | `/remove` `boss` | 管理者 |
| `/通知先` `チャンネル` | `/channel` `channel` | 管理者 |
| `/通知ロール` [`ロール`] | `/role` [`role`] | 管理者 |
| `/パネル` `チャンネル` | `/panel` `channel` | 管理者 |
| `/ヘルプ` | `/help` | 全員 |

時刻は日本時間で、`21:30`または`2026-12-31 21:30`の形式で入力する。`/missed`は「ボスが出現しなかった」という意味であり、「グループが見逃した」という意味ではない。実行すると、討伐または新しい時刻が入力されるまで、そのボスのタイマーと通知が停止する。

## 4. 設定

Composeは次の値を`.env`から読み取る。任意の項目を空にするとデフォルトになる。

| 設定 | デフォルト | 意味 |
|---|---|---|
| `NOROSHI_IMAGE` | 必須 | ダイジェスト付きのイメージ参照 |
| `NOROSHI_GUILD_ID` | 必須 | Botが対応する唯一のDiscordサーバー |
| `NOROSHI_SERVER_LABEL` | 必須 | 通知とパネルに表示するゲームサーバー名 |
| `NOROSHI_HOST_TOKEN_FILE` | 必須 | トークンファイルのホスト上のパス |
| `NOROSHI_HOST_BACKUP_DIR` | 必須 | バックアップ用の既存ホストディレクトリ |
| `NOROSHI_DEFAULT_DELAY_SECONDS` | 30 | 討伐されたと仮定するまでの全体の待機時間。新しいサイクルにだけ適用される |
| `NOROSHI_PANEL_FEEDBACK_SECONDS` | 300 | パネル用チャンネルで、プレイヤー操作の結果をBotが削除するまでの秒数。10〜86400の整数で、それ以外の値ではBotは起動しない。無効にはできない |
| `NOROSHI_HISTORY_DAYS` | 90 | 置き換えられたサイクルと操作記録の保持日数 |
| `NOROSHI_BACKUP_DAYS` | 14 | 日次バックアップの保持日数（7以上） |
| `NOROSHI_LOG_LEVEL` | INFO | DEBUG、INFO、WARNING、ERRORのいずれか |

特殊な環境向けの設定がほかにもいくつかあり、`src/noroshi/runtime/config.py`で検証される。変更は`docker compose up --detach`で適用する。

**トークンの変更。** 所有者とモードを維持したままトークンファイルの内容を置き換え、`docker compose up --detach --force-recreate`を実行する。データには影響しない。漏えいの可能性がある場合は、先にDeveloper Portalでトークンをリセットする。

## 5. 稼働状態とログ

```bash
docker compose ps
docker compose exec noroshi python -m noroshi healthcheck
docker compose exec noroshi cat /tmp/health.json
docker compose logs --since 1h noroshi
docker stats --no-stream
```

ログは1行につき1つのJSONオブジェクトで、トークンは含まれない。ヘルスチェックは次の場合に問題を報告する。

- スケジューラーが60秒間処理を完了していない、または報告がそれだけ古い
- データベースを使用できない
- Discordに5分間接続できていない

「unhealthy」は診断結果であり、Dockerがこれを理由にコンテナを再起動することはない。トークンの拒否や、データベースが2分間使用できない状態などの致命的な障害では、プロセスは30秒待ってからエラーで終了し、Dockerが再び起動する。Discordの短い障害には、再起動せずに対応する。

| `health.json`の項目 | 意味 |
|---|---|
| `worker_at`、`gateway_at` | スケジューラーが最後に処理を完了した時刻、Discordに最後に接続していた時刻（UTCエポック秒） |
| `oldest_pending_warning_at` | まだ通知が届いていない最も古い通知期間の開始時刻 |
| `notifications_configured`、`dashboard_configured` | `/通知先`（`/channel`）と`/パネル`（`/panel`）が設定済みかどうか |
| `dashboard_problem` | パネルを更新できない理由。正常時は`null` |
| `commands_registered` | スラッシュコマンドがDiscordに受理されたかどうか |
| `last_backup_at`、`backup_problem` | 最新の日次バックアップと直近の失敗 |

### よくある問題

| 兆候 | 原因と対処 |
|---|---|
| ログに`configuration error`が出てコンテナが再起動する | メッセージに設定名が示される。トークンファイルの場合は、所有者10001とモード0400も確認する |
| `login was refused` | トークンが無効。上記の手順で置き換える |
| `commands cannot be registered` | Botが設定したサーバーに参加していないか、`applications.commands`なしで招待されている。再度招待すると、自動で登録される |
| `another Noroshi process is using this database` | 別のコンテナが同じボリュームを使用している。どちらかを停止する |
| `setup problem` | チャンネル、ロール、権限のいずれかが不足している。Discord側で修正する。再起動は不要 |
| 通知にメンションが付かない | ロールにメンションできない。2章を参照 |
| パネルが更新されない、またはピン留めされていない | パネル用チャンネルでのBotの権限を確認し、1分ほど待つ。直らない場合は`/パネル`または`/panel`をもう一度実行する。その間もコマンドと通知は動作する |
| `temporary message not deleted` | パネル用チャンネルの古い結果の削除をDiscordが拒否したか、Discordに接続できなかった。Botは削除を試み続ける。ログに`http_403`とある場合は、Botがそのチャンネルを再び見られるようにする |
| `the database file system does not support WAL mode` | `/data`がネットワークファイルシステム上にある。ローカルボリュームを使用する |
| `backup failed` | 多くの場合、バックアップディレクトリの所有者または空き容量の問題 |

## 6. バックアップ

Botは検証済みバックアップを毎日作成し、データベースの移行前にも必ず作成する。日次バックアップは設定した日数が過ぎると削除される。手動および移行前のバックアップは、運用担当者が削除するまで残る。Botの動作中に`noroshi.sqlite3`自体をコピーしてはならない。直近の変更がコピーに含まれないことがある。

```bash
# 追加のバックアップ（Botの動作中でも安全）
docker compose exec noroshi python -m noroshi backup

# バックアップの確認
docker compose run --rm noroshi verify-backup /backups/<file>
```

バックアップには、Discordのユーザー、チャンネル、ロールのIDと操作履歴が含まれる。ディレクトリを保護し、このホストを失うと困る場合は別のマシンにもコピーする。

### 復元

復元すると、タイマーはバックアップ時点に戻り、それ以降の報告は失われる。上書きは行わず、現在のファイルを先に別の場所へ移動する。

```bash
docker compose down             # --volumes は決して付けない
docker compose run --rm --entrypoint sh noroshi -c \
  'mkdir /data/before-restore && mv /data/noroshi.sqlite3* /data/before-restore/'
docker compose run --rm noroshi restore /backups/<file> /data/noroshi.sqlite3
docker compose up --detach
```

復元後の状態を確認できたら、`/data/before-restore`を削除する。練習するには、Botの動作中に別のパスへ復元する。使用中のデータには影響しない。

```bash
docker compose run --rm noroshi restore /backups/<file> /data/drill.sqlite3
docker compose run --rm noroshi verify-backup /data/drill.sqlite3
docker compose exec noroshi rm /data/drill.sqlite3
```

## 7. 更新とロールバック

1. 現在の`NOROSHI_IMAGE`の値を控える。これがロールバック先になる。そのイメージは削除しない。
2. 追加のバックアップを作成する（6章）。
3. `NOROSHI_IMAGE`をレビュー済みのダイジェストに変更し、`docker compose pull`と`docker compose up --detach`を実行する。Composeは古いコンテナを停止してから新しいコンテナを起動する。
4. 稼働状態とログを確認し、続いてDiscordでパネルと`/一覧`または`/list`を確認する。

ロールバックするには、以前のダイジェストに戻して`docker compose up --detach`を実行する。データベースのスキーマがアプリケーションより新しいというログが出た場合は、更新によってデータベースが変更されている。以前のイメージで`pre-migration`バックアップを復元する。

`docker compose down --volumes`は決して使用せず、ボリューム`noroshi_data`も削除しない。すべてのタイマーと設定が保存されている。

### 更新とロールバックのリハーサル

リハーサルでは、公開済みの2つのイメージ、一時的なデータ、架空のトークンを使用し、ネットワークには接続しない。Discordには接続せず、導入済みのBotにも影響しない。所要時間は数分である。導入するイメージと、それより古いイメージを選ぶ。復元も練習できるように、古いイメージはデータベースのスキーマも古いものが望ましい。

**`compose.yaml`を別のディレクトリにコピーしても、そのままでは実際のボリューム`noroshi_data`が使われる。** リハーサルと実際のデータを分けているのは、下記の`.env`のプロジェクト名だけである。実際の`.env`とトークンは決してコピーしない。

```bash
# リハーサル専用の新しいディレクトリに compose.yaml をコピーしておく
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

# 「network_mode: none」と「name: noroshi-drill_data」の両方が表示されること。表示されなければ中止する
docker compose config | grep -E 'network_mode|_data'
```

1. 古いイメージを起動し、見分けやすい値を保存する。数秒後に`healthy`と表示される。ネットワークがないため5分後には問題ありと表示されるが、ここでは支障ない。

   ```bash
   docker compose up --detach
   docker compose exec noroshi python -m noroshi healthcheck
   docker compose exec noroshi python -c "import sqlite3; c = sqlite3.connect('/data/noroshi.sqlite3'); c.execute('UPDATE guild_settings SET notification_role_id = 4242'); c.commit()"
   ```

2. 更新：この`.env`の`NOROSHI_IMAGE`を、導入するイメージに変更する。保存した値が`[(4242,)]`と表示されること。スキーマが変わった場合は、`pre-migration`バックアップも作成されている。

   ```bash
   docker compose up --detach
   docker compose exec noroshi python -m noroshi healthcheck
   docker compose exec noroshi python -c "import sqlite3; print(sqlite3.connect('/data/noroshi.sqlite3').execute('SELECT notification_role_id FROM guild_settings').fetchall())"
   docker compose exec noroshi ls /backups
   ```

3. ロールバック：`NOROSHI_IMAGE`を古いイメージに戻し、`docker compose up --detach`を実行する。`docker compose logs noroshi`に、データベースのスキーマがアプリケーションより新しいと表示された場合は、このディレクトリで、6章の手順に従って`pre-migration`バックアップを復元する。その後、ヘルスチェックと保存した値の確認を繰り返す。
4. 後片付けをして、ディレクトリを削除する（バックアップの所有者はBotのユーザーなので、`sudo`が必要）。ほかのボリュームに影響しないように、ボリューム名を明示する。

   ```bash
   docker compose down
   docker volume rm noroshi-drill_data
   ```

## 8. 日次監査

既存のインフラ監査に追加する、読み取り専用の確認項目の例：

- コンテナの状態、ヘルス、再起動回数：`docker inspect --format '{{.State.Health.Status}} {{.RestartCount}}' noroshi-noroshi-1`
- 最新の`noroshi-daily-*.sqlite3`ファイルの経過時間：26時間未満
- Dockerボリュームとバックアップディレクトリの空き容量
- 直近1日の`WARNING`、`ERROR`、`CRITICAL`の行
- ホストの時刻同期

監査は再起動ポリシーの代わりにはならない。

## 9. 既知の制限

- Discordとデータベースを一度に更新することはできない。通知の送信からその記録までの間にプロセスが強制終了されると、同じ通知が2回届くことがある。通常の再起動では発生しない。
- 5分間の通知期間全体にわたる障害の後に、逃した通知を遅れて送ることはない。
- 再起動すると、表示中の確認操作（有効期間120秒）は無効になる。プレイヤーは最初からやり直せばよい。パネルのボタンと時刻入力画面は引き続き使用できる。
- パネル用チャンネルに出る討伐、時刻修正、未出現の結果は、パネルが見えるように5分後に消える（`NOROSHI_PANEL_FEEDBACK_SECONDS`）。それ以外はすべて残る。通知、管理者向けのお知らせと管理操作の結果、パネル自体、ほかの人のメッセージ、ほかのチャンネルのすべてのメッセージが該当する。データベース内の履歴には影響しない。
- BotまたはDiscordの停止中に期限が来た削除は、復旧後に行われる。パネルを移動した後も同じである。失敗した削除は、最初は30秒後、その後は徐々に間隔を広げて（最長1時間）、メッセージがなくなるまで繰り返す。結果の投稿からその記録までの間にプロセスが強制終了されると、そのメッセージは残るため、手動で削除する。

## 10. 開発

必要なもの：[uv](https://docs.astral.sh/uv/)、およびコンテナテスト用のDocker。テストは擬似的な時計とDiscordを使用するため、トークンは不要で、何も送信しない。

```bash
uv sync --locked
uv run ruff format --check . && uv run ruff check . && uv run mypy
uv run pytest -m "not container"

docker build --tag noroshi:test .
NOROSHI_TEST_IMAGE=noroshi:test uv run pytest -m container
```

CIは、すべてのプッシュとプルリクエストで同じ検査を実行する。`main`ではその後、linux/amd64とlinux/arm64向けのイメージをGitHub Container Registryに公開する。CIはどのホストにもアクセスできず、デプロイも行わない。パッケージは公開されているため、ホストはログインせずにイメージを取得できる。

**依存関係。** `uv lock --upgrade`で、ロックされたパッケージを更新する。`Dockerfile`のベースイメージと`.github/workflows/ci.yml`のアクションは、ダイジェストまたはコミットで固定されている。固定値は、バージョンのコメントまたはタグと一緒に更新する。

**データベースの変更。** `src/noroshi/storage/migrations/`に、番号を付けた新しいファイルを追加する。公開済みのファイルは決して編集しない。アプリケーションが変更を検出し、起動を拒否する。
