# Arc City Film · 一条弧线看一座城

把珠江的水面接到一盏茶，再接到一笼虾饺。镜头换了，观众的眼睛还落在同一条弧线上。

[广州样片《一穗，万家饭》](examples/guangzhou/preview.mp4) · [天津样片《九河下梢天津卫》](skills/arc-city-film/references/tianjin-v7.mp4) · [逐镜画面](examples/guangzhou/frames.jpg) · [下载 Skill 与高清样片](https://github.com/ZeroBean/arc-city-film/releases/latest)

[![广州片六个镜头，从虾饺、广彩、醒狮到满洲窗、广州塔和一碗饭](docs/guangzhou.jpg)](examples/guangzhou/preview.mp4)

仓库有两部分。**[arc-city-film Skill](skills/arc-city-film/SKILL.md)** 用于新城市的选材、构图、提示词和剪辑规划。**[广州工程](examples/guangzhou/)** 提供从底图、配乐到导出影片的完整例子。天津版随 Skill 提供样片、逐镜参考和节奏表。

## 用自己的城市试一次

从 [Releases](https://github.com/ZeroBean/arc-city-film/releases/latest) 下载 `arc-city-film.zip`，把解压后的 `arc-city-film` 目录放入 Codex 的技能目录，默认是 `~/.codex/skills/`。新开会话后可以这样说。

> $arc-city-film 为泉州做一条 20 秒的横版文旅片。必拍蟳埔簪花围和洛阳桥，先给我分镜。片尾请用一个动作回应开头。

也可以直接复制[中文提示词](skills/arc-city-film/references/prompts.md)。制作新城市时，保留弧线与节奏，重新选择本地物件、声音和结尾。新底图需要自己拍摄、准备素材或使用图像生成工具。

## 在任意平台生成分镜

在仓库根目录运行。分镜脚本只用 Python 3.9 及以上版本的标准库。

```sh
git clone https://github.com/ZeroBean/arc-city-film.git
cd arc-city-film
python3 skills/arc-city-film/scripts/board.py build examples/guangzhou/plan.csv build/board --seconds 20 --fps 25
```

输出包含逐镜画面和动态提示词、JSON 时间线及 SRT 题字。帧号从 0 开始，包含入帧，出帧属于下一镜。要另做一座城市，先生成空表，再参照[广州分镜](examples/guangzhou/plan.csv)填写。

```sh
python3 skills/arc-city-film/scripts/board.py template 泉州 build/quanzhou.csv
# 填好 build/quanzhou.csv 后继续
python3 skills/arc-city-film/scripts/board.py build build/quanzhou.csv build/quanzhou --seconds 20
```

## 在 macOS 复现广州片

渲染器使用 Metal、CoreText 和系统宋体。请准备支持 Metal 的 Mac、Xcode Command Line Tools、Python 3.11、FFmpeg 和 ffprobe，FFmpeg 需要支持 libx264 和 AAC。已提供所有入片底图，复现时无需生成服务或 API 密钥。

```sh
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r examples/guangzhou/requirements.txt
zsh examples/guangzhou/render.sh
```

得到 `examples/guangzhou/build/Guangzhou.mp4`。首次运行会合成音乐和拟音，导出后自动核对帧数、音轨与切点。追加参数 `3840` 可输出 4K 版，画面含放大素材。渲染和质检过程只写入工程的 `build/` 目录。

广州版是 16:9、25 fps、20 秒，共 38 镜。15.92 秒切到木棉花碗，一粒米落进热饭，碗身浮现青花色的“广州”。这段设计取意于[五羊赠穗的传说](examples/guangzhou/sources.md)。两部样片均有 AI 生成和数字合成画面，建筑和民俗细节经过艺术处理。

## 从哪里开始改

| 要改变的内容 | 对应文件 |
| --- | --- |
| 城市、题字、分镜和时长 | [广州分镜](examples/guangzhou/plan.csv)与[时间线生成器](skills/arc-city-film/scripts/board.py) |
| 照片与生图提示词 | [20 组 PNG 和同名 TXT](examples/guangzhou/plates/) |
| 每镜的裁切与弧顶位置 | [裁切参数](examples/guangzhou/crops.csv)与[透明构图辅助线](skills/arc-city-film/assets/arc-guide.svg) |
| 运镜、局部光效、落米与题字 | [Metal 着色器](examples/guangzhou/src/scene.metal)与[合成程序](examples/guangzhou/src/film.mm) |
| 音乐、狮鼓、茶水与落米声 | [基础配乐](examples/guangzhou/src/score.py)与[广州版混音](examples/guangzhou/src/sound.py) |

分镜工具可改变镜数和总时长。示例渲染器的材质光效、书法和声音按广州版的镜号与时间编排。迁移到另一座城市时，需要对照新素材调整这些位置和时间。[工程说明](examples/guangzhou/README.md)给出了裁切方法和检查步骤。

## 许可与署名

代码与 Skill 入口指令采用 [MIT](LICENSE)。本项目有权许可的原创提示词、分镜、美术素材、音乐与样片采用 [CC BY 4.0](CONTENT-LICENSE.md)，可署名商用。改编时请说明修改内容，保留各项第三方来源和许可。

推荐署名为「Arc City Film · ZeroBean · [项目链接](https://github.com/ZeroBean/arc-city-film) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)」。
