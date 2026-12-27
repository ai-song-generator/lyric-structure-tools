"""Keep the published lesson, example file and optional draft link in sync."""

import json
import re
import unittest
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

from lyric_check import analyze_lyrics, format_report

ROOT = Path(__file__).resolve().parents[1]
TEXT = (ROOT / "examples/last_bus_in.txt").read_text(encoding="utf-8")


class WalkthroughTests(unittest.TestCase):
    def test_empty_sections_before_and_after(self):
        draft = TEXT.replace("[Instrumental Intro]", "[Intro]").replace("[Instrumental Outro]", "[Outro]")
        findings = analyze_lyrics(draft)["findings"]
        self.assertEqual(
            [(f["rule_id"], f["line_number"], f["severity"]) for f in findings],
            [("section.empty", 1, "warning"), ("section.empty", 27, "warning")],
        )
        self.assertEqual(analyze_lyrics(TEXT)["findings"], [])

    def test_final_reply_and_alternate_ending(self):
        report = analyze_lyrics(TEXT, redact=True)
        first, last = report["chorus_comparisons"]
        self.assertEqual((first["match"], last["match"], last["new_lines"]), ("repeat", "variation", [25]))
        self.assertEqual(
            last["changes"],
            [
                {"kind": "unchanged", "previous_line": 16, "current_line": 24},
                {"kind": "modified", "previous_line": 17, "current_line": 25},
            ],
        )
        self.assertEqual(report["sections"][4]["syllables"], [7, 7])
        self.assertEqual(report["sections"][6]["syllables"], [7, 8])
        lines = TEXT.splitlines()
        for output in (format_report(report), json.dumps(report)):
            self.assertNotIn(lines[24], output)
            self.assertNotIn("Final Chorus", output)
        lines[24] = lines[16]
        alternate = analyze_lyrics("\n".join(lines))
        self.assertEqual([c["match"] for c in alternate["chorus_comparisons"]], ["repeat", "repeat"])

    def test_public_draft_preserves_the_exact_example(self):
        guide = (ROOT / "docs/prompt-to-lyrics.md").read_text(encoding="utf-8")
        (href,) = re.findall(r"\]\((https://songbounce\.com/[^)\s]*#draft\?[^)\s]+)\)", guide)
        url = urlsplit(href)
        self.assertEqual((url.scheme, url.netloc, url.path), ("https", "songbounce.com", "/"))
        self.assertEqual(
            url.query,
            "utm_source=github&utm_medium=referral&utm_campaign=open_tools&utm_content=lyric_last_bus_in",
        )
        mode, fields = url.fragment.split("?", 1)
        self.assertEqual(mode, "draft")
        self.assertCountEqual(
            parse_qsl(fields, keep_blank_values=True, strict_parsing=True),
            [
                ("mode", "lyrics"),
                ("title", "Last Bus In"),
                (
                    "style",
                    "Acoustic folk, fingerpicked guitar, upright bass, shaker enters in verse two, 92 BPM",
                ),
                ("lyrics", TEXT.rstrip()),
            ],
        )
