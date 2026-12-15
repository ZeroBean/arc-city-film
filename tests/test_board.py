"""End-to-end tests for the portable storyboard CLI, using only the standard library."""
import csv
import json
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path


SKILL = Path(__file__).resolve().parents[1] / "skills" / "arc-city-film"
BOARD = SKILL / "scripts" / "board.py"
REFERENCE = SKILL / "references" / "guangzhou.csv"
PROJECT_PLAN = SKILL.parents[1] / "examples" / "guangzhou" / "plan.csv"
CATEGORIES = ("建筑", "美食", "文化", "景观")


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


class BoardTest(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.folder = Path(work.name)
        self.plan = self.folder / "策划.csv"
        self.output = self.folder / "分镜"

    def board(self, *args, ok=True):
        result = subprocess.run(
            [sys.executable, "-B", BOARD, *args], cwd=self.folder,
            capture_output=True, encoding="utf-8",
        )
        self.assertEqual(result.returncode == 0, ok, result.stdout + result.stderr)
        return result

    def save_plan(self, rows):
        with self.plan.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)

    def test_guangzhou_reference_matches_project_and_finished_film(self):
        self.assertEqual(read_csv(REFERENCE), read_csv(PROJECT_PLAN))
        self.board("build", REFERENCE, self.output, "--check-balance")
        data = json.loads((self.output / "时间线.json").read_text(encoding="utf-8"))
        self.assertEqual((data["city"], data["fps"], data["frames"]), ("广州", 25, 500))
        self.assertEqual(data["category_counts"], {**dict.fromkeys(CATEGORIES, 9), "片尾": 2})
        self.assertEqual([s["入帧"] for s in data["shots"]], [
            0, 32, 58, 84, 95, 101, 107, 120, 134, 147, 161, 176, 189, 203, 218,
            226, 236, 244, 255, 267, 275, 285, 293, 301, 312, 319, 325, 333, 341,
            348, 356, 362, 369, 375, 382, 388, 393, 398,
        ])
        self.assertEqual(data["shots"][-1]["出帧不含"], 500)
        self.assertEqual(data["shots"][-1]["题字入帧"], 419)
        subs = (self.output / "题字.srt").read_text(encoding="utf-8").strip().split("\n\n")
        self.assertEqual([entry.splitlines()[2] for entry in subs],
                         [r["题字"] for r in read_csv(REFERENCE)])
        self.assertIn("城市英文名或拼音", data["shots"][-2]["动态提示词"])
        self.assertNotIn("城市英文名或拼音", data["shots"][-1]["动态提示词"])
        self.assertIn("102 px", data["shots"][-1]["动态提示词"])
        self.assertEqual(subs[-1], "38\n00:00:16,760 --> 00:00:20,000\n一穗，万家饭")

    def test_default_template_reuses_only_cuts_and_categories(self):
        self.board("template", "目标城市", self.plan)
        rows = read_csv(self.plan)
        self.assertEqual(len(rows), 38)
        self.assertEqual([(r["参考帧数"], r["类别"]) for r in rows],
                         [(r["参考帧数"], r["类别"]) for r in read_csv(REFERENCE)])
        self.assertEqual([r["类别"] for r in rows[-2:]], ["片尾", "片尾"])
        for row in rows:
            self.assertEqual(row["城市"], "目标城市")
            for key in ("题字", "主体细节", "弧线载体", "上方背景", "镜内变化", "字色", "核验与合成"):
                self.assertEqual(row[key], "")
        self.assertEqual(len({r["镜头任务"] for r in rows}), 38)
        frames = Counter()
        for r in rows[:-2]:
            frames[r["类别"]] += int(r["参考帧数"])
        self.assertEqual(frames, {"建筑": 99, "美食": 98, "文化": 98, "景观": 98})

    def test_custom_templates(self):
        for shots in (5, 6, 7, 14, 43):
            with self.subTest(shots=shots):
                plan = self.folder / f"{shots}.csv"
                self.board("template", "广州", plan, "--shots", str(shots))
                rows = read_csv(plan)
                self.assertEqual(len(rows), shots)
                counts = Counter(r["类别"] for r in rows)
                self.assertEqual(counts["片尾"], 1 if shots == 5 else 2)
                sizes = [counts[k] for k in CATEGORIES]
                self.assertLessEqual(max(sizes) - min(sizes), 1)
                self.assertGreater(min(sizes), 0)
                lengths = [int(r["参考帧数"]) for r in rows]
                self.assertEqual(sum(lengths), 500)
                self.assertEqual(lengths[-1], 102)
                self.assertGreater(min(lengths), 0)
                frames = Counter()
                for r in rows:
                    if r["类别"] != "片尾":
                        frames[r["类别"]] += int(r["参考帧数"])
                self.assertLessEqual(max(frames.values()) - min(frames.values()), 1)
        result = self.board("template", "广州", self.plan, "--shots", "4", ok=False)
        self.assertIn("至少需要 5 镜", result.stderr)
        self.assertFalse(self.plan.exists())

    def test_build_exports_categories_and_food_framing(self):
        self.board("template", "广州", self.plan)
        rows = read_csv(self.plan)
        for r in rows:
            for name in ("主体细节", "弧线载体", "上方背景", "镜内变化"):
                r[name] = r["类别"] + name
        rows[0]["题字"] = "珠江"
        embroidery = next(r for r in rows if r["类别"] == "文化")
        embroidery["弧线载体"] = "广绣的绣绷"
        self.save_plan(rows)
        result = self.board("build", self.plan, self.output, "--seconds", "20", "--check-balance")
        self.assertIn("美食 9 镜", result.stdout)
        data = json.loads((self.output / "时间线.json").read_text(encoding="utf-8"))
        self.assertEqual(data["category_counts"], {**dict.fromkeys(CATEGORIES, 9), "片尾": 2})
        self.assertEqual(data["frames"], 500)
        output = read_csv(self.output / "分镜.csv")
        self.assertEqual([r["类别"] for r in output], [r["类别"] for r in rows])
        self.assertEqual([r["类别"] for r in data["shots"]], [r["类别"] for r in rows])
        cursor = 0
        for shot in data["shots"]:
            self.assertEqual(shot["入帧"], cursor)
            cursor += shot["帧数"]
            self.assertEqual(shot["出帧不含"], cursor)
            photo = shot["无字底图提示词"]
            if shot["镜号"] == len(rows):
                self.assertNotIn("两行", photo)
                self.assertNotIn("题句", shot["动态提示词"])
                continue
            for text in ("距顶约41%", "画高16.5%和24%", "真实环境浅景深", "侧逆光"):
                self.assertIn(text, photo)
            for text in ("(50%, 16.5%)", "92 px 宋体", "(50%, 24%)", "40 px 细无衬线",
                         "城市英文名或拼音固定贯穿正文"):
                self.assertIn(text, shot["动态提示词"])
            if shot["类别"] == "美食":
                for text in ("近中景略俯拍", "连续后沿", "15%–23%", "餐具纹理", "半碗", "唯一自然弧线",
                             "不露桌面", "2–4 个完整成品", "62%–68%", "细薄自然的热汽"):
                    self.assertIn(text, photo)
                self.assertNotIn("紧密裁切", photo)
                self.assertNotIn("出画", photo)
            elif "绣绷" in shot["弧线载体"]:
                self.assertIn("两端降到约75%", photo)
            else:
                self.assertIn("两端降到约65%", photo)
                self.assertNotIn("点心拍", photo)
        self.assertEqual(cursor, 500)
        subs = (self.output / "题字.srt").read_text(encoding="utf-8")
        self.assertEqual(subs, "1\n00:00:00,000 --> 00:00:01,280\n珠江\n\n")

    def test_guide_matches_arc_and_text_centres(self):
        svg = ET.parse(SKILL / "assets" / "arc-guide.svg")
        arc = svg.find(".//*[@id='arc']").get("d")
        x0, y0, cx, cy, x1, y1 = map(float, arc.replace("M", "").replace("Q", "").split())
        self.assertEqual((x0, cx, x1), (0, 960, 1920))
        self.assertEqual(y0, y1)
        self.assertAlmostEqual(y0 / 1080, 0.65)
        self.assertAlmostEqual((y0 + 2 * cy + y1) / (4 * 1080), 0.41)
        for key, height in (("title", 0.165), ("city", 0.24)):
            box = svg.find(f".//*[@id='{key}']")
            self.assertEqual(float(box.get("x")) + float(box.get("width")) / 2, 960)
            self.assertAlmostEqual(float(box.get("y")) + float(box.get("height")) / 2, 1080 * height)

    def test_legacy_plan_preserves_timing_with_current_composition(self):
        rows = read_csv(REFERENCE)
        for row in rows:
            del row["类别"]
        rows[0]["参考帧数"] = "57"  # One extra second in a user's custom plan.
        self.save_plan(rows)
        result = self.board("build", self.plan, self.output)
        self.assertIn("缺少类别", result.stderr)
        data = json.loads((self.output / "时间线.json").read_text(encoding="utf-8"))
        self.assertEqual(data["category_counts"]["未分类"], 38)
        self.assertEqual(data["frames"], 525)
        for source, shot in zip(rows, data["shots"]):
            self.assertEqual(shot["帧数"], int(source["参考帧数"]))
            self.assertEqual(shot["题字"], source["题字"])
            self.assertEqual(shot["类别"], "")
            self.assertIn("距顶约41%", shot["无字底图提示词"])
            self.assertIn("画高16.5%和24%", shot["无字底图提示词"])
            self.assertIn("城市英文名", shot["动态提示词"])
        subs = (self.output / "题字.srt").read_text(encoding="utf-8")
        self.assertIn("00:00:17,760 --> 00:00:21,000\n一穗，万家饭", subs)
        result = self.board("build", self.plan, self.output, "--check-balance", ok=False)
        self.assertIn("缺少类别", result.stderr)

    def test_strict_check_requires_all_four_categories(self):
        rows = read_csv(REFERENCE)[:5]
        for row, kind in zip(rows, ("建筑", "美食", "文化", "片尾", "片尾")):
            row["类别"] = kind
        self.save_plan(rows)
        result = self.board("build", self.plan, self.output, "--check-balance", ok=False)
        self.assertIn("各至少需要 1 镜", result.stderr)

    def test_strict_check_and_advisory_mode(self):
        rows = read_csv(REFERENCE)[:7]
        for kinds, message in (
            ("建筑 建筑 建筑 文化 景观 美食 片尾", "相差超过 1 镜"),
            ("片尾 建筑 文化 美食 景观 美食 建筑", "片尾只能放在末段"),
            ("建筑 文化 美食 景观 片尾 片尾 片尾", "片尾最多 2 镜"),
        ):
            with self.subTest(kinds=kinds):
                for r, kind in zip(rows, kinds.split()):
                    r["类别"] = kind
                self.save_plan(rows)
                strict = self.board("build", self.plan, self.output, "--check-balance", ok=False)
                self.assertIn(message, strict.stderr)
                normal = self.board("build", self.plan, self.output)
                self.assertIn(message, normal.stderr)
        rows[0]["类别"] = "其它"
        self.save_plan(rows)
        result = self.board("build", self.plan, self.output, "--check-balance", ok=False)
        self.assertIn("第 1 镜的类别", result.stderr)


if __name__ == "__main__":
    unittest.main()
