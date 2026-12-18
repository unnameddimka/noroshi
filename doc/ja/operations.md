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
2. 特権インテントは、すべて無効のままにする。唯一の例外は、任意の名前検索（下記）に使うMessage Contentである。所有者だけがBotを招待できるようにする場合は、「Public Bot」を無効にする。
3. スコープ`bot`と`applications.commands`、および次の権限を指定してBotを招待する：チャンネルを見る、メッセージを送信、埋め込みリンク、メッセージ履歴を読む、メッセージをピン留め。管理者権限は不要である。
4. 通知用チャンネルとパネル用チャンネルでも、Botにこれらの権限があることを確認する。「メッセージをピン留め」が必要なのはパネル用チャンネルだけである。通知でパネルが流れないように、チャンネルを分けることを推奨する。同じチャンネルを両方に使うこともできる。
5. ロールへメンションする場合は、通知用ロールの「このロールに対して@mentionを許可する」を有効にする。無効の場合、通知はメンションなしで送信される。
6. サーバーIDをコピーする（開発者モードでサーバーを右クリック）。

**任意：名前検索。** 有効にすると、メンバーはセレクターの代わりに、パネル用チャンネルにボス名を入力できる（仕様書3.5節）。初期状態では無効である。承認を得た場合にだけ、次の順序で有効にする。

1. Developer PortalのBotで、特権インテント**Message Content Intent**を有効にする。
2. パネル用チャンネルだけで、チャンネルの権限上書きによりBotに**メッセージの管理**を許可する。サーバー全体には決して付与しない。この権限がないと検索は無効のままで、設定チェックが`direct search lacks permissions: manage_messages`を報告する。
3. `NOROSHI_DIRECT_SEARCH=true`を設定し（4章）、`docker compose up --detach`を実行する。

Botは、見えるすべてのチャンネルの新しいメッセージを受け取るようになるが、処理するのは現在のパネル用チャンネルにメンバーが送った短いプレーンなメッセージだけである。その本文を保存することも、ログに記録することもない。メンバーの名前メッセージを削除するのは、そのメンバー本人が返信からボスを開いた後だけである。検索を無効にするには、`NOROSHI_DIRECT_SEARCH=false`にして再起動し、その後インテントを無効にして権限上書きを削除する。Discordがインテントを拒否した場合、Botはそれを一度ログに記録して検索を無効にし、設定が修正されるまで検索なしで動作を続ける。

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
| `/登録` `名前` `リスポーン時間` `出現予定` [`討伐待機秒数`] [`初回出現時間`] [`リセット対象`] | `/add` `name` `respawn_hours` `appearance_time` [`defeat_delay_seconds`] [`initial_delay_hours`] [`maintenance_included`] | 管理者 |
| `/編集` `ボス` [`名前`] [`リスポーン時間`] [`討伐待機秒数`] [`デフォルトに戻す`] [`初回出現時間`] [`初回時間を未設定に`] [`リセット対象`] | `/edit` `boss` [`name`] [`respawn_hours`] [`defeat_delay_seconds`] [`reset_delay`] [`initial_delay_hours`] [`clear_initial_delay`] [`maintenance_included`] | 管理者 |
| `/削除` `ボス` | `/remove` `boss` | 管理者 |
| `/通知先` `チャンネル` | `/channel` `channel` | 管理者 |
| `/通知ロール` [`ロール`] | `/role` [`role`] | 管理者 |
| `/パネル` `チャンネル` | `/panel` `channel` | 管理者 |
| `/リセット` `メンテ終了日時` | `/reset` `maintenance_end` | 管理者 |
| `/ヘルプ` | `/help` | 全員 |

時刻は日本時間で、`21:30`または`2026-12-31 21:30`の形式で入力する。`/missed`は「ボスが出現しなかった」という意味であり、「グループが見逃した」という意味ではない。実行すると、討伐または新しい時刻が入力されるまで、そのボスのタイマーと通知が停止する。

`/reset`（パネルのボタン「メンテナンスリセット」も同じ）には、ゲームメンテナンスの実際の終了日時を、日付を含めて入力する。未来の日時は指定できない。プレビューと確定の後、対象のすべてのボスに、最初の出現予定「メンテナンス終了＋初回出現時間」を一度に設定する。初回出現時間0も有効である。初回出現時間が不明なボスは「初回出現時刻未設定」と表示され、討伐、時刻修正、または初回出現時間が入力されるまで通知されない。対象外のボスと、メンテナンス終了後の討伐が報告済みのボスは変わらない。同じ終了日時を繰り返しても何も変わらず、最後に適用した日時より前の日時は拒否される。

### ボスデータの照合

ボスデータ（名前、リスポーン時間、初回出現時間、リセット対象）は、管理者用コマンドでだけ変更する。インポート機能やデータベースの直接編集はない。公式の時刻表など外部の資料と一度だけ照合する場合は、次の手順で行う。

1. 資料、その日付、ゲームサーバーを確認し合う。比較は保護された場所で行い、このリポジトリやCIでは行わない。
2. 現在の状態を、`/list`とパネルの各ボスのカードから、ボスごと・項目ごとに比較する。資料のダッシュや空欄は「不明」を意味し、決して0ではない。
3. 差分を、レビューできる一覧として書き出す：ボス、項目、現在の値、提案する値、資料、理由。変更しない項目と不明な項目も明記し、より確かなローカルの値は維持する。
4. 差分の承認を得る。その後、バックアップを作成して確認する（6章）。
5. 承認された変更だけを、ボスごとに`/edit`で適用する（合意した顔ぶれの変更には`/add`または`/remove`）。リスポーン時間、初回出現時間、リセット対象を変更しても、進行中のタイマーは動かない。初回出現時間とリセット対象を使うのは次のリセットだけである。
6. 結果を`/list`とカードで差分と照らし合わせる。データを変更しただけの理由で`/reset`を実行しない。

想定した開始状態と異なる点があれば、作業を止めて指示を仰ぐ。すべての変更は監査履歴に残る。変更を取り消すには、以前の値を同じ方法で適用する。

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
| `NOROSHI_DIRECT_SEARCH` | false | `true`でパネル用チャンネルの名前検索を有効にする。Message Contentインテントと、パネル用チャンネルでのメッセージの管理権限が必要（2章）。true/false、1/0、yes/no、on/off以外の値では起動しない |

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
| `direct_search` | `disabled`、`active`、`missing_permissions`（パネル用チャンネルで権限が得られるまで検索は無効）、`intent_denied`（DiscordがMessage Contentを拒否した）のいずれか。検索が制限されていても、Botは不健全とはみなされない |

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
| `Discord refused the Message Content intent` | `NOROSHI_DIRECT_SEARCH`がtrueだが、Developer Portalでインテントが有効になっていない。検索は無効で、それ以外はすべて動作する。インテントを有効にして再起動するか、スイッチをfalseにする |
| `direct search lacks permissions` / `direct search is unavailable in the panel channel` | パネル用チャンネルでBotにメッセージの管理（または表示されたほかの権限）がない。そのチャンネルだけで付与する |
| `selected query left in place` | メンバーの名前メッセージを削除しなかった。編集またはピン留めされた、パネルが移動した、または削除が失敗し続けた（10回まで）ためである。ほかには影響しない |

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

メンテナンスリセットと名前検索を含むリリースでは、データベースのマイグレーション3と4が追加される。すべてのボス、タイマー、通知、履歴は維持され、既存のボスは「リセット対象」かつ「初回出現時間不明」になる。このリリースより前のイメージはマイグレーション後のデータベースを拒否するため、それより前に戻すには`pre-migration`バックアップが必要であり、更新後に記録した内容は失われる。

`docker compose down --volumes`は決して使用せず、ボリューム`noroshi_data`も削除しない。すべてのタイマーと設定が保存されている。

### 更新とロールバックのリハーサル

リハーサルでは公開済みの2つのイメージ、一時データ、架空のトークン、ネットワークを無効にしたコンテナを使用する。イメージ取得には引き続きホストのネットワークを使用する。導入するイメージと、それより古いレビュー済みイメージを選ぶ。復元の練習のため、古いイメージはDBスキーマも古いものが望ましい。これは範囲を限定した逐次保守訓練であり、ステージングサービスではない。

**本番の.envやトークンをコピーせず、リハーサルで指定なしの `docker compose` コマンドを使用しない。** Composeの変数展開ではシェル環境変数が.envより優先される。Composeファイルをコピーしただけでは、本番プロジェクト、ボリューム、バックアップディレクトリ、トークンファイルが選ばれる可能性がある。

対象ローカルDockerホスト（デフォルトのローカルDockerコンテキスト）で専用のBashセッションを使用する。以下のガードは運用担当者のPython 3標準ライブラリを使用し、Noroshiの新たな実行時依存関係ではない。開始前に必要なツールを確認し、エラーがあれば中止する。レビュー済みcompose.yamlのあるディレクトリから開始し、以前の訓練用ディレクトリを再利用せず、新しいディレクトリと一意なプロジェクト名を作る。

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

新しい.envの旧イメージの仮の値を、選択した完全な不変ダイジェストに置き換える。以下のコマンドは継承された環境変数を意図的に除去し、ローカルDockerコンテキストを選択し、プロジェクト名、ディレクトリ、環境ファイル、両Composeファイルを明示する。ガードは各Compose操作の前に、実際に解決されたプロジェクト、ボリューム、バックアップとトークンのパス、ネットワーク、架空のギルドを検証する。想定外の設定なら実行を拒否する。ガードを迂回しない。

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

1. 古いイメージを起動し、識別しやすい値を保存する。ヘルスチェックの準備完了を待つ。ネットワークがないため5分後には想定どおりDiscord接続の問題が表示される。最初のヘルスチェックがまだ準備完了していない場合は、待ってから再実行し、確認後に進む。

```bash
drill pull
drill up --detach
drill exec noroshi python -m noroshi healthcheck
drill exec noroshi python -c "import sqlite3; c = sqlite3.connect('/data/noroshi.sqlite3'); c.execute('UPDATE guild_settings SET notification_role_id = 4242'); c.commit()"
```

2. 更新：訓練用.envのNOROSHI_IMAGEだけを導入対象のレビュー済みイメージに変更する。照会結果が`[(4242,)]`であることを確認する。スキーマが変わった場合はpre-migrationバックアップも必要である。上記と同様にヘルスチェックの準備完了を待つ。

```bash
drill pull
drill up --detach
drill exec noroshi python -m noroshi healthcheck
drill exec noroshi python -c "import sqlite3; print(sqlite3.connect('/data/noroshi.sqlite3').execute('SELECT notification_role_id FROM guild_settings').fetchall())"
drill exec noroshi ls /backups
```

3. ロールバック：NOROSHI_IMAGEを古いダイジェストに戻して`drill up --detach`を実行し、`drill logs noroshi`を確認する。古いイメージが新しいスキーマを拒否した場合は停止し、この訓練自身のpre-migrationバックアップを下記コマンドの実ファイル名に置き換えて復元する。第6章の指定なしのComposeコマンドは使用しない。その後、ヘルスチェックと4242の照会を繰り返す。

```bash
drill down
drill run --rm --entrypoint sh noroshi -c \
  'mkdir /data/before-restore && mv /data/noroshi.sqlite3* /data/before-restore/'
drill run --rm noroshi restore /backups/REPLACE_WITH_PRE_MIGRATION_FILENAME /data/noroshi.sqlite3
drill up --detach
```

4. 訓練のリソースのみを片付ける。削除前にボリュームのComposeプロジェクトラベルを検証する。証拠を保持し、一意な一時ディレクトリが不要になったら削除する。UID 10001の所有ファイルにはsudoを使用する。本番ボリュームやバックアップディレクトリを決して削除しない。

```bash
drill down || exit 1
volume="${DRILL_PROJECT}_data"
owner=$(drill_docker volume inspect --format '{{ index .Labels "com.docker.compose.project" }}' "$volume") || exit 1
[ "$owner" = "$DRILL_PROJECT" ] || { echo "Unexpected volume owner; stop."; exit 1; }
drill_docker volume rm "$volume"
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
- メンテナンスリセットは、変更するボスについてすでに送信中の通知を取り消せない。ボスの最後のリセットより前の討伐は拒否される。リセット自体を元に戻す機能はないため、必要に応じて個々のボスを後から修正する。
- 名前検索：返信とそのボタンは120秒間有効で、再起動やパネルの移動で期限切れになる。その場合、メンバーはもう一度名前を入力する。名前メッセージを削除するのは、送った本人がボスを開いた後で、かつ現在のパネル用チャンネルにある、編集もピン留めもされていない同じメッセージである場合だけである。Discordには条件付き削除がないため、最後の確認から削除までの一瞬に編集やピン留めが行われる可能性は排除できない。開かれなかった名前メッセージは残る。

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
