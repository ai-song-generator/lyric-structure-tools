"""Check a list of staged UTF-8 drafts without printing their text or paths."""

import argparse
import sys
from pathlib import Path
from typing import List, Optional

from lyric_check import analyze_lyrics, format_report


class _HookParser(argparse.ArgumentParser):
    def error(self, message):
        # Even an unrecognized option may be a private filename.
        super().error("Invalid hook arguments. Use --help to check the options.")


def main(argv: Optional[List[str]] = None) -> int:
    parser = _HookParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--no-chorus", action="store_true")
    pacing = parser.add_mutually_exclusive_group()
    pacing.add_argument("--structure-only", action="store_true")
    pacing.add_argument(
        "--max-syllables", type=int, metavar="N", help="Syllable limit (default 14)"
    )
    parser.add_argument("files", nargs="+", type=Path)
    args = parser.parse_args(argv)
    # Older argparse versions treat an explicit default as an omitted option
    # when checking mutually exclusive arguments.
    if args.max_syllables is None:
        args.max_syllables = 14
    elif args.max_syllables < 1:
        parser.error("--max-syllables must be a positive integer")
    status = 0
    for index, file in enumerate(args.files, start=1):
        try:
            text = file.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeError):
            print(f"Draft {index}: cannot read UTF-8 input", file=sys.stderr)
            status = 2
            continue
        result = analyze_lyrics(
            text,
            max_syllables=args.max_syllables,
            structure_only=args.structure_only,
            require_chorus=not args.no_chorus,
            redact=True,
        )
        if result["warnings"] or result["long_lines"]:
            print(f"Draft {index}")
            print(format_report(result))
            status = max(status, 1)
    return status


if __name__ == "__main__":
    raise SystemExit(main())
