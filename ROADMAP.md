# Roadmap

[What shipped](CHANGELOG.md) · [How to contribute](CONTRIBUTING.md)

For the next iteration we want to learn where the checker disagrees with writers. A small original example is enough to start a discussion.

| Question | Evidence needed before changing the default |
| --- | --- |
| How well do the estimates work on everyday lyrics? | A separate set of original lines, annotated by readers without consulting estimates. Report exact agreement and the distribution of errors by line length. Keep it separate from the [dictionary comparison](BENCHMARKS.md). |
| Should a word with two readings allow an override? | Examples where the choice changes the rhyme or phrasing. Try per-line overrides that stay local and survive a redacted report without exposing words. |
| Which additional headings should be recognized? | Positive and negative examples from fluent writers. Check numbering, full-width punctuation and mixed scripts before adding a role. |

The core script should remain offline, with no required dictionary. New suggestions should leave the strict exit code stable unless a documented rule changes.
