#!/usr/bin/env python3
"""Deterministic style, citation, math, and layout audit for zhenluo-writing drafts."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

BANNED_TECHNICAL_PHRASES = [
    "大家好",
    "各位",
    "别小看",
    "非常聪明",
    "特别欣赏",
    "贴心",
    "聊完",
    "聊一聊",
    "谈一谈",
    "回头看",
    "值得一",
    "很爽",
    "优雅",
    "不得不说",
    "显而易见",
    "其实你会",
    "未来可期",
    "赋能",
    "范式跃迁",
    "抖头西",
]


def visual_width(line: str) -> int:
    width = 0
    for ch in line:
        width += 2 if ord(ch) > 0x7F else 1
    return width


def strip_frontmatter(text: str) -> tuple[str, str]:
    if text.startswith("---\n"):
        end = text.find("\n---\n", 4)
        if end != -1:
            return text[4:end], text[end + 5 :]
    return "", text


def strip_code_and_math(text: str) -> str:
    cleaned = re.sub(r"```[\s\S]*?```", "", text)
    cleaned = re.sub(r"`[^`\n]+`", "", cleaned)
    cleaned = re.sub(r"\$\$[\s\S]*?\$\$", "", cleaned)
    cleaned = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", cleaned)
    cleaned = re.sub(r"!\[\[[^\]]*\]\]", "", cleaned)
    cleaned = re.sub(r"https?://\S+", "", cleaned)
    return cleaned


def audit(path: Path, register: str, max_code_width: int) -> tuple[list[str], list[str], dict]:
    raw = path.read_text(encoding="utf-8")
    frontmatter, content = strip_frontmatter(raw)

    if "## 参考文献" in content:
        body, refs_block = content.split("## 参考文献", 1)
    else:
        body, refs_block = content, ""

    errors: list[str] = []
    warnings: list[str] = []

    prose = strip_code_and_math(body)
    prose_no_quotes = re.sub(r"「[^」]*」|“[^”]*”", "", prose)

    if register == "technical":
        second_person = re.findall(r"[你您]", prose_no_quotes)
        if second_person:
            errors.append(f"second-person pronouns found ({len(second_person)}): {second_person[:6]}")

        exclamations = re.findall(r"[!！]", prose_no_quotes)
        if exclamations:
            errors.append(f"exclamation marks found ({len(exclamations)})")

        em_dashes = re.findall(r"—", prose)
        if em_dashes:
            errors.append(f"em dashes found ({len(em_dashes)})")

        not_x_but_y = re.findall(r"(?:并非|不是)[^。！？\n]{1,35}而是", prose)
        if not_x_but_y:
            warnings.append(f"'not X, but Y' pattern found ({len(not_x_but_y)}): {not_x_but_y[:3]}")

        hits = [p for p in BANNED_TECHNICAL_PHRASES if p in prose_no_quotes]
        if hits:
            errors.append(f"banned conversational/flattering/slop phrases: {hits}")

    # Currency dollar trap: $ followed by digit where line has no math closing or looks like USD
    currency_hits = []
    for idx, line in enumerate(prose.splitlines(), start=1):
        for m in re.finditer(r"\$\d+(?:\.\d+)?(?:\s*[KMBkmb]|/|万|亿|美元)?", line):
            # Ignore valid math like $4.75$ or $100$
            after = line[m.end() : m.end() + 2]
            if not after.startswith("$"):
                currency_hits.append((idx, m.group(0)))
    if currency_hits:
        errors.append(f"possible currency '$' (breaks KaTeX inline parser): {currency_hits[:6]}")

    # Unbalanced inline $ check
    unbalanced_math = []
    for idx, line in enumerate(prose.splitlines(), start=1):
        unescaped = re.findall(r"(?<!\\)\$", line)
        if len(unescaped) % 2 != 0:
            unbalanced_math.append(idx)
    if unbalanced_math:
        errors.append(f"unbalanced inline '$' math delimiters on prose lines: {unbalanced_math[:6]}")

    # Headings check (H2/H3 must not be questions)
    question_headings = []
    for line in body.splitlines():
        if re.match(r"^#{2,3}\s+", line) and re.search(r"[?？]", line):
            question_headings.append(line.strip())
    if question_headings:
        errors.append(f"question sentences forbidden in section headings: {question_headings}")

    # Table column count check (>5 columns clips on 672px blog layout)
    wide_tables = []
    for idx, line in enumerate(body.splitlines(), start=1):
        if re.match(r"^\|\s*---", line):
            cols = len([c for c in line.strip().strip("|").split("|") if c.strip()])
            if cols > 5:
                wide_tables.append((idx, cols))
    if wide_tables:
        warnings.append(f"tables with >5 columns may clip on 672px layout: {wide_tables}")

    # Code block visual line width check
    wide_code_lines = []
    in_fence = False
    for idx, line in enumerate(body.splitlines(), start=1):
        if line.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            vw = visual_width(line)
            if vw > max_code_width:
                wide_code_lines.append((idx, vw, line[:48]))
    if wide_code_lines:
        warnings.append(
            f"code/diagram lines wider than {max_code_width} cols ({len(wide_code_lines)}): {wide_code_lines[:4]}"
        )

    # Citation consistency check
    cited = {int(x) for x in re.findall(r"\[(\d+)\]", prose)}
    refs = {int(x) for x in re.findall(r"^\[(\d+)\]", refs_block, re.M)}
    if cited or refs:
        missing = sorted(cited - refs)
        uncited = sorted(refs - cited)
        if missing:
            errors.append(f"citations missing from '## 参考文献': {missing}")
        if uncited:
            warnings.append(f"references never cited in body: {uncited}")

    words_cn = len(re.findall(r"[\u4e00-\u9fff]|[A-Za-z0-9]+", prose))
    stats = {
        "file": str(path),
        "register": register,
        "has_frontmatter": bool(frontmatter),
        "word_count": words_cn,
        "cited_count": len(cited),
        "refs_count": len(refs),
    }
    return errors, warnings, stats


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit a zhenluo-writing Markdown draft.")
    parser.add_argument("file", type=Path, help="Path to Markdown draft")
    parser.add_argument(
        "--register",
        choices=["technical", "note"],
        default="technical",
        help="Voice register to audit against (default: technical)",
    )
    parser.add_argument(
        "--max-code-width",
        type=int,
        default=72,
        help="Warn when fenced code/diagram lines exceed this half-width column budget (default: 72)",
    )
    args = parser.parse_args()

    if not args.file.is_file():
        print(f"ERROR: file not found: {args.file}", file=sys.stderr)
        return 2

    errors, warnings, stats = audit(args.file, args.register, args.max_code_width)
    print(
        f"AUDIT {stats['file']} [{stats['register']}] "
        f"words={stats['word_count']} refs={stats['cited_count']}/{stats['refs_count']}"
    )
    for w in warnings:
        print(f"  WARN: {w}")
    for e in errors:
        print(f"  FAIL: {e}")

    if errors:
        return 1
    print("  PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
