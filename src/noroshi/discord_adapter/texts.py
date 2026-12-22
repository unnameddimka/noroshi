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
    ResetApplied,
    ResetCategory,
    ResetEntry,
    ResetPreview,
)
from noroshi.application.ports import Alert
from noroshi.domain.errors import Invalid
from noroshi.domain.intervals import format_hours
from noroshi.domain.limits import CONFIRMATION_SECONDS, MAX_DELAY_SECONDS, MAX_NAME_LENGTH
from noroshi.domain.schedule import Reason, State
from noroshi.domain.timeinput import format_jst
from noroshi.release import notes_url

PROBABLE: Final = "推定（討伐未確認）"

STATES: Final = {
    State.EXPECTED: "出現予定",
    State.POSSIBLY_APPEARED: "出現の可能性あり・要確認",
    State.NOT_APPEARED: "未出現（報告済み）",
    State.UNRESOLVED: "初回出現時刻未設定",
}
UNKNOWN_TIME: Final = "未設定"
MAINTENANCE_FORMAT: Final = (
    "「2026-12-23 1500」または「2026-12-23 15:00」の形式（日本時間・24時間表記、日付も必須）"
)

TIME_FORMATS: Final = (
    "「2130」「21:30」「2026-12-31 2130」「2026-12-31 21:30」のいずれかの形式"
    "（日本時間・24時間表記）"
)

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
    Invalid.PROBABILITY: "通常出現確率は0〜100の整数（%）で入力してください。",
    Invalid.PROBABILITY_CONFLICT: (
        "「通常出現確率」と「出現確率を未設定に」は同時に指定できません。"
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
BOSS_GONE: Final = (
    "このボスは見つかりませんでした。削除された可能性があります。"
    "「/一覧」で最新のボスを確認してください。"
)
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
PANEL_GONE: Final = (
    "新しいパネルが準備中に削除されたため、切り替えませんでした。"
    "設定とこれまでのパネルは変わっていません。「/パネル」をもう一度実行してください。"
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


def catalog_probability(boss: BossView) -> str:
    """The catalog value for details, where an unknown one is said to be unknown."""
    percent = boss.appearance_probability_percent
    return f"通常出現確率：{UNKNOWN_TIME if percent is None else f'{percent}%'}"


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


# Compact schedule and reference rows (specification section 3.2). Dates are headings, the zone is
# stated once per page, and the marker is always explained by the legend on the same page.

MARK: Final = "※"
LEGEND: Final = f"{MARK} {PROBABLE}"
ROW_BUTTON: Final = "操作"
ZONE: Final = "時刻はすべて日本時間（JST）"
AWAITING: Final = "確認待ち（予定時刻を過ぎ、討伐の報告待ち）"
SUSPENDED: Final = STATES[State.NOT_APPEARED]
UNRESOLVED: Final = STATES[State.UNRESOLVED]
UPCOMING: Final = "出現予定"
LATER: Final = "2時間より先の予定"
SHORT: Final = {
    UPCOMING: UPCOMING,
    AWAITING: "確認待ち",
    SUSPENDED: "未出現",
    UNRESOLVED: UNRESOLVED,
}


def day(instant: int) -> str:
    """The calendar date in JST, the heading of schedule rows."""
    return format_jst(instant).split(" ")[0]


def clock(instant: int) -> str:
    return format_jst(instant).split(" ")[1]


def moment(instant: int) -> str:
    """Date and time without the zone, for pages that state it once."""
    return f"{day(instant)} {clock(instant)}"


def labelled(boss: BossView) -> str:
    """The name with the known probability, if it applies, and the marker of an estimate."""
    percent = boss.occurrence_probability
    name = f"**{safe(boss.name)}**"
    if percent is not None:
        name += f" ({percent}%)"
    return f"{name} {MARK}" if boss.probable else name


def schedule_row(boss: BossView, *, nearest: bool = False) -> str:
    """One boss under its date or status heading."""
    if boss.state is State.EXPECTED and boss.expected_at is not None:
        return f"{'⏰ ' if nearest else ''}{clock(boss.expected_at)} {labelled(boss)}"
    if boss.expected_at is None:
        return f"**{safe(boss.name)}**：{STATES[boss.state]}"
    status = "確認待ち" if boss.state is State.POSSIBLY_APPEARED else "未出現"
    return f"{labelled(boss)}：{status}（過ぎた予定時刻：{moment(boss.expected_at)}）"


def dated_row(boss: BossView) -> str:
    """A future boss whose heading is not its date."""
    return f"{day(boss.expected_at or 0)} {schedule_row(boss)}"


def reference_row(boss: BossView) -> str:
    """One boss in the name-ordered reference."""
    details = f"リスポーン：{format_hours(boss.respawn_seconds)}"
    if boss.appearance_probability_percent is not None:
        details += f"　{catalog_probability(boss)}"
    mark = f" {MARK}" if boss.probable else ""
    if boss.expected_at is None:
        status = STATES[boss.state]
    elif boss.state is State.EXPECTED:
        status = f"出現予定：{moment(boss.expected_at)}{mark}"
    else:
        label = "確認待ち" if boss.state is State.POSSIBLY_APPEARED else "未出現"
        status = f"{label}（過ぎた予定時刻：{moment(boss.expected_at)}{mark}）"
    return f"**{safe(boss.name)}**　{details}\n{status}"


PANEL_TITLE: Final = "ノロシ｜ボス出現予定"
PANEL_HINT: Final = "予定時刻は目安です。"
NONE_UPCOMING: Final = "これから出現予定のボスはありません。"


def panel_header(server: str, updated_at: int | None) -> str:
    lines = [f"## {PANEL_TITLE}", f"サーバー：{safe(server)}　{ZONE}"]
    if updated_at is not None:
        lines.append(f"最終更新：{moment(updated_at)}")
    return "\n".join(lines)


def omitted(counts: list[tuple[str, int]]) -> str:
    """How many bosses of each group have no row."""
    return f"ほかのボス：{group_counts(counts)}（「{ALL_BUTTON}」で確認できます）"


ALL_BUTTON: Final = "全予定"
LIST_BUTTON: Final = "一覧"
HELP_BUTTON: Final = "ヘルプ"
FIND_BUTTON: Final = "ほかのボスを探す"
NEXT_TITLE: Final = "2時間以内の出現予定"
SCHEDULE_TITLE: Final = "すべての予定"
REFERENCE_TITLE: Final = "ボス一覧（名前順）"
PAGE_GONE: Final = (
    "この画面の有効期限が切れたか、この画面では操作できません。"
    "パネルか「/次のボス」「/一覧」でもう一度開いてください。"
)
NEXT_PAGE_GONE: Final = (
    "ページ切り替えの有効期限が切れました。表示中の「操作」は引き続き使えます。"
    "ほかのページを見るには、「/次のボス」でもう一度開いてください。"
)
ROW_GONE: Final = (
    "この行の出現回は、すでに報告・修正・リセットされたか、さらに先の回に進んだため、"
    "ここからは登録できません。登録は行っていません。現在の状態は下のとおりです。"
    "続ける場合は、「/次のボス」かパネルから開き直してください。"
)


def earlier_occurrence(expected_at: int) -> str:
    return (
        f"この画面の操作は、{format_jst(expected_at)} の出現回が対象です。"
        "報告がなかったため、予定は自動で次の回に進んでいます。"
    )


def next_header(now: int, until: int) -> str:
    end = clock(until) if day(now) == day(until) else moment(until)
    return f"## {NEXT_TITLE}\n{moment(now)}〜{end}　{ZONE}"


def page_header(title: str, now: int) -> str:
    return f"## {title}\n{moment(now)}現在　{ZONE}"


def none_in_window(bosses: int, others: int) -> str:
    """Why the two-hour view is empty, and where the other bosses are."""
    if not bosses:
        return NO_BOSSES
    text = "これから2時間以内に出現予定のボスはありません。"
    if others:
        text += (
            f"\n確認待ち・未出現・初回出現時刻未設定のボスが{others}体あります。"
            "「/一覧」で確認できます。"
        )
    return text


def group_counts(counts: list[tuple[str, int]]) -> str:
    return "／".join(f"{SHORT[title]} {count}体" for title, count in counts)


def page_footer(page: int, total: int, count: int) -> str:
    return f"{page}/{total}ページ　全{count}体"


def summary_line(boss: BossView, now: int) -> str:
    """One boss outside a schedule: full estimate, or state and the estimate it refers to."""
    name = f"**{safe(boss.name)}**"
    if boss.state is State.EXPECTED:
        return f"{name}：{estimate(boss.expected_at, boss.probable)}　残り{countdown(boss, now)}"
    if boss.unresolved:
        return f"{name}：{STATES[boss.state]}"
    return f"{name}：{STATES[boss.state]}（予定時刻：{estimate(boss.expected_at, boss.probable)}）"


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
    lines.append(catalog_probability(boss))
    lines.append(f"討伐待機：{delay(boss)}")
    lines.append(maintenance_settings(boss))
    if boss.last_defeat_at is not None:
        lines.append(f"最後に報告された討伐：{format_jst(boss.last_defeat_at)}")
    return "\n".join(lines)


# Maintenance reset

RESET_CATEGORIES: Final = {
    ResetCategory.REINITIALIZED: "再設定（メンテナンス終了＋初回出現時間）",
    ResetCategory.UNRESOLVED: "初回出現時刻未設定（初回出現時間が未登録）",
    ResetCategory.PRESERVED: "そのまま（メンテナンス終了後の討伐が報告済み）",
    ResetCategory.EXCLUDED: "対象外（リセット対象外の設定）",
}
RESET_SHORT: Final = {
    ResetCategory.REINITIALIZED: "再設定",
    ResetCategory.UNRESOLVED: "初回出現時刻未設定",
    ResetCategory.PRESERVED: "そのまま",
    ResetCategory.EXCLUDED: "対象外",
}
RESET_TITLE: Final = "メンテナンスリセットの確認"
RESET_BUTTON: Final = "メンテナンスリセット"
PICKER_HINT: Final = (
    "一度に表示できるのは25体までです。ページを切り替えるか、名前で検索してください。"
)


def reset_omitted(count: int) -> str:
    return f"・ほか{count}体（「一覧」で確認できます）"


RESET_ALREADY: Final = (
    "このメンテナンス終了日時のリセットはすでに適用されています。変更は行っていません。"
)
RESET_NOTHING: Final = "このリセットで変わるボスはありません。変更は行っていません。"
RESET_REFRESHED: Final = (
    "⚠️ 確認している間にボスの状態や設定が変わったため、まだ適用していません。"
    "最新の内容を確認して、もう一度確定してください。"
)


def reset_counts(result: ResetPreview | ResetApplied) -> str:
    return "／".join(
        f"{RESET_SHORT[category]}：{len(result.of(category))}体" for category in ResetCategory
    )


def reset_entry(entry: ResetEntry) -> str:
    boss = entry.boss
    name = f"**{safe(boss.name)}**"
    if boss.unresolved:
        current = STATES[boss.state]
    elif boss.suspended:
        current = f"{STATES[boss.state]}（予定時刻：{estimate(boss.expected_at, boss.probable)}）"
    else:
        current = estimate(boss.expected_at, boss.probable)
    match entry.category:
        case ResetCategory.REINITIALIZED:
            delay = initial_delay(boss.initial_delay_seconds)
            return f"・{name}：{current} → {estimate(entry.first_at, False)}（＋{delay}）"
        case ResetCategory.UNRESOLVED:
            return f"・{name}：{current} → {STATES[State.UNRESOLVED]}"
        case _:
            return f"・{name}：{current}"


def reset_preview(preview: ResetPreview, entries: list[ResetEntry], page: int, pages: int) -> str:
    """The administrator's preview; `entries` is the part shown on this page."""
    lines = [f"メンテナンス終了：**{format_jst(preview.maintenance_end)}**", reset_counts(preview)]
    if preview.already_applied:
        lines += ["", RESET_ALREADY]
        return "\n".join(lines)
    if not preview.changes:
        lines += ["", RESET_NOTHING]
    section = None
    for entry in entries:
        if entry.category is not section:
            section = entry.category
            lines += ["", f"**{RESET_CATEGORIES[section]}**"]
        lines.append(reset_entry(entry))
    if pages > 1:
        lines += ["", f"{page}/{pages}ページ"]
    if preview.changes:
        lines += [
            "",
            "そのまま・対象外のボスは変わりません。討伐の記録は作りません。",
            "予定時刻をすでに過ぎたボスは、通常どおり討伐を仮定して次回の推定時刻に進みます。",
            "初回出現時刻未設定のボスは、討伐の報告、時刻修正、"
            "または初回出現時間の設定で追跡を再開します。",
            f"{CONFIRMATION_SECONDS}秒以内に選択してください。",
        ]
    return "\n".join(lines)


def reset_applied(applied: ResetApplied, user_id: int, limit: int = 1800) -> str:
    """Public result for the group; names of bosses that still need a time are listed."""
    lines = [
        f"🔧 メンテナンスリセットを適用しました（<@{user_id}>）",
        f"メンテナンス終了：{format_jst(applied.maintenance_end)}",
        reset_counts(applied),
    ]
    unresolved = [safe(entry.boss.name) for entry in applied.of(ResetCategory.UNRESOLVED)]
    if unresolved:
        text = "初回出現時刻未設定（討伐か時刻修正で再開）："
        shown: list[str] = []
        for name in unresolved:
            if len(text) + sum(len(n) + 1 for n in shown) + len(name) > limit:
                break
            shown.append(name)
        text += "、".join(shown)
        if len(shown) < len(unresolved):
            text += f" ほか{len(unresolved) - len(shown)}体"
        lines.append(text)
    lines.append("新しい予定はパネルと「/一覧」で確認できます。")
    return "\n".join(lines)


# Direct search in the panel channel. The query itself is never repeated.

SEARCH_OPEN: Final = "開く"
SEARCH_GONE: Final = (
    "この検索の返信は期限切れか、すでに使われています。もう一度ボスの名前を入力してください。"
)


def search_found(boss: BossView, requester_id: int, now: int, seconds: int) -> str:
    return (
        f"🔎 {summary_line(boss, now)}\n"
        f"<@{requester_id}> さんだけが「{SEARCH_OPEN}」で操作できます。"
        f"開くと、この返信と入力した名前のメッセージは削除されます（{seconds}秒で期限切れ）。"
    )


def search_choices(count: int, requester_id: int, seconds: int) -> str:
    return (
        f"🔎 一致するボスが{count}体あります。下から選んでください。\n"
        f"<@{requester_id}> さんだけが選べます。"
        f"選ぶと、この返信と入力した名前のメッセージは削除されます（{seconds}秒で期限切れ）。"
    )


def search_too_many(count: int, requester_id: int) -> str:
    return (
        f"🔎 一致するボスが{count}体あります（<@{requester_id}> さん）。"
        "名前をもう少し詳しく入力してください。"
    )


UNRESOLVED_NOTE: Final = (
    "メンテナンス後の初回出現時間が未設定のため、出現予定はなく、自動更新と通知も行いません。"
    "討伐の報告、時刻修正、または管理者による初回出現時間の設定で追跡を再開します。"
    "対象の出現回がないため、未出現は報告できません。"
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
        f"{maintenance_settings(boss)}\n"
        f"{catalog_probability(boss)}"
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
    if before.appearance_probability_percent != after.appearance_probability_percent:
        old, new = (catalog_probability(b).removeprefix("通常出現確率：") for b in (before, after))
        lines.append(f"通常出現確率：{old} → {new}（表示だけに使い、予定と通知は変わりません）")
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


def alert(alert: Alert) -> str:
    """The boss comes first, so that it survives a shortened preview on a phone."""
    first = f"🔔 {safe(alert.boss_name)} — あと{about(alert.expected_at - alert.now)}"
    if alert.probability is not None:
        first += f" ({alert.probability}%)"
    lines = [f"{first} {MARK}", LEGEND] if alert.probable else [first]
    lines.append(f"出現予定：{format_jst(alert.expected_at)}")
    lines.append(f"サーバー：{safe(alert.server_label)}")
    return "\n".join(lines)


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


def release_announcement(release: str) -> str:
    return f"🔄 ノロシを更新しました。変更内容：{notes_url(release)}"


WARNINGS_FAILING: Final = "⚠️ 通知を送信できていません。出現予定はこのパネルで確認してください。"


def panel_degraded(channel_id: int) -> str:
    return (
        f"⚠️ 管理者の方へ：<#{channel_id}> のパネルを更新できません。"
        "Botの権限とチャンネルを確認し、必要なら「/パネル」で作り直してください。"
        "タイマーと通知は動作しています。"
    )


HELP: Final = [
    (
        "基本の使い方",
        f"ピン留めされたパネルで、ボスの行の「{ROW_BUTTON}」を押すか、下の欄でボスを選ぶと、"
        "討伐の登録や時刻の修正ができます。画面はあなただけに表示されます。"
        "パネルが使えないときは、次のコマンドを使ってください。\n"
        "コマンドは日本語名と英語名のどちらでも同じように使えます。\n"
        "パネルのチャンネルに出る討伐・時刻修正・未出現の登録結果は、しばらくすると自動で消えます。",
    ),
    (
        "みんなが使えるコマンド",
        "`/次のボス` `/next` これから2時間以内に出現予定のボス\n"
        "`/一覧` `/list` すべてのボス（名前順）とリスポーン時間・状態\n"
        "`/討伐` `/defeat` 討伐を登録（時刻を省略すると今）\n"
        "`/時刻修正` `/correct` 次の出現予定を入力し直す\n"
        "`/未出現` `/missed` 予定時刻に出現しなかったことを報告\n"
        "`/ヘルプ` `/help` この説明",
    ),
    (
        "時刻の入力方法（日本時間）",
        "`2130`、`21:30`、`2026-12-31 2130`、`2026-12-31 21:30` のどれでも入力できます。\n"
        "・コロンを省くときは、必ず4桁で入力します（8時16分は `0816`）。\n"
        "・討伐時刻の `2130` は、直近に過ぎた21:30です。\n"
        "・出現予定の `2130` は、次に来る21:30です（翌日になることもあります）。\n"
        "・それ以外の日や、過去の出現予定は、日付も入力してください。\n"
        "登録時に、日付を含む時刻を表示します。",
    ),
    (
        f"「{PROBABLE}」と {MARK} の意味",
        "討伐の報告がないまま予定時刻を過ぎると、一定時間後（通常30秒）に"
        "討伐されたものと仮定して、次回の時刻を計算します。"
        "実際の討伐を確認したものではないため、この表示が付きます。"
        f"予定表と通知では短く {MARK} と表示します。"
        "討伐の報告か時刻の修正を登録すると、正しい時刻に置き換わります。",
    ),
    (
        "(33%) などの数字",
        "ゲームの通常リスポーンで、そのボスが出現する確率です。登録されているボスだけに表示します。"
        f"時刻が推定かどうか（{MARK}）とは別の情報で、100%でも時刻が確実という意味ではありません。"
        "メンテナンス後の初回や、入力された予定には当てはまらないため表示しません。",
    ),
    (
        "出現予定について",
        "予定時刻はすべて目安です。出現を保証するものではありません。\n"
        "パネルに「⚠️ 通知を送信できていません」と出ている間は、通知が届きません。"
        "パネルか `/次のボス` で時刻を確認してください。",
    ),
    (
        "見逃したとき・出現しなかったとき",
        "・討伐時刻が分かる場合：`/討伐` に時刻を入力\n"
        "・次の出現時刻が分かる場合：`/時刻修正`\n"
        "・出現しなかった場合：`/未出現`。そのボスの自動更新と通知が止まり、"
        "`/討伐` か `/時刻修正` で再開します。",
    ),
    (
        "パネルと一覧の見方",
        "日付ごとに、出現予定が近い順に並びます。⏰ が次のボスです。"
        "予定時刻を過ぎて討伐の報告を待っているボス、未出現と報告されたボス、"
        "初回出現時刻未設定のボスは、それぞれ別にまとめて表示します。\n"
        f"・パネルに入りきらないボスは数だけ表示します。「{ALL_BUTTON}」で全員の予定を確認できます。\n"
        f"・「{LIST_BUTTON}」は名前順の一覧です。\n"
        "・自分だけに表示された予定と一覧は、開いてから15分間操作できます。"
        "期限が切れたら、もう一度開いてください。パネルのボタンに期限はありません。\n"
        f"・「/次のボス」の各行の「{ROW_BUTTON}」は15分を過ぎても使えます（ページ切り替えは15分間）。"
        "ただし、表示した出現回がすでに報告・修正されたか、さらに先の回に進んだ場合は登録できません。"
        "Discordが画面を自動で消すことがあります。その場合は開き直すか、パネルを使ってください。\n"
        "・選択欄と入力候補に出るのは25体までです。"
        "ほかのボスは、名前の一部を入力するか、一覧で探してください。",
    ),
    (
        "名前で探す（有効な場合）",
        "パネルのチャンネルにボスの名前だけを送ると、そのボスを開くボタンか選択肢が返信されます。"
        "使えるのは送った本人だけで、120秒で期限切れになります。"
        "開くと、送った名前と返信は自動で消えます。開かなかった名前は消えません。"
        "名前を送っても、討伐や時刻は変わりません。",
    ),
    (
        "メンテナンス後（管理者）",
        "管理者は `/リセット` `/reset` またはパネルの「メンテナンスリセット」で、"
        "実際のメンテナンス終了日時（例：`2026-12-23 1500`）を入力します。"
        "内容を確認してから確定すると、対象のボスの出現予定を"
        "「メンテナンス終了＋初回出現時間」にまとめて設定します。\n"
        "・初回出現時間 0 は、メンテナンス終了と同時に出現します。\n"
        "・初回出現時間が未設定のボスは「初回出現時刻未設定」になり、"
        "討伐の報告か時刻修正、または初回出現時間の設定で再開します。\n"
        "・メンテナンス終了後の討伐がすでに報告されたボスと、リセット対象外のボスは変わりません。\n"
        "・同じ日時でもう一度リセットしても、何も変わりません。",
    ),
    (
        "管理者用コマンド（サーバー管理権限）",
        "`/登録` `/add` ボスを追加（初回出現時間・リセット対象・通常出現確率も指定可）\n"
        "`/編集` `/edit` 名前・時間・初回出現時間・リセット対象・通常出現確率を変更\n"
        "`/削除` `/remove` ボスを削除\n"
        "`/通知先` `/channel` 通知するチャンネル\n"
        "`/通知ロール` `/role` メンションするロール（省略で解除）\n"
        "`/パネル` `/panel` パネルを作成・移動\n"
        "`/リセット` `/reset` メンテナンス後に出現予定をまとめて再設定\n"
        "リスポーン時間は次の計算から、討伐待機秒数は次の出現回から、"
        "初回出現時間とリセット対象は次のリセットから適用されます。"
        "通常出現確率は表示だけに使い、分からない場合は未設定のままにします。",
    ),
]
