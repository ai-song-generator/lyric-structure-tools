# Changelog

## 0.1.0

First tagged release of the offline Python lyric checker.

- Match complete chorus and hook labels, including numbered and final sections. Report empty sections by line number. Use `--no-chorus` for other song forms.
- Read a UTF-8 file or standard input (`-`). Accept a UTF-8 byte order mark and straight or curly apostrophes.
- Skip estimates on unsupported lines. JSON adds `unestimated_lines` and uses `null` for unavailable word totals. With `--structure-only`, word counts and the syllable threshold are `null`.
- Add `--redact` to hide section names and over-limit text in both output formats.
- Add `--strict` for automation. Findings exit 1 only in strict mode. Invalid arguments and input errors now exit 2.
- Include the four-line “Slow Spin” draft and regression tests for the original 5-section, 18-line, 144-word sample.
