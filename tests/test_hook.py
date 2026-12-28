import io
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from lyric_hook import main


class HookTests(unittest.TestCase):
    def test_invalid_arguments_never_expose_or_read_drafts(self):
        first = "private-first.txt"
        second = "private-second.txt"
        for args in (
            [first, "--max-syllables", "7", second],
            [first, "--no-chorus", second],
            [first, "--" + second],
        ):
            log = io.StringIO()
            with self.subTest(args=args), redirect_stdout(log), redirect_stderr(log):
                with patch.object(Path, "read_text") as read, self.assertRaises(SystemExit) as error:
                    main(args)
                self.assertEqual(error.exception.code, 2)
                read.assert_not_called()
                self.assertNotIn(first, log.getvalue())
                self.assertNotIn(second, log.getvalue())
                self.assertIn("Invalid hook arguments", log.getvalue())

    def test_limit_applies_to_each_draft(self):
        example = str(Path(__file__).resolve().parents[1] / "examples" / "night_train.txt")
        with TemporaryDirectory() as folder:
            first = Path(folder, "private draft.txt")
            first.write_text("[Verse]\nOne two three", encoding="utf-8")
            log = io.StringIO()
            with redirect_stdout(log), redirect_stderr(log):
                self.assertEqual(main([example]), 0)
                self.assertEqual(main(["--max-syllables", "8", example]), 0)
                self.assertEqual(log.getvalue(), "")
                self.assertEqual(main(["--no-chorus", "--max-syllables", "7", str(first), example]), 1)
            self.assertTrue(log.getvalue().startswith("Draft 2\n"))
            self.assertIn("Line 4 [Section 1] (~8 syl)", log.getvalue())
            self.assertNotIn(example, log.getvalue())

    def test_limit_errors_do_not_echo_arguments(self):
        for args in ([], ["0"], ["-1"], ["1.5"], ["private.txt"], ["14", "--structure-only"]):
            log = io.StringIO()
            with self.subTest(args=args), redirect_stdout(log), redirect_stderr(log):
                with self.assertRaises(SystemExit) as error:
                    main(["other-private.txt", "--max-syllables", *args])
                self.assertEqual(error.exception.code, 2)
                self.assertNotIn("private", log.getvalue())
                self.assertNotIn("Draft", log.getvalue())

    def test_input_error_wins_over_limit_in_either_order(self):
        with TemporaryDirectory() as folder:
            draft = Path(folder, "private.txt")
            draft.write_text("[Private label]\nBlue light", encoding="utf-8")
            broken = Path(folder, "invalid.txt")
            broken.write_bytes(b"\xff")
            for bad in (broken, Path(folder, "missing.txt")):
                for position, files in enumerate(((draft, bad), (bad, draft)), start=1):
                    log = io.StringIO()
                    with redirect_stdout(log), redirect_stderr(log):
                        self.assertEqual(main(["--max-syllables", "1", "--no-chorus", *map(str, files)]), 2)
                    self.assertIn(f"Draft {position}\n", log.getvalue())
                    self.assertIn("Lines over 1", log.getvalue())
                    for hidden in (folder, "Private label", "Blue light"):
                        self.assertNotIn(hidden, log.getvalue())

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
