# Lyric checks, rules version 0.4.1

Run `python3 lyric_check.py examples/night_train.txt --json --redact` to inspect the report. Use `-` as the file name for UTF-8 standard input. Choose one output format per run. Plain text is the default, `--json` exposes all fields and `--markdown` produces a review with section and chorus tables.

```python
from pathlib import Path
from lyric_check import analyze_lyrics, format_markdown, load_cmudict

draft = Path("examples/lanterns.txt").read_text(encoding="utf-8")
dictionary = load_cmudict("examples/lanterns.dict")
report = analyze_lyrics(draft, cmudict=dictionary, rhyme=True, redact=True)
assert report["rhyme_schemes"][0]["scheme"] == "ABAB"
print(format_markdown(report))
```

The Python entry point is `analyze_lyrics(text, max_syllables=14, *, require_chorus=True, structure_only=False, redact=False, cmudict=None, rhyme=False)`. It accepts a string and returns a dictionary. Pass the result to `format_report(report)` for text or `format_markdown(report)` for Markdown. Choose redaction when analyzing the draft. Both renderers use the fields already present in the report.

## Reading a report

`rules_version` identifies the behavior of this release. Match on `rule_id` when processing reports. Human wording can change. Line numbers start at 1 and count blank lines. The checker accepts a leading UTF-8 byte order mark and both LF and CRLF line endings.

Every entry in `findings` has a `rule_id`, a source `line_number` (`null` for draft-wide findings) and a `severity`. The original `warnings` strings and `long_lines` arrays remain available. A line above the limit stays in `long_lines` and gets an `english.limit` finding. The CLI exits 0 after analysis, or 1 when `--strict` encounters a warning, including `english.limit`. Advice never affects the exit code. Invalid options, unreadable input or a bad dictionary exit 2.

Use `--redact` for a review you intend to share. It replaces labels with numbered names, omits long-line text and rhyme words, and suppresses input details in CLI errors. Roles, counts, line locations, rhyme groups and repeated-word patterns remain visible. Check those details before publishing.

| Rule ID | Meaning |
| --- | --- |
| `label.malformed` | A line with square brackets must contain exactly one bracketed label. A malformed line ends the previous section and is skipped. |
| `label.empty` | A label such as `[]` starts an unnamed section. |
| `label.spacing` | No blank line before a new section. |
| `label.missing` | Text before the first label or after a broken label starts an unnamed section. |
| `line.empty` | A nonblank line contains no letters or numbers. It is skipped. |
| `draft.empty` | No sections remain after parsing. |
| `draft.no_lyrics` | Only empty instrumental cues remain. |
| `section.empty` | A vocal or custom section has no lyric lines. |
| `chorus.missing` | No populated chorus or hook was found while the chorus check was enabled. |
| `english.unavailable` | A whole line was skipped for English estimates. Its lyrics still count for structure. |
| `english.limit` | An estimate exceeds the configured maximum, which defaults to 14. |
| `rhythm.outlier` | Advice to rehearse a line that stands out within a section. |

## Section names

The parser trims outer spaces, folds case, collapses whitespace and accepts a trailing ASCII or full-width number with or without a space. The full-width digits are recognized only in that numeric suffix. For instance, `[Final   HOOK 2]`, `[副歌2]` and `[副歌２]` all have the role `chorus`. Only complete labels match.

| Role | Labels |
| --- | --- |
| `verse` | Verse, Verso, Estrofa, Couplet, 主歌, ヴァース, 벌스 |
| `chorus` | Chorus, Hook, Final Chorus, Final Hook, Refrain, Refrão, Coro, Estribillo, 副歌, サビ, 후렴, 후렴구 |
| `instrumental` | Instrumental, Instrumental Intro, Instrumental Break, Instrumental Interlude, Instrumental Outro, Guitar Solo, Bass Solo, Drum Solo, Piano Solo, Sax Solo, Saxophone Solo, 间奏, 間奏, 吉他独奏, 吉他獨奏 |
| `other` | Any other label, including Intro, Outro, Pre-Chorus, Bridge and Rap Break |

An instrumental cue can be empty. If you put words under it, they are checked like any other line. For an instrumental arrangement without sung words there is no lyric draft to check.

## Reading the estimates

Each section pairs `line_numbers` with `syllables` in source order. A skipped estimate is `null`. Numbers, non-ASCII letters and combining marks skip the entire line. A skipped line also makes the section and draft word totals `null`. Remaining lines are treated as English. Pronunciation, accents, contractions and how a singer stretches words can change the result.

The `estimate_mode` field records the method.

- `english_heuristic` uses vowel groups, common suffixes and a small set of exceptions. It estimates “waited” as two syllables and “played” as one. See [the benchmark](BENCHMARKS.md) for coverage and limitations.
- `english_cmudict` uses `--cmudict PATH`. Every listed reading must agree on the number of vowel phones for the checker to accept a word's count. Unknown words and conflicting counts use the heuristic. `dictionary_coverage.resolved` and `dictionary_coverage.fallback` count word occurrences on eligible lines, including repeats. In other modes `dictionary_coverage` is `null`.
- `off` uses `--structure-only`. Word counts, threshold, medians and each syllable estimate are `null`. Line counts and refrain comparisons still work. The CLI disallows combining this flag with `--max-syllables` or `--cmudict`.

### Local pronunciation files

Use `load_cmudict(path)` once and pass its return value to multiple calls to `analyze_lyrics` or `estimate_line_syllables(line, cmudict=None)`. For an in-memory dictionary, `parse_cmudict(rows)` accepts an iterable of strings, one entry per string. A leading byte order mark (U+FEFF) on the first row is ignored. The CLI reads a local UTF-8 file and never downloads a dictionary. [The handwritten demo](examples/lanterns.dict) covers the line endings of [Lanterns](examples/lanterns.txt). It resolves 14 of the draft's 61 words. The remaining 47 use the heuristic.

An entry contains a word followed by space-separated uppercase ARPAbet phones. Each vowel requires a stress digit, such as `EY1` in `rain R EY1 N`. Letter case in the word is ignored. A numbered suffix such as `read(2)` adds a pronunciation. The parser accepts `;;;` comment lines and ignores text after `#`. It skips nonword headwords and consonant-only entries. Missing pronunciations, invalid phones or no usable entries raise `ValueError`.

### English end rhymes

```sh
python3 lyric_check.py examples/lanterns.txt --cmudict examples/lanterns.dict --rhyme --markdown
```

`--rhyme` requires `--cmudict`. Each nonempty section gets a separate entry in `rhyme_schemes`, containing `section_line`, `scheme` and `lines`. With rhyme analysis off, the array is empty. The checker takes the last word on each eligible line, starts at its last primary or secondary stressed vowel, and compares that vowel and all following sounds with stress digits removed. Matching endings share a letter. For example, “rain” and “train” share `EY N`, while “stone” and “alone” share `OW N`. These four words in verse order form `ABAB`.

Letters are assigned in order of first appearance. A single occurrence also gets a letter. After 26 groups, labels continue as `AA`, `AB` and the scheme includes spaces between all labels. Each line exposes `line_number`, `group`, `status` and, when available and unredacted, `word`. If the same final word occurs again, `repeat_of` points to the first such line in that section.

| Status | Group | Meaning |
| --- | --- | --- |
| `resolved` | Letter | Listed pronunciations agree on the ending. |
| `unknown` | `?` | No usable entry for the final word. |
| `unsupported` | `?` | The line was ineligible for English estimation. |
| `unstressed` | `?` | No pronunciation has a stressed vowel. |
| `ambiguous` | `?` | Pronunciations disagree on the ending or the presence of stress. |

Syllable counts and rhyme groups are independent. Two readings of “read” can agree on one syllable while ending in different vowels. Unresolved endings never trigger a strict failure by themselves. The checker makes no spelling-based guesses and does not assess near rhymes, intent or performance.

### Local rhythm

`rhythm_outliers` compares each eligible line with the median of all estimated lines in that section. It needs at least three estimates. A difference must reach **both** three syllables and half the median. With a median of 8, a line of 11 stays unmarked and a line of 12 gets advice. A line of 4 gets advice too. Half-integer medians stay unrounded. The sign of `syllable_delta` shows whether the line is longer or shorter.

### Verse and chorus returns

The comparison arrays carry their own rule IDs. They are descriptive and do not add warnings. Each new nonempty section is compared to the most recent nonempty section of the same role, even across a bridge. `previous_section` and `current_section` point to the **label lines**.

- `verse.balance` in `verse_comparisons` reports both line counts. Each pair compares the same lyric position and subtracts the previous estimate from the current one. Positions with a missing estimate are left out. Later lines keep their original positions.
- `chorus.return` in `chorus_comparisons` compares whole lines after case folding and Unicode NFC normalization. It keeps letters, numbers and combining marks, drops straight and curly apostrophes and collapses separators to one space. Punctuation between adjacent CJK ideographs, kana or Hangul characters can be omitted without changing the match. This includes the Japanese prolonged sound mark (U+30FC). The mark itself remains part of the line. Explicit spaces remain significant.

For example, an earlier chorus with “Row” and “Ride” shares one line with a later chorus with “Row” twice. Each earlier line can be reused once. `new_lines` points to the second “Row”. A return with the same sequence is a `repeat`, the same lines in a different order are `reordered`, partial overlap is a `variation`, and zero overlap gives `no_shared_lines`. A shorter variation can have no new lines.

### Reading the chorus changes

Each `changes` entry contains `kind`, `previous_line` and `current_line`. Every source line appears once on its side of the comparison. A missing side is `null`. In [Lanterns](examples/lanterns.txt), the second chorus has these changes.

| Kind | Previous line | Current line |
| --- | ---: | ---: |
| `moved` | 9 | 15 |
| `unchanged` | 8 | 16 |
| `removed` | 10 | |
| `unchanged` | 11 | 17 |
| `modified` | 12 | 18 |
| `added` | | 19 |

### Why can a repeated line stay in place?

Consider a chorus with “Stay”, “Daylight at the gate”, “Stay”. If the final chorus starts at “Daylight at the gate” and ends with “Stay”, deleting the opening line explains the entire change. The last two lines remain in order. Pairing the two first occurrences of “Stay” too early would make “Daylight at the gate” look as if it moved.

1. Find a longest sequence of normalized lines that appears in both choruses in the same order. These pairs are `unchanged`. When two sequences have the same length, keep the smaller ending index in the earlier chorus. For the same ending index keep the first occurrence in the current chorus.
2. Pair the remaining identical lines in occurrence order as `moved`. Each copy is used at most once. `shared_lines` counts both kinds of exact matches. `new_lines` lists unmatched current line numbers.
3. Between unchanged lines, pair remaining unmatched lines in order as `modified`. Extra earlier lines are `removed` and extra current lines are `added`. This is a positional edit summary. It cannot determine the writer's intent.

**Long drafts.** If one chorus is a subsequence of the other, a linear scan keeps it intact regardless of length. Otherwise the checker considers all equal-line pairs up to 100,000 candidates. For denser repetitions it limits each search to nearby copies of that line. The allowed difference in occurrence numbers is `max(1, floor(50000 / current_lines))`. This keeps memory use linear in draft size plus a fixed budget. On that fallback path the number of moves can be higher than the minimum. The total number of shared lines remains exact.

## Reusing the test cases

[fixtures.json](tests/fixtures.json) uses schema version 1. The file contains all public inputs and expected values. It can be read by any runtime without running Python, fetching a song or consulting another repository.

1. Check the corpus `rules_version` against the implementation. Pass each case's `input` and `options` to the checker. Defaults are `max_syllables=14`, `require_chorus=true`, `structure_only=false` and `redact=false`.
2. Compare only the fields in `expected`. Every case specifies `strict_exit`, `total_lyric_lines` and the ordered `findings` array. Emit parsing findings as lines are read, then draft checks, then section checks and rhythm advice in section order, then the missing chorus check.
3. For `roles`, `syllables`, `line_numbers` and `medians`, collect each section's `role`, `syllables`, `line_numbers` and `median_syllables` respectively. Other expected report fields are compared directly. Preserve array order and treat numerically equal JSON numbers as equal.

Run `python3 tests/test_examples.py` to see the reference implementation's results. The Python runner checks strict process exits and JSON data. The portable cases require no dictionary. [The review tests](tests/test_review.py) cover pronunciations, output privacy, Markdown, long repetitions and 900 pairs of short refrains. The short cases enumerate every common subsequence to verify that the checker keeps the maximum possible number of lines in order. Only publish invented or shareable drafts as fixtures.
