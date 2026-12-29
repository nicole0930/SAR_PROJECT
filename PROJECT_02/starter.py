"""PROJECT 02 · MSTAR 十分类起点。依赖 numpy、Pillow。

python starter.py                         # 只在原 train 内开发
python starter.py --test                  # 冻结方案后，原 train 全量拟合并评测 test
python starter.py --data "path/to/soc"     # 数据移动后显式指定 soc 目录
结果写入脚本旁的 outputs/val 或 outputs/test。同一模式重跑将更新结果。
"""
import argparse
import csv
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
DATA = HERE / "soc"
LABELS = ("2S1", "BMP2", "BRDM2", "BTR60", "BTR70", "D7", "T62", "T72", "ZIL131", "ZSU234")


def split_data(data, final):
    """每类独立留出约 20%。先排序再打乱，避免依赖文件系统的遍历顺序。"""
    rng = np.random.default_rng(42)
    train, evaluation = [], []
    print("类别       拟合   评估")
    for i, name in enumerate(LABELS):
        files = sorted((data / "train" / name).glob("*.jpg"))
        if len(files) < 5:
            raise ValueError(f"训练样本不足，请检查 {data / 'train' / name}")
        rng.shuffle(files)
        if final:
            held = sorted((data / "test" / name).glob("*.jpg"))
            if not held:
                raise ValueError(f"缺失测试样本，请检查 {data / 'test' / name}")
        else:
            n = round(0.20 * len(files))
            held, files = files[:n], files[n:]
        print(f"{name:<8} {len(files):5} {len(held):5}")
        train.extend((path, i) for path in files)
        evaluation.extend((path, i) for path in held)
    return train, evaluation


def read_chip(path):
    # 原图有多种尺寸，宽高本身就可能泄露类别。固定中心视窗，保留像素尺度。
    with Image.open(path) as image:
        if min(image.size) < 96:
            raise ValueError(f"图像过小：{path}")
        x, y = (image.width - 96) // 2, (image.height - 96) // 2
        return image.convert("L").crop((x, y, x + 96, y + 96))


def feature(chip):
    """基线：按 4×4 不重叠小块平均，展平成 576 维。"""
    pixels = np.asarray(chip, dtype=np.float32) / 255.0
    # 练习一：另写一种特征，在完全相同的划分上比较。
    return pixels.reshape(24, 4, 24, 4).mean(axis=(1, 3)).ravel()


def predict(train, evaluation):
    """最近类中心法。均值仅用拟合部分求取。"""
    x = np.stack([feature(read_chip(p)) for p, _ in train])
    y = np.array([i for _, i in train])
    centers = np.stack([x[y == i].mean(axis=0) for i in range(len(LABELS))])
    predictions = []
    for path, _ in evaluation:
        vector = feature(read_chip(path))
        distance2 = ((centers - vector) ** 2).sum(axis=1)
        predictions.append(int(distance2.argmin()))
    return np.asarray(predictions)


def preview(train, filename):
    canvas = Image.new("L", (5 * 112, 2 * 124), 24)
    draw = ImageDraw.Draw(canvas)
    for i, label in enumerate(LABELS):
        path = next(p for p, cls in train if cls == i)
        x, y = (i % 5) * 112 + 8, (i // 5) * 124 + 6
        canvas.paste(read_chip(path), (x, y))
        draw.text((x, y + 98), label, fill=245)
    canvas.save(filename)


def save_csv(path, header, rows):
    with path.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.writer(stream)
        writer.writerow(header)
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DATA, help="包含 train 和 test 的 soc 目录")
    parser.add_argument("--test", action="store_true", help="仅在完成验证、锁定方案后启用")
    args = parser.parse_args()
    stage = "test" if args.test else "val"
    # 复制为 method_b.py 时，将结果写进独立子目录，保留原基线。
    root = HERE / "outputs"
    if Path(__file__).stem != "starter":
        root = root / Path(__file__).stem
    out = root / stage
    train, evaluation = split_data(args.data, args.test)
    out.mkdir(parents=True, exist_ok=True)
    print(f"拟合 {len(train)} 张，{stage} 评估 {len(evaluation)} 张。")
    save_csv(out / "split.csv", ["split", "path", "label"],
             ((group, p.relative_to(args.data).as_posix(), LABELS[i])
              for group, rows in [("train", train), (stage, evaluation)] for p, i in rows))
    preview(train, out / "samples.png")
    pred = predict(train, evaluation)
    truth = np.array([i for _, i in evaluation])
    cm = np.zeros((len(LABELS), len(LABELS)), dtype=int)
    np.add.at(cm, (truth, pred), 1)  # 行是真实类别，列是预测类别
    save_csv(out / "confusion.csv", ["true/pred", *LABELS],
             ([name, *row] for name, row in zip(LABELS, cm)))
    save_csv(out / "predictions.csv", ["path", "true", "pred"],
             ((p.relative_to(args.data).as_posix(), LABELS[i], LABELS[j])
              for (p, i), j in zip(evaluation, pred)))
    print(f"{stage} Accuracy = {(truth == pred).mean():.2%}，输出目录 {out}")
    # 练习二：从 cm 计算逐类召回率、F1 和宏平均 F1，并找出最易混淆的类别。


if __name__ == "__main__":
    main()
