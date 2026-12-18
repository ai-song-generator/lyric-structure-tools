#!/usr/bin/env python3
"""Lightweight lyric structure and syllable pacing checker (stdlib only)."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SECTION_RE = re.compile(r"^\s*\[([^\]]+)\]\s*$")
WORD_RE = re.compile(r"[A-Za-z']+")


def estimate_word_syllables(word: str) -> int:
    cleaned = re.sub(r"[^a-z]", "", word.lower())
    if not cleaned:
        return 0
    if len(cleaned) <= 3:
        return 1
    cleaned = re.sub(r"(?:[^laeiouy]es|ed|[^laeiouy]e)$", "", cleaned)
    cleaned = re.sub(r"^y", "", cleaned)
    groups = re.findall(r"[aeiouy]{1,2}", cleaned)
    return max(1, len(groups))


def estimate_line_syllables(line: str) -> int:
    return sum(estimate_word_syllables(w) for w in WORD_RE.findall(line))


def analyze_lyrics(text: str, max_syllables: int = 14) -> dict:
    lines = text.splitlines()
    sections: list[dict] = []
    current_section: dict | None = None
    warnings: list[str] = []
    long_lines: list[dict] = []

    for idx, raw in enumerate(lines, start=1):
        stripped = raw.strip()
        if not stripped:
            continue

        sec_match = SECTION_RE.match(stripped)
        if sec_match:
            if idx > 1 and lines[idx - 2].strip() != "":
                warnings.append(f"Line {idx}: consider adding a blank line before [{sec_match.group(1)}].")
            current_section = {"name": sec_match.group(1).strip(), "line_number": idx, "lines": 0, "words": 0}
            sections.append(current_section)
            continue

        if current_section is None:
            current_section = {"name": "Unlabeled", "line_number": idx, "lines": 0, "words": 0}
            sections.append(current_section)

        words = WORD_RE.findall(stripped)
        syllables = estimate_line_syllables(stripped)
        current_section["lines"] += 1
        current_section["words"] += len(words)

        if syllables > max_syllables:
            long_lines.append(
                {
                    "line_number": idx,
                    "section": current_section["name"],
                    "syllables": syllables,
                    "text": stripped,
                }
            )

    section_names = [s["name"].lower() for s in sections]
    if not any("chorus" in n or "hook" in n for n in section_names):
        warnings.append("No [Chorus] or [Hook] section marker found.")

    if any(n == "unlabeled" for n in section_names):
        warnings.append("Some lyric lines appear before the first [Section] marker.")

    return {
        "total_sections": len(sections),
        "total_lyric_lines": sum(s["lines"] for s in sections),
        "total_words": sum(s["words"] for s in sections),
        "max_syllables_threshold": max_syllables,
        "sections": sections,
        "long_lines": long_lines,
        "warnings": warnings,
    }


def format_report(result: dict) -> str:
    out = [
        f"Sections: {result['total_sections']} | Lyric lines: {result['total_lyric_lines']} | Words: {result['total_words']}",
        "",
        "Section breakdown:",
    ]
    for sec in result["sections"]:
        out.append(f"  - [{sec['name']}] (line {sec['line_number']}): {sec['lines']} lines, {sec['words']} words")

    if result["long_lines"]:
        out.append("")
        out.append(f"Lines over {result['max_syllables_threshold']} estimated syllables:")
        for item in result["long_lines"]:
            out.append(f"  - Line {item['line_number']} [{item['section']}] (~{item['syllables']} syl): {item['text']}")

    if result["warnings"]:
        out.append("")
        out.append("Warnings:")
        for w in result["warnings"]:
            out.append(f"  - {w}")

    if not result["long_lines"] and not result["warnings"]:
        out.append("")
        out.append("Checks passed: clean section tags and balanced line lengths.")

    return "\n".join(out)


def main() -> int:
    parser = argparse.ArgumentParser(description="Check lyric section tags and syllable pacing.")
    parser.add_argument("file", help="Path to a plain-text lyrics file")
    parser.add_argument("--max-syllables", type=int, default=14, help="Max estimated syllables per line (default: 14)")
    parser.add_argument("--json", action="store_true", help="Output result as JSON")
    args = parser.parse_args()

    path = Path(args.file)
    if not path.is_file():
        print(f"Error: file not found: {path}", file=sys.stderr)
        return 1

    result = analyze_lyrics(path.read_text(encoding="utf-8"), max_syllables=args.max_syllables)
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(format_report(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
