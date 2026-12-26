#!/usr/bin/env python3
"""Check lyric structure and estimate English syllables offline."""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

VERSION = "0.1.0"
SECTION_RE = re.compile(r"\[([^\[\]]*)\]")
CHORUS_RE = re.compile(r"(?:final )?(?:chorus|hook)(?: [0-9]+)?")
WORD_RE = re.compile(r"[a-zA-Z]+(?:['’][a-zA-Z]+)*")


def estimate_word_syllables(word: str) -> int:
    """Approximate spoken English using vowel groups and common silent endings."""
    cleaned = re.sub(r"[^a-z]", "", word.lower())
    if not cleaned:
        return 0
    if len(cleaned) <= 3:
        return 1
    cleaned = re.sub(r"(?:[^laeiouy]es|ed|[^laeiouy]e)$", "", cleaned)
    cleaned = re.sub(r"^y", "", cleaned)
    return max(1, len(re.findall(r"[aeiouy]{1,2}", cleaned)))


def english_counts(line: str) -> tuple[int, int] | None:
    """Count the entire line or skip it. Never count just the ASCII fragments."""
    for char in line:
        if char.isnumeric():
            return None
        if not char.isascii() and (char.isalpha() or unicodedata.category(char).startswith("M")):
            return None
    words = WORD_RE.findall(line)
    if not words:
        return None
    return len(words), sum(estimate_word_syllables(word) for word in words)


def estimate_line_syllables(line: str) -> int | None:
    counts = english_counts(line)
    return counts[1] if counts else None


def analyze_lyrics(
    text: str,
    max_syllables: int = 14,
    *,
    require_chorus: bool = True,
    structure_only: bool = False,
    redact: bool = False,
) -> dict:
    lines = text.lstrip("\ufeff").splitlines()
    sections: list[dict] = []
    warnings: list[str] = []
    long_lines: list[dict] = []
    unestimated: list[int] = []
    has_chorus = False
    in_chorus = False

    for number, raw in enumerate(lines, start=1):
        line = raw.strip()
        if not line:
            continue

        header = SECTION_RE.fullmatch(line)
        if header or not sections:
            if header:
                name = header.group(1).strip()
                if not name:
                    warnings.append(f"Line {number}: Give this section a name inside the brackets.")
                    name = "Unlabeled"
                if number > 1 and lines[number - 2].strip():
                    warnings.append(f"Line {number}: Add a blank line before this section.")
            else:
                name = "Unlabeled"
                warnings.append(f"Line {number}: Lyrics appear before the first section label.")

            normalized = " ".join(name.casefold().split())
            in_chorus = bool(CHORUS_RE.fullmatch(normalized))
            sections.append({
                "name": f"Section {len(sections) + 1}" if redact else name,
                "line_number": number,
                "lines": 0,
                "words": None if structure_only else 0,
            })
            if header:
                continue

        if not any(char.isalnum() for char in line):
            warnings.append(f"Line {number}: No letters or numbers found. Skipping this line.")
            continue

        section = sections[-1]
        section["lines"] += 1
        if in_chorus:
            has_chorus = True
        if structure_only:
            continue

        counts = english_counts(line)
        if counts is None:
            section["words"] = None
            unestimated.append(number)
            warnings.append(
                f"Line {number}: English estimates unavailable for this text. "
                "Use --structure-only to check labels alone."
            )
            continue

        words, syllables = counts
        if section["words"] is not None:
            section["words"] += words
        if syllables > max_syllables:
            item = {"line_number": number, "section": section["name"], "syllables": syllables}
            if not redact:
                item["text"] = line
            long_lines.append(item)

    if not sections:
        warnings.append("Empty draft. Add a section and a lyric line.")
    for section in sections:
        if not section["lines"]:
            warnings.append(f"Line {section['line_number']}: Empty section. Add lyrics or remove the label.")
    if require_chorus and not has_chorus:
        warnings.append("Missing a non-empty [Chorus] or [Hook]. Use --no-chorus to allow this form.")

    return {
        "total_sections": len(sections),
        "total_lyric_lines": sum(s["lines"] for s in sections),
        "total_words": None if (structure_only or unestimated) else sum(s["words"] for s in sections),
        "max_syllables_threshold": None if structure_only else max_syllables,
        "sections": sections,
        "long_lines": long_lines,
        "unestimated_lines": unestimated,
        "warnings": warnings,
    }


def format_report(result: dict) -> str:
    def display(count):
        return count if count is not None else "n/a"

    def quantity(count, unit):
        return f"{display(count)} {unit}" + ("" if count == 1 else "s")

    out = [
        f"Sections: {result['total_sections']} | Lyric lines: {result['total_lyric_lines']} "
        f"| Words: {display(result['total_words'])}",
        "",
        "Section breakdown:",
    ]
    for sec in result["sections"]:
        out.append(
            f"  - [{sec['name']}] (line {sec['line_number']}): "
            f"{quantity(sec['lines'], 'line')}, {quantity(sec['words'], 'word')}"
        )

    if result["long_lines"]:
        out.extend(["", f"Lines over {result['max_syllables_threshold']} estimated syllables:"])
        for item in result["long_lines"]:
            suffix = f": {item['text']}" if "text" in item else ""
            out.append(f"  - Line {item['line_number']} [{item['section']}] (~{item['syllables']} syl){suffix}")

    if result["warnings"]:
        out.extend(["", "Warnings:"])
        out.extend(f"  - {warning}" for warning in result["warnings"])

    if not result["long_lines"] and not result["warnings"]:
        out.extend(["", "Checks passed."])

    return "\n".join(out)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=f"%(prog)s {VERSION}")
    parser.add_argument("file", help="UTF-8 lyric file, or - for standard input")
    parser.add_argument("--json", action="store_true", help="Output JSON")
    parser.add_argument("--redact", action="store_true", help="Hide lyric text and section names in reports")
    parser.add_argument("--strict", action="store_true", help="Exit 1 for warnings or over-limit lines")
    parser.add_argument("--no-chorus", action="store_true", help="Allow songs without a chorus or hook")
    pacing = parser.add_mutually_exclusive_group()
    pacing.add_argument("--structure-only", action="store_true", help="Skip word and syllable estimates")
    pacing.add_argument("--max-syllables", type=int, default=14, help="Estimated syllable limit (default 14)")
    args = parser.parse_args()
    if args.max_syllables < 1:
        parser.error("--max-syllables must be a positive integer")

    try:
        if args.file == "-":
            text = sys.stdin.buffer.read().decode("utf-8-sig")
        else:
            path = Path(args.file)
            if not path.is_file():
                parser.error("expected a readable file or - for standard input")
            text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        parser.error("the input must be UTF-8 text")
    except OSError:
        parser.error("could not read input. Check file permissions")

    result = analyze_lyrics(
        text, args.max_syllables, require_chorus=not args.no_chorus,
        structure_only=args.structure_only, redact=args.redact,
    )
    print(json.dumps(result, indent=2, ensure_ascii=False) if args.json else format_report(result))
    return 1 if args.strict and (result["warnings"] or result["long_lines"]) else 0


if __name__ == "__main__":
    raise SystemExit(main())
