# How close are the English estimates?

The default checker agreed with **108,508 of 115,895** eligible dictionary headwords in this comparison. Each word counts once, including names and uncommon words. A one-syllable error counts as a miss. A sung phrase can fit several rhythms even when every word count is correct.

| Offline rules | Exact matches | Agreement | Mean absolute error | Words ending in -ces or -ges |
| --- | ---: | ---: | ---: | ---: |
| v0.2.0 | 102,445 | 88.39% | 0.12080 | 7 / 388 |
| v0.3.0, v0.4.0 and v0.4.1 | 108,508 | 93.63% | 0.06609 | 367 / 388 |

## Reproduce the comparison

Use the [CMU Pronouncing Dictionary](https://github.com/cmusphinx/cmudict/tree/74790861f652b15e4ac49015a90074ad62a27690) at the revision below. Review its [terms](https://github.com/cmusphinx/cmudict/blob/74790861f652b15e4ac49015a90074ad62a27690/LICENSE) before distributing the data. The checkout and release do not bundle this dictionary. The CLI never downloads it.

From the repository root, with a local copy of the original file or a new download, run

```sh
curl -fLo cmudict.dict https://raw.githubusercontent.com/cmusphinx/cmudict/74790861f652b15e4ac49015a90074ad62a27690/cmudict.dict
python3 -m benchmarks.syllables cmudict.dict
```

The script verifies the file checksum. Keep LF line endings. To compare with the older code in a Git clone, copy the benchmark into a separate temporary directory.

```sh
work=$(mktemp -d)
cp -R benchmarks "$work/"
cp cmudict.dict "$work/"
git show v0.2.0:lyric_check.py > "$work/lyric_check.py"
(cd "$work" && python3 -m benchmarks.syllables cmudict.dict)
```

The reference counts stress-marked vowel phones, including stress 0. It combines numbered pronunciations, keeps a–z headwords with one agreed count and excludes punctuation, apostrophes and variable counts. The estimator sees the spelling alone. No reference pronunciations are passed to it. See [the measured output](benchmarks/results.json).

## What improved and where the estimate can fail

The old suffix rule dropped the final syllable in *voices*, *faces* and *pages*. The new rules distinguish voiced endings, adjacent vowels in words like *radio*, consonantal y and silent endings. A short list handles exceptions such as *rhythm*. Some changes also introduce misses. In this run 4,373 words were underestimated and 3,014 overestimated.

We inspected error patterns on this same dictionary while developing the rules. This is a reproducible regression benchmark. It does not measure generalization to an unseen set, frequency-weighted lyric accuracy, other languages or musical quality. For rehearsal, compare the singer's reading against the estimate. For local pronunciation lookup use `--cmudict PATH`. Ambiguous or missing counts fall back to the heuristic and are counted in the coverage summary.
