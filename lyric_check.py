#!/usr/bin/env python3
"""Check lyric structure and estimate English syllables offline."""

import argparse
import json
import re
import sys
import unicodedata
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from statistics import median
from typing import List, Optional, Tuple

VERSION = "0.2.0"
RULES_VERSION = "0.2.0"
SECTION_RE = re.compile(r"\[([^\[\]]*)\]")
CHORUS_NAMES = {
    "chorus", "hook", "final chorus", "final hook", "refrain",
    "coro", "estribillo", "副歌", "サビ", "후렴", "후렴구",
}
VERSE_NAMES = {"verse", "estrofa", "couplet", "主歌", "ヴァース", "벌스"}
INSTRUMENTAL_NAMES = {
    "instrumental", "instrumental intro", "instrumental break", "instrumental interlude",
    "instrumental outro", "guitar solo", "bass solo", "drum solo", "piano solo",
    "sax solo", "saxophone solo", "间奏", "間奏", "吉他独奏", "吉他獨奏",
}
WORD_RE = re.compile(r"[a-zA-Z]+(?:['’][a-zA-Z]+)*")


def estimate_word_syllables(word: str) -> int:
    """Approximate spoken English using vowel groups and common silent endings."""
    cleaned = re.sub(r"[^a-z]", "", word.lower())
    if not cleaned:
        return 0
    if len(cleaned) <= 3:
        return 1
    # The extra vowel is usually audible in waited/needed, silent in walked/played.
    if cleaned.endswith("ed") and not cleaned.endswith(("ted", "ded")):
        cleaned = cleaned[:-2]
    elif cleaned.endswith("es") and not cleaned.endswith(("ses", "xes", "zes", "ches", "shes", "les")):
        cleaned = cleaned[:-2]
    elif cleaned.endswith("e") and not re.search(r"[^aeiouy]le$", cleaned):
        cleaned = cleaned[:-1]
    cleaned = re.sub(r"^y", "", cleaned)
    return max(1, len(re.findall(r"[aeiouy]{1,2}", cleaned)))


def english_counts(line: str) -> Optional[Tuple[int, int]]:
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


def estimate_line_syllables(line: str) -> Optional[int]:
    counts = english_counts(line)
    return counts[1] if counts else None


def section_role(name: str) -> str:
    """Only complete labels match. Never treat a pre-chorus as a chorus."""
    normalized = " ".join(name.casefold().split())
    normalized = re.sub(r" ?[0-9]+$", "", normalized)
    if normalized in CHORUS_NAMES:
        return "chorus"
    if normalized in VERSE_NAMES:
        return "verse"
    if normalized in INSTRUMENTAL_NAMES:
        return "instrumental"
    return "other"


@dataclass
class LyricLine:
    number: int
    text: str
    syllables: Optional[int]


@dataclass
class Section:
    name: str
    number: int
    role: str
    words: Optional[int]
    lyrics: List[LyricLine] = field(default_factory=list)


def compare_verses(previous: Section, current: Section) -> dict:
    pairs = []
    for left, right in zip(previous.lyrics, current.lyrics):
        if left.syllables is not None and right.syllables is not None:
            pairs.append({
                "previous_line": left.number,
                "current_line": right.number,
                "syllable_delta": right.syllables - left.syllables,
            })
    return {
        "rule_id": "verse.balance",
        "previous_section": previous.number,
        "current_section": current.number,
        "previous_lines": len(previous.lyrics),
        "current_lines": len(current.lyrics),
        "pairs": pairs,
    }


def refrain_key(line: LyricLine) -> str:
    # Keep word boundaries, but fold punctuation and straight/curly apostrophes.
    text = unicodedata.normalize("NFC", line.text).casefold()
    text = text.replace("’", "").replace("'", "")
    return " ".join(re.findall(r"[^\W_]+", text))


def compare_choruses(previous: Section, current: Section) -> dict:
    before = [refrain_key(line) for line in previous.lyrics]
    after = [refrain_key(line) for line in current.lyrics]
    remaining = Counter(before)
    new_lines = []
    for line, key in zip(current.lyrics, after):
        if remaining[key]:
            remaining[key] -= 1
        else:
            new_lines.append(line.number)
    shared = len(after) - len(new_lines)
    if before == after:
        match = "repeat"
    elif shared == len(before) == len(after):
        match = "reordered"
    elif shared:
        match = "variation"
    else:
        match = "no_shared_lines"
    return {
        "rule_id": "chorus.return",
        "previous_section": previous.number,
        "current_section": current.number,
        "previous_lines": len(before),
        "current_lines": len(after),
        "match": match,
        "shared_lines": shared,
        "new_lines": new_lines,
    }


def analyze_lyrics(
    text: str,
    max_syllables: int = 14,
    *,
    require_chorus: bool = True,
    structure_only: bool = False,
    redact: bool = False,
) -> dict:
    """Analyze a draft in memory. All source locations are one-based line numbers."""
    lines = text.lstrip("\ufeff").splitlines()
    sections: List[Section] = []
    warnings = []
    findings = []
    long_lines = []
    unestimated = []

    def warn(rule_id, message, number=None):
        warnings.append(f"Line {number}: {message}" if number else message)
        findings.append({"rule_id": rule_id, "line_number": number, "severity": "warning"})

    for number, raw in enumerate(lines, start=1):
        line = raw.strip()
        if not line:
            continue
        header = SECTION_RE.fullmatch(line)
        if not header and ("[" in line or "]" in line):
            warn("label.malformed", "Put one [Section] on its own line, then lyrics below it.", number)
            continue

        if header or not sections:
            if header:
                name = header.group(1).strip()
                if not name:
                    warn("label.empty", "Give this section a name inside the brackets.", number)
                    name = "Unlabeled"
                if number > 1 and lines[number - 2].strip():
                    warn("label.spacing", "Add a blank line before this section.", number)
            else:
                name = "Unlabeled"
                warn("label.missing", "Lyrics appear before the first section label.", number)

            sections.append(Section(
                f"Section {len(sections) + 1}" if redact else name,
                number, section_role(name), None if structure_only else 0,
            ))
            if header:
                continue

        if not any(char.isalnum() for char in line):
            warn("line.empty", "No letters or numbers found. Skipping this line.", number)
            continue

        section = sections[-1]
        syllables = None
        if not structure_only:
            counts = english_counts(line)
            if counts is None:
                section.words = None
                unestimated.append(number)
                warn("english.unavailable", "English estimates unavailable for this text. "
                     "Use --structure-only to skip estimates.", number)
            else:
                words, syllables = counts
                if section.words is not None:
                    section.words += words
                if syllables > max_syllables:
                    item = {"line_number": number, "section": section.name, "syllables": syllables}
                    if not redact:
                        item["text"] = line
                    long_lines.append(item)
                    findings.append({"rule_id": "english.limit", "line_number": number, "severity": "warning"})
        section.lyrics.append(LyricLine(number, line, syllables))

    if not sections:
        warn("draft.empty", "Empty draft. Add a section and a lyric line.")
    elif all(s.role == "instrumental" and not s.lyrics for s in sections):
        warn("draft.no_lyrics", "No lyric lines. Add a vocal section to check a lyric draft.")

    summaries = []
    outliers = []
    verses = []
    choruses = []
    last_verse = last_chorus = None
    for section in sections:
        estimates = [row.syllables for row in section.lyrics if row.syllables is not None]
        middle = median(estimates) if estimates else None
        summaries.append({
            "name": section.name,
            "line_number": section.number,
            "lines": len(section.lyrics),
            "words": section.words,
            "role": section.role,
            "syllables": [row.syllables for row in section.lyrics],
            "line_numbers": [row.number for row in section.lyrics],
            "median_syllables": middle,
        })
        if not section.lyrics:
            if section.role != "instrumental":
                warn("section.empty", "Empty section. Add lyrics or remove the label.", section.number)
            continue
        if section.role == "verse":
            if last_verse:
                verses.append(compare_verses(last_verse, section))
            last_verse = section
        elif section.role == "chorus":
            if last_chorus:
                choruses.append(compare_choruses(last_chorus, section))
            last_chorus = section

        if len(estimates) >= 3:
            for row in section.lyrics:
                if row.syllables is None:
                    continue
                delta = row.syllables - middle
                if abs(delta) >= max(3, middle / 2):
                    outliers.append({
                        "line_number": row.number, "syllables": row.syllables,
                        "median_syllables": middle, "syllable_delta": delta,
                    })
                    findings.append({"rule_id": "rhythm.outlier", "line_number": row.number, "severity": "advice"})

    if require_chorus and last_chorus is None:
        warn("chorus.missing", "Missing a non-empty [Chorus] or [Hook]. Use --no-chorus to allow this form.")

    return {
        "rules_version": RULES_VERSION,
        "estimate_mode": "off" if structure_only else "english_heuristic",
        "total_sections": len(sections),
        "total_lyric_lines": sum(len(s.lyrics) for s in sections),
        "total_words": None if (structure_only or unestimated) else sum(s.words for s in sections),
        "max_syllables_threshold": None if structure_only else max_syllables,
        "sections": summaries,
        "long_lines": long_lines,
        "unestimated_lines": unestimated,
        "warnings": warnings,
        "findings": findings,
        "rhythm_outliers": outliers,
        "verse_comparisons": verses,
        "chorus_comparisons": choruses,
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
        "Section breakdown (English estimates):" if result["estimate_mode"] == "english_heuristic"
        else "Section breakdown (estimates off):",
    ]
    for sec in result["sections"]:
        counts = ", ".join(str(display(n)) for n in sec["syllables"])
        pacing = f" | syllables per line: {counts}" if sec["median_syllables"] is not None else ""
        out.append(
            f"  - [{sec['name']}] (line {sec['line_number']}): "
            f"{quantity(sec['lines'], 'line')}, {quantity(sec['words'], 'word')}{pacing}"
        )

    if result["long_lines"]:
        out.extend(["", f"Lines over {result['max_syllables_threshold']} estimated syllables:"])
        for item in result["long_lines"]:
            suffix = f": {item['text']}" if "text" in item else ""
            out.append(f"  - Line {item['line_number']} [{item['section']}] (~{item['syllables']} syl){suffix}")

    if result["rhythm_outliers"]:
        out.extend(["", "Rhythm suggestions (read these lines against their neighbors):"])
        for item in result["rhythm_outliers"]:
            out.append(
                f"  - Line {item['line_number']}: ~{item['syllables']} syllables vs section median "
                f"{item['median_syllables']:g} ({item['syllable_delta']:+g})."
            )

    if result["verse_comparisons"]:
        out.extend(["", "Verse comparisons (by line position):"])
        for pair in result["verse_comparisons"]:
            note = (f"  - Labels at lines {pair['previous_section']} and {pair['current_section']}: "
                    f"{pair['previous_lines']} vs {pair['current_lines']} lyric lines.")
            if pair["pairs"]:
                peak = max(pair["pairs"], key=lambda p: abs(p["syllable_delta"]))
                if peak["syllable_delta"]:
                    note += (f" Largest change from line {peak['previous_line']} to {peak['current_line']}: "
                             f"{peak['syllable_delta']:+d} estimated syllables.")
                else:
                    note += " All comparable lines have matching estimates."
            out.append(note)

    if result["chorus_comparisons"]:
        out.extend(["", "Chorus comparisons (case and punctuation ignored):"])
        for pair in result["chorus_comparisons"]:
            note = (f"  - Labels at lines {pair['previous_section']} and {pair['current_section']}: "
                    f"{pair['match'].replace('_', ' ')}. "
                    f"{pair['shared_lines']} of {pair['current_lines']} current lines reused "
                    f"from {pair['previous_lines']} earlier lines.")
            if pair["new_lines"]:
                note += " New or changed lines: " + ", ".join(map(str, pair["new_lines"])) + "."
            out.append(note)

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
