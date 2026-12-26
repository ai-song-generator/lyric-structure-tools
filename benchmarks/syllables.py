"""Measure the dependency-free estimator against a pinned, local CMUdict file."""

import argparse
import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path

from lyric_check import VERSION, estimate_word_syllables

DIGEST = "81917843c7f44ce2b094ac63873c2c7a4cf802040792c455ba3ca406891c3d22"


def reference(text):
    # Count stress-bearing and unstressed vowels from the source file. Keep
    # this separate from the CLI parser so we are not testing it against itself.
    counts = defaultdict(set)
    for line in text.splitlines():
        tokens = line.partition("#")[0].split()
        if not tokens:
            continue
        word = re.sub(r"\(\d+\)$", "", tokens[0].lower())
        if re.fullmatch("[a-z]+", word):
            size = sum(phone.endswith(("0", "1", "2")) for phone in tokens[1:])
            if size:
                counts[word].add(size)
    return {word: next(iter(sizes)) for word, sizes in counts.items() if len(sizes) == 1}


def score(deltas):
    size = len(deltas)
    exact = deltas.count(0)
    return {
        "words": size,
        "exact": exact,
        "agreement_percent": round(exact * 100 / size, 3),
        "mean_absolute_error": round(sum(map(abs, deltas)) / size, 5),
        "under": sum(d < 0 for d in deltas),
        "over": sum(d > 0 for d in deltas),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dictionary", type=Path)
    args = parser.parse_args()
    try:
        raw = args.dictionary.read_bytes()
    except OSError:
        parser.error("Cannot read dictionary")
    if hashlib.sha256(raw).hexdigest() != DIGEST:
        parser.error("Unexpected dictionary. See BENCHMARKS.md for the exact revision and line endings.")
    words = reference(raw.decode("utf-8"))
    errors = {w: estimate_word_syllables(w) - n for w, n in words.items()}
    report = {
        "version": VERSION,
        "sha256": DIGEST,
        "all": score(list(errors.values())),
        "ces_ges": score([d for w, d in errors.items() if w.endswith(("ces", "ges"))]),
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
