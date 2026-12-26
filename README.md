# Lyric Structure Tools

Check a draft for missing or empty sections and lines that might feel rushed when sung. The Python script runs offline with the standard library. No extra packages, account, or API key needed.

## Check a draft

With Python 3.8 or newer, [download the repository](https://github.com/ai-song-generator/lyric-structure-tools/archive/refs/heads/main.zip) and open the extracted directory, or clone it with Git.

```sh
git clone https://github.com/ai-song-generator/lyric-structure-tools.git
cd lyric-structure-tools
python3 lyric_check.py examples/sample_lyrics.txt
```

The [sample draft](examples/sample_lyrics.txt) has two verses, two choruses and a bridge. Its summary reads

```text
Sections: 5 | Lyric lines: 18 | Words: 144
```

Try `python3 lyric_check.py examples/sample_lyrics.txt --max-syllables 3` to see all 18 lines flagged. The normal limit is 14. Read flagged lines aloud at the intended tempo before deciding where to cut.

## Does a pre-chorus count as a chorus?

**Before** · This draft stops at the build-up. Try it through standard input.

```sh
python3 lyric_check.py - <<'EOF_LYRICS'
[Verse]
Two red socks behind the glass

[Pre-Chorus]
The last blue minute blinks
EOF_LYRICS
```

```text
Warnings:
  - Missing a non-empty [Chorus] or [Hook]. Use --no-chorus to allow this form.
```

**After** · Leave a blank line and add a short refrain.

```text
[Chorus]
Spin a little slower now
Let the night go round
```

Run `python3 lyric_check.py examples/slow_spin.txt --strict` on the [complete draft](examples/slow_spin.txt). It passes with 3 sections, 4 lyric lines and 21 words. An empty label alone still triggers a warning.

[Open “Slow Spin” in Songbounce’s My lyrics editor](https://songbounce.com/?utm_source=github&utm_medium=referral&utm_campaign=open_tools&utm_content=lyric_readme#draft?mode=lyrics&lyrics=%5BVerse%5D%0ATwo+red+socks+behind+the+glass%0A%0A%5BPre-Chorus%5D%0AThe+last+blue+minute+blinks%0A%0A%5BChorus%5D%0ASpin+a+little+slower+now%0ALet+the+night+go+round&style=Warm+soul%2C+muted+guitar%2C+brushed+drums%2C+84+BPM&title=Slow+Spin) to edit this public example with a warm soul arrangement. The link contains only the example. Your local files stay on your computer. The optional hosted service has its own [plans](https://songbounce.com/pricing).

## Choose the checks

- Put each label on its own line in square brackets. Leave a blank line before the next section. Custom names are welcome.
- A chorus needs at least one lyric line. `[Chorus]`, `[Hook]`, `[Chorus 2]` and `[Final Chorus]` count regardless of case. `[Pre-Chorus]` and `[Post-Chorus]` have separate roles. Use `--no-chorus` for a form without a refrain. Empty drafts and empty sections still trigger warnings.
- Use `--structure-only` for any language. By default the script estimates English syllables from vowel groups. It cannot identify languages written with ASCII letters or account for every pronunciation. Numbers, accented letters and other scripts skip estimates for the entire affected line. The report identifies skipped lines and shows affected word totals as `n/a` (`null` in JSON). Eligible lines still get checked.

## Automate a check

```sh
python3 lyric_check.py --strict --json --redact - < examples/sample_lyrics.txt
```

**Use `--redact` for shared logs.** Normal reports include section names and the text of over-limit lines. Redaction replaces labels with section numbers and omits line text. Counts, line numbers and warnings remain visible.

Read `warnings`, `long_lines` and `unestimated_lines` in the JSON report. Line numbers start at 1 and include blank lines in the source. Input must be UTF-8.

| Exit | Meaning |
| --- | --- |
| 0 | Report produced. With `--strict`, all enabled checks passed. |
| 1 | Strict mode found a warning or a line over the limit. |
| 2 | Invalid arguments or unreadable input. |

## Reproduce the results

Run `python3 tests/test_examples.py` for [20 short drafts](tests/test_examples.py) with their expected and actual strict exit codes. A deliberate warning should return 1. Run `python3 -m unittest discover -s tests -v` for the full suite, including JSON and privacy checks. These tests measure program behavior. Only you can judge how the words fit a melody.

[Songwriting checklist](checklists/pre-generation-checklist.md) · [Music prompt templates](https://github.com/ai-song-generator/ai-music-prompt-templates) · [Changelog](CHANGELOG.md) · [MIT license](LICENSE)
