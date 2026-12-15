#!/usr/bin/env python3
"""Prepare an editable city brief or compile it to an edit list. Standard library only."""
import argparse
import csv
import json
import sys
from fractions import Fraction
from pathlib import Path

SAMPLE = Path(__file__).resolve().parents[1] / "references" / "tianjin-v7.csv"
FIELDS = "城市 镜号 段落 镜头任务 参考帧数 题字 主体细节 弧线载体 上方背景 镜内变化 字色 题字延迟秒 核验与合成".split()
KEEP = {"镜号", "段落", "镜头任务", "参考帧数"}
REQUIRED = "城市 镜号 参考帧数 主体细节 弧线载体 上方背景 镜内变化".split()


def load(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        names = reader.fieldnames or []
        missing = [x for x in FIELDS if x not in names]
        if missing:
            raise ValueError("表头缺少 " + "、".join(missing))
        result = []
        for i, row in enumerate(reader, 1):
            if None in row:
                raise ValueError(f"第 {i} 镜列数过多，检查英文逗号及引号")
            result.append({k: (row[k] or "").strip() for k in FIELDS})
    if not result:
        raise ValueError("分镜表为空")
    return result


def write_csv(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(data[0]))
        writer.writeheader()
        writer.writerows(data)


def template(city, path):
    if not city.strip():
        raise ValueError("请输入城市名")
    if path.exists():
        raise ValueError(f"文件已存在，请另取文件名以保留原表 {path}")
    rows = [{k: v if k in KEEP else "" for k, v in row.items()} for row in load(SAMPLE)]
    for row in rows:
        row["城市"] = city.strip()
        row["题字延迟秒"] = "0"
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


def prompts(row, duration):
    photo = (
        f"为{row['城市']}拍一张独立的横版16:9无字摄影底图。{row['主体细节']}。"
        f"主弧取自{row['弧线载体']}。弧顶在画宽正中、距顶约48.7%，两端降到约62%高。"
        f"弧线向左右两边延伸出画，按真实结构紧密裁切。上半部为{row['上方背景']}，弧顶附近留一块干净的背景。"
        "顺着现场光线表现材质，保留真实比例与清晰轮廓，不强行拉弯。无题字、辅助线、水印、拼图。"
    )
    motion = (
        f"本镜 {round(duration, 3):g} 秒。{row['镜内变化']}。弧顶、焦点、整体曝光保持稳定。"
        "变化限制在指定部位，保留真实质地。题字单独合成。"
    )
    return photo, motion


def build(path, folder, fps, seconds):
    if fps <= 0 or (seconds is not None and seconds <= 0):
        raise ValueError("帧率和指定时长须为正数")
    rows = load(path)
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
        photo, motion = prompts(r, duration)
        output.append({
            "镜号": i, "题字": r["题字"], "入帧": start, "出帧不含": end, "帧数": end - start,
            "起秒": round(start / fps, 6), "止秒": round(end / fps, 6),
            "时长秒": round(duration, 6), "段落": r["段落"], "镜头任务": r["镜头任务"],
            "弧线载体": r["弧线载体"], "无字底图提示词": photo, "动态提示词": motion,
            "题字入帧": title_in if r["题字"] else "", "字色": r["字色"], "核验与合成": r["核验与合成"],
            "城市": r["城市"], "帧率": fps,
        })
        start = end
    csv_path = folder / "分镜.csv"
    if path.resolve() == csv_path.resolve():
        raise ValueError("请把输出放到另一目录，避免覆盖输入表")
    write_csv(csv_path, output)
    data = {"city": rows[0]["城市"], "fps": fps, "frames": target, "seconds": target / fps,
            "end_exclusive": True, "shots": output}
    (folder / "时间线.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (folder / "题字.srt").write_text("".join(subs), encoding="utf-8")
    print(f"{data['city']} · {len(rows)} 镜 · {target} 帧 · {fps} fps · {target/fps:g} 秒 → {folder}")


def main():
    parser = argparse.ArgumentParser(description="生成城市弧线片的空白策划表或逐镜制作用表。")
    cmds = parser.add_subparsers(dest="cmd", required=True)
    new = cmds.add_parser("template", help="生成空表，保留节奏与镜头任务")
    new.add_argument("city")
    new.add_argument("path", type=Path)
    make = cmds.add_parser("build", help="编译已填写的 CSV")
    make.add_argument("path", type=Path)
    make.add_argument("folder", type=Path)
    make.add_argument("--fps", type=int, default=25)
    make.add_argument("--seconds", type=Fraction, help="覆盖总时长，按累计帧比例换算")
    args = parser.parse_args()
    try:
        if args.cmd == "template":
            template(args.city, args.path)
        else:
            build(args.path, args.folder, args.fps, args.seconds)
    except (OSError, ValueError, csv.Error, ZeroDivisionError) as exc:
        sys.exit(f"无法生成分镜 · {exc}")


if __name__ == "__main__":
    main()
