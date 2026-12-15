# Arc City Film · 一条弧线看一座城

[![广州《一穗，万家饭》六帧画面，依次为虾饺、荔湾湖、广东醒狮、广州塔、广绣和木棉花碗，点击观看有声样片](docs/guangzhou.jpg)][gz-film]

**输入城市名，让 AI Agent 用一道弧线串起 20 秒的地方风物。**

在广州，珠江的水光接到一盏早茶，茶盏的边沿又接到蒸笼里热腾腾的虾饺。镜头不停地换，目光始终落在同一道弧线上。

[一句话交给 Agent](#一句话交给-agent) · [看广州和天津样片](#样片观赏) · [下载 Skill][skill-zip] · [打开广州完整工程](examples/guangzhou/)

## 它能做什么

Arc City Film 是一套给 AI Agent 用的[短片制作指南和分镜工具](skills/arc-city-film/SKILL.md)。你可以只要一份分镜，也可以让具备图像、音频和剪辑工具的 Agent 继续做成片。

- **挑选本地题材。** 从标志性建筑、美食、文化、景观中均衡取材。默认每类 9 镜，再留 2 镜收尾，共 38 镜。
- **让镜头接得上。** 用桥拱、笼沿、绣绷等真实轮廓衔接画面，逐镜写出构图、光影变化和题字，统一剪辑节奏。
- **设计有来由的片尾。** 从地方故事里找一个动作回应开头。广州的最后一粒米落进木棉花碗，把[五羊赠穗的传说](examples/guangzhou/sources.md)带回家常的一餐。
- **导出剪辑文件。** 导出含画面与动态提示词的分镜表、精确到帧的时间线和 SRT 题字字幕。

## 如何使用

### 一句话交给 Agent

把下面这一句复制给能访问 GitHub 的 Agent，**只需把「泉州」换成你的城市**，无需先安装 Skill。

```text
请读取 https://github.com/ZeroBean/arc-city-film 中的 skills/arc-city-film/SKILL.md，为泉州制作一条 20 秒、16:9 的文旅短片，交付分镜和带配乐的 MP4。
```

只想先看创意？把最后半句改成「先给我逐镜分镜表和两个片尾方案」。有必拍的地标、想避开的题材或喜欢的参考片，也可以一起发给它。

- **Agent 不能联网**　[下载 Skill 压缩包][skill-zip]，解压后把整个 `arc-city-film` 文件夹交给它，让它先读里面的 `SKILL.md`。
- **只能用文字聊天**　复制[通用提示词第 01 段](skills/arc-city-film/references/prompts.md)，填入城市名，让模型直接在对话里写分镜。

### 安装 Skill，反复使用

[下载并解压 Skill][skill-zip]，或从仓库复制整个 [arc-city-film 文件夹](skills/arc-city-film/)。根据你的工具选一个位置，放好后新开会话，复制最后一列的示例。

| 工具 | 项目根目录下的安装位置 | 调用示例 |
| --- | --- | --- |
| [Codex](https://developers.openai.com/codex/skills/) | `.agents/skills/arc-city-film/` | `$arc-city-film 为泉州做一条 20 秒文旅片` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `.claude/skills/arc-city-film/` | `/arc-city-film 为泉州做一条 20 秒文旅片` |

确认安装目录下能直接看到 `SKILL.md`、`references/`、`assets/` 和 `scripts/`。跨项目使用时，Codex 用户可将整个文件夹放进 `~/.agents/skills/`，Claude Code 用户放进 `~/.claude/skills/`。

## 样片观赏

下方是无声预览。**点击画面观看有声版**，也可以打开逐镜图，看看每次切镜时弧线落在哪里。

| 广州 ·《一穗，万家饭》 | 天津 ·《九河下梢天津卫》 |
| :---: | :---: |
| [![广州样片，从珠江晨光到木棉花碗](docs/guangzhou.webp)][gz-film] | [![天津样片，从东疆潮汐到扇面落墨](docs/tianjin.webp)][tj-film] |
| 从一盏早茶到一碗饭，读懂广州的「穗」。 | 海水、河水、墨水，汇成「津」的三点水。 |
| [▶ 有声版 · 20 秒][gz-film] · [逐镜图](examples/guangzhou/frames.jpg) · [分镜表](examples/guangzhou/plan.csv) | [▶ 有声版 · 20.08 秒][tj-film] · [逐镜图](skills/arc-city-film/references/tianjin-v7.jpg) · [分镜表](skills/arc-city-film/references/tianjin-v7.csv) |

**广州高清下载**　[1080p MP4][gz-hd] · [4K MP4][gz-4k]　｜　**仓库内的样片**　[广州](examples/guangzhou/preview.mp4) · [天津](skills/arc-city-film/references/tianjin-v7.mp4)

广州展示新版双行题字和四类选材，天津保留最初的构图与节奏。两部样片均含 AI 生成和数字合成画面，部分建筑与民俗细节经过艺术处理。广州 4K 版含放大素材。

## 自己动手制作

### 运行分镜脚本

只需 Python 3.9 及以上版本，无需安装第三方库。用广州的现成分镜试跑一次。

```sh
git clone https://github.com/ZeroBean/arc-city-film.git
cd arc-city-film
python3 skills/arc-city-film/scripts/board.py build examples/guangzhou/plan.csv build/guangzhou --seconds 20 --fps 25 --check-balance
```

打开 `build/guangzhou/` 查看 `分镜.csv`、`时间线.json` 和 `题字.srt`。时间线从第 0 帧开始，含入帧、不含出帧。字幕只含逐镜主标题，常驻城市名由合成程序另加。

<details>
<summary>换一座城市，生成自己的分镜表</summary>

在仓库根目录运行下面的命令。单独安装 Skill 时，从技能文件夹运行，把脚本路径改成 `scripts/board.py`。

```sh
python3 skills/arc-city-film/scripts/board.py template 泉州 build/quanzhou.csv --shots 38
```

让 Agent 参照[广州分镜](examples/guangzhou/plan.csv)填写空表，核实每个题材的地方出处，再编译。

```sh
python3 skills/arc-city-film/scripts/board.py build build/quanzhou.csv build/quanzhou --seconds 20 --fps 25 --check-balance
```

`--shots` 可改镜数，最少 5 镜。`--check-balance` 检查逐镜类别、四类是否齐全、镜数差是否在一镜以内，以及片尾是否集中在末段且最多两镜。旧表或有意偏重某一类时可省略该选项。

</details>

### 复现广州片

[广州完整工程](examples/guangzhou/) 包含[无字底图与提示词](examples/guangzhou/plates/)、[裁切参数](examples/guangzhou/crops.csv)、[配乐与合成源码](examples/guangzhou/src/)。底图已备好，复现时无需图像生成服务或 API 密钥。

在支持 Metal 的 Mac 上准备 Xcode Command Line Tools、系统宋体、Python 3.11、FFmpeg 和 ffprobe。FFmpeg 需支持 libx264 和 AAC。在仓库根目录执行以下命令。

```sh
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r examples/guangzhou/requirements.txt
zsh examples/guangzhou/render.sh
```

成片保存在 `examples/guangzhou/build/Guangzhou.mp4`。运行 `zsh examples/guangzhou/render.sh 3840` 可导出 4K。渲染器会检查 500 帧、37 个切点和音轨。

**换城市时**，分镜工具可以直接复用。广州渲染器的光影、配乐和片尾按这 38 镜编排，需要为新城市准备素材并调整合成。可从[替换一镜](examples/guangzhou/README.md#试着换掉一镜)开始，配合[透明构图辅助线](skills/arc-city-film/assets/arc-guide.svg)检查画面。

## 许可与署名

代码和 Skill 入口指令采用 [MIT](LICENSE)。项目有权许可的原创素材、提示词、分镜、音乐和样片采用 [CC BY 4.0](CONTENT-LICENSE.md)，允许署名商用。改编时请注明修改，保留第三方来源与许可。

> 署名示例　[Arc City Film](https://github.com/ZeroBean/arc-city-film) · ZeroBean · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · 已改编

[skill-zip]: https://github.com/ZeroBean/arc-city-film/releases/latest/download/arc-city-film.zip
[gz-film]: https://cdn.jsdelivr.net/gh/ZeroBean/arc-city-film@v1.1.0/examples/guangzhou/preview.mp4
[tj-film]: https://cdn.jsdelivr.net/gh/ZeroBean/arc-city-film@v1.1.0/skills/arc-city-film/references/tianjin-v7.mp4
[gz-hd]: https://github.com/ZeroBean/arc-city-film/releases/latest/download/Guangzhou.mp4
[gz-4k]: https://github.com/ZeroBean/arc-city-film/releases/latest/download/Guangzhou-4K.mp4
