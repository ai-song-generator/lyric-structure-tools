# Lyric Structure Tools

Catch broken section labels, compare verse lengths and see which lines return in the chorus. See which lines are unusually long or short for their section. The Python script runs offline with the standard library. No extra packages, account, or API key needed.

**[Download the standalone script](https://github.com/ai-song-generator/lyric-structure-tools/releases/download/v0.2.0/lyric_check.py)** · [Try the Night Train example](examples/night_train.txt) · [Read the rules](RULES.md)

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
- A chorus needs at least one lyric line. `[Chorus]`, `[Hook]`, `[Chorus 2]`, `[Final Chorus]`, `[副歌]` and `[Coro]` count. `[Pre-Chorus]` and `[Post-Chorus]` have separate roles. Use `--no-chorus` for a form without a refrain.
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

Run `python3 tests/test_examples.py` to compare expected and actual strict exit codes, rule IDs, line numbers and selected analysis details for [78 public drafts](tests/fixtures.json). The [test runner](tests/test_examples.py) includes the original 20 cases and seven vocal layouts from the music prompt templates. A deliberate warning should return 1.

Run `python3 -m unittest discover -s tests -v` for the full suite including those drafts, the walkthrough, CLI errors and redaction. The cases test reproducibility. Only you can judge how the words fit a melody.

[Songwriting checklist](checklists/pre-generation-checklist.md) · [Music prompt templates](https://github.com/ai-song-generator/ai-music-prompt-templates) · [Changelog](CHANGELOG.md) · [MIT license](LICENSE)
