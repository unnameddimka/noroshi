"""All Japanese wording shown to players and administrators.

Functions return plain strings; nothing here talks to Discord. Boss names are escaped by the
caller through `safe()` wherever Markdown is interpreted.
"""

from __future__ import annotations

from typing import Final

import discord

from noroshi.application.model import (
    BossView,
    Committed,
    ConfirmationNeeded,
    CorrectEstimate,
    DeleteBoss,
    ReportDefeat,
    ReportNonAppearance,
)
from noroshi.domain.errors import Invalid
from noroshi.domain.intervals import format_hours
from noroshi.domain.limits import CONFIRMATION_SECONDS, MAX_DELAY_SECONDS, MAX_NAME_LENGTH
from noroshi.domain.schedule import Reason, State
from noroshi.domain.timeinput import format_jst

PROBABLE: Final = "推定（討伐未確認）"

STATES: Final = {
    State.EXPECTED: "出現予定",
    State.POSSIBLY_APPEARED: "出現の可能性あり・要確認",
    State.NOT_APPEARED: "未出現（報告済み）",
    State.UNRESOLVED: "初回出現時刻未設定",
}
UNKNOWN_TIME: Final = "未設定"
MAINTENANCE_FORMAT: Final = "「2026-12-23 15:00」の形式（日本時間・24時間表記、日付も必須）"

TIME_FORMATS: Final = "「21:30」または「2026-12-31 21:30」の形式（日本時間・24時間表記）"

INVALID: Final = {
    Invalid.TIME_FORMAT: f"時刻を読み取れませんでした。{TIME_FORMATS}で入力してください。",
    Invalid.TIME_RANGE: "扱える日時の範囲を超えています。日付とリスポーン時間を確認してください。",
    Invalid.DEFEAT_IN_FUTURE: "討伐時刻に未来の日時は指定できません。",
    Invalid.INTERVAL: (
        "リスポーン時間は、0より大きく8760以下の時間数で入力してください（例：12、1.5）。"
        "秒単位に換算して割り切れる値だけ使えます。"
    ),
    Invalid.DELAY: f"討伐待機秒数は1〜{MAX_DELAY_SECONDS}の整数で入力してください。",
    Invalid.DELAY_CONFLICT: "「討伐待機秒数」と「デフォルトに戻す」は同時に指定できません。",
    Invalid.NAME_EMPTY: "ボスの名前を入力してください。",
    Invalid.NAME_TOO_LONG: f"ボスの名前は{MAX_NAME_LENGTH}文字以内で入力してください。",
    Invalid.NAME_CHARACTERS: "ボスの名前に改行や制御文字は使えません。",
    Invalid.NAME_DUPLICATE: "同じ名前のボスがすでに登録されています。",
    Invalid.NOTHING_TO_EDIT: "変更する項目を1つ以上指定してください。",
    Invalid.NOT_YET_EXPECTED: (
        "まだ出現予定時刻になっていないため、未出現として報告できません。"
        "予定時刻が違う場合は「時刻修正」を使ってください。"
    ),
    Invalid.ALREADY_SUSPENDED: (
        "このボスはすでに未出現として報告されています。"
        "「討伐」または「時刻修正」で追跡を再開できます。"
    ),
    Invalid.NO_ESTIMATE: (
        "このボスはメンテナンス後の初回出現時刻が未設定のため、未出現は報告できません。"
        "「討伐」または「時刻修正」で追跡を再開してください。"
    ),
    Invalid.INITIAL_DELAY: (
        "初回出現時間は、0以上8760以下の時間数で入力してください（例：0、1.5）。"
        "秒単位に換算して割り切れる値だけ使えます。"
    ),
    Invalid.INITIAL_DELAY_CONFLICT: (
        "「初回出現時間」と「初回時間を未設定に」は同時に指定できません。"
    ),
    Invalid.MAINTENANCE_FORMAT: (
        f"メンテナンス終了日時を読み取れませんでした。{MAINTENANCE_FORMAT}で入力してください。"
    ),
    Invalid.MAINTENANCE_IN_FUTURE: (
        "メンテナンス終了日時に未来の日時は指定できません。実際に終了した日時を入力してください。"
    ),
    Invalid.MAINTENANCE_BEFORE_LAST: (
        "前回リセットしたメンテナンス終了日時より前の日時は指定できません。"
        "誤ってリセットした場合は、各ボスの「討伐」「時刻修正」や初回出現時間の設定で直してください。"
    ),
    Invalid.DEFEAT_BEFORE_MAINTENANCE: (
        "討伐時刻が、このボスに適用されたメンテナンス終了日時より前です。"
        "メンテナンス前の討伐では追跡を更新できません。予定を直す場合は「時刻修正」を使ってください。"
    ),
}

REASONS: Final = {
    Reason.EARLY_DEFEAT: "討伐時刻が現在の出現予定時刻より前です。",
    Reason.NOT_AFTER_LAST_DEFEAT: "すでに登録されている最後の討伐時刻と同じか、それより前です。",
    Reason.CORRECTION: "現在の出現予定時刻を置き換えます。",
    Reason.NON_APPEARANCE: (
        "未出現を報告すると、討伐または時刻修正が登録されるまで、"
        "このボスの自動更新と通知が止まります。"
    ),
    Reason.DELETION: "このボスの追跡と通知を終了し、一覧から削除します。",
}

NOT_ALLOWED: Final = "この操作を行う権限がないか、このサーバーでは使用できません。"
ADMIN_ONLY: Final = "この操作は「サーバー管理」権限を持つ管理者だけが行えます。"
NOT_YOURS: Final = (
    "この操作画面は別の人のものです。自分でパネルまたはコマンドから操作してください。"
)
BOSS_GONE: Final = "このボスは見つかりませんでした。削除された可能性があります。"
STALE: Final = (
    "操作中にほかの変更が登録されたか、次の出現回に進んだため、実行しませんでした。"
    "最新の状態を確認して、もう一度操作してください。"
)
CONFIRMATION_GONE: Final = (
    "確認の有効期限が切れたか、すでに処理されています。変更は行っていません。"
    "必要な場合は、もう一度最初から操作してください。"
)
DASHBOARD_CHANGED: Final = (
    "同時に別のパネルが作成されたため、この操作は取り消しました。現在のパネルを確認してください。"
)
OLD_PANEL: Final = "このパネルは現在使われていません。新しいパネルかコマンドを使ってください。"
DUPLICATE: Final = "この操作はすでに処理されています。"
UNCHANGED: Final = "すでに同じ内容で登録されているため、変更はありません。"
CANCELLED: Final = "キャンセルしました。変更は行っていません。"
DONE: Final = "✅ 登録しました。"
FAILED: Final = (
    "処理中に問題が発生しました。反映されたかどうかを「/一覧」で確認してから、"
    "もう一度お試しください。"
)
BAD_OPTION: Final = "指定された内容を確認できませんでした。候補から選び直してください。"
NO_BOSSES: Final = "登録されているボスはありません。管理者が「/登録」で追加できます。"
PANEL_MOVED: Final = "このパネルは使われなくなりました。新しいパネルを利用してください。"

CONFIRM_BUTTON: Final = "確定する"
CANCEL_BUTTON: Final = "キャンセル"


def safe(text: str) -> str:
    """Make user-supplied text inert in Markdown and mentions."""
    return discord.utils.escape_markdown(discord.utils.escape_mentions(text))


def estimate(expected_at: int | None, probable: bool) -> str:
    """A time estimate. The probable label is part of it so that no display can omit it."""
    if expected_at is None:
        return UNKNOWN_TIME
    return f"{format_jst(expected_at)} — {PROBABLE}" if probable else format_jst(expected_at)


def countdown(boss: BossView, now: int) -> str:
    """Remaining time of a future estimate; empty for anything else."""
    if boss.expected_at is None or boss.expected_at <= now:
        return ""
    return remaining(boss.expected_at - now)


def initial_delay(seconds: int | None) -> str:
    return UNKNOWN_TIME if seconds is None else format_hours(seconds) if seconds else "0時間"


def maintenance_settings(boss: BossView) -> str:
    included = "対象" if boss.maintenance_included else "対象外"
    return f"メンテナンスリセット：{included}　初回出現時間：{initial_delay(boss.initial_delay_seconds)}"


def remaining(seconds: int) -> str:
    """Countdown to the minute. Callers never pass elapsed estimates; nothing goes negative."""
    minutes = seconds // 60
    if minutes < 1:
        return "1分未満"
    days, minutes = divmod(minutes, 1440)
    hours, minutes = divmod(minutes, 60)
    parts = [(days, "日"), (hours, "時間"), (minutes, "分")]
    return "".join(f"{value}{unit}" for value, unit in parts if value)


def about(seconds: int) -> str:
    """Rounded countdown for alerts, which are sent a few seconds into a minute."""
    return "1分未満" if seconds < 60 else f"約{(seconds + 30) // 60}分"


def delay(boss: BossView) -> str:
    origin = "全体の設定" if boss.delay_override_seconds is None else "個別設定"
    return f"{boss.effective_delay_seconds}秒（{origin}）"


def summary_line(boss: BossView) -> str:
    """One boss in a list: estimate, or state and the estimate it refers to."""
    when = estimate(boss.expected_at, boss.probable)
    if boss.state is State.EXPECTED:
        return f"**{safe(boss.name)}**：{when}"
    if boss.unresolved:
        return f"**{safe(boss.name)}**：{STATES[boss.state]}"
    return f"**{safe(boss.name)}**：{STATES[boss.state]}（予定時刻：{when}）"


def list_line(boss: BossView, now: int) -> str:
    line = f"{summary_line(boss)}\n　リスポーン：{format_hours(boss.respawn_seconds)}"
    if boss.state is State.EXPECTED:
        line += f"　残り：{countdown(boss, now)}"
    return line


def next_boss(boss: BossView, now: int) -> str:
    return (
        f"⏰ 次のボス：**{safe(boss.name)}**\n"
        f"出現予定：{estimate(boss.expected_at, boss.probable)}\n"
        f"残り：{countdown(boss, now)}"
    )


def no_next_boss(unresolved: int) -> str:
    if unresolved:
        return (
            "これから出現予定のボスはありません。"
            f"確認待ち・未出現のボスが{unresolved}体あります。「/一覧」で確認してください。"
        )
    return f"これから出現予定のボスはありません。{NO_BOSSES}"


def card(boss: BossView, now: int) -> str:
    """The individual view."""
    lines = [f"状態：{STATES[boss.state]}"]
    if boss.state is State.EXPECTED:
        lines.append(f"出現予定：{estimate(boss.expected_at, boss.probable)}")
        lines.append(f"残り：{countdown(boss, now)}")
    elif not boss.unresolved:
        lines.append(f"予定時刻：{estimate(boss.expected_at, boss.probable)}")
    if boss.state is State.POSSIBLY_APPEARED:
        lines.append(
            "討伐の報告を待っています。"
            f"予定時刻から{boss.cycle_delay_seconds}秒以内に報告がない場合は、"
            "討伐されたものと仮定して次回の推定時刻に進みます。"
        )
    if boss.state is State.NOT_APPEARED:
        lines.append("自動更新と通知は停止中です。討伐または時刻修正の登録で再開します。")
    if boss.unresolved:
        lines.append(UNRESOLVED_NOTE)
    if boss.maintenance_anchor is not None:
        lines.append(f"適用済みのメンテナンス終了：{format_jst(boss.maintenance_anchor)}")
    lines.append(f"リスポーン時間：{format_hours(boss.respawn_seconds)}")
    lines.append(f"討伐待機：{delay(boss)}")
    lines.append(maintenance_settings(boss))
    if boss.last_defeat_at is not None:
        lines.append(f"最後に報告された討伐：{format_jst(boss.last_defeat_at)}")
    return "\n".join(lines)


UNRESOLVED_NOTE: Final = (
    "メンテナンス後の初回出現時間が未設定のため、出現予定はなく、自動更新と通知も行いません。"
    "討伐の報告、時刻修正、または管理者による初回出現時間の設定で追跡を再開します。"
)


def confirmation(needed: ConfirmationNeeded) -> str:
    """Why confirmation is needed, with the old and the proposed values."""
    boss = needed.boss
    lines = [f"対象：**{safe(boss.name)}**"]
    lines += [f"⚠️ {REASONS[reason]}" for reason in Reason if reason in needed.reasons]
    if boss.state is State.NOT_APPEARED:
        current = f"{STATES[boss.state]}（予定時刻：{estimate(boss.expected_at, boss.probable)}）"
    elif boss.unresolved:
        current = STATES[boss.state]
    else:
        current = estimate(boss.expected_at, boss.probable)
    lines.append("")
    match needed.action:
        case ReportDefeat(at=at):
            lines.append(f"討伐時刻：{format_jst(at.instant)}")
            if boss.last_defeat_at is not None:
                lines.append(f"登録済みの最後の討伐：{format_jst(boss.last_defeat_at)}")
            lines.append(f"変更前の出現予定：{current}")
            lines.append(f"変更後の出現予定：{format_jst(needed.proposed_at or 0)}")
        case CorrectEstimate(expected_at=expected_at):
            lines.append(f"変更前の出現予定：{current}")
            lines.append(f"変更後の出現予定：{format_jst(expected_at)}")
        case ReportNonAppearance():
            target = estimate(needed.target_at or 0, needed.target_probable)
            lines.append(f"未出現として報告する出現回：{target}")
            lines.append(f"変更前の出現予定：{current}")
            lines.append(f"変更後の状態：{STATES[State.NOT_APPEARED]}")
        case DeleteBoss():
            lines.append(f"現在の出現予定：{current}")
    lines.append("")
    lines.append(f"{CONFIRMATION_SECONDS}秒以内に選択してください。")
    return "\n".join(lines)


def committed(done: Committed, user_id: int) -> str:
    """Public feedback. The mention only names the player; nobody is notified."""
    boss = done.boss
    name, who = f"**{safe(boss.name)}**", f"（<@{user_id}>）"
    following = f"次回の出現予定：{estimate(boss.expected_at, boss.probable)}"
    match done.action:
        case ReportDefeat(at=at):
            return f"⚔️ {name} の討伐を登録しました{who}\n討伐時刻：{format_jst(at.instant)}\n{following}"
        case CorrectEstimate(expected_at=expected_at):
            text = f"🕒 {name} の出現予定を修正しました{who}\n入力された時刻：{format_jst(expected_at)}"
            return f"{text}\n{following}"
        case ReportNonAppearance():
            return (
                f"🚫 {name} の未出現を登録しました{who}\n"
                f"対象の出現回：{estimate(boss.expected_at, boss.probable)}\n"
                "討伐または時刻修正が登録されるまで、自動更新と通知を停止します。"
            )
        case DeleteBoss():
            return f"🗑️ {name} を一覧から削除しました{who}"


def registered(boss: BossView, entered_at: int, user_id: int) -> str:
    return (
        f"🆕 **{safe(boss.name)}** を登録しました（<@{user_id}>）\n"
        f"入力された出現予定：{format_jst(entered_at)}\n"
        f"出現予定：{estimate(boss.expected_at, boss.probable)}\n"
        f"リスポーン時間：{format_hours(boss.respawn_seconds)}　討伐待機：{delay(boss)}\n"
        f"{maintenance_settings(boss)}"
    )


def edited(before: BossView, after: BossView, user_id: int) -> str:
    lines = [f"✏️ **{safe(after.name)}** の設定を変更しました（<@{user_id}>）"]
    if before.name != after.name:
        lines.append(f"名前：{safe(before.name)} → {safe(after.name)}")
    if before.respawn_seconds != after.respawn_seconds:
        old, new = format_hours(before.respawn_seconds), format_hours(after.respawn_seconds)
        lines.append(f"リスポーン時間：{old} → {new}（次の計算から適用）")
    if before.delay_override_seconds != after.delay_override_seconds:
        lines.append(f"討伐待機：{delay(before)} → {delay(after)}（次の出現回から適用）")
    if before.maintenance_included != after.maintenance_included:
        old, new = ("対象" if b.maintenance_included else "対象外" for b in (before, after))
        lines.append(f"メンテナンスリセット：{old} → {new}（次のリセットから適用）")
    if before.initial_delay_seconds != after.initial_delay_seconds:
        old = initial_delay(before.initial_delay_seconds)
        new = initial_delay(after.initial_delay_seconds)
        lines.append(f"初回出現時間：{old} → {new}（次のリセットから適用）")
    if before.unresolved and not after.unresolved and after.maintenance_anchor is not None:
        lines.append(
            f"メンテナンス終了（{format_jst(after.maintenance_anchor)}）をもとに出現予定を設定しました："
            f"{estimate(after.expected_at, after.probable)}"
        )
    elif after.unresolved:
        lines.append(f"現在の状態は変わりません：{STATES[after.state]}")
    else:
        lines.append(
            f"現在の出現予定は変わりません：{estimate(after.expected_at, after.probable)}\n"
            "必要な場合は「/時刻修正」で変更してください。"
        )
    return "\n".join(lines)


def choose_from(names: list[str], more: bool) -> str:
    if not names:
        return "一致するボスが見つかりませんでした。入力候補から選んでください。"
    listed = "、".join(safe(name) for name in names)
    suffix = " ほか" if more else ""
    return f"ボスを1体に特定できませんでした。入力候補から選んでください。\n候補：{listed}{suffix}"


def alert(name: str, expected_at: int, probable: bool, server: str, now: int) -> str:
    return (
        "🔔 ボス出現予定のお知らせ\n"
        f"ボス：{safe(name)}\n"
        f"出現予定：{estimate(expected_at, probable)}\n"
        f"サーバー：{safe(server)}\n"
        f"残り：{about(expected_at - now)}"
    )


PERMISSIONS: Final = {
    "view_channel": "チャンネルを見る",
    "send_messages": "メッセージを送信",
    "embed_links": "埋め込みリンク",
    "read_message_history": "メッセージ履歴を読む",
    "pin_messages": "メッセージをピン留め",
}


def missing_permissions(channel_id: int, names: list[str]) -> str:
    listed = "、".join(f"「{PERMISSIONS[name]}」" for name in names)
    return f"<#{channel_id}> でBotに必要な権限が不足しています：{listed}\n権限を追加してから、もう一度実行してください。"


def notification_channel_set(channel_id: int) -> str:
    return f"✅ 通知先を <#{channel_id}> に設定しました。出現予定の5分前にお知らせします。"


def role_set(role_id: int, mentionable: bool) -> str:
    text = f"✅ 通知時に <@&{role_id}> へメンションします。"
    if not mentionable:
        text += (
            "\n⚠️ 現在、Botはこのロールにメンションできません。"
            "ロールの設定で「このロールに対して@mentionを許可する」を有効にしてください。"
            "それまではメンションなしで通知します。"
        )
    return text


ROLE_CLEARED: Final = "✅ 通知時のロールメンションを解除しました。通知は引き続き送信します。"
ROLE_INVALID: Final = "@everyone は指定できません。通知用のロールを選んでください。"


def panel_created(channel_id: int, pinned: bool) -> str:
    text = f"✅ <#{channel_id}> にパネルを作成しました。"
    if not pinned:
        text += "\n⚠️ ピン留めできませんでした。「メッセージをピン留め」の権限を確認してください。"
    return text


def panel_degraded(channel_id: int) -> str:
    return (
        f"⚠️ 管理者の方へ：<#{channel_id}> のパネルを更新できません。"
        "Botの権限とチャンネルを確認し、必要なら「/パネル」で作り直してください。"
        "タイマーと通知は動作しています。"
    )


HELP: Final = [
    (
        "基本の使い方",
        "ピン留めされたパネルでボスを選ぶと、討伐の登録や時刻の修正ができます。"
        "パネルが使えないときは、次のコマンドを使ってください。\n"
        "コマンドは日本語名と英語名のどちらでも同じように使えます。\n"
        "パネルのチャンネルに出る討伐・時刻修正・未出現の登録結果は、しばらくすると自動で消えます。",
    ),
    (
        "みんなが使えるコマンド",
        "`/次のボス` `/next` 次に出現予定のボスと残り時間\n"
        "`/一覧` `/list` すべてのボスの予定と状態\n"
        "`/討伐` `/defeat` 討伐を登録（時刻を省略すると今）\n"
        "`/時刻修正` `/correct` 次の出現予定を入力し直す\n"
        "`/未出現` `/missed` 予定時刻に出現しなかったことを報告\n"
        "`/ヘルプ` `/help` この説明",
    ),
    (
        "時刻の入力方法（日本時間）",
        "`21:30` または `2026-12-31 21:30` の形式で入力します。\n"
        "・討伐時刻の `21:30` は、直近に過ぎた21:30です。\n"
        "・出現予定の `21:30` は、次に来る21:30です（翌日になることもあります）。\n"
        "・それ以外の日や、過去の出現予定は、日付も入力してください。\n"
        "登録時に、日付を含む時刻を表示します。",
    ),
    (
        f"「{PROBABLE}」とは",
        "討伐の報告がないまま予定時刻を過ぎると、一定時間後（通常30秒）に"
        "討伐されたものと仮定して、次回の時刻を計算します。"
        "実際の討伐を確認したものではないため、この表示が付きます。"
        "討伐の報告か時刻の修正を登録すると、正しい時刻に置き換わります。",
    ),
    (
        "出現予定について",
        "予定時刻はすべて目安です。出現を保証するものではありません。",
    ),
    (
        "見逃したとき・出現しなかったとき",
        "・討伐時刻が分かる場合：`/討伐` に時刻を入力\n"
        "・次の出現時刻が分かる場合：`/時刻修正`\n"
        "・出現しなかった場合：`/未出現`。そのボスの自動更新と通知が止まり、"
        "`/討伐` か `/時刻修正` で再開します。",
    ),
    (
        "管理者用コマンド（サーバー管理権限）",
        "`/登録` `/add` ボスを追加\n"
        "`/編集` `/edit` 名前・時間を変更\n"
        "`/削除` `/remove` ボスを削除\n"
        "`/通知先` `/channel` 通知するチャンネル\n"
        "`/通知ロール` `/role` メンションするロール（省略で解除）\n"
        "`/パネル` `/panel` パネルを作成・移動\n"
        "リスポーン時間は次の計算から、討伐待機秒数は次の出現回から適用されます。",
    ),
]
