# Lyric Structure Tools

[English](README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [Español](README.es.md)

[![Checks](https://github.com/ai-song-generator/lyric-structure-tools/actions/workflows/checks.yml/badge.svg)](https://github.com/ai-song-generator/lyric-structure-tools/actions/workflows/checks.yml)
[![Release](https://img.shields.io/github/v/release/ai-song-generator/lyric-structure-tools)](https://github.com/ai-song-generator/lyric-structure-tools/releases/latest)
![Python 3.8 or later](https://img.shields.io/badge/python-3.8%2B-3973a6)
[![MIT](https://img.shields.io/badge/license-MIT-9cc955)](LICENSE)

**Which line changed in the last chorus? Which verse runs long?** Compare sections, find uneven lines and map English end rhymes on your own computer. The script uses the Python standard library. No sign-in, network request or API key.

[Download the script](https://github.com/ai-song-generator/lyric-structure-tools/releases/download/v0.4.1/lyric_check.py) · [See a report](docs/lanterns.md) · [Rules](RULES.md) · [English benchmark](BENCHMARKS.md)

![Terminal excerpts showing the Lanterns rhyme scheme and the lines removed, moved and rewritten in its final chorus](assets/demo.gif)

**[From music prompt to finished lyric structure](docs/prompt-to-lyrics.md)** · Turn a 92 BPM folk outline into a postcard and a reply. Fix two empty sections and compare the last line of each chorus.

## Try it in a minute

Use Python 3.8+ and [unpack the examples](https://github.com/ai-song-generator/lyric-structure-tools/archive/refs/tags/v0.4.1.zip), or run these commands.

```sh
git clone https://github.com/ai-song-generator/lyric-structure-tools.git
cd lyric-structure-tools
python3 lyric_check.py examples/lanterns.txt --cmudict examples/lanterns.dict --rhyme
```

Open [Lanterns](examples/lanterns.txt) alongside [the report](docs/lanterns.md). In the opening verse, *rain* pairs with *train* and *stone* with *alone*. The scheme is **ABAB**. Follow the chorus by source line.

| Earlier | Final | What changed |
| ---: | ---: | --- |
| 9 | 15 | The second line moved to the front. |
| 10 | — | The line disappeared. |
| 12 | 18 | A word changed at the end of the phrase. |
| — | 19 | A new line closes the song. |

**Repeated lines.** Suppose a chorus reads `One / Two / One` and its return reads `Two / One`. Only the first line was cut. The checker keeps the last two in order, so the surviving “One” doesn't get marked as moved. [Matching rules](RULES.md) explain tie breaks and the limit on very dense repeats.

The [small handwritten dictionary](examples/lanterns.dict) covers just the example endings. For your own work, supply a [local pronunciation dictionary](BENCHMARKS.md#reproduce-the-comparison) or leave out both flags for ordinary checks. The rhyme report uses stressed vowel sounds and the phones after them. Unresolved readings show `?`. The letters describe pronunciation within each section. A singer can make a different choice.

## Choose an output

```sh
python3 lyric_check.py examples/slow_spin.txt --markdown --redact
python3 lyric_check.py examples/sample_lyrics.txt --strict --json
python3 lyric_check.py examples/lanterns.txt --structure-only
```

Use `--redact` for shared reports. Normal output can include your words. To install `lyric-check` in an active virtual environment, run `python3 -m pip install .` from the project directory. See [the Python API, JSON Schema, pre-commit and Actions examples](docs/integrations.md).

## Which line should I try singing twice?

Run `python3 lyric_check.py examples/night_train.txt --strict` on [Night Train](examples/night_train.txt). Every line fits the default limit, yet the first verse has a noticeable change in pace.

| Source line | Words | Estimated syllables |
| --- | --- | --- |
| 2 | Roof beams shake | 3 |
| 3 | One wheel groans | 3 |
| 4 | The last train rolls back through the town | 8 |

The report shows three places to listen closely.

- **Line 4** has five more syllables than the median of its verse. Tap a steady beat through all three lines. Try “Trains roll through” on the last phrase and listen for the difference.
- **Lines 4 and 13** occupy the same position in consecutive verses. The second verse ends with “The train stops”, five syllables shorter. Holding the last word could make the stop feel deliberate.
- **Line 17** changes in the final chorus. The first line stays the same and “I am home now” replaces “Keep the gate wide”. Sing the opening line the same way both times to hear the change in the ending.

The draft passes strict mode. These comparisons are rehearsal suggestions. They cannot tell how a melody divides the words across beats.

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

- Reserve square brackets for section labels. Put one label on its own line and leave a blank line before the next section. Fix `[Verse][Bridge]` or `[Verse] More words` before reviewing counts. The checker skips those lines and flags their location.
- A chorus needs at least one lyric line. `[Chorus]`, `[Hook]`, `[Chorus 2]`, `[Final Chorus]`, `[副歌]` and `[Coro]` count. `[Pre-Chorus]` and `[Post-Chorus]` both count as `other`. Use `--no-chorus` for a form without a refrain.
- You can leave explicit instrumental cues such as `[Guitar Solo]` or `[Instrumental Break]` empty within a song. An empty `[Intro]`, `[Bridge]` or custom section gets a warning. Write `[Instrumental Intro]` for an opening without vocals. A draft still needs at least one lyric line.
- Use `--structure-only` for any language. This keeps section checks and comparisons and skips word and syllable estimates. The default English heuristic counts vowel groups with simple ending rules. It cannot identify languages written with ASCII letters or account for every pronunciation. Numbers, accented letters and other scripts skip estimates for the entire affected line. The report identifies skipped lines and shows affected word totals as `n/a` (`null` in JSON). Eligible lines still get checked.

See the [rules guide](RULES.md) for all aliases, thresholds and worked examples of how a repeated line is counted.

## Automate a check

```sh
python3 lyric_check.py --strict --json --redact - < examples/sample_lyrics.txt
```

**Use `--redact` for shared logs.** Normal reports include section names and the text of over-limit lines. Redaction replaces labels with section numbers and omits line text. Counts, section roles, line numbers, comparisons and warnings remain visible.

Read `warnings`, `long_lines` and `unestimated_lines` as before. The JSON report adds `rules_version` and `findings` with stable rule IDs. Read `rhythm_outliers`, `verse_comparisons` and `chorus_comparisons` for rehearsal suggestions. Line numbers start at 1 and include blank lines in the source. Input must be UTF-8.

| Exit | Meaning |
| --- | --- |
| 0 | Report produced. With `--strict`, all enabled checks passed. |
| 1 | Strict mode found a warning or a line over the limit. |
| 2 | Invalid arguments or unreadable input. |

## Reproduce the results

Run `python3 tests/test_examples.py` to compare expected and actual strict exit codes, rule IDs, line numbers and selected analysis details for [all portable cases](tests/fixtures.json). The [test runner](tests/test_examples.py) includes the original 20 cases and seven vocal layouts from the music prompt templates. A deliberate warning should return 1.

Run `python3 -m unittest discover -s tests -v` for the full suite including those drafts, the walkthrough, CLI errors and redaction. The cases test reproducibility. Only you can judge how the words fit a melody.

[Songwriting checklist](checklists/pre-generation-checklist.md) · [Music prompt templates](https://github.com/ai-song-generator/ai-music-prompt-templates)

[Contributing](CONTRIBUTING.md) · [Roadmap](ROADMAP.md) · [Changelog](CHANGELOG.md) · [MIT](LICENSE)
