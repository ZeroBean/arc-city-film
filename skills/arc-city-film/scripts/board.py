#!/usr/bin/env python3
"""Prepare an editable city brief or compile it to an edit list. Standard library only."""
import argparse
import csv
import json
import sys
from fractions import Fraction
from pathlib import Path

SAMPLE = Path(__file__).resolve().parents[1] / "references" / "guangzhou.csv"
FIELDS = "城市 镜号 类别 段落 镜头任务 参考帧数 题字 主体细节 弧线载体 上方背景 镜内变化 字色 题字延迟秒 核验与合成".split()
CATEGORIES = ("景观", "建筑", "美食", "文化")
OUTRO = "片尾"
TASKS = {
    "景观": (
        "让人一眼认出本地山水的轮廓，为片尾留下线索", "从独特地貌里找一段自然弧线",
        "拍一处有地名的水岸、山脊或林冠", "让本地时令花木点出季节",
        "从城市公园的典型视角看景", "用当地物候或水纹接住前一镜的颜色",
        "看一处有地域特征的田园或湿地", "用自然边界分开城景与天色",
        "让当地晨昏的光线呼应开场",
    ),
    "建筑": (
        "保留城市地标一眼可辨的结构和周边尺度", "找一处老街特有的门窗或屋面",
        "用历史建筑的真实轮廓承接弧线", "选有当地特色的桥、塔或廊道",
        "用有出处的装饰细部点明建筑", "让现代地标与上一镜形成材料对照",
        "从公共建筑中取一处可辨的弧面", "用地标的屋顶或前景接住天际线",
        "以暮色或灯光写清最后一处地标",
    ),
    "美食": (
        "拍当地招牌成品，保留 2–4 只完整点心或半碗带配料的食物", "以本地代表早餐交代街巷生活",
        "让当地独有的摆盘说清一道菜", "用本地时令物产的颜色承接上镜",
        "辨认一道本地老味道和它的食器", "用看得清形状的本地小吃交代口感",
        "挑一道当地常见的热菜，以热气接光", "拍能叫出本地名字的甜品",
        "让一种有地域来由的家常味呼应开场",
    ),
    "文化": (
        "挑一件当地人熟悉的器物点出代表性习俗", "让本地手艺的纹理接住前镜亮点",
        "用真实材料和工艺细节识别一门地方技艺", "选地方表演中可辨的服饰或头饰",
        "让本地乐器与一个重音相接", "选有当地渊源的民间艺术形象",
        "让一处节庆细节说清本地习俗", "用有来历的纹饰连接材质和记忆",
        "借有出处的地方故事引出片尾",
    ),
    OUTRO: ("用一件有地方来历的东西接住前景，给最后动作铺垫",
            "让开场线索在一个动作中揭晓，留出读完城名的时间"),
}
REQUIRED = "城市 镜号 参考帧数 主体细节 弧线载体 上方背景 镜内变化".split()


def load(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        names = reader.fieldnames or []
        missing = [x for x in FIELDS if x != "类别" and x not in names]
        if missing:
            raise ValueError("表头缺少 " + "、".join(missing))
        result = []
        for i, row in enumerate(reader, 1):
            if None in row:
                raise ValueError(f"第 {i} 镜列数过多，检查英文逗号及引号")
            result.append({k: (row.get(k) or "").strip() for k in FIELDS})
    if not result:
        raise ValueError("分镜表为空")
    return result


def write_csv(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(data[0]))
        writer.writeheader()
        writer.writerows(data)


def template_slots(shots):
    """Pair each cut with a category, reserving the final reveal and its lead-in."""
    if shots < 5:
        raise ValueError("至少需要 5 镜，四类各一镜并留一镜片尾")
    sample = load(SAMPLE)
    reference = [int(row["参考帧数"]) for row in sample]
    if shots == len(sample):
        # Reuse Guangzhou's cuts and category order, keeping all local subjects out of the template.
        return zip(reference, (row["类别"] for row in sample))

    outro = min(2, shots - len(CATEGORIES))
    body = reference[:-outro]
    size = shots - outro
    lengths = [body[i * len(body) // size] for i in range(size)]

    # In each group of four, give the longest slot to the category with
    # the least screen time so far.
    frames = dict.fromkeys(CATEGORIES, 0)
    order = list(CATEGORIES)
    kinds = [""] * size
    for start in range(0, size, 4):
        order.sort(key=frames.get)
        slots = range(start, min(start + 4, size))
        for i, kind in zip(sorted(slots, key=lengths.__getitem__, reverse=True), order):
            kinds[i] = kind
            frames[kind] += lengths[i]

    # Give each category an equal frame budget. Keep at least one frame per
    # shot and weight the rest by the sampled cuts.
    budget, extra = divmod(max(sum(body), size), len(CATEGORIES))
    for index, kind in enumerate(sorted(CATEGORIES, key=kinds.count, reverse=True)):
        slots = [i for i, name in enumerate(kinds) if name == kind]
        available = budget + (index < extra) - len(slots)
        elapsed = previous = 0
        for i in slots:
            elapsed += lengths[i]
            cut = nearest(Fraction(elapsed * available, frames[kind]))
            lengths[i] = 1 + cut - previous
            previous = cut
    return zip(lengths + reference[-outro:], kinds + [OUTRO] * outro)


def category_counts(rows, strict=False):
    counts = dict.fromkeys((*CATEGORIES, OUTRO), 0)
    issues = []
    for i, row in enumerate(rows, 1):
        kind = row["类别"]
        if not kind:
            counts["未分类"] = counts.get("未分类", 0) + 1
            continue
        if kind not in (*CATEGORIES, OUTRO):
            raise ValueError(f"第 {i} 镜的类别“{kind}”无效，请选建筑、美食、文化、景观或片尾")
        if kind != OUTRO and counts[OUTRO] and not issues:
            issues.append("片尾只能放在末段")
        counts[kind] += 1
    if counts.get("未分类"):
        issues.append("缺少类别，请给每镜标明建筑、美食、文化、景观或片尾")
    if counts[OUTRO] > 2:
        issues.append("片尾最多 2 镜")
    sizes = [counts[k] for k in CATEGORIES]
    if not counts.get("未分类") and min(sizes) == 0:
        issues.append("建筑、美食、文化、景观各至少需要 1 镜")
    if max(sizes) - min(sizes) > 1:
        issues.append("四类镜数相差超过 1 镜，请检查选材")
    report = "、".join(f"{k} {v} 镜" for k, v in counts.items())
    if issues and strict:
        raise ValueError("，".join(issues) + "（" + report + "）")
    if issues:
        print("提示 · " + "，".join(issues), file=sys.stderr)
    print(report)
    return counts


def template(city, path, shots=38):
    if not city.strip():
        raise ValueError("请输入城市名")
    if path.exists():
        raise ValueError(f"文件已存在，请另取文件名以保留原表 {path}")
    used = dict.fromkeys(CATEGORIES, 0)
    rows = []
    for i, (length, kind) in enumerate(template_slots(shots), 1):
        row = dict.fromkeys(FIELDS, "")
        if kind == OUTRO:
            stage = OUTRO
            task = TASKS[OUTRO][-1 if i == shots else 0]
        else:
            stage = "初识" if i <= 4 else "入城" if i <= shots / 2 else "回望"
            task = TASKS[kind][used[kind] % len(TASKS[kind])]
            used[kind] += 1
        row.update(城市=city.strip(), 镜号=i, 类别=kind, 参考帧数=length,
                   段落=stage, 镜头任务=task, 题字延迟秒="0")
        rows.append(row)
    category_counts(rows, strict=True)
    write_csv(path, rows)
    print(f"已为{city}生成 {len(rows)} 镜空表 {path}")


def nearest(x):
    return int(x + Fraction(1, 2))


def stamp(frame, fps):
    ms = nearest(Fraction(frame * 1000, fps))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def prompts(row, duration, *, closing=False):
    kind = row.get("类别")
    edges = "65%"
    framing = "只留一道自然弧线延伸至左右边缘，保留可辨认的局部。"
    space = "真实环境浅景深，暗底用侧逆光。画宽50%、画高16.5%和24%处留出两行干净的空间。"
    lettering = (
        "文字单独合成，深底暖白、浅底墨色。1080p 主标题中心在 (50%, 16.5%)，"
        "约 92 px 宋体，字形略收窄，字距疏朗。城市英文名或拼音固定贯穿正文，"
        "中心在 (50%, 24%)，约 40 px 细无衬线。末镜可单独设计。"
    )
    if closing:
        # The closing action replaces the main sequence's two-line title.
        space = "为收尾动作和城名留白，让主体本身承接弧线。"
        lettering = "撤去正文双行字，单独合成城名，保留读完落款的时间。"
        if row["题字"]:
            lettering += "按题字时码渐显片尾题句，1080p 可用 102 px 宋体。"
    if kind == "美食":
        edges = "62%–68%"
        framing = (
            "近中景略俯拍，以盛器的连续后沿做唯一自然弧线，保留少量餐具纹理。"
            "点心拍 2–4 个完整成品，每只约占画宽的 15%–23%，碗装食物保留能看清配料的半碗。"
            "只见后沿与弧内的食物，不露桌面、前沿和整盘，不拍铺满画面的大断面。"
            "热食可有一缕细薄自然的热汽。"
        )
    elif "绣绷" in row["弧线载体"] or "绣绷" in row["主体细节"]:
        edges = "75%"
    arc = ("弧顶在画宽正中，按落款和动作的空间调整高度。"
           if closing else f"弧顶在画宽正中、距顶约41%，两端降到约{edges}高。")
    photo = (
        f"为{row['城市']}拍一张独立的横版16:9无字摄影底图。{row['主体细节']}。"
        f"主弧取自{row['弧线载体']}。{arc}"
        f"{framing}上方为{row['上方背景']}，{space}"
        "顺着现场光线表现材质，保留真实比例与清晰轮廓，不强行拉弯。无题字、辅助线、水印、拼图。"
    )
    motion = (
        f"本镜 {round(duration, 3):g} 秒。{row['镜内变化']}。弧顶、焦点、整体曝光保持稳定。"
        f"变化限制在指定部位，保留真实质地。{lettering}"
    )
    return photo, motion


def build(path, folder, fps, seconds, check_balance=False):
    if fps <= 0 or (seconds is not None and seconds <= 0):
        raise ValueError("帧率和指定时长须为正数")
    rows = load(path)
    counts = category_counts(rows, check_balance)
    lengths, delays = [], []
    for i, row in enumerate(rows, 1):
        missing = [k for k in REQUIRED if not row[k]]
        if missing:
            raise ValueError(f"第 {i} 镜缺少 " + "、".join(missing))
        if row["城市"] != rows[0]["城市"] or int(row["镜号"]) != i:
            raise ValueError(f"第 {i} 镜的城市或连续镜号有误")
        length = int(row["参考帧数"])
        delay = Fraction(row["题字延迟秒"] or 0)
        if length <= 0 or not 0 <= delay < Fraction(length, 25):
            raise ValueError(f"第 {i} 镜的帧数或题字延迟超出范围")
        lengths.append(length)
        delays.append(delay)
    total = sum(lengths)
    target = nearest((seconds if seconds is not None else Fraction(total, 25)) * fps)
    if target < len(rows):
        raise ValueError("总帧数少于镜头数，请增加时长或减少镜头")
    cursor, start = 0, 0
    output, subs = [], []
    for i, (r, length, delay) in enumerate(zip(rows, lengths, delays), 1):
        cursor += length
        end = nearest(Fraction(cursor * target, total))
        if end <= start:
            raise ValueError(f"第 {i} 镜不足 1 帧，请调整帧数比例")
        title_in = start + nearest(delay * 25 * (end - start) / length)
        if r["题字"] and title_in >= end:
            raise ValueError(f"第 {i} 镜的题字没有有效显示帧")
        if r["题字"]:
            subs.append(f"{len(subs)+1}\n{stamp(title_in, fps)} --> {stamp(end, fps)}\n{r['题字']}\n\n")
        duration = (end - start) / fps
        photo, motion = prompts(r, duration, closing=i == len(rows) and r["类别"] == OUTRO)
        output.append({
            "镜号": i, "题字": r["题字"], "入帧": start, "出帧不含": end, "帧数": end - start,
            "起秒": round(start / fps, 6), "止秒": round(end / fps, 6),
            "时长秒": round(duration, 6), "段落": r["段落"], "镜头任务": r["镜头任务"],
            "弧线载体": r["弧线载体"], "无字底图提示词": photo, "动态提示词": motion,
            "题字入帧": title_in if r["题字"] else "", "字色": r["字色"], "核验与合成": r["核验与合成"],
            "城市": r["城市"], "帧率": fps, "类别": r["类别"],
        })
        start = end
    csv_path = folder / "分镜.csv"
    if path.resolve() == csv_path.resolve():
        raise ValueError("请把输出放到另一目录，避免覆盖输入表")
    write_csv(csv_path, output)
    data = {"city": rows[0]["城市"], "fps": fps, "frames": target, "seconds": target / fps,
            "end_exclusive": True, "category_counts": counts, "shots": output}
    (folder / "时间线.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (folder / "题字.srt").write_text("".join(subs), encoding="utf-8")
    print(f"{data['city']} · {len(rows)} 镜 · {target} 帧 · {fps} fps · {target/fps:g} 秒 → {folder}")


def main():
    parser = argparse.ArgumentParser(description="生成城市弧线片的空白策划表或逐镜制作用表。")
    cmds = parser.add_subparsers(dest="cmd", required=True)
    new = cmds.add_parser("template", help="生成空表，保留节奏与镜头任务")
    new.add_argument("city")
    new.add_argument("path", type=Path)
    new.add_argument("--shots", type=int, default=38, help="总镜数，至少 5 镜，默认 38")
    make = cmds.add_parser("build", help="编译已填写的 CSV")
    make.add_argument("path", type=Path)
    make.add_argument("folder", type=Path)
    make.add_argument("--fps", type=int, default=25)
    make.add_argument("--seconds", type=Fraction, help="覆盖总时长，按累计帧比例换算")
    make.add_argument("--check-balance", action="store_true",
                      help="要求逐镜标注类别，四类各至少 1 镜且镜数差不超过 1，片尾最多 2 镜且只在末段")
    args = parser.parse_args()
    try:
        if args.cmd == "template":
            template(args.city, args.path, args.shots)
        else:
            build(args.path, args.folder, args.fps, args.seconds, args.check_balance)
    except (OSError, ValueError, csv.Error, ZeroDivisionError) as exc:
        sys.exit(f"无法生成分镜 · {exc}")


if __name__ == "__main__":
    main()
