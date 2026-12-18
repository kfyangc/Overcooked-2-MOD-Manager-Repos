#!/usr/bin/env python3
"""Format local MOD repository source TOMLs.

Run ``python format_repositories.py`` to format source files, or add ``--check``
to verify formatting without writing. Requires Python 3.11+ (stdlib tomllib).
"""

from __future__ import annotations

import argparse
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "mods.toml"
MOD_HEADER = re.compile(r"(?m)^\[\[mods\]\][ \t]*(?:\r?\n|$)")
ASSIGNMENT = re.compile(r"^\s*([A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*)\s*=")
NOTE_ASSIGNMENT = re.compile(r"^\s*(note_i18n\.[A-Za-z0-9_-]+)\s*=")
LOCALE_ORDER = ["zh-CN", "zh-TW", "en", "de", "fr", "it", "es-ES", "ru", "pl", "pt-BR", "ko", "ja"]
BASE_ORDER = [f"{key}_i18n.{locale}" for key in ("name", "group") for locale in LOCALE_ORDER]


class FormatError(ValueError):
    """Raised when a source does not match the known repository layout."""


def parse_toml(text: str, label: str) -> dict:
    try:
        return tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        raise FormatError(f"{label}: invalid TOML: {error}") from error


def assignment_key(line: str) -> str | None:
    match = ASSIGNMENT.match(line)
    return match.group(1) if match else None


def _find_unescaped(text: str, token: str, start: int) -> int:
    position = start
    while True:
        position = text.find(token, position)
        if position < 0:
            return -1
        if token == "'''":
            return position
        backslashes = 0
        cursor = position - 1
        while cursor >= 0 and text[cursor] == "\\":
            backslashes += 1
            cursor -= 1
        if backslashes % 2 == 0:
            return position
        position += len(token)


def statement_end(lines: list[str], start: int) -> int:
    """Return the first line after a string-valued TOML assignment."""
    line = lines[start]
    rhs = line.split("=", 1)[1].lstrip()
    delimiter = next((quote for quote in ('"""', "'''" ) if rhs.startswith(quote)), None)
    if delimiter is None:
        return start + 1

    opener = line.find(delimiter, line.find("=") + 1)
    close = _find_unescaped(line, delimiter, opener + len(delimiter))
    if close >= 0:
        return start + 1
    for index in range(start + 1, len(lines)):
        if _find_unescaped(lines[index], delimiter, 0) >= 0:
            return index + 1
    raise FormatError(f"Unclosed multiline TOML string on line {start + 1}")


def _line_ending(line: str, fallback: str) -> str:
    if line.endswith("\r\n"):
        return "\r\n"
    if line.endswith("\n"):
        return "\n"
    return fallback


def format_repository_block(header: str, body: str, label: str, fallback_newline: str) -> str:
    lines = body.splitlines(keepends=True)
    fields: dict[str, str] = {}
    field_indices: list[int] = []
    note_index = len(lines)
    for index, line in enumerate(lines):
        if line.lstrip().startswith("["):
            break
        if NOTE_ASSIGNMENT.match(line):
            note_index = index
            break
        key = assignment_key(line)
        if key == "enabled" or key in BASE_ORDER:
            fields[key] = line
            field_indices.append(index)

    enabled = fields.pop("enabled", None)
    if enabled is None:
        raise FormatError(f"{label}: missing enabled field")
    enabled_match = re.fullmatch(r"\s*enabled\s*=\s*(true|false)(\s+#.*)?", enabled.rstrip())
    if enabled_match is None:
        raise FormatError(f"{label}: enabled must be true or false")
    enabled_value, enabled_comment = enabled_match.groups()
    newline = _line_ending(header, fallback_newline)
    enabled_line = f"enabled = {enabled_value}{enabled_comment or ''}{newline}"

    # Keep comments, optional fields and multiline arrays in their original positions.
    ordered = [enabled_line] + [fields[key] for key in BASE_ORDER if key in fields]
    for index, line in zip(field_indices, ordered, strict=True):
        lines[index] = line

    note_lines = lines[note_index:]
    note_spans: list[tuple[str, int, int]] = []
    index = 0
    while index < len(note_lines):
        if note_lines[index].lstrip().startswith("["):
            break
        match = NOTE_ASSIGNMENT.match(note_lines[index])
        if not match:
            index += 1
            continue
        end = statement_end(note_lines, index)
        note_spans.append((match.group(1), index, end))
        index = end

    priority = {f"note_i18n.{locale}": i for i, locale in enumerate(LOCALE_ORDER)}
    ordered_notes = sorted(note_spans, key=lambda span: priority.get(span[0], len(priority)))
    output = lines[:note_index]
    cursor = 0
    for (_, start, end), (_, src, stop) in zip(note_spans, ordered_notes):
        output.extend(note_lines[cursor:start])
        output.extend(note_lines[src:stop])
        cursor = end
    output.extend(note_lines[cursor:])
    return header + "".join(output)


def format_source_text(text: str, label: str) -> tuple[str, int]:
    before = parse_toml(text, label)
    matches = list(MOD_HEADER.finditer(text))
    mods = before.get("mods", [])
    if len(matches) != len(mods):
        raise FormatError(f"{label}: found {len(matches)} MOD headers for {len(mods)} parsed entries")
    if not matches:
        raise FormatError(f"{label}: no [[mods]] entries found")

    newline = "\r\n" if "\r\n" in text else "\n"
    output: list[str] = []
    cursor = 0
    for index, match in enumerate(matches):
        output.append(text[cursor : match.start()])
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        output.append(format_repository_block(match.group(0), text[match.end() : end], label, newline))
        cursor = end
    output.append(text[cursor:])
    formatted = "".join(output)

    after = parse_toml(formatted, label)
    if before != after:
        raise FormatError(f"{label}: formatting unexpectedly changed MOD data")
    return formatted, len(mods)


def source_files() -> list[Path]:
    if not INDEX.is_file():
        raise FormatError(f"Missing source index: {INDEX}")
    index = parse_toml(INDEX.read_text(encoding="utf-8-sig"), INDEX.name)
    paths: list[Path] = []
    for source in index.get("mod_sources", []):
        url = source.get("url")
        if not isinstance(url, str) or not url.lower().endswith(".toml") or "://" in url:
            continue
        path = (ROOT / url).resolve()
        if ROOT not in path.parents:
            raise FormatError(f"Repository source escapes the project directory: {url}")
        if not path.is_file():
            raise FormatError(f"Repository source does not exist: {url}")
        if path not in paths:
            paths.append(path)
    if not paths:
        raise FormatError(f"No local TOML mod_sources found in {INDEX.name}")
    return paths


def _self_test() -> None:
    fixture = '''[[mods]]
name_i18n.en = "Example"
enabled = false # keep enabled comment
name_i18n.ko = "예시"
name_i18n.zh-TW = "範例"
name_i18n.ja = "例"
name_i18n.zh-CN = "示例"
group_i18n.en = "Tools"
group_i18n.ko = "도구"
group_i18n.ja = "ツール"
group_i18n.zh-TW = "工具"
group_i18n.zh-CN = "工具"
provider = "github"
username = "owner"
repository = "repo"
# 下载方式
download_mode = "release"
# 仓库备注
note_i18n.en = """English note"""
note_i18n.zh-CN = """中文备注"""
note_i18n.ko = """한국어 메모"""
note_i18n.ja = """日本語メモ"""
note_i18n.zh-TW = """繁體備註"""
[[mods.relations.default.rules]]
kind = "requires"
guid = "example.core"
[[mods.relations.by_version]]
version = ">=2"
[[mods.relations.by_version.rules]]
kind = "requires"
guid = "example.core"
version = ">=3"
[[mod_sources]]
id = "example"
url = "child.toml"
[mod_sources.note_i18n]
en = "Child"
'''
    for newline in ("\n", "\r\n"):
        source = fixture.replace("\n", newline)
        formatted, count = format_source_text(source, "self-test.toml")
        parsed = parse_toml(formatted, "self-test.toml")["mods"][0]
        assert count == 1
        assert formatted.splitlines()[1] == "enabled = false # keep enabled comment"
        assert "region" not in parsed
        for field in ("name_i18n", "group_i18n", "note_i18n"):
            assert list(parsed[field]) == ["zh-CN", "zh-TW", "en", "ko", "ja"]
        if newline == "\r\n":
            assert "\n" not in formatted.replace("\r\n", ""), "CRLF line endings were not preserved"
        again, _ = format_source_text(formatted, "self-test.toml")
        assert again == formatted, "formatter is not idempotent"


def main() -> int:
    parser = argparse.ArgumentParser(description="Format local MOD repository source TOMLs.")
    parser.add_argument("--check", action="store_true", help="report files needing formatting without writing")
    parser.add_argument("--self-test", action="store_true", help="run the built-in formatter behavior test")
    args = parser.parse_args()

    try:
        if args.self_test:
            _self_test()
            print("Formatter self-test passed.")
            return 0

        updates: list[tuple[Path, bytes, int]] = []
        for path in source_files():
            raw = path.read_bytes()
            bom = b"\xef\xbb\xbf" if raw.startswith(b"\xef\xbb\xbf") else b""
            text = raw[len(bom) :].decode("utf-8")
            formatted, count = format_source_text(text, path.name)
            new_raw = bom + formatted.encode("utf-8")
            if new_raw != raw:
                updates.append((path, new_raw, count))

        if args.check:
            if updates:
                for path, _, _ in updates:
                    print(f"Needs formatting: {path.relative_to(ROOT)}", file=sys.stderr)
                return 1
            print(f"All {len(source_files())} local repository source files are formatted.")
            return 0

        for path, content, _ in updates:
            path.write_bytes(content)
        if updates:
            for path, _, count in updates:
                print(f"Formatted {path.relative_to(ROOT)} ({count} repositories)")
        else:
            print(f"All {len(source_files())} local repository source files already match the format.")
        return 0
    except (OSError, UnicodeError, FormatError, AssertionError) as error:
        print(f"format_repositories.py: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
