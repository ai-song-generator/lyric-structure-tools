# Integrate Lyric Structure Tools

Use a local check for private drafts. For team review, start with the public [Lanterns example](../examples/lanterns.txt) and [its report](lanterns.md). A redacted report still reveals line numbers, roles, counts and repetition patterns. Review that information before sharing.

## Run locally

From the repository root, use Python 3.8 or later. The standalone script needs only the standard library. Use a file or pass UTF-8 input through a pipe.

```sh
python3 lyric_check.py examples/lanterns.txt --markdown --redact
python3 lyric_check.py - --json --strict --redact < examples/lanterns.txt
```

For reusable commands, install this checkout in a virtual environment. The build may fetch build tools. Checking a draft works offline.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
lyric-check --version
lyric-check examples/lanterns.txt --strict --redact
lyric-check-files examples/lanterns.txt examples/night_train.txt
```

On Windows PowerShell, create the environment with `py -3 -m venv .venv` and activate it with `.\.venv\Scripts\Activate.ps1`. The `lyric-check` command handles one draft and accepts the script's options. The `lyric-check-files` command checks one or more paths in strict, redacted mode and stays silent on success.

## Python API

Load a pronunciation dictionary once and reuse it across drafts. The [small sample dictionary](../examples/lanterns.dict) covers the final words in Lanterns. Omit `cmudict` and `rhyme` for heuristic English estimates. Use `structure_only=True` without a dictionary to compare sections in other languages.

```python
from pathlib import Path
from lyric_check import analyze_lyrics, load_cmudict

dictionary = load_cmudict("examples/lanterns.dict")
text = Path("examples/lanterns.txt").read_text(encoding="utf-8")
report = analyze_lyrics(text, cmudict=dictionary, rhyme=True, redact=True)

print(report["rhyme_schemes"][0]["scheme"])  # ABAB
for pair in report["chorus_comparisons"]:
    for change in pair["changes"]:
        if change["kind"] == "modified":
            print(change["previous_line"], change["current_line"])  # 12 18

has_warnings = any(item["severity"] == "warning" for item in report["findings"])
```

A report is a Python dictionary. Choose `redact=True` before rendering with `format_report(report)` or `format_markdown(report)`. Redaction replaces section labels and omits long-line text and final words. Handle file access errors and invalid options separately from the findings. The [rules guide](../RULES.md) explains the function arguments, supported section names, pronunciation format and comparison algorithm.

## Validate a JSON report

The [Draft 7 schema](report.schema.json) describes one report for `rules_version` 0.4.1. Keep the schema and checker versions together. The schema accepts redacted and ordinary reports, so validation alone cannot verify privacy. Use `rule_id` and `severity` for automation. A `null` estimate means no estimate was available.

| CLI exit | Standard output with `--json` | How to handle it |
| --- | --- | --- |
| 0 | One report | Check findings if strict mode was off. |
| 1 | One report | Read warning locations and rule IDs. Strict mode found a problem. |
| 2 | Empty | Handle the input or argument error on standard error. |

To check the schema locally, install the optional validator in the virtual environment. The runtime has no dependency on it.

```sh
python -m pip install fastjsonschema==2.21.2
python -m unittest discover -s tests -p test_schema.py -v
```

The tests validate the [portable corpus](../tests/fixtures.json), local dictionary output and redacted reports. They also reject invalid field values and check the error exit. Without the optional package, the schema tests skip and the rest of the suite can still run.

```python
import json
from pathlib import Path

import fastjsonschema
from lyric_check import analyze_lyrics

schema = json.loads(Path("docs/report.schema.json").read_text(encoding="utf-8"))
validate = fastjsonschema.compile(schema)
draft = Path("examples/lanterns.txt").read_text(encoding="utf-8")
validate(analyze_lyrics(draft, redact=True))
```

## Check staged files with pre-commit

Add the following entry under `repos` in your project's `.pre-commit-config.yaml`. The [hook](../.pre-commit-hooks.yaml) checks UTF-8 text drafts under `lyrics/` by default. Change `files` to match your directory.

```yaml
repos:
  - repo: https://github.com/ai-song-generator/lyric-structure-tools
    rev: v0.4.1
    hooks:
      - id: lyric-structure
        files: ^lyrics/.*\.txt$
        args: [--structure-only]
```

With pre-commit installed, run `pre-commit install` and then `pre-commit run lyric-structure --all-files` to check existing tracked drafts. The first run fetches the hook and builds a local environment. Remove `args` to enable English estimates. Add `--no-chorus` to the list for forms without a refrain.

**Unreleased:** To flag lines over seven estimated syllables in each draft, replace
`args: [--structure-only]` with `args: [--max-syllables, "7"]`. The pinned release above
does not support this option. With estimates enabled, the default limit is 14.

The hook identifies each failing draft by its position in the current batch. To locate an issue, rerun `lyric-check` locally on the individual file with the same options and `--strict --redact`. A hook cannot prevent an unpublished file from being pushed. Keep private drafts outside shared repositories.

## GitHub Actions for public examples

This workflow assumes the repository contains the reviewed `lyric_check.py` and the two public example files below. Save it as `.github/workflows/lyric-examples.yml`. A hosted runner receives the checkout, so keep unpublished drafts out of that repository. This example uses read-only permissions, no secrets and no artifact uploads.

```yaml
name: Check public lyric examples
on:
  pull_request:
  push:
    branches: [main]

permissions:
  contents: read

jobs:
  examples:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - name: Check public drafts
        run: |
          set -eu
          python3 lyric_check.py examples/lanterns.txt --strict --redact
          python3 lyric_check.py examples/night_train.txt --strict --redact
```

To see how this project checks the whole corpus, read [the repository workflow](../.github/workflows/checks.yml).
