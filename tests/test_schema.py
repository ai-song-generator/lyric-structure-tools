"""Check the versioned JSON contract with an optional development dependency."""

import json
import subprocess
import sys
import unittest
from copy import deepcopy
from pathlib import Path

from lyric_check import RULES_VERSION, analyze_lyrics, load_cmudict, parse_cmudict

try:
    import fastjsonschema
except ModuleNotFoundError:
    fastjsonschema = None

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "examples/lanterns.txt"
DICT = ROOT / "examples/lanterns.dict"


def json_cli(*args, stdin=b""):
    return subprocess.run(
        [sys.executable, "-B", "lyric_check.py", "--strict", "--json", *args],
        cwd=ROOT,
        input=stdin,
        capture_output=True,
        timeout=10,
    )


@unittest.skipIf(fastjsonschema is None, "Install fastjsonschema==2.21.2 for JSON Schema validation")
class ReportSchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = json.loads((ROOT / "docs/report.schema.json").read_text(encoding="utf-8"))
        cls.validate = staticmethod(fastjsonschema.compile(cls.schema))

    def test_public_corpus(self):
        corpus = json.loads((ROOT / "tests/fixtures.json").read_text(encoding="utf-8"))
        self.assertEqual(self.schema["$schema"], "http://json-schema.org/draft-07/schema#")
        self.assertEqual(self.schema["properties"]["rules_version"]["const"], RULES_VERSION)
        self.assertEqual(corpus["rules_version"], RULES_VERSION)
        self.assertGreaterEqual(len(corpus["cases"]), 90)
        for case in corpus["cases"]:
            with self.subTest(case=case["id"]):
                report = analyze_lyrics(case["input"], **case["options"])
                self.validate(report)
                self.assertEqual(report["total_sections"], len(report["sections"]))
                self.assertEqual(report["total_lyric_lines"], sum(s["lines"] for s in report["sections"]))
                for section in report["sections"]:
                    self.assertEqual(len(section["syllables"]), section["lines"])
                    self.assertEqual(len(section["line_numbers"]), section["lines"])

    def test_dictionary_only_and_strict_rhyme_reports(self):
        for flags, status in (([], 0), (["--rhyme", "--max-syllables", "1"], 1)):
            with self.subTest(flags=flags):
                run = json_cli(DEMO, "--cmudict", DICT, *flags)
                self.assertEqual(run.returncode, status, run.stderr)
                self.assertEqual(run.stderr, b"")
                report = json.loads(run.stdout)
                self.validate(report)
                self.assertEqual(report["dictionary_coverage"], {"resolved": 14, "fallback": 47})
                self.assertEqual(bool(report["rhyme_schemes"]), "--rhyme" in flags)
                if status == 1:
                    self.assertIn("word", report["rhyme_schemes"][0]["lines"][0])
                    self.assertIn("text", report["long_lines"][0])

    def test_redacted_and_unresolved_rhymes(self):
        lexicon = parse_cmudict(["read R IY1 D", "read(2) R EH1 D", "a AH0", "rain R EY1 N"])
        text = "[Private label]\nQuiet rain\nRain\nRead\nA\nXyzy\n月"
        for redact in (True, False):
            with self.subTest(redact=redact):
                report = analyze_lyrics(text, 1, redact=redact, cmudict=lexicon, rhyme=True)
                self.validate(report)
                lines = report["rhyme_schemes"][0]["lines"]
                self.assertEqual(lines[1]["repeat_of"], 2)
                self.assertEqual(
                    [line["status"] for line in lines],
                    ["resolved", "resolved", "ambiguous", "unstressed", "unknown", "unsupported"],
                )
                if redact:
                    self.assertEqual(report["sections"][0]["name"], "Section 1")
                    self.assertEqual(report["long_lines"][0]["section"], "Section 1")
                    self.assertFalse(any("text" in item for item in report["long_lines"]))
                    self.assertFalse(any("word" in item for item in lines))
                    self.assertNotRegex(json.dumps(report).lower(), r"private label|quiet|rain|xyzy")

    def test_cli_error_has_no_json_payload(self):
        for args in (["-"], ["-", "--rhyme"], ["-", "--cmudict", "PrivateFile.dict"]):
            with self.subTest(args=args):
                run = json_cli("--redact", *args, stdin=b"PrivateText\xff")
                self.assertEqual(run.returncode, 2)
                self.assertEqual(run.stdout, b"")
                self.assertTrue(run.stderr)
                self.assertNotRegex(run.stderr, b"Traceback|PrivateFile|PrivateText")

    def test_reject_invalid_reports(self):
        report = analyze_lyrics(DEMO.read_text(encoding="utf-8"), 1, cmudict=load_cmudict(DICT), rhyme=True)
        self.validate(report)
        for path, value in (
            (("rules_version",), "0.2.0"),
            (("total_words",), -1),
            (("source_path",), "unexpected"),
            (("estimate_mode",), "off"),
            (("dictionary_coverage",), None),
            (("sections", 0, "role"), "unknown"),
            (("sections", 0, "line_numbers"), [2, 2]),
            (("findings", 0, "severity"), "advice"),
            (("long_lines", 0, "line_number"), 0),
            (("chorus_comparisons", 0, "changes", 0, "kind"), "added"),
            (("chorus_comparisons", 0, "changes", 0, "current_line"), None),
            (("rhyme_schemes", 0, "lines", 0, "group"), "?"),
            (("rhyme_schemes", 0, "lines", 0, "status"), "unsupported"),
        ):
            with self.subTest(path=path):
                altered = deepcopy(report)
                location = altered
                for key in path[:-1]:
                    location = location[key]
                location[path[-1]] = value
                with self.assertRaises(fastjsonschema.JsonSchemaException):
                    self.validate(altered)
        del report["rhyme_schemes"]
        with self.assertRaises(fastjsonschema.JsonSchemaException):
            self.validate(report)
