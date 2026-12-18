# Lyric Structure Tools

Zero-dependency Python utilities and checklists for checking lyric structure, section tags, line length, and rough syllable pacing before generating AI vocals. Maintained by [Songbounce](https://songbounce.com/).

## Quick Start

Requires Python 3.8+ (standard library only).

```bash
python3 lyric_check.py examples/sample_lyrics.txt
```

Output machine-readable JSON:

```bash
python3 lyric_check.py examples/sample_lyrics.txt --json
```

Adjust the maximum syllable warning threshold (default `14`):

```bash
python3 lyric_check.py examples/sample_lyrics.txt --max-syllables 12
```

## What It Checks

- Counts `[Verse]`, `[Chorus]`, `[Pre-Chorus]`, `[Bridge]`, `[Intro]`, and `[Outro]` section headers.
- Flags lyrics missing a `[Chorus]` / `[Hook]` marker.
- Estimates syllables per line using a lightweight vowel-group heuristic and highlights lines that may feel rushed when sung.
- Warns if blank lines are missing between sections.

## Files

- [`lyric_check.py`](./lyric_check.py) — Standalone CLI checker.
- [`examples/sample_lyrics.txt`](./examples/sample_lyrics.txt) — Sample formatted lyric draft.
- [`checklists/pre-generation-checklist.md`](./checklists/pre-generation-checklist.md) — Pre-flight songwriting checklist.

## Related Resources

- [`ai-music-prompt-templates`](https://github.com/ai-song-generator/ai-music-prompt-templates) — Structured genre prompts and songwriting guide.
- [Songbounce](https://songbounce.com/) — Workspace for turning lyrics, ideas, or hummed melodies into songs.

## License

MIT License. See [`LICENSE`](./LICENSE).
