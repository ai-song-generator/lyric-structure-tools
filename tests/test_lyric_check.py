"""Public test drafts. Each rule checks behavior, not musical quality."""

import json
import re
import subprocess
import sys
import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from lyric_check import analyze_lyrics, estimate_line_syllables

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = "examples/sample_lyrics.txt"


def cli(*args, stdin=b""):
    return subprocess.run(
        [sys.executable, "-B", "lyric_check.py", *args],
        cwd=ROOT, input=stdin, capture_output=True, timeout=10,
    )


class RuleTests(unittest.TestCase):
    def test_section_names(self):
        for tag in ("Chorus", "  CHORUS   2 ", "Final Chorus", "Hook", "Hook 3", "final hook"):
            with self.subTest(tag=tag):
                self.assertEqual(analyze_lyrics(f"[{tag}]\nGlass turns")["warnings"], [])

        for tag in ("Pre-Chorus", "Post-Chorus", "Pre Chorus", "PostChorus", "Hookup",
                    "Chorus reprise", "Pre-Hook", "Verse 1", "Bridge"):
            with self.subTest(tag=tag):
                result = analyze_lyrics(f"[{tag}]\nThe dial ticks")
                self.assertEqual(len(result["warnings"]), 1)
                self.assertIn("Missing", result["warnings"][0])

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
        self.assertEqual(result["long_lines"], [
            {"line_number": 3, "section": "Hook", "syllables": 4, "text": "It’s half-past ten"}
        ])
        self.assertEqual(estimate_line_syllables("A little paper boat"), 6)


class CommandTests(unittest.TestCase):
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
        for args in (["missing.txt"], ["examples"], ["-"], ["-", "--max-syllables", "0"],
                     ["-", "--max-syllables", "-2"], ["-", "--max-syllables", "four"]):
            with self.subTest(args=args):
                run = cli(*args, stdin=b"\xff")
                self.assertEqual(run.returncode, 2)
                self.assertEqual(run.stdout, b"")
                self.assertNotIn(b"Traceback", run.stderr)

    def test_readme_example(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        draft = (ROOT / "examples/slow_spin.txt").read_text(encoding="utf-8").strip()
        link, = re.findall(r"\((https://songbounce\.com/\?[^)]+)\)", readme)
        url = urlsplit(link)
        self.assertEqual(parse_qs(url.query), {
            "utm_source": ["github"], "utm_medium": ["referral"],
            "utm_campaign": ["open_tools"], "utm_content": ["lyric_readme"],
        })
        mode, params = url.fragment.split("?", 1)
        self.assertEqual(mode, "draft")
        self.assertEqual(parse_qs(params)["mode"], ["lyrics"])
        self.assertEqual(parse_qs(params)["lyrics"], [draft])
        self.assertEqual(cli("-", "--strict", stdin=draft.encode()).returncode, 0)
        self.assertEqual(cli("-", "--strict", stdin=draft.split("[Chorus]")[0].encode()).returncode, 1)
