# Changelog

## 0.4.1

- Recognize Portuguese verse and refrain labels and full-width digits at the end of supported labels. Preserve the original heading in ordinary reports.
- Keep a Japanese chorus match when only punctuation after a prolonged sound mark changes. Preserve explicit spaces and changes to the mark itself.
- Accept a leading byte order mark on the first in-memory pronunciation dictionary row. Keep the original line numbers for validation errors.
- Follow [Last Bus In](docs/prompt-to-lyrics.md) from a folk outline to a checked draft. The portable suite now has 100 cases. Report consumers should use the matching rules version and schema.

Thanks to @leofratu for [#6](https://github.com/ai-song-generator/lyric-structure-tools/pull/6) and [#14](https://github.com/ai-song-generator/lyric-structure-tools/pull/14), @Mahdere2 for [#11](https://github.com/ai-song-generator/lyric-structure-tools/pull/11) and @Mannerless for [#12](https://github.com/ai-song-generator/lyric-structure-tools/pull/12).

## 0.4.0

- Keep matching chorus lines in order when a repeated phrase is cut or added. Pair remaining exact matches as moves before comparing rewrites. See [the rules](RULES.md) for the bounded fallback on very dense repetitions.
- Expand the portable suite to 92 cases. Test ambiguous repeats, redaction and long inputs. The report schema and existing command options remain compatible.
- Support alternate hosted macOS images for manual retries. Automatic branch checks still run independently.

## 0.3.0

- Trace moved, repeated, removed, changed and added chorus lines. Read the [example report](docs/lanterns.md) in Markdown.
- Look up English syllables and stressed end rhymes in an optional local dictionary. Unknown or ambiguous endings get a question mark. The [pinned comparison](BENCHMARKS.md) measures the standalone estimator.
- Handle mixed scripts and malformed labels more consistently, including in redacted reports. Expand the portable suite to 90 cases.
- Add [a Python API guide, pre-commit hook and Actions example](docs/integrations.md), a JSON report schema and guides in Chinese, Japanese and Spanish.

## 0.2.0

- Report malformed square brackets by source line. A broken label or two labels on one line can no longer fill an empty chorus.
- Recognize additional verse and chorus labels such as `[主歌]` and `[副歌]`. Allow empty dedicated instrumental sections inside a lyric draft.
- Show English estimates by line and keep the extra syllable in common endings like “waited”, “needed” and “wanted”.
- Flag local rhythm changes and compare successive verses and choruses. These suggestions leave strict status unchanged.
- Keep the CLI flags and original JSON fields. Add rule IDs, a rules version and structured comparison data. Redaction covers both report formats.
- Add a [walkthrough](README.md#which-line-should-i-try-singing-twice), a [rules guide](RULES.md) and 78 portable test cases, including the original 20 examples.

## 0.1.0

First tagged release of the offline Python lyric checker.

- Match complete chorus and hook labels, including numbered and final sections. Report empty sections by line number. Use `--no-chorus` for other song forms.
- Read a UTF-8 file or standard input (`-`). Accept a UTF-8 byte order mark and straight or curly apostrophes.
- Skip estimates on unsupported lines. JSON adds `unestimated_lines` and uses `null` for unavailable word totals. With `--structure-only`, word counts and the syllable threshold are `null`.
- Add `--redact` to hide section names and over-limit text in both output formats.
- Add `--strict` for automation. Findings exit 1 only in strict mode. Invalid arguments and input errors now exit 2.
- Include the four-line “Slow Spin” draft and regression tests for the original 5-section, 18-line, 144-word sample.
