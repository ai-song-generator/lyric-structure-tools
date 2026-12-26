"""Public test drafts. Each rule checks behavior, not musical quality."""

import json
import re
import subprocess
import sys
import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from lyric_check import RULES_VERSION, VERSION, analyze_lyrics, estimate_line_syllables

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = "examples/sample_lyrics.txt"


def cli(*args, stdin=b""):
    return subprocess.run(
        [sys.executable, "-B", "lyric_check.py", *args],
        cwd=ROOT,
        input=stdin,
        capture_output=True,
        timeout=10,
    )


class RuleTests(unittest.TestCase):
    def test_section_names(self):
        for tag in ("Chorus", "  CHORUS   2 ", "Final Chorus", "Hook", "Hook 3", "final hook"):
            with self.subTest(tag=tag):
                self.assertEqual(analyze_lyrics(f"[{tag}]\nGlass turns")["warnings"], [])

        for tag in (
            "Pre-Chorus",
            "Post-Chorus",
            "Pre Chorus",
            "PostChorus",
            "Hookup",
            "Chorus reprise",
            "Pre-Hook",
            "Verse 1",
            "Bridge",
        ):
            with self.subTest(tag=tag):
                result = analyze_lyrics(f"[{tag}]\nThe dial ticks")
                self.assertEqual(len(result["warnings"]), 1)
                self.assertIn("Missing", result["warnings"][0])

    def test_full_width_numbered_labels_preserve_headings(self):
        text = "[Verse \uff11]\nplaceholder\n\n[Chorus\uff12]\nplaceholder"
        run = cli("-", "--json", "--structure-only", "--strict", stdin=text.encode("utf-8"))
        self.assertEqual(run.returncode, 0)
        sections = json.loads(run.stdout)["sections"]
        self.assertEqual([section["role"] for section in sections], ["verse", "chorus"])
        self.assertEqual([section["name"] for section in sections], ["Verse \uff11", "Chorus\uff12"])

    def test_empty_and_repeated_sections(self):
        for text in ("[Chorus]", "[Hook]\n \t", "[Chorus]\n\n[Verse]\nBlue glass"):
            with self.subTest(text=text):
                warnings = analyze_lyrics(text)["warnings"]
                self.assertIn("Line 1: Empty section", warnings[0])
                self.assertIn("Missing", warnings[1])
        warnings = analyze_lyrics("[Hook]\nSpin\n\n[Chorus]")["warnings"]
        self.assertEqual(len(warnings), 1)
        self.assertIn("Line 4: Empty section", warnings[0])

    def test_chorus_opt_out_does_not_hide_empty_drafts(self):
        self.assertFalse(analyze_lyrics("[Verse]\nThin light", require_chorus=False)["warnings"])
        for text in ("", " \t\n", "[Instrumental]", "[Verse]\n...", "[Hook]\n♪"):
            with self.subTest(text=text):
                self.assertTrue(analyze_lyrics(text, require_chorus=False)["warnings"])

    def test_line_numbers_and_spacing(self):
        result = analyze_lyrics("\ufeff\r\nThe last turn\r\n[Chorus]\r\nStay")
        self.assertEqual([s["line_number"] for s in result["sections"]], [2, 3])
        warnings = " ".join(result["warnings"])
        self.assertIn("Line 2", warnings)
        self.assertIn("Line 3", warnings)
        self.assertIn("blank line", warnings)

    def test_blank_tag(self):
        for tag in ("[]", "[   ]"):
            with self.subTest(tag=tag):
                self.assertTrue(analyze_lyrics(f"{tag}\nSpin\n\n[Hook]\nWait")["warnings"])

    def test_unsupported_text_is_not_a_zero_word_success(self):
        for line in ("微光", "夜の道", "빛", "أضواء", "Mañana", "Cafe\u0301", "День", "Turn 4", "夜 light"):
            with self.subTest(line=line):
                result = analyze_lyrics(f"[Chorus]\n{line}")
                self.assertIsNone(result["total_words"])
                self.assertIsNone(result["sections"][0]["words"])
                self.assertIsNone(estimate_line_syllables(line))
                self.assertEqual(result["unestimated_lines"], [2])
                self.assertIn("English", result["warnings"][0])
                self.assertEqual(len(result["warnings"]), 1)

    def test_eligible_lines_still_checked_in_mixed_draft(self):
        result = analyze_lyrics("[Verse]\n海风\n\n[Hook]\nSpin it twice", max_syllables=2)
        self.assertIsNone(result["total_words"])
        self.assertEqual(result["sections"][1]["words"], 3)
        self.assertEqual(result["long_lines"][0]["line_number"], 5)

    def test_english_and_threshold_boundary(self):
        result = analyze_lyrics("[Hook]\nDon't—stop\nIt’s half-past ten", max_syllables=2)
        self.assertEqual(result["total_words"], 6)
        self.assertEqual(
            result["long_lines"],
            [{"line_number": 3, "section": "Hook", "syllables": 4, "text": "It’s half-past ten"}],
        )
        self.assertEqual(estimate_line_syllables("A little paper boat"), 6)

    def test_common_endings(self):
        for syllables, words in (
            (1, "walked played danced picked stopped"),
            (2, "needed waited wanted lifted painted ended"),
        ):
            for word in words.split():
                with self.subTest(word=word):
                    self.assertEqual(estimate_line_syllables(word), syllables)

    def test_malformed_headers_never_fill_a_refrain(self):
        malformed = ("[Verse][Bridge]", "[Verse] More words", "Lost [Verse]", "[[Verse]]", "Verse]")
        for line in malformed:
            for structure_only in (True, False):
                with self.subTest(line=line, structure_only=structure_only):
                    report = analyze_lyrics("[Hook]\n" + line, structure_only=structure_only)
                    self.assertEqual(report["total_lyric_lines"], 0)
                    self.assertEqual(
                        [f["rule_id"] for f in report["findings"]],
                        ["label.malformed", "section.empty", "chorus.missing"],
                    )

    def test_outlier_and_limit_are_independent(self):
        text = "[Hook]\nRun\nHide\nLeave the gate wide"
        result = analyze_lyrics(text, max_syllables=3)
        self.assertEqual(
            [(f["rule_id"], f["severity"], f["line_number"]) for f in result["findings"]],
            [("english.limit", "warning", 4), ("rhythm.outlier", "advice", 4)],
        )
        self.assertEqual(len(result["long_lines"]), 1)
        self.assertEqual(result["warnings"], [])
        self.assertEqual(analyze_lyrics(text, structure_only=True)["findings"], [])

    def test_multiple_sections_and_mixed_lines(self):
        draft = "[Verse 1]\nBlue\nRed\n\n[Verse 2]\n海风\nDeep red\n\n[Hook]\nThe light"
        result = analyze_lyrics(draft)
        self.assertEqual(result["sections"][1]["syllables"], [None, 2])
        self.assertEqual(result["sections"][1]["line_numbers"], [6, 7])
        self.assertEqual(
            result["verse_comparisons"][0]["pairs"],
            [{"previous_line": 3, "current_line": 7, "syllable_delta": 1}],
        )

    def test_shorter_chorus_is_a_variation(self):
        result = analyze_lyrics("[Hook]\nRed\nBlue\n\n[Final Chorus]\nBlue")
        (item,) = result["chorus_comparisons"]
        self.assertEqual(item["match"], "variation")
        self.assertEqual(item["new_lines"], [])
        self.assertEqual(item["shared_lines"], 1)


class CommandTests(unittest.TestCase):
    def test_version_and_walkthrough(self):
        self.assertEqual(cli("--version").stdout.decode().strip(), f"lyric_check.py {VERSION}")
        demo = "examples/night_train.txt"
        run = cli(demo, "--strict")
        self.assertEqual(run.returncode, 0)
        for detail in (
            b"Line 4: ~8 syllables vs section median 3 (+5)",
            b"from line 4 to 13: -5 estimated syllables",
            b"New or changed lines: 17",
        ):
            self.assertIn(detail, run.stdout)
        report = json.loads(cli(demo, "--json").stdout)
        self.assertEqual(report["rules_version"], RULES_VERSION)
        self.assertEqual(report["estimate_mode"], "english_heuristic")
        self.assertEqual(report["warnings"], [])

    def test_redaction_across_comparisons_and_malformed_labels(self):
        text = (
            b"[HiddenMarker]\nMasked\n\n[Verse]\nSecretLyric\n\n[Hook]\nSecretRefrain"
            b"\n[HiddenTag] HiddenWords\n\n[Verse 2]\nSecretLine\n\n[Hook]\nSecretRefrain"
        )
        for flags in ([], ["--json"]):
            run = cli("-", "--redact", "--strict", "--max-syllables", "1", *flags, stdin=text)
            self.assertEqual(run.returncode, 1)
            self.assertNotRegex(run.stdout + run.stderr, b"Hidden|Masked|Secret|\\[Verse|\\[Hook")
            if flags:
                report = json.loads(run.stdout)
                self.assertTrue(report["verse_comparisons"])
                self.assertEqual(report["chorus_comparisons"][0]["match"], "repeat")
                self.assertTrue(all("text" not in item for item in report["long_lines"]))
                self.assertEqual(
                    [s["name"] for s in report["sections"]], [f"Section {n}" for n in range(1, 6)]
                )

    def test_sample(self):
        clean = cli(SAMPLE, "--json", "--strict")
        self.assertEqual(clean.returncode, 0)
        result = json.loads(clean.stdout)
        self.assertEqual(result["total_sections"], 5)
        self.assertEqual(result["total_lyric_lines"], 18)
        self.assertEqual(result["total_words"], 144)
        self.assertEqual(result["warnings"], [])
        self.assertEqual(result["long_lines"], [])
        self.assertIn(b"Words: 144", cli(SAMPLE).stdout)

    def test_threshold_status(self):
        for flags, expected in (([], 0), (["--strict"], 1)):
            run = cli(SAMPLE, "--max-syllables", "3", "--json", *flags)
            self.assertEqual(run.returncode, expected)
            self.assertEqual(len(json.loads(run.stdout)["long_lines"]), 18)

    def test_stdin_and_warning_status(self):
        draft = b"\xef\xbb\xbf[Pre-Chorus]\r\nThe light blinks"
        self.assertEqual(cli("-", stdin=draft).returncode, 0)
        self.assertEqual(cli("-", "--strict", stdin=draft).returncode, 1)
        self.assertEqual(cli("-", "--strict", "--no-chorus", stdin=draft).returncode, 0)

    def test_structure_only(self):
        run = cli("-", "--strict", "--json", "--structure-only", stdin="[Hook]\n微光".encode())
        self.assertEqual(run.returncode, 0)
        report = json.loads(run.stdout)
        self.assertIsNone(report["total_words"])
        self.assertIsNone(report["max_syllables_threshold"])

    def test_private_labels_and_lines(self):
        draft = b"[PrivateMarker]\nSecretText all day\n[SecretLabel]\nPrivateInput"
        for mode in ([], ["--json"]):
            run = cli("-", "--max-syllables", "1", "--redact", "--strict", *mode, stdin=draft)
            self.assertEqual(run.returncode, 1)
            self.assertNotRegex(run.stdout + run.stderr, b"Secret|Private")
            if mode:
                report = json.loads(run.stdout)
                self.assertNotIn("text", report["long_lines"][0])
                self.assertEqual(report["long_lines"][0]["line_number"], 2)

    def test_input_errors(self):
        for args in (
            ["missing.txt"],
            ["examples"],
            ["-"],
            ["-", "--max-syllables", "0"],
            ["-", "--max-syllables", "-2"],
            ["-", "--max-syllables", "four"],
        ):
            with self.subTest(args=args):
                run = cli(*args, stdin=b"\xff")
                self.assertEqual(run.returncode, 2)
                self.assertEqual(run.stdout, b"")
                self.assertNotIn(b"Traceback", run.stderr)

    def test_readme_example(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        draft = (ROOT / "examples/slow_spin.txt").read_text(encoding="utf-8").strip()
        (link,) = re.findall(r"\((https://songbounce\.com/\?[^)]+)\)", readme)
        url = urlsplit(link)
        self.assertEqual(
            parse_qs(url.query),
            {
                "utm_source": ["github"],
                "utm_medium": ["referral"],
                "utm_campaign": ["open_tools"],
                "utm_content": ["lyric_readme"],
            },
        )
        mode, params = url.fragment.split("?", 1)
        self.assertEqual(mode, "draft")
        self.assertEqual(parse_qs(params)["mode"], ["lyrics"])
        self.assertEqual(parse_qs(params)["lyrics"], [draft])
        self.assertEqual(cli("-", "--strict", stdin=draft.encode()).returncode, 0)
        self.assertEqual(cli("-", "--strict", stdin=draft.split("[Chorus]")[0].encode()).returncode, 1)
