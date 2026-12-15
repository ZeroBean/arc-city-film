# Arc City Film · 一条弧线看一座城

珠江的水光接到一盏茶，茶盏的弧线再接到一笼虾饺。每一镜换一个广州人熟悉的细节，最后一粒米落进木棉花碗。

[广州样片《一穗，万家饭》](examples/guangzhou/preview.mp4) · [逐镜画面](examples/guangzhou/frames.jpg) · [天津版](skills/arc-city-film/references/tianjin-v7.mp4) · [下载 Skill、1080p 与 4K 成片](https://github.com/ZeroBean/arc-city-film/releases/latest)

[![广州片六镜，虾饺、荔湾湖、醒狮、广州塔、广绣与木棉花碗](docs/guangzhou.jpg)](examples/guangzhou/preview.mp4)

[Skill](skills/arc-city-film/SKILL.md) 用来为新城市选材、写分镜和安排剪辑。[广州工程](examples/guangzhou/) 提供可直接渲染的底图、提示词、配乐源码和合成程序。

## 如何使用

| 你想做什么 | 从这里开始 |
| --- | --- |
| 用 Codex 或 Claude Code 做自己的城市 | [安装 Skill](#安装-skill) |
| 让另一个 Agent 接手，或只使用聊天工具 | [复制任务给其他 Agent](#复制任务给其他-agent) |
| 不装 Skill，先看分镜、时间线和字幕 | [运行分镜脚本](#运行分镜脚本) |
| 在本地重做广州片或换掉一镜 | [复现广州片](#复现广州片) · [改镜头指南](examples/guangzhou/README.md) |

### 安装 Skill

从 [Releases](https://github.com/ZeroBean/arc-city-film/releases/latest) 下载 `arc-city-film.zip` 并解压，或从本仓库复制整个 [skills/arc-city-film](skills/arc-city-film/) 文件夹。选择一种方式安装，保留 `references`、`assets` 和 `scripts` 子目录。

| 工具 | 在你的项目根目录放置 | 在新会话中调用 |
| --- | --- | --- |
| [Codex](https://developers.openai.com/codex/skills/) | `.agents/skills/arc-city-film/SKILL.md` | `$arc-city-film` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `.claude/skills/arc-city-film/SKILL.md` | `/arc-city-film` |

想在多个项目中复用，可把同一文件夹放到个人目录 `~/.agents/skills/`（Codex）或 `~/.claude/skills/`（Claude Code）。检查文件夹内第一层就有 `SKILL.md`。使用 Claude Code 时把下例的调用名换成 `/arc-city-film`。

> $arc-city-film 给泉州制作一条 20 秒、16:9 的文旅短片。必拍洛阳桥和蟳埔簪花围。请核实地方出处，均衡选取建筑、美食、文化、景观，沿用广州样片的弧线与双行题字。先给我逐镜表，片尾用一个动作回应开头。

### 复制任务给其他 Agent

能读取文件的 Agent 可以直接打开仓库。把下段一起交给它，把「泉州」换成目标城市即可。

```text
请使用 https://github.com/ZeroBean/arc-city-film 为泉州做一条 20 秒、25 fps、16:9 的城市短片。
在仓库内读取 skills/arc-city-film/SKILL.md，以及该文件夹下的 references/prompts.md
和 assets/arc-guide.svg。参考 examples/guangzhou/frames.jpg 的构图和 plan.csv 的字段。
脚本路径是 skills/arc-city-film/scripts/board.py。如果只有独立 Skill 文件夹，
从其中的 SKILL.md 开始，用 scripts/board.py，按模板字段填写，跳过广州示例。
请核实当地资料，用脚本的 template 生成 38 镜空表，由你填写四类各 9 镜和 2 镜片尾。
保留一道主弧。食物只露后沿与几件可辨的成品，中文短题下排该城市的英文名或拼音。
用脚本的 build 子命令编译，追加 --seconds 20 --fps 25 --check-balance 并核对 500 帧。
交付填好的策划表、分镜.csv、时间线.json、题字.srt、选材出处和片尾构思。
具备图像、声音和剪辑工具时继续制作并检查 MP4，说明生成和实拍的部分。
缺少工具时列出已完成的文件及后续制作需要的素材。
```

Agent 无法访问 GitHub 时，直接上传解压后的 Skill 文件夹。只能发文字时，复制[通用提示词第 01 段](skills/arc-city-film/references/prompts.md)，要求把分镜表写在对话里。没有命令行也能做选材和策划。

### 运行分镜脚本

需要 Python 3.9+，仅用标准库。先用完整广州案例跑通一次。

```sh
git clone https://github.com/ZeroBean/arc-city-film.git
cd arc-city-film
python3 skills/arc-city-film/scripts/board.py build examples/guangzhou/plan.csv build/guangzhou --seconds 20 --fps 25 --check-balance
```

在 `build/guangzhou/` 查看 `分镜.csv`（逐镜画面与动态提示词）、`时间线.json`（类别统计和从 0 起算的帧区间，含入帧、不含出帧）以及 `题字.srt`（主标题和时码）。常驻城市名、字号、位置和渐显由合成程序处理。

为新城市生成空表，再让 Agent 参照[广州分镜](examples/guangzhou/plan.csv)填入本地内容。以下命令均在仓库根目录执行。单独安装 Skill 的用户在技能文件夹内将脚本路径改成 `scripts/board.py` 即可。

```sh
python3 skills/arc-city-film/scripts/board.py template 泉州 build/quanzhou.csv --shots 38
# 填好 build/quanzhou.csv 后执行下一条命令
python3 skills/arc-city-film/scripts/board.py build build/quanzhou.csv build/quanzhou --seconds 20 --fps 25 --check-balance
```

- 每镜只计一类。默认 36 镜在建筑、美食、文化、景观中各取 9 镜，最后 2 镜专门收尾。广州版本中四类各占 98 或 99 帧。[题材和出处](examples/guangzhou/sources.md)列出选择依据。
- `--shots` 可改总镜数，最少 5 镜。`--check-balance` 检查类别齐全、四类镜数相差至多一镜、片尾集中在最后且至多两镜。旧表或主题偏重某一类时可省略检查。地方代表性仍需结合画面和资料判断。
- [构图辅助线](skills/arc-city-film/assets/arc-guide.svg)标出弧顶和两行文字的位置。食物保留一道笼沿或碗沿，切掉前沿和桌面，里面仍能认出几只点心。用手机尺寸复看，最后隐藏辅助线。

### 复现广州片

在支持 Metal 的 Mac 上准备 Xcode Command Line Tools、系统宋体、Python 3.11、FFmpeg 和 ffprobe，FFmpeg 需支持 libx264 和 AAC。在仓库根目录执行以下命令，全部底图随仓库提供，无需生成服务或 API 密钥。

```sh
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r examples/guangzhou/requirements.txt
zsh examples/guangzhou/render.sh
```

成片在 `examples/guangzhou/build/Guangzhou.mp4`。运行 `zsh examples/guangzhou/render.sh 3840` 导出 4K，部分底图经过放大。合成后自动解码检查 500 帧、37 个切点和音轨。片中 15.92 秒切入木棉花碗，片尾取意于[五羊赠穗的传说](examples/guangzhou/sources.md)。

换城市需要新素材和相应的合成、配乐安排。分镜脚本负责策划文件，广州渲染器为这 38 镜专门编排。详见[工程指南](examples/guangzhou/README.md)、[无字底图与原始提示词](examples/guangzhou/plates/)、[裁切与效果表](examples/guangzhou/crops.csv)、[合成源码和配乐](examples/guangzhou/src/)。

## 许可与署名

代码与 Skill 入口指令采用 [MIT](LICENSE)。本项目有权许可的原创提示词、分镜、美术素材、音乐与样片采用 [CC BY 4.0](CONTENT-LICENSE.md)，可署名商用。两部样片包含 AI 生成与数字合成画面，建筑、民俗和景观细节经过艺术处理。改编时请说明修改内容，保留各项第三方来源和许可。

推荐署名为「Arc City Film · ZeroBean · [项目链接](https://github.com/ZeroBean/arc-city-film) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)」。
