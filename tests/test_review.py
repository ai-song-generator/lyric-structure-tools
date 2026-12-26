"""Regression cases for section boundaries, refrain edits and offline phonetics."""

import itertools
import json
import os
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from lyric_check import (
    analyze_lyrics,
    estimate_line_syllables,
    format_markdown,
    load_cmudict,
    parse_cmudict,
)

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "examples/lanterns.txt"
LEXICON = ROOT / "examples/lanterns.dict"


def cli(*args, stdin=b"", encoding="utf-8"):
    return subprocess.run(
        [sys.executable, "-B", "lyric_check.py", *args],
        cwd=ROOT,
        input=stdin,
        capture_output=True,
        env={**os.environ, "PYTHONIOENCODING": encoding},
        timeout=15,
    )


class RefrainTests(unittest.TestCase):
    def test_malformed_label_is_a_boundary(self):
        for broken in ("[Verse", "Verse]", "[Verse] Bridge", "[A][B]", "[[Bridge]]"):
            with self.subTest(broken=broken):
                result = analyze_lyrics(f"[Hook]\n\n{broken}\nA line\nAnother\n\n[Verse]\nA third")
                self.assertEqual([s["line_numbers"] for s in result["sections"]], [[], [4, 5], [8]])
                self.assertEqual(
                    [item["rule_id"] for item in result["findings"]],
                    ["label.malformed", "label.missing", "section.empty", "chorus.missing"],
                )

    def test_orthographic_boundaries(self):
        for before, after, repeat in [
            ("コーヒー どうぞ", "コーヒーどうぞ", False),
            ("コーヒどうぞ", "コーヒーどうぞ", False),
            ("待って、いて", "待っていて", True),
            ("天色，亮了", "天色亮了", True),
            ("का", "की", False),
            ("พี่", "พี", False),
            ("Luz de café", "LUZ DE CAFE\u0301", True),
            ("밤 거리", "밤거리", False),
            ("the gate", "thegate", False),
        ]:
            with self.subTest(before=before, after=after):
                report = analyze_lyrics(f"[Hook]\n{before}\n\n[Chorus]\n{after}", structure_only=True)
                self.assertEqual(report["chorus_comparisons"][0]["match"] == "repeat", repeat)

    def test_punctuation_after_a_prolonged_sound_mark(self):
        punctuated = "コーヒー、どうぞ"
        plain = "コーヒーどうぞ"
        for before, after in [(punctuated, plain), (plain, punctuated)]:
            with self.subTest(before=before):
                report = analyze_lyrics(f"[Chorus]\n{before}\n\n[Chorus]\n{after}", structure_only=True)
                (pair,) = report["chorus_comparisons"]
                self.assertEqual(pair["match"], "repeat")
                self.assertEqual(pair["shared_lines"], 1)
                self.assertEqual(pair["new_lines"], [])
                self.assertEqual(pair["changes"], [{"kind": "unchanged", "previous_line": 2, "current_line": 5}])

    def test_all_changes_and_original_line_numbers(self):
        result = analyze_lyrics(DEMO.read_text(encoding="utf-8"))
        (pair,) = result["chorus_comparisons"]
        self.assertEqual(pair["new_lines"], [18, 19])
        self.assertEqual(pair["shared_lines"], 3)
        self.assertEqual(
            [(x["kind"], x["previous_line"], x["current_line"]) for x in pair["changes"]],
            [
                ("moved", 9, 15),
                ("unchanged", 8, 16),
                ("removed", 10, None),
                ("unchanged", 11, 17),
                ("modified", 12, 18),
                ("added", None, 19),
            ],
        )

    def test_repeated_line_at_the_start(self):
        for earlier, later, expected in [
            (
                ["Stay!", "Daylight at the gate", "Stay"],
                ["Daylight at the gate", "STAY"],
                [("removed", 2, None), ("unchanged", 3, 7), ("unchanged", 4, 8)],
            ),
            (
                ["Daylight at the gate", "Stay"],
                ["Stay", "Daylight at the gate", "STAY"],
                [("added", None, 6), ("unchanged", 2, 7), ("unchanged", 3, 8)],
            ),
        ]:
            text = "\n".join(["[Chorus]", *earlier, "", "[Final Chorus]", *later])
            (pair,) = analyze_lyrics(text, redact=True)["chorus_comparisons"]
            actual = [(c["kind"], c["previous_line"], c["current_line"]) for c in pair["changes"]]
            self.assertEqual(actual, expected)
            self.assertNotIn("daylight", json.dumps(pair).lower())

    def test_long_repetitions(self):
        # Over a million possible equal pairs. Pure deletions stay exact.
        block = ["Stay", "Wait"] * 800
        earlier = ["Stay", *block]
        for later, counts in [
            (block, {"removed": 1, "unchanged": len(block)}),
            ([*block, "Stay"], {"moved": 1, "unchanged": len(block)}),
        ]:
            text = "\n".join(["[Chorus]", *earlier, "", "[Chorus]", *later])
            (pair,) = analyze_lyrics(text, structure_only=True)["chorus_comparisons"]
            self.assertEqual(Counter(c["kind"] for c in pair["changes"]), counts)
            self.assertEqual(pair["shared_lines"], len(later))

    def test_no_double_counting_across_insertions_deletions_and_duplicates(self):
        # All 900 pairs of one-to-four-line refrains using two different words.
        refrains = [rows for n in range(1, 5) for rows in itertools.product(("Red", "Blue"), repeat=n)]
        # An independent oracle. Enumerate every possible ordered subset
        # of each short refrain, including the empty sequence.
        subsets = {
            rows: {seq for n in range(len(rows) + 1) for seq in itertools.combinations(rows, n)}
            for rows in refrains
        }
        for before, after in itertools.product(refrains, repeat=2):
            draft = "\n".join(["[Hook]", *before, "", "[Chorus]", *after])
            result = analyze_lyrics(draft, structure_only=True, redact=True)
            (pair,) = result["chorus_comparisons"]
            changes = pair["changes"]
            for field, section in zip(("previous_line", "current_line"), result["sections"]):
                seen = [c[field] for c in changes if c[field] is not None]
                self.assertEqual(sorted(seen), section["line_numbers"], draft)
            shared = sum((Counter(before) & Counter(after)).values())
            self.assertEqual(pair["shared_lines"], shared, draft)
            exact = [c for c in changes if c["kind"] in {"unchanged", "moved"}]
            self.assertEqual(len(exact), shared, draft)
            stable = [c for c in exact if c["kind"] == "unchanged"]
            optimum = max(map(len, subsets[before] & subsets[after]))
            self.assertEqual(len(stable), optimum, draft)
            for key in ("previous_line", "current_line"):
                ordered = [c[key] for c in stable]
                self.assertEqual(ordered, sorted(ordered), draft)
            self.assertEqual(
                [c["current_line"] for c in changes if c["kind"] in {"added", "modified"}],
                pair["new_lines"],
                draft,
            )
            for change in exact:
                lines = draft.splitlines()
                self.assertEqual(lines[change["previous_line"] - 1], lines[change["current_line"] - 1])


class PronunciationTests(unittest.TestCase):
    def test_rhyme_classification_is_distinct_from_word_repetition(self):
        dictionary = parse_cmudict(["RAIN R EY1 N", "reign R EY1 N", "Train T R EY2 N", "tin T IH1 N"])
        result = analyze_lyrics("[Hook]\nRain\nreign\nRAIN!\nTrain\nTin", cmudict=dictionary, rhyme=True)
        (section,) = result["rhyme_schemes"]
        self.assertEqual(section["scheme"], "AAAAB")
        self.assertEqual(section["lines"][2]["repeat_of"], 2)
        self.assertNotIn("repeat_of", section["lines"][1])
        self.assertNotIn("repeat_of", section["lines"][3])

    def test_complete_sound_from_the_last_stress(self):
        dictionary = parse_cmudict(
            [
                "coal K OW1 L",
                "cold K OW1 L D",
                "foal F OW1 L",
                "fold F OW1 L D",
                "colder K OW1 L D ER0",
                "holder HH OW1 L D ER0",
            ]
        )
        result = analyze_lyrics(
            "[Hook]\ncoal\ncold\nfoal\nfold\ncolder\nholder", cmudict=dictionary, rhyme=True
        )
        self.assertEqual(result["rhyme_schemes"][0]["scheme"], "ABABCC")

    def test_pronunciation_agreement_is_per_feature(self):
        entries = [
            "READ R IY1 D",
            "read(2)  R EH1 D # past",
            "fire F AY1 R",
            "fire(2) F AY1 ER0",
            "night N AY1 T",
            "night(2) N AY1 T",
            "a AH0",
            ";;; comment",
            "! B AE1 NG",
        ]
        dictionary = parse_cmudict(entries)
        self.assertEqual(parse_cmudict(reversed(entries)), dictionary)
        self.assertIsNone(dictionary["fire"].syllables)
        self.assertEqual(dictionary["read"].syllables, 1)
        result = analyze_lyrics("[Hook]\nRead\nFire\nNight\nA\nXyzy\n天空", cmudict=dictionary, rhyme=True)
        self.assertEqual(result["dictionary_coverage"], {"resolved": 3, "fallback": 2})
        (section,) = result["rhyme_schemes"]
        self.assertEqual(section["scheme"], "??A???")
        self.assertEqual(
            [line["status"] for line in section["lines"]],
            ["ambiguous", "ambiguous", "resolved", "unstressed", "unknown", "unsupported"],
        )
        self.assertEqual(result["unestimated_lines"], [7])

    def test_dictionary_coverage_and_hard_limit(self):
        dictionary = parse_cmudict(["XY Z EH1 D IY0", "don’t D OW1 N T"])
        self.assertEqual(estimate_line_syllables("Xy don’t", dictionary), 3)
        result = analyze_lyrics("[Hook]\nXy don't\nXy radio", cmudict=dictionary, max_syllables=2)
        self.assertEqual(result["dictionary_coverage"], {"resolved": 3, "fallback": 1})
        self.assertEqual(result["estimate_mode"], "english_cmudict")
        self.assertEqual(result["long_lines"][0]["syllables"], 3)
        self.assertEqual(result["rhyme_schemes"], [])

    def test_missing_invalid_and_incompatible_dictionary(self):
        for lines in ([], [";;; demo"], ["word"], ["abc D EY"], ["abc XX9"], ["shh SH"]):
            with self.subTest(lines=lines), self.assertRaises(ValueError):
                parse_cmudict(lines)
        with self.assertRaises(ValueError):
            analyze_lyrics("[Hook]\nRain", rhyme=True)
        with self.assertRaises(ValueError):
            analyze_lyrics("[Hook]\nRain", structure_only=True, cmudict=load_cmudict(LEXICON))
        with self.assertRaises(ValueError):
            analyze_lyrics("[Hook]\nRain", max_syllables=0)

    def test_parse_cmudict_strips_leading_bom_on_first_row(self):
        plain_rows = ["rain R EY1 N", "train T R EY1 N"]
        bom_rows = ["\ufeffrain R EY1 N", "train T R EY1 N"]
        dictionary = parse_cmudict(iter(bom_rows))
        self.assertEqual(dictionary, parse_cmudict(iter(plain_rows)))
        self.assertEqual(sorted(dictionary), ["rain", "train"])

        report = analyze_lyrics("[Chorus]\nrain\ntrain", cmudict=dictionary, rhyme=True)
        self.assertEqual(report["rhyme_schemes"][0]["scheme"], "AA")

        single = parse_cmudict(iter(["\ufeffrain R EY1 N"]))
        self.assertEqual(sorted(single), ["rain"])

        with self.assertRaisesRegex(ValueError, "line 2"):
            parse_cmudict(iter(["\ufeffrain R EY1 N", "train XX9"]))

        later_bom = parse_cmudict(iter(["rain R EY1 N", "\ufefftrain T R EY1 N"]))
        self.assertEqual(sorted(later_bom), ["rain"])

    def test_beyond_twenty_six_labels(self):
        words = [f"word{s}" for s in "abcdefghijklmnopqrstuvwxyz"] + ["extra"]
        dictionary = parse_cmudict([f"{w} AA1 " + " T" * n for n, w in enumerate(words)])
        result = analyze_lyrics("[Hook]\n" + "\n".join(words), cmudict=dictionary, rhyme=True)
        self.assertEqual(result["rhyme_schemes"][0]["scheme"].split()[-2:], ["Z", "AA"])


class OutputTests(unittest.TestCase):
    def test_example_markdown_and_json(self):
        result = analyze_lyrics(DEMO.read_text(encoding="utf-8"), cmudict=load_cmudict(LEXICON), rhyme=True)
        self.assertEqual([s["scheme"] for s in result["rhyme_schemes"]], ["ABAB", "ABCDB", "ABCAD"])
        self.assertEqual(result["dictionary_coverage"], {"resolved": 14, "fallback": 47})
        options = [DEMO, "--cmudict", LEXICON, "--rhyme", "--strict"]
        self.assertEqual(json.loads(cli(*options, "--json").stdout), result)
        md = cli(*options, "--markdown")
        self.assertEqual(md.returncode, 0)
        self.assertEqual(md.stdout.decode("utf-8").splitlines(), format_markdown(result).splitlines())
        self.assertIn(b"| modified | 12 | 18 |", md.stdout)
        self.assertIn(b"ABAB", md.stdout)

    def test_redaction_in_all_modes(self):
        for option in ([], ["--json"], ["--markdown"]):
            run = cli(
                DEMO,
                "--cmudict",
                LEXICON,
                "--rhyme",
                "--max-syllables",
                "1",
                "--strict",
                "--redact",
                *option,
            )
            self.assertEqual(run.returncode, 1)
            self.assertNotRegex(
                run.stdout.lower() + run.stderr.lower(),
                rb"lanterns|stone|glass|tent|train|alone|final chorus",
            )
            self.assertIn(b"ABAB", run.stdout)

    def test_markdown_escapes_inline_html_and_table_delimiters(self):
        draft = "[<b>Test|Title</b>]\n<img src=x> in the tent\n\n[Chorus]\nKeep the tent"
        md = format_markdown(analyze_lyrics(draft, max_syllables=1))
        self.assertIn(r"&lt;b&gt;Test\|Title&lt;/b&gt;", md)
        self.assertNotIn("<img", md)
        self.assertNotIn("<b>", md)

    def test_invalid_cli_options_and_private_paths(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "PrivateMarker"
            path.write_text("SecretSnippet BADPHONE", encoding="utf-8")
            for args in (
                ["--rhyme"],
                ["--cmudict", LEXICON, "--structure-only"],
                ["--cmudict", path],
                ["--cmudict", "PrivateMarker"],
                ["--json", "--markdown"],
                ["--PrivateMarker"],
            ):
                with self.subTest(args=args):
                    run = cli(DEMO, "--redact", *args)
                    self.assertEqual(run.returncode, 2)
                    self.assertEqual(run.stdout, b"")
                    self.assertNotRegex(run.stderr, b"Traceback|PrivateMarker|SecretSnippet|BADPHONE")

    def test_utf8_output_is_independent_of_pipe_locale(self):
        output = cli(
            "-", "--structure-only", "--markdown", stdin="[副歌]\n月亮".encode("utf-8"), encoding="ascii"
        )
        self.assertEqual(output.returncode, 0)
        self.assertIn("副歌", output.stdout.decode("utf-8"))
