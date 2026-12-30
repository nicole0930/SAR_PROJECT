"""复现 PROJECT 02。默认先验证，再用已选定的两种表示完成最终测试。"""
import argparse
import csv
from functools import lru_cache
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE / "results"
DATA = HERE.parents[1] / "PROJECT_02"
# 不向课程示例目录写入字节码。
sys.dont_write_bytecode = True
sys.path.insert(0, str(DATA))
import starter as lab

LABELS = lab.LABELS
I, J = LABELS.index("BMP2"), LABELS.index("BTR70")
baseline = lab.feature


def rms(chip):
    """每块 16 个像素的均方根。灰度仍按 255 缩放。"""
    x = np.asarray(chip, dtype=np.float32) / 255.0
    blocks = x.reshape(24, 4, 24, 4)
    return np.sqrt((blocks ** 2).mean(axis=(1, 3))).ravel()


def unit(vector):
    return vector / max(np.linalg.norm(vector), 1e-12)


def feature(chip):
    return unit(rms(chip))


def masked(chip):
    # 仅在验证集的附加扰动实验中使用。保留中心 64 x 64。
    x = np.asarray(chip)
    out = np.full_like(x, np.median(x))
    out[16:80, 16:80] = x[16:80, 16:80]
    return Image.fromarray(out)


def save(name, header, rows):
    with (OUT / name).open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def measure(stage, method, true, pred):
    matrix = np.zeros((len(LABELS), len(LABELS)), dtype=int)
    np.add.at(matrix, (true, pred), 1)
    f1 = 2 * matrix.diagonal() / (matrix.sum(0) + matrix.sum(1))
    hit = matrix.trace()
    result = [stage, method, hit, len(true), f"{hit / len(true):.6f}",
              f"{f1.mean():.6f}", matrix[I, J], matrix[J, I]]
    print(*result, flush=True)
    return result, matrix


def font(size, bold=False):
    for f in (("DejaVuSans-Bold.ttf", "arialbd.ttf") if bold
              else ("DejaVuSans.ttf", "arial.ttf")):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            pass
    try:
        return ImageFont.load_default(size=size)
    except TypeError:  # Pillow 10.0
        return ImageFont.load_default()


INK = "#152E43"
TEAL = "#086568"
RED = "#BD421A"


def plot_confusion(matrices):
    """行是真值，列是预测。数字为张数，底色按行归一。"""
    im = Image.new("RGB", (1600, 838), "white")
    d = ImageDraw.Draw(im)
    d.text((35, 18), "TEST   /   15 deg     |     2,425 chips", font=font(30, True), fill=INK)
    d.text((35, 63), "Rows: true label     Columns: prediction     Counts in cells     Darker = larger share of row",
           font=font(23), fill=INK)
    for index, (title, cm) in enumerate(zip(["A   Block mean", "B   RMS + L2"], matrices)):
        left, top, w, h = 122 + index * 790, 203, 65, 56
        d.text((left, 110), title, font=font(28, True), fill=TEAL)
        for k, label in enumerate(LABELS):
            color = RED if k in (I, J) else INK
            d.text((left+(k+.5)*w, top-20), label, font=font(15, True), fill=color, anchor="mm")
            d.text((left-12, top+(k+.5)*h), label, font=font(19, True), fill=color, anchor="rm")
        for r, row in enumerate(cm):
            for c, count in enumerate(row):
                strength = np.sqrt(count / row.sum())
                bg = tuple(round(a + (b-a)*strength) for a, b in zip((242,247,249),(6,75,91)))
                pair = (r, c) in ((I, J), (J, I))
                x, y = left+c*w, top+r*h
                d.rectangle((x,y,x+w-2,y+h-2), fill=bg,
                            outline=RED if pair else None, width=4 if pair else 1)
                d.text((x+w/2,y+h/2), str(count), font=font(21, pair),
                       fill="white" if strength>.57 else INK, anchor="mm")
    d.text((35, 787), "Orange outlines: BMP2 to BTR70 and BTR70 to BMP2", font=font(23, True), fill=RED)
    im.save(OUT / "confusion.png")


def plot_examples(rows, pa, pb):
    im = Image.new("RGB", (1340, 860), "white")
    d = ImageDraw.Draw(im)
    d.text((30, 19), "VALIDATION   /   17 deg     |     One mistake and one correct prediction",
           font=font(28, True), fill=INK)
    for k, label in enumerate(["96 x 96 input", "A   Block mean", "B   RMS + L2"]):
        d.text((353+k*321, 92), label, font=font(22, True), fill=TEAL)
    for r, (category, name) in enumerate([("BMP2","HB03939.jpg"),("BTR70","HB03830.jpg")]):
        idx = next(i for i, (p,c) in enumerate(rows) if p.name == name and LABELS[c] == category)
        chip = lab.read_chip(rows[idx][0])
        y = 140+r*322
        d.text((29, y+31), category, font=font(30, True), fill=INK)
        d.text((29, y+82), name, font=font(22), fill=INK)
        for line, (method, pred) in enumerate([("A",pa[idx]),("B",pb[idx])]):
            d.text((29,y+147+line*45), f"{method} predicts  {LABELS[pred]}",
                   font=font(21, True), fill=TEAL if LABELS[pred]==category else RED)
        for k, item in enumerate((np.asarray(chip)/255, baseline(chip), feature(chip))):
            a = item.reshape(96,96) if k==0 else item.reshape(24,24)
            display = np.sqrt(a if k==0 else a/max(a.max(),1e-12))
            patch_img = Image.fromarray(np.uint8(255*display)).resize((288,288), Image.Resampling.NEAREST)
            im.paste(patch_img, (353+k*321,y))
        for x0, x1, color in [(15,41,"#48E5E6"),(42,66,"#FFB557")]:
            d.rectangle((353+3*x0,y+3*31,353+3*x1,y+3*62),outline=color,width=3)
    d.text((30, 779), "Cyan: dark region     Amber: bright returns     Display only: square root stretch",
           font=font(21), fill=INK)
    d.text((30, 816), "Feature maps are scaled separately to show their spatial patterns.", font=font(21), fill=INK)
    im.save(OUT / "outputs" / "examples.png")


def run(data, validation_only):
    summary = []
    for final in ([False] if validation_only else [False, True]):
        stage = "test" if final else "valid"
        train, rows = lab.split_data(data, final)
        true = np.array([i for _, i in rows])
        # 两个方案共用同一份索引和同一分类器，临时替换特征函数。
        methods = {"mean": baseline, "rms_l2": feature}
        if not final:
            methods.update(rms=rms, mean_l2=lambda chip: unit(baseline(chip)),
                           masked_rms_l2=feature)
        preds, matrices = {}, []
        for method, fn in methods.items():
            if method == "masked_rms_l2":
                # 只扰动验证输入，拟合样本保持不变。
                read = lab.read_chip
                val_files = {p for p, _ in rows}

                def reader(p):
                    return masked(read(p)) if p in val_files else read(p)
            else:
                reader = lab.read_chip
            with patch.object(lab, "feature", fn), patch.object(lab, "read_chip", reader):
                pred = lab.predict(train, rows)
            preds[method] = pred
            score, matrix = measure(stage, method, true, pred)
            summary.append(score)
            if method in ("mean", "rms_l2"):
                matrices.append(matrix)
                save(f"{stage}_{method}.csv", ["true/pred", *LABELS],
                     ([name, *row] for name,row in zip(LABELS,matrix)))
        # 样本路径只进入核对表，不能参与特征计算。长表写入本地忽略目录。
        save(f"outputs/{stage}_split.csv", ["split","path","true"],
             ([group,p.relative_to(data).as_posix(),LABELS[i]]
              for group,items in [("fit",train),(stage,rows)] for p,i in items))
        save(f"outputs/{stage}_predictions.csv", ["path","true",*methods],
             ([p.relative_to(data).as_posix(),LABELS[c],*(LABELS[v[k]] for v in preds.values())]
              for k,(p,c) in enumerate(rows)))
        if final:
            plot_confusion(matrices)
        else:
            plot_examples(rows, preds["mean"], preds["rms_l2"])
    save("validation_summary.csv" if validation_only else "summary.csv",
         ["stage","method","correct","n","accuracy","macro_f1","BMP2_as_BTR70","BTR70_as_BMP2"], summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--validation-only", action="store_true", help="仅做验证，不解压测试图片")
    args = parser.parse_args()
    (OUT/"outputs").mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory() as tmp, ZipFile(DATA/"soc.zip") as z:
        groups = ("soc/train/",) if args.validation_only else ("soc/train/", "soc/test/")
        z.extractall(tmp, members=[n for n in z.namelist() if n.startswith(groups) and n.endswith(".jpg")])
        cached = lru_cache(maxsize=None)(lab.read_chip)
        with patch.object(lab, "read_chip", cached):
            run(Path(tmp)/"soc", args.validation_only)
