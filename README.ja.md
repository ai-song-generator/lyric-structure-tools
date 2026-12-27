[English](README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [Español](README.es.md)

# 歌詞の構成チェックツール

最後のサビでどの行を書き換えたか。2番も1番と同じリズムで歌えそうか。Songbounce のこのツールでは、手元の歌詞をセクションごとに比較し、追加、削除、移動を元の行番号でたどれます。英語の音節数の推定と脚韻の分析にも対応しています。

**日本語の歌詞には `--structure-only` を使ってください。** 英語の単語数と音節数の推定をオフにして、セクションの構成と繰り返しを確認できます。日本語のモーラ数は計算しません。

[サンプル付き ZIP](https://github.com/ai-song-generator/lyric-structure-tools/archive/refs/heads/main.zip) · [レポート例](docs/lanterns.md) · [判定ルールとラベル一覧](RULES.md) · [英語の評価結果](BENCHMARKS.md)

![Lanterns の脚韻と、サビで削除・移動・変更した行の表示例](assets/demo.gif)

[プロンプトから歌詞を仕上げるまで（英語）](docs/prompt-to-lyrics.md) · 「Last Bus In」で空のセクションを2つ直し、最後のサビで返事に変わる一行を見つけます。

## サビの違いを確かめる

ZIP を展開して `lyric_check.py` があるフォルダに移動します。Python 3.8 以降の標準ライブラリだけで実行できます。チェックはオフラインで完結し、ログインや API キーも不要です。

次のブロックをそのまま Bash または zsh に貼り付けてください。ファイル名の代わりに `-` を指定すると、標準入力から UTF-8 の歌詞を読み取ります。

```sh
python3 lyric_check.py - --structure-only --strict <<'EOF_LYRICS'
[ヴァース]
坂の下でバスを降りた

[サビ]
窓に、明かりがひとつ
もうすぐ帰るよ

[サビ 2]
窓に明かりがひとつ
ただいま、帰ったよ
EOF_LYRICS
```

結果は3セクション、歌詞5行です。2回目のサビは一部が変わった `variation` と判定されます。行番号は1から始まり、ラベルや空行も含みます。

| 最初のサビ | 2回目のサビ | 判定 |
| --- | --- | --- |
| 5行目 | 9行目 | `unchanged`。ここでは読点の有無を区別しません。 |
| 6行目 | 10行目 | `modified`。帰り道のひと言から帰宅の挨拶に変わります。 |

9〜10行目を6行目、5行目の順に置き換えると、同じ2行の順番が変わった `reordered` になります。前のサビの各行は一度だけ対応付けられます。前回1行だけだったフレーズを連続で2回使うと、2回目は新しい行として数えます。文字の間に入れた空白は比較に影響します。

自分の歌詞を UTF-8 のテキストファイルに保存し、次のコマンドのファイル名を差し替えてください。こうすれば未公開の歌詞をシェルの履歴に残さずに済みます。

```sh
python3 lyric_check.py examples/lanterns.txt --structure-only
```

## セクションの警告を直す

- 半角の角括弧はラベル専用です。ラベルだけで1行使い、次のセクションの前に空行を入れます。`[ヴァース] 歌い出し` と同じ行に書くと警告が出て、その行は読み飛ばされます。
- `[サビ]`、`[Chorus]`、`[Hook]` には1行以上の歌詞が必要です。`[Pre-Chorus]` はサビに含まれません。サビのない曲には `--no-chorus` を指定します。
- `[間奏]` や `[Guitar Solo]` は空のままで構いません。歌のない前奏には `[Instrumental Intro]` を使います。`[Intro]` が空だと警告が出ます。全体で最低1行の歌詞が必要です。

## 英語の脚韻とリズムを読む

```sh
python3 lyric_check.py examples/lanterns.txt --cmudict examples/lanterns.dict --rhyme --markdown
python3 lyric_check.py examples/night_train.txt --strict
```

[Lanterns の歌詞](examples/lanterns.txt)と[レポート](docs/lanterns.md)を並べてみましょう。最初のヴァースでは *rain* と *train*、*stone* と *alone* がそれぞれ韻を踏み、**ABAB** になります。最後のサビでは9行目が15行目に移り、10行目が消え、19行目が加わります。

`--rhyme` には `--cmudict` で指定するローカルの発音辞書が必要です。各行の末尾の単語について、最後に強勢のある母音から後ろの音を比べます。記号はセクションごとに振り直し、判定できない行は `?` と表示します。[付属の小さな辞書](examples/lanterns.dict)にあるのは作例の行末の単語だけです。自分の歌詞には[別途辞書を用意](BENCHMARKS.md#reproduce-the-comparison)するか、両方のオプションを外して通常のチェックを行ってください。

[Night Train](examples/night_train.txt) の4行目は推定8音節です。このヴァースの中央値は3音節で、次のヴァースの同じ位置にある13行目も3音節です。一定の拍に合わせて両方を歌い、語尾を伸ばすか、言葉を減らすか試してみてください。どちらも既定の上限である14音節以内で、リズムに関する提案だけで厳格モードが失敗することはありません。

推定では言語を自動判別できず、実際の歌い方も考慮できません。数字、アクセント記号付きの文字、日本語などを含む行は丸ごと推定の対象外です。該当するセクションと曲全体の単語数は `n/a`、JSON では `null` になります。`--structure-only` と `--max-syllables`、`--cmudict`、`--rhyme` は併用できません。

## レポートの共有と自動チェック

```sh
python3 lyric_check.py examples/slow_spin.txt --markdown --redact
python3 lyric_check.py --strict --json --redact - < examples/sample_lyrics.txt
```

**ログを共有するときは `--redact` を指定してください。** 通常のレポートにはセクション名、上限を超えた行の歌詞、脚韻の単語が含まれることがあります。このオプションでラベルを番号に置き換え、歌詞や脚韻の単語を省略できます。行番号、セクションの役割、集計値、変更箇所、韻のグループは残るので、共有前に確認してください。元ファイルやシェルの履歴には作用しません。

自動処理では `rules_version` でルールの版を確認し、`findings` 内の `rule_id` で判定を識別できます。`chorus.missing` は歌詞の入ったサビがない場合、`english.limit` は音節数が上限を超えた場合に出ます。

| 終了コード | 意味 |
| --- | --- |
| 0 | レポートを出力しました。`--strict` を指定した場合はチェックに合格しています。 |
| 1 | 厳格モードで警告または音節数の上限超過がありました。 |
| 2 | 引数が無効、入力が読み取れない、または辞書に問題があります。 |

仮想環境を有効にして `python3 -m pip install .` を実行すると、`lyric-check` コマンドを使えます。`python3 tests/test_examples.py` で[テスト用の作例](tests/fixtures.json)を検証できます。

[Python API と自動化](docs/integrations.md) · [レポートの JSON Schema](docs/report.schema.json) · [作詞チェックリスト](checklists/pre-generation-checklist.md) · [AI作曲用プロンプト集](https://github.com/ai-song-generator/ai-music-prompt-templates) · [変更履歴](CHANGELOG.md) · [MIT ライセンス](LICENSE)
