"""Assemble release downloads and a reproducible SHA256SUMS manifest offline."""

import argparse
import hashlib
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="new output directory")
    target = parser.parse_args().directory
    version = subprocess.check_output(
        [sys.executable, "-I", "lyric_check.py", "--version"], cwd=ROOT, text=True
    ).strip()
    files = {
        "lyric_check.py": "lyric_check.py",
        "slow_spin.txt": "examples/slow_spin.txt",
        "night_train.txt": "examples/night_train.txt",
        "lanterns.txt": "examples/lanterns.txt",
        "lanterns.dict": "examples/lanterns.dict",
        "last_bus_in.txt": "examples/last_bus_in.txt",
        "fixtures.json": "tests/fixtures.json",
        "report.schema.json": "docs/report.schema.json",
        "results.json": "benchmarks/results.json",
        "LICENSE": "LICENSE",
    }
    target.mkdir(parents=True)
    manifest = []
    for name, source in sorted(files.items()):
        raw = (ROOT / source).read_bytes()
        (target / name).write_bytes(raw)
        manifest.append(f"{hashlib.sha256(raw).hexdigest()}  {name}\n")
    (target / "SHA256SUMS").write_bytes("".join(manifest).encode("ascii"))
    print(f"Built {len(files)} files for {version} in {target}")


if __name__ == "__main__":
    main()
