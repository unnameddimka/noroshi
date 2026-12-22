"""What Discord documents as valid, for everything Noroshi sends.

Read on 2026-12-22 in https://github.com/discord/discord-api-docs, directory `developers/`:

MESSAGE     resources/message.mdx, "Create Message" and "Embed Limits"
COMPONENTS  components/reference.mdx
COMMANDS    interactions/application-commands.mdx
RESPONSES   interactions/receiving-and-responding.mdx

A violation is answered like the real service does: status 400, code 50035 and the invalid fields.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

type Json = dict[str, Any]

COMPONENTS_V2 = 1 << 15

# MESSAGE
CONTENT = 2000
NONCE = 25
EMBEDS = 10
EMBED_TITLE = 256
EMBED_DESCRIPTION = 4096
EMBED_FIELDS = 25
FIELD_NAME = 256
FIELD_VALUE = 1024
FOOTER = 2048
AUTHOR = 256
EMBED_TOTAL = 6000
# COMPONENTS
ALL_COMPONENTS = 40
LEGACY_ROWS = 5
ROW_BUTTONS = 5
SECTION_TEXTS = 3
LAYOUT_TEXT = 4000
CUSTOM_ID = 100
BUTTON_LABEL = 80
PLACEHOLDER = 150
OPTIONS = 25
OPTION_TEXT = 100
INPUT_VALUE = 4000
INPUT_PLACEHOLDER = 100
INPUT_LABEL = 45
# RESPONSES
CHOICES = 25
MODAL_TITLE = 45
MODAL_COMPONENTS = 5
# COMMANDS
COMMAND_NAME = 32
COMMAND_DESCRIPTION = 100
COMMAND_OPTIONS = 25
COMMAND_CHOICES = 25
CHOICE_TEXT = 100
COMMAND_TOTAL = 8000


class Refused(Exception):
    """The request is invalid. `errors` has the nested form of Discord's answer."""

    def __init__(self, field: str, reason: str) -> None:
        super().__init__(f"{field}: {reason}")
        errors: Json = {"_errors": [{"code": reason, "message": "not acceptable"}]}
        for key in reversed(field.split(".")):
            errors = {key: errors}
        self.errors = errors


def need(condition: object, field: str, reason: str = "BASE_TYPE_BAD_LENGTH") -> None:
    if not condition:
        raise Refused(field, reason)


def length(value: str | None, low: int, high: int, field: str) -> int:
    size = len(value or "")
    need(low <= size <= high, field)
    return size


def check_nonce(nonce: object) -> None:
    if nonce is not None:
        need(isinstance(nonce, int | str), "nonce", "NONCE_TYPE_INVALID")
        need(len(str(nonce)) <= NONCE, "nonce", "BASE_TYPE_MAX_LENGTH")


def check_message(message: Json) -> None:
    check_nonce(message.get("nonce"))
    if message["flags"] & COMPONENTS_V2:
        _layout(message)
        return
    rows = message["components"]
    need(all(row["type"] == 1 for row in rows), "components", "UNION_TYPE_CHOICES")
    need(message["content"] or message["embeds"] or rows, "content", "BASE_TYPE_REQUIRED")
    length(message["content"], 0, CONTENT, "content")
    need(len(message["embeds"]) <= EMBEDS, "embeds")
    total = 0
    for index, embed in enumerate(message["embeds"]):
        at = f"embeds.{index}"
        total += length(embed.get("title"), 0, EMBED_TITLE, f"{at}.title")
        total += length(embed.get("description"), 0, EMBED_DESCRIPTION, f"{at}.description")
        total += length((embed.get("footer") or {}).get("text"), 0, FOOTER, f"{at}.footer.text")
        total += length((embed.get("author") or {}).get("name"), 0, AUTHOR, f"{at}.author.name")
        fields = embed.get("fields", [])
        need(len(fields) <= EMBED_FIELDS, f"{at}.fields")
        for number, field in enumerate(fields):
            total += length(field["name"], 1, FIELD_NAME, f"{at}.fields.{number}.name")
            total += length(field["value"], 1, FIELD_VALUE, f"{at}.fields.{number}.value")
    need(total <= EMBED_TOTAL, "embeds", "MAX_EMBED_SIZE_EXCEEDED")
    need(len(rows) <= LEGACY_ROWS, "components")
    ids: list[str] = []
    for index, row in enumerate(rows):
        _row(row, ids, f"components.{index}")
    _unique(ids)


def _layout(message: Json) -> None:
    need(not message["content"], "content", "MESSAGE_CANNOT_USE_LEGACY_FIELDS_WITH_COMPONENTS_V2")
    need(not message["embeds"], "embeds", "MESSAGE_CANNOT_USE_LEGACY_FIELDS_WITH_COMPONENTS_V2")
    count = characters = 0
    ids: list[str] = []
    for index, item in enumerate(message["components"]):
        at = f"components.{index}"
        count += 1
        texts = []
        match item["type"]:
            case 10:
                texts = [item]
            case 9:
                texts = item["components"]
                need(1 <= len(texts) <= SECTION_TEXTS, f"{at}.components")
                _button(item["accessory"], ids, f"{at}.accessory")
                count += len(texts) + 1
            case 1:
                _row(item, ids, at)
                count += len(item["components"])
            case _:
                raise Refused(at, "UNION_TYPE_CHOICES")
        for text in texts:
            need(text["type"] == 10, at, "UNION_TYPE_CHOICES")
            characters += length(text["content"], 1, LAYOUT_TEXT, f"{at}.content")
    need(1 <= count <= ALL_COMPONENTS, "components")
    need(characters <= LAYOUT_TEXT, "components", "COMPONENT_DISPLAYABLE_TEXT_SIZE_EXCEEDED")
    _unique(ids)


def _button(button: Json, ids: list[str], at: str) -> None:
    need(button["type"] == 2, at, "UNION_TYPE_CHOICES")
    length(button["label"], 1, BUTTON_LABEL, f"{at}.label")
    length(button["custom_id"], 1, CUSTOM_ID, f"{at}.custom_id")
    ids.append(button["custom_id"])


def _row(row: Json, ids: list[str], at: str) -> None:
    items = row["components"]
    need(1 <= len(items) <= ROW_BUTTONS, f"{at}.components")
    for index, item in enumerate(items):
        inner = f"{at}.components.{index}"
        if item["type"] == 2:
            _button(item, ids, inner)
            continue
        need(item["type"] == 3, inner, "UNION_TYPE_CHOICES")
        need(len(items) == 1, f"{at}.components")
        length(item["custom_id"], 1, CUSTOM_ID, f"{inner}.custom_id")
        ids.append(item["custom_id"])
        length(item.get("placeholder"), 0, PLACEHOLDER, f"{inner}.placeholder")
        options = item["options"]
        need(1 <= len(options) <= OPTIONS, f"{inner}.options")
        for number, option in enumerate(options):
            each = f"{inner}.options.{number}"
            length(option["label"], 1, OPTION_TEXT, f"{each}.label")
            length(option["value"], 1, OPTION_TEXT, f"{each}.value")
            length(option.get("description"), 0, OPTION_TEXT, f"{each}.description")
        values = [option["value"] for option in options]
        need(len(set(values)) == len(values), inner, "SELECT_COMPONENT_OPTION_VALUE_DUPLICATED")


def _unique(ids: Iterable[str]) -> None:
    known = list(ids)
    need(len(set(known)) == len(known), "components", "COMPONENT_CUSTOM_ID_DUPLICATED")


def check_choices(choices: list[Json]) -> None:
    need(len(choices) <= CHOICES, "data.choices")
    for index, choice in enumerate(choices):
        _choice(choice, f"data.choices.{index}")


def _choice(choice: Json, at: str) -> int:
    size = length(choice["name"], 1, CHOICE_TEXT, f"{at}.name")
    for text in (choice.get("name_localizations") or {}).values():
        length(text, 1, CHOICE_TEXT, f"{at}.name_localizations")
    if isinstance(choice["value"], str):
        size += length(choice["value"], 1, CHOICE_TEXT, f"{at}.value")
    return size


def check_modal(modal: Json) -> None:
    length(modal["title"], 1, MODAL_TITLE, "data.title")
    length(modal["custom_id"], 1, CUSTOM_ID, "data.custom_id")
    need(1 <= len(modal["components"]) <= MODAL_COMPONENTS, "data.components")
    ids: list[str] = []
    for index, row in enumerate(modal["components"]):
        at = f"data.components.{index}"
        need(row["type"] == 1 and len(row["components"]) == 1, at, "UNION_TYPE_CHOICES")
        field = row["components"][0]
        need(field["type"] == 4, at, "UNION_TYPE_CHOICES")
        length(field["custom_id"], 1, CUSTOM_ID, f"{at}.custom_id")
        ids.append(field["custom_id"])
        length(field["label"], 1, INPUT_LABEL, f"{at}.label")
        length(field.get("placeholder"), 0, INPUT_PLACEHOLDER, f"{at}.placeholder")
        length(field.get("value"), 0, INPUT_VALUE, f"{at}.value")
        need(0 <= (field.get("min_length") or 0) <= INPUT_VALUE, f"{at}.min_length")
        need(1 <= (field.get("max_length") or 1) <= INPUT_VALUE, f"{at}.max_length")
    _unique(ids)


def check_commands(commands: list[Json]) -> None:
    names = [command["name"] for command in commands]
    need(len(set(names)) == len(names), "name", "APPLICATION_COMMANDS_DUPLICATE_NAME")
    for index, command in enumerate(commands):
        total = _described(command, str(index))
        options = command.get("options", [])
        need(len(options) <= COMMAND_OPTIONS, f"{index}.options")
        required = [bool(option.get("required")) for option in options]
        need(required == sorted(required, reverse=True), f"{index}.options")
        for number, option in enumerate(options):
            at = f"{index}.options.{number}"
            total += _described(option, at)
            choices = option.get("choices") or []
            need(len(choices) <= COMMAND_CHOICES, f"{at}.choices")
            total += sum(_choice(choice, f"{at}.choices") for choice in choices)
        need(total <= COMMAND_TOTAL, str(index), "APPLICATION_COMMAND_TOO_LARGE")


def _described(item: Json, at: str) -> int:
    """Name and description with their translations; the longest of each counts for the total."""
    size = 0
    for key, high in (("name", COMMAND_NAME), ("description", COMMAND_DESCRIPTION)):
        texts = [item[key], *(item.get(f"{key}_localizations") or {}).values()]
        size += max(length(text, 1, high, f"{at}.{key}") for text in texts)
        if key == "name":
            valid = all(text == text.lower() and " " not in text for text in texts)
            need(valid, f"{at}.name", "STRING_TYPE_REGEX")
    return size
