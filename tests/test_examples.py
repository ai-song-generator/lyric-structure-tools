"""Run the portable draft corpus through the real CLI and display expected vs actual."""

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORPUS = json.loads((ROOT / "tests/fixtures.json").read_text(encoding="utf-8"))


def cli_flags(options):
    flags = []
    for key, value in options.items():
        if key == "require_chorus":
            if not value:
                flags.append("--no-chorus")
        elif key == "max_syllables":
            flags.extend(["--max-syllables", str(value)])
        elif key in ("structure_only", "redact"):
            if value:
                flags.append("--" + key.replace("_", "-"))
        else:
            raise ValueError(f"Unknown option {key}")
    return flags


def check_draft(case):
    run = subprocess.run(
        [sys.executable, "-B", "lyric_check.py", "-", "--json", "--strict", *cli_flags(case["options"])],
        cwd=ROOT,
        # Text-mode pipes translate LF on Windows, even inside an existing CRLF.
        input=case["input"].encode("utf-8"),
        capture_output=True,
        timeout=10,
    )
    if run.stderr:
        raise AssertionError(run.stderr)
    report = json.loads(run.stdout)
    observed = dict(report, strict_exit=run.returncode)
    for key, field in (
        ("roles", "role"),
        ("section_names", "name"),
        ("syllables", "syllables"),
        ("medians", "median_syllables"),
        ("line_numbers", "line_numbers"),
    ):
        observed[key] = [section[field] for section in report["sections"]]
    return observed


class PublicExamples(unittest.TestCase):
    def test_fixture_contract(self):
        self.assertEqual(CORPUS["schema_version"], 1)
        cases = CORPUS["cases"]
        self.assertGreaterEqual(len(cases), 50)
        self.assertEqual(len({case["id"] for case in cases}), len(cases))
        for case in cases:
            self.assertTrue({"strict_exit", "total_lyric_lines", "findings"} <= case["expected"].keys())
        for example_id in ("night-train", "lanterns"):
            example = next(case for case in cases if case["id"] == example_id)
            filename = example_id.replace("-", "_") + ".txt"
            self.assertEqual(example["input"], (ROOT / "examples" / filename).read_text(encoding="utf-8"))

    def test_strict_exit_codes(self):
        show_table = __name__ == "__main__"
        if show_table:
            print("Case | Expected exit | Actual exit | All assertions", flush=True)
            print("--- | --- | --- | ---", flush=True)
        for case in CORPUS["cases"]:
            with self.subTest(case=case["id"]):
                expected = dict(case["expected"], rules_version=CORPUS["rules_version"])
                report = check_draft(case)
                actual = {key: report[key] for key in expected}
                if show_table:
                    status = "PASS" if actual == expected else "FAIL"
                    print(
                        f"{case['id']} | {expected['strict_exit']} | {actual['strict_exit']} | {status}",
                        flush=True,
                    )
                self.assertEqual(actual, expected)


if __name__ == "__main__":
    unittest.main()
