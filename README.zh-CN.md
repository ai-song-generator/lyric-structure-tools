[English](README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [Español](README.es.md)

# 歌词结构检查工具

最后一遍副歌改了哪一句？第二段主歌的结尾会不会唱得太赶？Songbounce 的开源工具能在本地对照段落、标出增删和换序，也能估算英文音节、分析英文尾韵。**中文歌词建议使用 `--structure-only`**，保留结构检查和段落对比，关闭英文词数和音节估算。

[下载项目和示例](https://github.com/ai-song-generator/lyric-structure-tools/archive/refs/heads/main.zip) · [查看报告](docs/lanterns.md) · [规则和标签](RULES.md) · [英文评测](BENCHMARKS.md)

![Lanterns 的英文韵脚及副歌删改、换序演示](assets/demo.gif)

[从提示词到完整歌词（英文教程）](docs/prompt-to-lyrics.md) · 跟着《Last Bus In》修正两个空段落，再看最后一遍副歌里哪句话变成了回答。

## 用十行文字试一次

解压后，在 `lyric_check.py` 所在目录运行。Python 3.8 或更高版本即可，检查过程不联网，也无需安装第三方包、登录或填写 API 密钥。

在 Bash 或 zsh 中粘贴整段命令。单个 `-` 表示从标准输入读取 UTF-8 文本。

```sh
python3 lyric_check.py - --structure-only --strict <<'EOF_LYRICS'
[主歌]
末班车拐进小巷

[副歌]
灯，留一盏
等我回家

[副歌 2]
灯留一盏
我到家了
EOF_LYRICS
```

结果为 3 个段落、5 行歌词。两段副歌的关系是 `variation`。报告的行号从 1 开始，标签和空行都算在内。

| 第一次副歌 | 第二次副歌 | 对比结果 |
| --- | --- | --- |
| 第 5 行 | 第 9 行 | `unchanged`，汉字之间的逗号不影响匹配。 |
| 第 6 行 | 第 10 行 | `modified`，从等待转为已经到家。 |

想试试换序，可以把第 9、10 行依次替换成第 6、5 行，结果会变为 `reordered`。每一行只能匹配一次。把原本只出现一次的句子唱两遍，第二遍会计入新增。汉字之间手动插入的空格仍会影响匹配。

检查自己的稿件时，将歌词保存为 UTF-8 文本，把下面的示例文件名换成实际路径。这样也可以避免将未公开的歌词写进终端命令历史。

```sh
python3 lyric_check.py examples/lanterns.txt --structure-only
```

## 段落报错怎么改

- 方括号只放段落标签，标签独占一行，下一段开始前空一行。把 `[主歌] 第一句` 拆成两行，否则这一行会被跳过并标出位置。
- `[副歌]`、`[Chorus]` 和 `[Hook]` 下至少要写一行歌词。`[Pre-Chorus]` 是预副歌。整首歌没有副歌时加 `--no-chorus`。
- `[间奏]`、`[吉他独奏]` 等纯器乐段落可以留空。无人声前奏用 `[Instrumental Intro]`，空的 `[Intro]` 会触发警告。整份稿件仍需至少一行歌词。

## 英文歌词怎样看节奏和尾韵

```sh
python3 lyric_check.py examples/lanterns.txt --cmudict examples/lanterns.dict --rhyme --markdown
python3 lyric_check.py examples/night_train.txt --strict
```

对照 [Lanterns 原稿](examples/lanterns.txt)和[报告](docs/lanterns.md)。第一段里 *rain* 和 *train* 同韵，*stone* 和 *alone* 同韵，得到 **ABAB**。最后一遍副歌把第 9 行移到第 15 行，删掉第 10 行，还在第 19 行加了一句。

`--rhyme` 需要 `--cmudict` 指向本地发音词典。工具从末词最后一个带重音的元音开始比较发音，每段重新分组。无法确定的尾韵显示为 `?`。[小词典](examples/lanterns.dict)只覆盖示例行尾，检查其他稿件可[另备完整词典](BENCHMARKS.md#reproduce-the-comparison)。普通检查可以省略这两个选项。

在 [Night Train](examples/night_train.txt) 中，第 4 行估计有 8 个音节，所在主歌的中位数是 3，下一段主歌相同位置的第 13 行也只有 3 个。试着用相同节拍唱两遍，判断末句是否需要缩短。两行都没有超过默认的 14 音节上限，节奏建议不会导致严格模式失败。

英文估算无法判断实际唱法，也不会自动识别语言。含数字、带重音的字母或汉字的行会整行跳过估算，相关词数显示为 `n/a`，在 JSON 中为 `null`。`--structure-only` 不能和 `--max-syllables`、`--cmudict` 或 `--rhyme` 同用。

## 分享报告与自动检查

```sh
python3 lyric_check.py examples/slow_spin.txt --markdown --redact
python3 lyric_check.py --strict --json --redact - < examples/sample_lyrics.txt
```

**分享报告时，先用 `--redact` 生成脱敏版本。** 普通报告可能含有段落名、超长歌词原文和韵脚词。脱敏会将段落名换成编号，并省去歌词和韵脚词。行号、段落类型、统计、改动位置和押韵分组依然可见，分享前请复核。命令行历史记录和原稿不在脱敏范围内。

自动化时用 `rules_version` 确认规则版本，用 `findings` 中的 `rule_id` 定位问题。例如 `chorus.missing` 表示缺少含歌词的副歌，`english.limit` 表示超出音节上限。

| 退出码 | 含义 |
| --- | --- |
| 0 | 已生成报告。启用 `--strict` 时表示检查通过。 |
| 1 | 严格模式发现警告或超出音节上限的行。 |
| 2 | 参数无效、输入无法读取或词典有误。 |

在已激活的虚拟环境中执行 `python3 -m pip install .` 可安装 `lyric-check` 命令。用 `python3 tests/test_examples.py` 可以在本地复核[测试用例](tests/fixtures.json)。

[Python 接口和自动化示例](docs/integrations.md) · [报告 JSON Schema](docs/report.schema.json) · [创作检查清单](checklists/pre-generation-checklist.md) · [AI 音乐提示词模板](https://github.com/ai-song-generator/ai-music-prompt-templates) · [更新日志](CHANGELOG.md) · [MIT 许可证](LICENSE)
