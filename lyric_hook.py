"""Check a list of staged UTF-8 drafts without printing their text or paths."""

import argparse
import sys
from pathlib import Path
from typing import List, Optional

from lyric_check import analyze_lyrics, format_report


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-chorus", action="store_true")
    parser.add_argument("--structure-only", action="store_true")
    parser.add_argument("files", nargs="+", type=Path)
    args = parser.parse_args(argv)
    status = 0
    for index, file in enumerate(args.files, start=1):
        try:
            text = file.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeError):
            print(f"Draft {index}: cannot read UTF-8 input", file=sys.stderr)
            status = 2
            continue
        result = analyze_lyrics(
            text, structure_only=args.structure_only, require_chorus=not args.no_chorus, redact=True
        )
        if result["warnings"] or result["long_lines"]:
            print(f"Draft {index}")
            print(format_report(result))
            status = max(status, 1)
    return status


if __name__ == "__main__":
    raise SystemExit(main())
