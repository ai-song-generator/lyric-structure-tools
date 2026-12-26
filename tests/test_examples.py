"""Run this file directly for a reproducible table of public example outcomes."""

import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Draft, extra options, expected strict exit code. The line breaks are intentional.
EXAMPLES = (
    ("[Verse]\nSoap at the seam\n\n[Hook]\nLet it spin", "", 0),
    ("[Verse]\nThe empty chair\n[Hook]\nTurn", "", 1),
    ("[Verse 2]\nThe street goes still", "", 1),
    ("[Verse 2]\nThe buses start to move", "--no-chorus", 0),
    ("[Pre-Chorus]\nCoins in my pocket", "", 1),
    ("[Post-Chorus]\nBlue after blue", "", 1),
    ("[Chorus 2]\nA copper sky", "", 0),
    ("[Final   CHORUS]\nDrift with the steam", "", 0),
    ("[Chorus]\n\n[Hook]\nClouds in the drum", "", 1),
    ("[Chorus]\n  ", "", 1),
    ("Cold tile\n\n[Chorus]\nGleam", "", 1),
    ("[Instrumental]", "--no-chorus", 1),
    ("[Hook]\nTurn it twice", "--max-syllables 3", 0),
    ("[Hook]\nSpin it once", "--max-syllables 2", 1),
    ("[Hook]\nDon’t wait", "--max-syllables 2", 0),
    ("[Chorus]\n窗外微光", "", 1),
    ("[Chorus]\n巷口清风", "--structure-only", 0),
    ("[Verse]\nRain 又落下\n\n[Hook]\nSoft steps", "", 1),
    ("[Hook]\nLuz de café", "--structure-only", 0),
    ("[Hook]\n2 minutes left", "", 1),
)


class PublicExamples(unittest.TestCase):
    def test_strict_exit_codes(self):
        show_table = __name__ == "__main__"
        if show_table:
            print("Draft (escaped) | Extra flags | Expected | Actual | Result")
            print("--- | --- | --- | --- | ---")
        for draft, flags, expected in EXAMPLES:
            with self.subTest(draft=draft, flags=flags):
                run = subprocess.run(
                    [sys.executable, "-B", "lyric_check.py", "-", "--strict", *flags.split()],
                    cwd=ROOT, input=draft, capture_output=True, encoding="utf-8", timeout=10,
                )
                if show_table:
                    status = "PASS" if expected == run.returncode else "FAIL"
                    print(f"{draft!r} | {flags or '-'} | {expected} | {run.returncode} | {status}")
                self.assertEqual(run.returncode, expected, run.stdout + run.stderr)


if __name__ == "__main__":
    unittest.main()
