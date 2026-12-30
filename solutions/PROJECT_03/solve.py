"""复现 PROJECT 03。仅写入统计表和本地 outputs 目录，不会下载数据。"""
import argparse
import csv
from pathlib import Path
import sys

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "PROJECT_03"))
import water  # 使用题目提供的读取、有效性判断、基线、计数和可视化

CANDIDATES = (-24, -23, -22, -21, -20)
CHIP = "Paraguay_280900"
# 按 (行, 列) 指定。仅用于事后读图和解释，未参与门槛选择。
POINTS = {"A": (190, 244), "B": (267, 232), "C": (190, 353)}
METRICS = ["valid", "TP", "FP", "FN", "TN", "precision", "recall", "IoU", "F1"]


def predict(vv, vh, threshold):
    base = water.predict(vv, vh, -17)
    return base if threshold is None else base | (vh < threshold)


def write_csv(folder, name, header, rows):
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / name).open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def summary(n):
    precision, recall, f1, iou = water.metrics(n)
    return [n.sum(), *n, *(f"{v:.6f}" for v in [precision, recall, iou, f1])]


def load_split(rows, group):
    result = {}
    for row in rows:
        if row["split"] == group:
            key = row["image"].removesuffix("_S1Hand.tif")
            result[key] = water.load_pair(row, check_hash=True)
    if len(result) != {"train": 12, "valid": 6, "test": 6, "bolivia": 3}[group]:
        raise ValueError(f"数据清单中的 {group} 组数量不符")
    return result


def describe_training(samples):
    # 先合并训练集各幅图的有效观测，再对水体与非水体分别取分位数。
    data = np.concatenate([np.stack((vv[ok], vh[ok], y[ok]))
                           for vv, vh, y, ok in samples.values()], axis=1)
    vv, vh, y = data
    rows = []
    for label in (0, 1):
        for subset, mask in [("all", y == label), ("vv_ge_-17", (y == label) & (vv >= -17))]:
            for name, band in [("VV", vv), ("VH", vh)]:
                q = np.percentile(band[mask], [10, 25, 50, 75, 90])
                rows.append([label, subset, name, mask.sum(), *(f"{x:.4f}" for x in q)])
    return rows


def evaluate(samples, threshold):
    return {chip: water.counts(predict(vv, vh, threshold), y, ok)
            for chip, (vv, vh, y, ok) in samples.items()}


def compare_iou(stats, best, results):
    """只画各组汇总指标，原始像元图仅在本地 outputs 下生成。"""
    ink, muted = "#15354c", "#496276"
    chart = Image.new("RGB", (1130, 452), "white")
    pen = ImageDraw.Draw(chart)

    def label(x, y, value, size=21, color=ink, anchor="lm", bold=False):
        for face in (("DejaVuSans-Bold.ttf", "arialbd.ttf") if bold
                     else ("DejaVuSans.ttf", "arial.ttf")):
            try:
                font = ImageFont.truetype(face, size)
                break
            except OSError:
                continue
        else:
            try:
                font = ImageFont.load_default(size=size)
            except TypeError:
                font = ImageFont.load_default()
        pen.text((x, y), value, fill=color, font=font, anchor=anchor)

    shades = ("#176778", "#bd4d1a")
    label(30, 38, "Water IoU", 30, bold=True)
    label(250, 38, "VV < -17 dB", 23, shades[0], bold=True)
    label(551, 38, f"VV < -17 dB  or  VH < {best} dB", 23, shades[1], bold=True)
    for tick in range(5):
        x = 250 + 175*tick
        pen.line((x, 80, x, 392), fill="#cfdee3", width=1)
        label(x, 415, f"{tick/4:g}", 19, muted, "mm")
    for k, (group, title) in enumerate([("valid", "Validation"), ("test", "Test"),
                                         ("bolivia", "Bolivia")]):
        y = 130 + k * 105
        label(30, y, title, 22, bold=True)
        selected = [r[-2] for r in stats if r[0] == group and r[2] in ("", best)]
        assert len(selected) == 2
        for i, score in enumerate(selected):
            cy = y - 17 + 34*i
            end = 250 + round(700 * float(score))
            pen.rectangle((250, cy-11, end, cy+11), fill=shades[i])
            label(end+12, cy, f"{float(score):.4f}", 20, shades[i], bold=True)
    chart.save(results / "iou.png")


def neighbors(x):
    return sliding_window_view(np.pad(x, 1, mode="edge"), (3, 3))


def median3(x):
    # 逐波段按 dB 中位数滤波，边缘复制。该例两个通道均为有限值。
    if not np.isfinite(x).all():
        raise ValueError("选做的示例图包含无效波段读数，须先定义滤波策略")
    return np.median(neighbors(x), axis=(-2, -1))


def make_case(sample, threshold, results, outputs):
    vv, vh, y, ok = sample
    base = predict(vv, vh, None)
    dual = predict(vv, vh, threshold)
    mv, mh = median3(vv), median3(vh)
    filtered = predict(mv, mh, threshold)

    # 标注只用于计分和读图。thin 是少量邻域水像元的代理，不能据此确定水道宽度。
    win = np.zeros_like(ok)
    win[130:300, 10:500] = True
    nw = neighbors(y == 1).sum(axis=(-2, -1))
    thin = win & ok & (y == 1) & (nw <= 3)
    table = []
    for name, pred in [("VV", base), ("OR", dual), ("Median_OR", filtered)]:
        table.append([name, *summary(water.counts(pred, y, ok & win)),
                      thin.sum(), pred[thin].sum()])
    write_csv(results, "filter.csv", ["method", *METRICS, "thin_water", "thin_TP"], table)
    values = []
    for key, (r, c) in POINTS.items():
        box = np.s_[r-5:r+6, c-5:c+6]
        assert ok[box].all()
        values.append([key, CHIP, r, c, *(f"{x[r, c]:.3f}" for x in (vv, vh, mv, mh)),
                       *(int(x[r, c]) for x in (y, base, dual, filtered, nw)),
                       int((y[box] == 1).sum()), dual[box].sum()])
    write_csv(results, "points.csv", ["point", "chip", "row", "column", "VV", "VH",
              "median_VV", "median_VH", "label", "VV_pred", "OR_pred", "filtered_pred",
              "water_3x3", "water_11x11", "OR_water_11x11"], values)

    # 按相同位置裁剪，1 个像素单元放大 2 倍。Pillow 坐标是 (列, 行)。
    a, b, f = [water.panel(vv, vh, y, ok, p) for p in (base, dual, filtered)]
    tiles = [(a, 0, "VV"), (a, 1, "VH"), (a, 2, "Reference"), (f, 4, "Median + OR errors"),
             (a, 3, "VV prediction"), (b, 3, "OR prediction"),
             (a, 4, "VV errors"), (b, 4, "OR errors")]
    canvas = Image.new("RGB", (1700, 816), "#f3f6fa")
    draw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.load_default(size=21)
    except TypeError:  # Pillow 10.0
        font = ImageFont.load_default()
    for i, (panel, col, label) in enumerate(tiles):
        x, z = 12 + (i % 4) * 422, 42 + (i // 4) * 406
        draw.text((x, z-30), label, fill="#183647", font=font)
        left = col * 512 + 170
        crop = panel.crop((left, 130, left + 205, 308))
        canvas.paste(crop.resize((410, 356), Image.Resampling.NEAREST), (x, z))
        for key, (r, c) in POINTS.items():
            xp, yp = x + (c-170)*2 + 1, z + (r-130)*2 + 1
            for radius, color in [(11, "black"), (10, "#fff158")]:
                draw.ellipse((xp-radius, yp-radius, xp+radius, yp+radius), outline=color, width=2)
            draw.text((xp+12, yp-23), key, fill="#fff158", stroke_width=2,
                      stroke_fill="black", font=font)
    canvas.save(outputs / f"{CHIP}_detail.png")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=water.ROOT,
                        help="直接包含 S1Hand 与 LabelHand 的目录，默认用原题数据")
    parser.add_argument("--outputs", type=Path, default=HERE / "outputs", help="仅供本地查看的图像目录")
    args = parser.parse_args()
    # 无论使用哪份本地数据，均按仓库中的课程清单及 SHA-256 校验。
    rows = water.inventory()
    water.ROOT = args.data
    results = HERE / "results"
    if not (water.ROOT / "S1Hand").is_dir():
        parser.error("请先从仓库根目录运行 python PROJECT_03/download.py，或用 --data 指定数据目录")
    train = describe_training(load_split(rows, "train"))
    write_csv(results, "training.csv", ["label", "subset", "band", "n",
              "p10", "p25", "median", "p75", "p90"], train)

    valid = load_split(rows, "valid")
    stats = []
    scores = {}
    for t in (None, *CANDIDATES):
        n = sum(evaluate(valid, t).values())
        stats.append(["valid", "VV" if t is None else "OR", "" if t is None else t, *summary(n)])
        if t is not None:
            scores[t] = water.metrics(n)[3]
    # 只用未舍入的验证组 IoU，平分时保留更严格（更负）的阈值。
    best = max(CANDIDATES, key=scores.get)
    print(f"验证选定 VV < -17 dB 或 VH < {best} dB，IoU = {scores[best]:.6f}")

    details = []
    for group in ("test", "bolivia"):
        samples = load_split(rows, group)
        for method, t in [("VV", None), ("OR", best)]:
            by_chip = evaluate(samples, t)
            n = sum(by_chip.values())
            stats.append([group, method, "" if t is None else t, *summary(n)])
            print(group, method, "IoU", summary(n)[-2])
            for chip, counts in by_chip.items():
                details.append([group, chip, method, *summary(counts)])
                vv, vh, y, ok = samples[chip]
                assert counts.sum() == ok.sum()
                folder = args.outputs / group
                folder.mkdir(parents=True, exist_ok=True)
                water.panel(vv, vh, y, ok, predict(vv, vh, t)).save(folder / f"{chip}_{method}.png")
        if group == "test":
            make_case(samples[CHIP], best, results, args.outputs)
    write_csv(results, "metrics.csv", ["split", "method", "VH_dB", *METRICS], stats)
    write_csv(results, "by_chip.csv", ["split", "chip", "method", *METRICS], details)
    compare_iou(stats, best, results)


if __name__ == "__main__":
    main()
