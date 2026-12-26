import io
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

from lyric_hook import main


class HookTests(unittest.TestCase):
    def test_multiple_drafts_and_redaction(self):
        with TemporaryDirectory() as folder:
            files = [Path(folder, f"private draft {n}.txt") for n in range(4)]
            files[0].write_text("[Chorus]\nBlue light", encoding="utf-8-sig")
            files[1].write_text("[Private heading]\nPrivate text", encoding="utf-8")
            files[2].write_bytes(b"\xff")
            args = list(map(str, files))
            log = io.StringIO()
            with redirect_stdout(log), redirect_stderr(log):
                self.assertEqual(main(args[:1]), 0)
                self.assertEqual(log.getvalue(), "")
                self.assertEqual(main(args[:2]), 1)
                self.assertIn("Draft 2", log.getvalue())
                self.assertEqual(main(["--no-chorus", "--structure-only", *args[:2]]), 0)
                self.assertEqual(main(args[::-1]), 2)
            self.assertNotIn("private", log.getvalue().lower())
            self.assertNotIn(folder, log.getvalue())
