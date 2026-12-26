# Contributing to Lyric Structure Tools

Small, reproducible drafts are especially useful. Please invent the words in a report and remove identifying details, even from labels and file names. The issue tracker is public. For security concerns, [report privately](https://github.com/ai-song-generator/.github/blob/main/SECURITY.md).

## A first contribution

- Try a section label in your language. Show a draft that should pass and a similar one that should fail. Explain whether it means a verse, refrain or a different section.
- Find a correctly pronounced word with a bad estimate. Give its context, the syllable count you expected and a counterexample to the proposed rule. Some words have several common readings.
- Test an editor's export in UTF-8, including blank lines and a final newline. Include only the smallest original example needed to reproduce the problem.

## Test a change

Use a virtual environment with a current Python. The installed tool itself needs only Python 3.8+.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --only-binary=:all: --require-hashes -r requirements-dev.txt
python -m pip install --only-binary=:all: -r requirements-quality.txt
python tests/test_examples.py
python -m unittest discover -s tests -v
ruff check .
python scripts/check_docs.py
```

On Windows, activate with `.venv\Scripts\Activate.ps1` in PowerShell. For CLI coverage, run `coverage erase`, `coverage run -m unittest discover -s tests`, `coverage combine` and `coverage report -m` in sequence.

Start with a failing regression. For a portable example, append a small case to [fixtures](tests/fixtures.json) and keep the previous cases. Specify expected rule IDs, source lines and strict exit code. Add a focused test for any new output. Check a private label and lyric in plain, JSON and Markdown reports with `--redact`.

Review [the rules](RULES.md) and [report schema](docs/report.schema.json) together. Describe breaking changes before changing existing fields or rule IDs. If the estimator changes, [rerun the pinned comparison](BENCHMARKS.md) and include any regressions. Keep dictionary downloads out of the repository.

## Prepare a release

Update the version, release notes and pinned examples. Run `python scripts/build_release.py ../lyric-assets` with a fresh directory and check `SHA256SUMS` inside it using `sha256sum -c SHA256SUMS` or `shasum -a 256 -c SHA256SUMS`. The script only assembles files locally. Publish the reviewed commit after its checks pass and verify the downloads against the same manifest.

## Cross-platform checks

The required workflow checks Linux and Windows, then runs coverage and a release rehearsal. [macOS compatibility](.github/workflows/macos.yml) runs separately for each branch push and for pull requests from forks. On a same-repository PR, read the push result for that commit. If a job is stuck waiting for a runner, a maintainer can select **Actions → macOS compatibility → Run workflow** and choose another image for the same branch. Verify the commit SHA. If GitHub cannot allocate a Mac, run the suite from a clean checkout on macOS before releasing. Investigate any actual test failure before publishing. Record the tested commit, Python version and architecture.
