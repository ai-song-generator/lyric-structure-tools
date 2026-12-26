# Lyric checks, rules version 0.2.0

Run `python3 lyric_check.py examples/night_train.txt --json --redact` to see the fields described here. For a Python project, place `lyric_check.py` on the import path and pass a string directly.

```python
from lyric_check import analyze_lyrics

report = analyze_lyrics("[Hook]\nWaited for the last train", redact=True)
print(report["sections"][0]["syllables"])  # [6]
```

## Reading a report

`rules_version` identifies the behavior of this release. Match on `rule_id` when processing reports. Human wording can change. Line numbers start at 1 and count blank lines. The checker accepts a leading UTF-8 byte order mark and both LF and CRLF line endings.

Every entry in `findings` has a `rule_id`, a source `line_number` (`null` for draft-wide findings) and a `severity`. In strict mode any `warning` exits 1. The original `warnings` strings and `long_lines` arrays remain available. A line above the limit stays in `long_lines` and gets an `english.limit` finding. Advice has no effect on the exit code.

| Rule ID | Meaning |
| --- | --- |
| `label.malformed` | A line with square brackets must contain exactly one bracketed label. A malformed line is skipped. |
| `label.empty` | A label such as `[]` starts an unnamed section. |
| `label.spacing` | No blank line before a new section. |
| `label.missing` | The draft starts with text before the first label. |
| `line.empty` | A nonblank line contains no letters or numbers. It is skipped. |
| `draft.empty` | No sections remain after parsing. |
| `draft.no_lyrics` | Only empty instrumental cues remain. |
| `section.empty` | A vocal or custom section has no lyric lines. |
| `chorus.missing` | No populated chorus or hook was found while the chorus check was enabled. |
| `english.unavailable` | A whole line was skipped for English estimates. Its lyrics still count for structure. |
| `english.limit` | An estimate exceeds the configured maximum, which defaults to 14. |
| `rhythm.outlier` | Advice to rehearse a line that stands out within a section. |

## Section names

The parser trims outer spaces, folds case, collapses whitespace and accepts a trailing number with or without a space. For instance, `[Final   HOOK 2]` and `[副歌2]` both have the role `chorus`. Only complete labels match.

| Role | Labels |
| --- | --- |
| `verse` | Verse, Estrofa, Couplet, 主歌, ヴァース, 벌스 |
| `chorus` | Chorus, Hook, Final Chorus, Final Hook, Refrain, Coro, Estribillo, 副歌, サビ, 후렴, 후렴구 |
| `instrumental` | Instrumental, Instrumental Intro, Instrumental Break, Instrumental Interlude, Instrumental Outro, Guitar Solo, Bass Solo, Drum Solo, Piano Solo, Sax Solo, Saxophone Solo, 间奏, 間奏, 吉他独奏, 吉他獨奏 |
| `other` | Any other label, including Intro, Outro, Pre-Chorus, Bridge and Rap Break |

An instrumental cue can be empty. If you put words under it, they are checked like any other line. For an instrumental arrangement without sung words there is no lyric draft to check.

## Reading the estimates

In `english_heuristic` mode, each section pairs `line_numbers` with `syllables` in source order. A skipped estimate is `null`. Numbers, non-ASCII letters and combining marks skip the entire line. Remaining lines are treated as English. The checker counts short vowel groups and adjusts some endings. It estimates “waited” as two syllables and “played” as one. Pronunciation, accents, contractions, note lengths and the way a singer stretches words can change the result.

In `off` mode (`--structure-only`), word counts, threshold, medians and each syllable estimate are `null`. Line counts and refrain comparisons still work. A skipped estimate never becomes zero.

### Local rhythm

`rhythm_outliers` compares each eligible line with the median of all estimated lines in that section. It needs at least three estimates. A difference must reach **both** three syllables and half the median. With a median of 8, a line of 11 stays unmarked and a line of 12 gets advice. A line of 4 gets advice too. Half-integer medians stay unrounded. The sign of `syllable_delta` shows whether the line is longer or shorter.

### Verse and chorus returns

The comparison arrays carry their own rule IDs. They are descriptive and do not add warnings. Each new nonempty section is compared to the most recent nonempty section of the same role, even across a bridge. `previous_section` and `current_section` point to the **label lines**.

- `verse.balance` in `verse_comparisons` reports both line counts. Each pair compares the same lyric position and subtracts the previous estimate from the current one. Positions with a missing estimate are left out. Later lines keep their original positions.
- `chorus.return` in `chorus_comparisons` compares whole lines after Unicode NFC normalization and case folding. Straight and curly apostrophes are removed. Runs of letters and numbers are joined with single spaces. Punctuation can separate words. The comparison does not infer semantic or melodic similarity.

For example, an earlier chorus with “Row” and “Ride” shares one line with a later chorus with “Row” twice. Each earlier line can be reused once. `new_lines` points to the second “Row”. A return with the same sequence is a `repeat`, the same lines in a different order are `reordered`, partial overlap is a `variation`, and zero overlap gives `no_shared_lines`. A shorter variation can have no new lines.

## Reusing the test cases

[fixtures.json](tests/fixtures.json) uses schema version 1. The file contains all public inputs and expected values. It can be read by any runtime without running Python, fetching a song or consulting another repository.

1. Check the corpus `rules_version` against the implementation. Pass each case's `input` and `options` to the checker. Defaults are `max_syllables=14`, `require_chorus=true`, `structure_only=false` and `redact=false`.
2. Compare only the fields in `expected`. Every case specifies `strict_exit`, `total_lyric_lines` and the ordered `findings` array. Emit parsing findings as lines are read, then draft checks, then section checks and rhythm advice in section order, then the missing chorus check.
3. For `roles`, `syllables`, `line_numbers` and `medians`, collect each section's `role`, `syllables`, `line_numbers` and `median_syllables` respectively. Other expected report fields are compared directly. Preserve array order and treat numerically equal JSON numbers as equal.

Run `python3 tests/test_examples.py` to see the reference implementation's results. The Python runner checks actual strict process exits as well as JSON data. Only publish invented or shareable drafts as fixtures. A redacted report still reveals lengths, roles and repetition patterns.
