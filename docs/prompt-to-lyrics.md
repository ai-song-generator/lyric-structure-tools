# From music prompt to finished lyric structure

**Last Bus In** starts with a two-line postcard. By the last chorus, the person who received it has an answer. Use the same melody for both voices in your head and see where the extra syllable lands.

You can [read the finished draft](../examples/last_bus_in.txt) and start at [the comparison](#read-the-last-two-lines) right away. The checks below run offline with Python 3.8 or later and the standard library. They require no account, model or audio.

## Start with a sound

Open [the acoustic folk brief](https://github.com/ai-song-generator/ai-music-prompt-templates/blob/main/examples/try.md#template-acoustic-folk). Both arrangements use fingerpicked steel strings at 92 BPM. Choose A to bring the shaker in with the bus in verse two. Choose B if you want the pulse under the postcard from the start.

To print the outline yourself, run these commands from the root of [AI Music Prompt Templates](https://github.com/ai-song-generator/ai-music-prompt-templates) v1.3.0 or later. On Windows you can use `py -3` in place of `python3`.

```sh
python3 catalog.py find --id acoustic-folk --format editor
python3 catalog.py find --id acoustic-folk --format outline
```

The outline sets the order. The shaker cue belongs in the arrangement. Keep production directions out of the sung lines.

| Outline | What the listener learns |
| --- | --- |
| Intro | Fingerpicked guitar alone |
| Verse 1 | A postcard is pinned to the door. |
| Chorus | The two lines on the card ask for a light. |
| Verse 2 | A yellow suitcase appears in the bus doorway. |
| Chorus | Repeat the message exactly. |
| Bridge | Someone catches the case. The dog wakes up. |
| Final Chorus | Keep the bus time and answer the request. |
| Outro | Let the guitar finish. |

## Fix the two empty sections

Switch to the root of Lyric Structure Tools. The [example](../examples/last_bus_in.txt) has already been filled in. To reproduce the first draft, put the two original headings back in memory. Start Python with `python3` and paste this snippet. It leaves the file unchanged.

```python
from pathlib import Path
from lyric_check import analyze_lyrics

text = Path("examples/last_bus_in.txt").read_text(encoding="utf-8")
draft = text.replace("[Instrumental Intro]", "[Intro]").replace("[Instrumental Outro]", "[Outro]")
print([(f["rule_id"], f["line_number"]) for f in analyze_lyrics(draft)["findings"]])
```

```text
[('section.empty', 1), ('section.empty', 27)]
```

An intro can contain words, so an empty `[Intro]` invites a warning. Here the guitar plays alone. Use `[Instrumental Intro]` on line 1 and `[Instrumental Outro]` on line 27. If you want a sung entrance instead, keep `[Intro]` and add the words underneath it.

Return to the shell with `exit()` and check the finished file with line numbers visible and section names hidden.

```sh
python3 lyric_check.py examples/last_bus_in.txt --strict --redact
```

Expect exit 0, eight sections, twelve lyric lines and no warnings. The two instrumental cues still count as sections. Blank lines count toward source positions.

## Read the last two lines

The checker compares each chorus with the previous one. The first two choruses match exactly. The final one keeps one line and changes one.

| Second chorus | Final chorus | Result |
| --- | --- | --- |
| 16 · Last bus in at half past three | 24 · Last bus in at half past three | `unchanged` |
| 17 · Leave the porch light on for me | 25 · I kept the porch light on for you | `modified` |

Try singing line 25 in the space you gave line 17. The estimate rises from seven to eight syllables. Try picking up “I” just before the beat so “kept” lands where “Leave” did. Or drop “I” and start on “Kept”. Both endings pass the structure check. Listen for the one that makes the change of speaker clear.

For a machine-readable review, run the same check with `--json`. In `chorus_comparisons` look for `repeat` followed by `variation` and `new_lines` equal to `[25]`. Redaction hides the words, but the report still shows line numbers and patterns of repetition.

## Try a different ending

Make a copy, put the postcard’s original request back on line 25 and check it again. You should see two repeats. Decide whether the story still resolves.

[Open Last Bus In in Songbounce](https://songbounce.com/?utm_source=github&utm_medium=referral&utm_campaign=open_tools&utm_content=lyric_last_bus_in#draft?mode=lyrics&lyrics=%5BInstrumental+Intro%5D%0A%0A%5BVerse+1%5D%0AI+pinned+your+postcard+to+the+door%0ATwo+lines+of+pencil%2C+nothing+more%0A%0A%5BChorus%5D%0ALast+bus+in+at+half+past+three%0ALeave+the+porch+light+on+for+me%0A%0A%5BVerse+2%5D%0AThe+driver+folds+the+front+doors+wide%0AA+yellow+suitcase+tips+outside%0A%0A%5BChorus%5D%0ALast+bus+in+at+half+past+three%0ALeave+the+porch+light+on+for+me%0A%0A%5BBridge%5D%0AI+catch+the+handle+as+it+falls%0AWe+laugh+and+wake+the+dog+next+door%0A%0A%5BFinal+Chorus%5D%0ALast+bus+in+at+half+past+three%0AI+kept+the+porch+light+on+for+you%0A%0A%5BInstrumental+Outro%5D&style=Acoustic+folk%2C+fingerpicked+guitar%2C+upright+bass%2C+shaker+enters+in+verse+two%2C+92+BPM&title=Last+Bus+In) to edit this public example with the shaker entering in verse two. The link fills the lyrics, title and style. It cannot read your local edits. Copy any changes yourself and review the [credit cost](https://songbounce.com/pricing) before choosing to generate. Keep private work out of shared URLs.
