#!/usr/bin/env python3
"""Check lyric structure and estimate English syllables offline."""

import argparse
import html
import json
import re
import sys
import unicodedata
from bisect import bisect_left
from collections import defaultdict, deque
from dataclasses import dataclass, field
from pathlib import Path
from statistics import median
from typing import Dict, Iterable, List, Optional, Tuple, Union

VERSION = "0.4.0"
RULES_VERSION = "0.4.0"
SECTION_RE = re.compile(r"\[([^\[\]]*)\]")
CHORUS_NAMES = {
    "chorus",
    "hook",
    "final chorus",
    "final hook",
    "refrain",
    "refrão",
    "coro",
    "estribillo",
    "副歌",
    "サビ",
    "후렴",
    "후렴구",
}
VERSE_NAMES = {"verse", "verso", "estrofa", "couplet", "主歌", "ヴァース", "벌스"}
INSTRUMENTAL_NAMES = {
    "instrumental",
    "instrumental intro",
    "instrumental break",
    "instrumental interlude",
    "instrumental outro",
    "guitar solo",
    "bass solo",
    "drum solo",
    "piano solo",
    "sax solo",
    "saxophone solo",
    "间奏",
    "間奏",
    "吉他独奏",
    "吉他獨奏",
}
WORD_RE = re.compile(r"[a-zA-Z]+(?:['’][a-zA-Z]+)*")


# One reading for a short list of common exceptions. A local dictionary
# can override this approximation when the reader needs more detail.
_WORD_COUNTS = {
    "anyone": 3,
    "area": 3,
    "business": 2,
    "choir": 2,
    "every": 2,
    "idea": 3,
    "maybe": 2,
    "reality": 4,
    "rhythm": 2,
    "rhythms": 2,
    "someone": 2,
    "prayer": 1,
    "guard": 1,
    "guards": 1,
}


def estimate_word_syllables(word: str) -> int:
    """Estimate one English word from vowel nuclei, suffixes and hiatus."""
    word = re.sub(r"[^a-z]", "", word.lower())
    if not word:
        return 0
    if word in _WORD_COUNTS:
        return _WORD_COUNTS[word]

    # Mark consonantal letters before counting vowel groups.
    stem = re.sub(r"^y(?=[aeiou])", "", word)
    stem = re.sub(r"qu(?=[aeiou])", "q", stem)
    stem = re.sub(r"gue(?=s?$)", "g", stem)
    stem = re.sub(r"(?<=[^aeiouy])e(?=ly$|ness|less|ful|ments?$)", "", stem)
    if stem.endswith("ed") and not stem.endswith(("ted", "ded")):
        stem = stem[:-1] if re.search(r"[^aeiouyl]led$", stem) else stem[:-2]
    elif stem.endswith("es") and not re.search(r"(?:[csxzg]|[cs]h|[^aeiouyl]l)es$", stem):
        stem = stem[:-2]
    elif stem.endswith("e") and not re.search(r"[^aeiouyl]le$", stem):
        stem = stem[:-1]

    # Diphthongs usually form one nucleus. Count common vowel breaks
    # separately, except the compressed vowels in e.g. 'station'.
    stem = re.sub(r"(?<=[aeiou])y(?=[aeiou])", "-", stem)
    stem = re.sub(r"^re(?=act|en[tf]|in[tsv]|aliz|app|org|est|open)", "re-", stem)
    stem = re.sub(r"(?<![qg])u(?=ers?$)", "u-", stem)
    stem = re.sub(r"([aeouy])(?=ing$)", r"\1-", stem)
    stem = re.sub(r"(?<![csxt])i(?=[auo])", "i-", stem)
    stem = re.sub(r"(?<=[^aeiouy])i(?=ers?$|est$|et$|en[ct])", "i-", stem)
    stem = re.sub(r"o(?=e[mt]|e$|ism)", "o-", stem)
    stem = re.sub(r"e(?=o(?![pu])|a[tb](?:e|i|or|le))", "e-", stem)
    stem = re.sub(r"u(?=[ao]|e[nl])", "u-", stem)
    # A syllabic consonant can survive a silent ending in e.g. "prism".
    count = len(re.findall(r"[aeiouy]+", stem))
    if re.search(r"isms?$", stem):
        count += 1
    if re.match(r"mc[^aeiouy]", word):
        count += 1
    return max(1, count)


VOWELS = frozenset("AA AE AH AO AW AY EH ER EY IH IY OW OY UH UW".split())
CONSONANTS = frozenset("B CH D DH F G HH JH K L M N NG P R S SH T TH V W Y Z ZH".split())


@dataclass(frozen=True)
class Pronunciation:
    """Information shared by every listed pronunciation of a word."""

    syllables: Optional[int]
    ending: Optional[str]
    ambiguous_ending: bool = False


Dictionary = Dict[str, Pronunciation]


def parse_cmudict(rows: Iterable[str]) -> Dictionary:
    """Read standard CMUdict entries. Skip punctuation and nonword headwords."""
    result: Dictionary = {}
    for number, raw in enumerate(rows, 1):
        if number == 1 and raw.startswith("\ufeff"):
            raw = raw[1:]
        row = raw.partition("#")[0].strip()
        if not row or row.startswith(";;;"):
            continue
        key, *phones = row.split()
        word = re.sub(r"\([0-9]+\)$", "", key).lower().replace("’", "'")
        if not WORD_RE.fullmatch(word):
            continue
        stressed = None
        count = 0
        if not phones:
            raise ValueError(f"Missing pronunciation on dictionary line {number}")
        for i, phone in enumerate(phones):
            if phone in CONSONANTS:
                continue
            if phone[:-1] not in VOWELS or phone[-1] not in "012":
                raise ValueError(f"Invalid phone on dictionary line {number}")
            count += 1
            if phone[-1] != "0":
                stressed = i
        if not count:  # Interjections such as "shh" lack syllabic phones.
            continue
        ending = None
        if stressed is not None:
            # Treat secondary and primary stress as stressed. Keep the vowel
            # identity and every phone after it, including weak syllables.
            ending = " ".join(phone.rstrip("012") for phone in phones[stressed:])
        prior = result.get(word)
        if prior is None:
            result[word] = Pronunciation(count, ending)
        else:
            ambiguous = prior.ambiguous_ending or prior.ending != ending
            result[word] = Pronunciation(
                count if prior.syllables == count else None,
                None if ambiguous else ending,
                ambiguous,
            )
    if not result:
        raise ValueError("No usable pronunciations in dictionary")
    return result


def load_cmudict(path: Union[Path, str]) -> Dictionary:
    """Load a local UTF-8 pronunciation dictionary once for any number of drafts."""
    with Path(path).open(encoding="utf-8-sig") as rows:
        return parse_cmudict(rows)


def english_words(line: str) -> List[str]:
    """Count the entire line or skip it. Never count just the ASCII fragments."""
    for char in line:
        if char.isnumeric():
            return []
        if not char.isascii() and (char.isalpha() or unicodedata.category(char).startswith("M")):
            return []
    return WORD_RE.findall(line.lower().replace("’", "'"))


def count_syllables(words: List[str], cmudict: Optional[Dictionary]) -> Tuple[int, int]:
    """Return the count and the number of words resolved by the dictionary."""
    total = resolved = 0
    for word in words:
        entry = cmudict.get(word) if cmudict else None
        if entry and entry.syllables is not None:
            total += entry.syllables
            resolved += 1
        else:
            total += estimate_word_syllables(word)
    return total, resolved


def english_counts(line: str, cmudict: Optional[Dictionary] = None) -> Optional[Tuple[int, int]]:
    words = english_words(line)
    if not words:
        return None
    return len(words), count_syllables(words, cmudict)[0]


def estimate_line_syllables(line: str, cmudict: Optional[Dictionary] = None) -> Optional[int]:
    counts = english_counts(line, cmudict)
    return counts[1] if counts else None


def section_role(name: str) -> str:
    """Only complete labels match. Never treat a pre-chorus as a chorus."""
    normalized = " ".join(unicodedata.normalize("NFC", name.casefold()).split())
    normalized = re.sub(r" ?[0-9\uff10-\uff19]+$", "", normalized)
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
            pairs.append(
                {
                    "previous_line": left.number,
                    "current_line": right.number,
                    "syllable_delta": right.syllables - left.syllables,
                }
            )
    return {
        "rule_id": "verse.balance",
        "previous_section": previous.number,
        "current_section": current.number,
        "previous_lines": len(previous.lyrics),
        "current_lines": len(current.lyrics),
        "pairs": pairs,
    }


def rhyme_label(index: int) -> str:
    label = ""
    while index >= 0:
        index, letter = divmod(index, 26)
        label = chr(65 + letter) + label
        index -= 1
    return label


def rhyme_scheme(section: Section, cmudict: Dictionary, redact: bool) -> dict:
    """Classify exact stressed endings within one section, never guessing by spelling."""
    groups: Dict[str, str] = {}
    first_seen: Dict[str, int] = {}
    rows = []
    for line in section.lyrics:
        words = english_words(line.text)
        word = words[-1] if words else None
        entry = cmudict.get(word) if word else None
        label = "?"
        if not word:
            status = "unsupported"
        elif entry is None:
            status = "unknown"
        elif entry.ambiguous_ending:
            status = "ambiguous"
        elif entry.ending is None:
            status = "unstressed"
        else:
            status = "resolved"
            label = groups.setdefault(entry.ending, rhyme_label(len(groups)))
        row = {"line_number": line.number, "group": label, "status": status}
        if word:
            if not redact:
                row["word"] = word
            if word in first_seen:
                row["repeat_of"] = first_seen[word]
            else:
                first_seen[word] = line.number
        rows.append(row)
    # Compact ABAB notation until a section needs two-letter labels.
    separator = " " if len(groups) > 26 else ""
    return {
        "section_line": section.number,
        "scheme": separator.join(row["group"] for row in rows),
        "lines": rows,
    }


def _east_asian(char: str) -> bool:
    # U+30FC is named KATAKANA-HIRAGANA PROLONGED SOUND MARK.
    return char == "ー" or unicodedata.name(char, "").startswith(("CJK ", "KATAKANA ", "HIRAGANA ", "HANGUL "))


def refrain_key(line: LyricLine) -> str:
    """Keep marks attached to their base character across scripts."""
    text = unicodedata.normalize("NFC", line.text.casefold())
    chars: List[str] = []
    separator = space = False
    for char in text:
        if char in "'’":
            continue
        if char.isalnum() or unicodedata.category(char).startswith("M"):
            if chars and separator and (space or not (_east_asian(chars[-1]) and _east_asian(char))):
                chars.append(" ")
            chars.append(char)
            separator = space = False
        else:
            separator = True
            space = space or char.isspace()
    return "".join(chars)


# Keep the extra work for highly repetitive choruses bounded.
_CHORUS_PAIR_BUDGET = 100_000


def _ordered_chain(candidates: Iterable[Tuple[int, int]]) -> List[Tuple[int, int]]:
    """Longest strictly increasing chain of (current, previous) pairs."""
    tails: List[int] = []
    last: List[int] = []
    nodes: List[Tuple[int, int, int]] = []
    for current, previous in candidates:
        slot = bisect_left(tails, previous)
        if slot < len(tails) and tails[slot] == previous:
            continue  # Prefer the first current line for an identical tail.
        parent = last[slot - 1] if slot else -1
        nodes.append((current, previous, parent))
        if slot == len(tails):
            tails.append(previous)
            last.append(len(nodes) - 1)
        else:
            tails[slot] = previous
            last[slot] = len(nodes) - 1
    chain = []
    index = last[-1] if last else -1
    while index != -1:
        current, previous, index = nodes[index]
        chain.append((current, previous))
    return chain[::-1]


def _candidate_pairs(before: List[str], after: List[str]) -> Iterable[Tuple[int, int]]:
    """Yield equal-line pairs, narrowing the search for dense repetitions."""
    positions = defaultdict(list)
    for i, key in enumerate(before):
        positions[key].append(i)

    # In a dense comparison keep candidates near the same occurrence number.
    # A radius of at least one allows the first copy to be deleted or added.
    total = sum(len(positions.get(key, ())) for key in after)
    radius = max(1, _CHORUS_PAIR_BUDGET // (2 * len(after))) if total > _CHORUS_PAIR_BUDGET else None
    seen = defaultdict(int)
    for j, key in enumerate(after):
        indices = positions.get(key, ())
        if radius is not None:
            rank = seen[key]
            seen[key] += 1
            indices = indices[max(0, rank - radius) : rank + radius + 1]
        # Hunt–Szymanski LCS. Descending previous indices prevent choosing
        # two different copies for the same current line.
        for i in reversed(indices):
            yield j, i


def _anchors(before: List[str], after: List[str]) -> List[Tuple[int, int]]:
    """Match in-order lines before assigning any moves."""
    # A plain insertion or deletion needs only a linear scan, even if every
    # line is identical. Match the shorter chorus inside the longer one.
    scan_previous = len(after) <= len(before)
    shorter, longer = (after, before) if scan_previous else (before, after)
    chain = []
    for index, key in enumerate(longer):
        slot = len(chain)
        if slot == len(shorter):
            break
        if key == shorter[slot]:
            chain.append((slot, index) if scan_previous else (index, slot))
    if len(chain) == len(shorter):
        return chain

    return _ordered_chain(_candidate_pairs(before, after))


def line_changes(
    previous: Section,
    current: Section,
    matches: Dict[int, int],
    anchors: Optional[List[Tuple[int, int]]] = None,
) -> list:
    """Pair replacements only within gaps between stable lines."""
    if anchors is None:
        anchors = _ordered_chain(sorted(matches.items()))
    before, after = previous.lyrics, current.lyrics
    used = set(matches.values())
    changes = []

    def record(kind, left, right):
        changes.append(
            {
                "kind": kind,
                "previous_line": before[left].number if left is not None else None,
                "current_line": after[right].number if right is not None else None,
            }
        )

    start_current = start_previous = 0
    for right, left in anchors + [(len(after), len(before))]:
        available = (i for i in range(start_previous, left) if i not in used)
        for j in range(start_current, right):
            if j in matches:
                record("moved", matches[j], j)
            else:
                old = next(available, None)
                record("modified" if old is not None else "added", old, j)
        for i in available:
            record("removed", i, None)
        if right < len(after):
            record("unchanged", left, right)
        start_current, start_previous = right + 1, left + 1
    return changes


def compare_choruses(previous: Section, current: Section) -> dict:
    before = [refrain_key(line) for line in previous.lyrics]
    after = [refrain_key(line) for line in current.lyrics]
    anchors = _anchors(before, after)
    matches = dict(anchors)
    stable = set(matches.values())
    positions = defaultdict(deque)
    for i, key in enumerate(before):
        if i not in stable:
            positions[key].append(i)
    new_lines = []
    for j, key in enumerate(after):
        if j in matches:
            continue
        if positions.get(key):
            matches[j] = positions[key].popleft()
        else:
            new_lines.append(current.lyrics[j].number)
    shared = len(matches)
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
        "changes": line_changes(previous, current, matches, anchors),
    }


def analyze_lyrics(
    text: str,
    max_syllables: int = 14,
    *,
    require_chorus: bool = True,
    structure_only: bool = False,
    redact: bool = False,
    cmudict: Optional[Dictionary] = None,
    rhyme: bool = False,
) -> dict:
    """Analyze a draft in memory. All source locations are one-based line numbers."""
    if rhyme and not cmudict:
        raise ValueError("Rhyme analysis requires a pronunciation dictionary")
    if structure_only and cmudict is not None:
        raise ValueError("Structure-only mode does not use pronunciations")
    if max_syllables < 1:
        raise ValueError("The syllable limit must be positive")
    lines = text.lstrip("\ufeff").splitlines()
    sections: List[Section] = []
    warnings = []
    findings = []
    long_lines = []
    unestimated = []
    boundary = False
    resolved = fallback = 0

    def warn(rule_id, message, number=None):
        warnings.append(f"Line {number}: {message}" if number else message)
        findings.append({"rule_id": rule_id, "line_number": number, "severity": "warning"})

    for number, raw in enumerate(lines, start=1):
        line = raw.strip()
        if not line:
            continue
        header = SECTION_RE.fullmatch(line)
        if not header and ("[" in line or "]" in line):
            # Do not silently attribute text after a broken heading to
            # the previous section. Start an unnamed section if text follows.
            boundary = True
            warn("label.malformed", "Put one [Section] on its own line, then lyrics below it.", number)
            continue

        if header or not sections or boundary:
            boundary = False
            if header:
                name = header.group(1).strip()
                if not name:
                    warn("label.empty", "Give this section a name inside the brackets.", number)
                    name = "Unlabeled"
                if number > 1 and lines[number - 2].strip():
                    warn("label.spacing", "Add a blank line before this section.", number)
            else:
                name = "Unlabeled"
                warn("label.missing", "Lyrics need a valid section label.", number)

            sections.append(
                Section(
                    f"Section {len(sections) + 1}" if redact else name,
                    number,
                    section_role(name),
                    None if structure_only else 0,
                )
            )
            if header:
                continue

        if not any(char.isalnum() for char in line):
            warn("line.empty", "No letters or numbers found. Skipping this line.", number)
            continue

        section = sections[-1]
        syllables = None
        if not structure_only:
            words = english_words(line)
            if not words:
                section.words = None
                unestimated.append(number)
                warn(
                    "english.unavailable",
                    "English estimates unavailable for this text. Use --structure-only to skip estimates.",
                    number,
                )
            else:
                syllables, hits = count_syllables(words, cmudict)
                resolved += hits
                fallback += len(words) - hits
                if section.words is not None:
                    section.words += len(words)
                if syllables > max_syllables:
                    item = {"line_number": number, "section": section.name, "syllables": syllables}
                    if not redact:
                        item["text"] = line
                    long_lines.append(item)
                    findings.append(
                        {"rule_id": "english.limit", "line_number": number, "severity": "warning"}
                    )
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
        summaries.append(
            {
                "name": section.name,
                "line_number": section.number,
                "lines": len(section.lyrics),
                "words": section.words,
                "role": section.role,
                "syllables": [row.syllables for row in section.lyrics],
                "line_numbers": [row.number for row in section.lyrics],
                "median_syllables": middle,
            }
        )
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
                    outliers.append(
                        {
                            "line_number": row.number,
                            "syllables": row.syllables,
                            "median_syllables": middle,
                            "syllable_delta": delta,
                        }
                    )
                    findings.append(
                        {"rule_id": "rhythm.outlier", "line_number": row.number, "severity": "advice"}
                    )

    if require_chorus and last_chorus is None:
        warn(
            "chorus.missing", "Missing a non-empty [Chorus] or [Hook]. Use --no-chorus to allow this form."
        )

    mode = "off" if structure_only else "english_heuristic"
    if cmudict is not None:
        mode = "english_cmudict"
    return {
        "rules_version": RULES_VERSION,
        "estimate_mode": mode,
        "dictionary_coverage": {"resolved": resolved, "fallback": fallback}
        if cmudict is not None
        else None,
        "rhyme_schemes": [rhyme_scheme(s, cmudict, redact) for s in sections if s.lyrics] if rhyme else [],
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


def _markdown_text(value: str) -> str:
    """Render draft strings literally inside a Markdown list or table."""
    return re.sub(r"([\\`*_{}\[\]()~|])", r"\\\1", html.escape(value))


def format_report(result: dict, *, markdown: bool = False) -> str:
    def display(count):
        return count if count is not None else "n/a"

    def quantity(count, unit):
        return f"{display(count)} {unit}" + ("" if count == 1 else "s")

    def heading(title):
        out.extend(["", f"## {title}" if markdown else f"{title}:"])

    def literal(value):
        return _markdown_text(value) if markdown else value

    out = ["# Lyric review", ""] if markdown else []
    out.append(
        f"Sections: {result['total_sections']} | Lyric lines: {result['total_lyric_lines']} "
        f"| Words: {display(result['total_words'])}"
    )
    mode = result["estimate_mode"]
    heading(
        "Section breakdown (estimates off)" if mode == "off" else "Section breakdown (English estimates)"
    )
    if mode == "english_cmudict":
        coverage = result["dictionary_coverage"]
        out.append(
            f"Words counted by dictionary: {coverage['resolved']} | "
            f"Heuristic fallback: {coverage['fallback']}"
        )
    if markdown:
        out.extend(
            [
                "",
                "| Label line | Section | Lines | Words | Syllables per line |",
                "| ---: | --- | ---: | ---: | --- |",
            ]
        )
    for sec in result["sections"]:
        counts = ", ".join(str(display(n)) for n in sec["syllables"])
        if markdown:
            out.append(
                f"| {sec['line_number']} | {literal(sec['name'])} | {sec['lines']} "
                f"| {display(sec['words'])} | {counts or '—'} |"
            )
        else:
            pacing = f" | syllables per line: {counts}" if sec["median_syllables"] is not None else ""
            out.append(
                f"  - [{sec['name']}] (line {sec['line_number']}): "
                f"{quantity(sec['lines'], 'line')}, {quantity(sec['words'], 'word')}{pacing}"
            )

    if result["long_lines"]:
        heading(f"Lines over {result['max_syllables_threshold']} estimated syllables")
        for item in result["long_lines"]:
            suffix = f": {literal(item['text'])}" if "text" in item else ""
            out.append(
                f"  - Line {item['line_number']} [{literal(item['section'])}] (~{item['syllables']} syl){suffix}"
            )

    if result["rhythm_outliers"]:
        heading("Rhythm suggestions (read these lines against their neighbors)")
        for item in result["rhythm_outliers"]:
            out.append(
                f"  - Line {item['line_number']}: ~{item['syllables']} syllables vs section median "
                f"{item['median_syllables']:g} ({item['syllable_delta']:+g})."
            )

    if result["verse_comparisons"]:
        heading("Verse comparisons (by line position)")
        for pair in result["verse_comparisons"]:
            note = (
                f"  - Labels at lines {pair['previous_section']} and {pair['current_section']}: "
                f"{pair['previous_lines']} vs {pair['current_lines']} lyric lines."
            )
            if pair["pairs"]:
                peak = max(pair["pairs"], key=lambda p: abs(p["syllable_delta"]))
                if peak["syllable_delta"]:
                    note += (
                        f" Largest change from line {peak['previous_line']} to {peak['current_line']}: "
                        f"{peak['syllable_delta']:+d} estimated syllables."
                    )
                else:
                    note += " All comparable lines have matching estimates."
            out.append(note)

    if result["chorus_comparisons"]:
        heading("Chorus comparisons")
        for pair in result["chorus_comparisons"]:
            note = (
                f"Labels at lines {pair['previous_section']} and {pair['current_section']}: "
                f"{pair['match'].replace('_', ' ')}. "
                f"{pair['shared_lines']} of {pair['current_lines']} current lines reused "
                f"from {pair['previous_lines']} earlier lines."
            )
            if pair["new_lines"]:
                note += " New or changed lines: " + ", ".join(map(str, pair["new_lines"])) + "."
            if markdown:
                out.extend(
                    ["", note, "", "| Change | Previous line | Current line |", "| --- | ---: | ---: |"]
                )
            else:
                out.append("  - " + note)
            for change in pair["changes"]:
                left, right = change["previous_line"] or "-", change["current_line"] or "-"
                if markdown:
                    out.append(f"| {change['kind']} | {left} | {right} |")
                else:
                    out.append(f"    {change['kind']:<9} {left:>3} -> {right}")

    if result["rhyme_schemes"]:
        heading("End rhymes by section")
        for scheme in result["rhyme_schemes"]:
            out.append(f"  - Section at line {scheme['section_line']}: {scheme['scheme']}")
            for row in scheme["lines"]:
                detail = f" ({row['status']})" if row["status"] != "resolved" else ""
                if "repeat_of" in row:
                    detail += f" (same word as line {row['repeat_of']})"
                word = " " + row["word"] if "word" in row else ""
                out.append(f"    - Line {row['line_number']}: {row['group']}{word}{detail}")

    if result["warnings"]:
        heading("Warnings")
        out.extend(f"  - {warning}" for warning in result["warnings"])

    if not result["long_lines"] and not result["warnings"]:
        out.extend(["", "Checks passed."])

    return "\n".join(out)


def format_markdown(result: dict) -> str:
    """Render a report suitable for a Markdown file or review comment."""
    return format_report(result, markdown=True)


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        # argparse normally echoes invalid option values, including paths.
        if "--redact" in sys.argv[1:]:
            message = "Invalid options or unreadable input. Use --help to check accepted formats."
        super().error(message)


def main() -> int:
    parser = _Parser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--version", action="version", version=f"%(prog)s {VERSION}")
    parser.add_argument("file", help="UTF-8 lyric file, or - for standard input")
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--json", action="store_true", help="Output JSON")
    output.add_argument("--markdown", action="store_true", help="Output a Markdown review")
    parser.add_argument("--redact", action="store_true", help="Hide lyrics, section names and rhyme words")
    parser.add_argument("--strict", action="store_true", help="Exit 1 for warnings or over-limit lines")
    parser.add_argument("--no-chorus", action="store_true", help="Allow songs without a chorus or hook")
    parser.add_argument("--cmudict", type=Path, help="Use a local UTF-8 CMUdict file for English estimates")
    parser.add_argument(
        "--rhyme", action="store_true", help="Show English end rhyme groups (requires --cmudict)"
    )
    pacing = parser.add_mutually_exclusive_group()
    pacing.add_argument("--structure-only", action="store_true", help="Skip word and syllable estimates")
    pacing.add_argument(
        "--max-syllables", type=int, default=14, help="Estimated syllable limit (default 14)"
    )
    args = parser.parse_args()
    if args.max_syllables < 1:
        parser.error("--max-syllables must be a positive integer")
    if args.rhyme and not args.cmudict:
        parser.error("--rhyme requires --cmudict PATH")
    if args.structure_only and args.cmudict:
        parser.error("--structure-only conflicts with --cmudict")

    dictionary = None
    if args.cmudict:
        try:
            if not args.cmudict.is_file():
                parser.error("expected a readable pronunciation dictionary")
            dictionary = load_cmudict(args.cmudict)
        except (OSError, UnicodeDecodeError):
            parser.error("expected a readable UTF-8 pronunciation dictionary")
        except ValueError as error:
            parser.error(str(error))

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
        text,
        args.max_syllables,
        require_chorus=not args.no_chorus,
        structure_only=args.structure_only,
        redact=args.redact,
        cmudict=dictionary,
        rhyme=args.rhyme,
    )
    # Keep the CLI's UTF-8 contract when stdout is piped on Windows.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(format_report(result, markdown=args.markdown))
    return 1 if args.strict and (result["warnings"] or result["long_lines"]) else 0


if __name__ == "__main__":
    raise SystemExit(main())
