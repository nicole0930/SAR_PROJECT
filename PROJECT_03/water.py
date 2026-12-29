"""PROJECT 03  水体解译。先运行 python download.py 和 python water.py，锁定方法后加 --final。
图像来自 Sen1Floods11 v1.1 官方公开文件，读入即为 dB。仅需 numpy, Pillow, tifffile。
"""
import argparse
import csv
import hashlib
from pathlib import Path

import numpy as np
from PIL import Image
from tifffile import TiffFile

HERE = Path(__file__).resolve().parent
ROOT = HERE / "Sen1Floods11"


def inventory():
    with (ROOT / "manifest.csv").open(newline="", encoding="utf-8-sig") as f:
        records = list(csv.DictReader(f))
    assert len({r["image"] for r in records}) == len(records), "影像重复"
    return records


def load_pair(row, check_hash=False):
    """返回 VV、VH、人工标签和有效掩膜。判读时不用标签做输入。"""
    files = (ROOT / "S1Hand" / row["image"], ROOT / "LabelHand" / row["label"])
    if row["label"] != row["image"].replace("_S1Hand", "_LabelHand"):
        raise ValueError("影像与标签编号不同")
    if check_hash:
        for f, key in zip(files, ("image_sha256", "label_sha256")):
            if hashlib.sha256(f.read_bytes()).hexdigest() != row[key]:
                raise ValueError(f"文件校验不一致 {f.name}")
    with TiffFile(files[0]) as src, TiffFile(files[1]) as ref:
        a, b = src.pages[0], ref.pages[0]
        # 比较像元间距、地理定位点和坐标参考系。浮点元数据允许舍入误差。
        for key in (33550, 33922, 34735):
            if not np.allclose(a.tags[key].value, b.tags[key].value, rtol=0., atol=1e-12):
                raise ValueError(f"配准元数据不匹配 {row['image']}")
        x, y = a.asarray(), b.asarray()
    if x.shape == (512, 512, 2):
        x = x.transpose(2, 0, 1)
    if x.shape != (2, 512, 512) or y.shape != (512, 512) or not np.isin(y, [-1, 0, 1]).all():
        raise ValueError(f"维度或标签值异常 {row['image']}")
    vv, vh = x
    ok = (y >= 0) & np.isfinite(vv) & np.isfinite(vh)
    if not ok.any():
        raise ValueError(f"没有有效像元 {row['image']}")
    return vv, vh, y, ok


def predict(vv, vh, threshold):
    """方法 A。练习时复制脚本，修改本函数实现方法 B；不要传入标签或有效掩膜。"""
    return vv < threshold


def counts(pred, y, ok):
    p, w = pred[ok].astype(bool), y[ok] == 1
    return np.array([(p & w).sum(), (p & ~w).sum(), (~p & w).sum(), (~p & ~w).sum()])


def metrics(n):
    tp, fp, fn, tn = n
    def ratio(a, b):
        return a / b if b else float("nan")
    return [ratio(tp, tp+fp), ratio(tp, tp+fn), ratio(2*tp, 2*tp+fp+fn), ratio(tp, tp+fp+fn)]


def panel(vv, vh, y, ok, pred):
    """从左向右为 VV、VH、真值、预测、误差图。两通道显示范围均为 -32 到 0 dB。"""
    def gray(band):
        a = np.nan_to_num(band, nan=-32.)
        g = np.uint8(np.clip((a + 32.) * (255./32.), 0, 255))
        return np.repeat(g[:, :, None], 3, axis=2)
    tp, fp, fn = [12, 143, 171], [237, 114, 53], [202, 80, 154]
    invalid, land = [204, 211, 215], [27, 44, 63]
    def paint(mask):
        a = np.zeros((*y.shape, 3), dtype=np.uint8)
        a[:] = land
        a[mask] = tp
        a[~ok] = invalid
        return a
    diff = paint((y == 1) & pred)
    diff[ok & pred & (y == 0)] = fp
    diff[ok & ~pred & (y == 1)] = fn
    return Image.fromarray(np.concatenate([gray(vv), gray(vh), paint(y == 1), paint(pred), diff], axis=1))


def process(rows, split, t, out, audit):
    total = np.zeros(4, dtype=np.int64)
    samples = []
    folder = out/split
    folder.mkdir(exist_ok=True, parents=True)
    for row in rows:
        if row["split"] != split:
            continue
        vv, vh, y, ok = load_pair(row, audit)
        chip = row["image"].removesuffix("_S1Hand.tif")
        pred = predict(vv, vh, t)
        assert pred.dtype == bool and pred.shape == y.shape, "预测须为与输入同大小的布尔数组"
        n = counts(pred, y, ok)
        assert n.sum() == ok.sum()
        total += n
        samples.append([chip, int(n.sum()), *n, *metrics(n)])
        if split != "train" or chip == "India_285297":
            panel(vv, vh, y, ok, pred).save(folder / f"{chip}.png")
    if not samples:
        raise ValueError(f"未找到 {split} 样本")
    values = metrics(total)
    with (folder/"metrics.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["chip", "valid", "TP", "FP", "FN", "TN", "precision", "recall", "F1", "IoU"])
        writer.writerows(samples)
        writer.writerow(["TOTAL", int(total.sum()), *total, *values])
    print(f"{split:>8}  {len(samples):2} 对  有效 {total.sum():,}  P {values[0]:.4f}  "
          f"R {values[1]:.4f}  F1 {values[2]:.4f}  IoU {values[3]:.4f}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--threshold", type=float, default=-17., help="VV 阈值，单位 dB")
    parser.add_argument("--final", action="store_true", help="冻结规则后，分别测 test 和 bolivia")
    parser.add_argument("--check", action="store_true", help="附加核对当前组的 SHA-256")
    args = parser.parse_args()
    if not np.isfinite(args.threshold):
        parser.error("请输入有限阈值")
    rows = inventory()
    out = HERE/"outputs"/f"{Path(__file__).stem}_{args.threshold:g}dB"
    print(f"VV 阈值 {args.threshold:g} dB。各组先累加有效像素计数，再计算指标。")
    for group in (["test", "bolivia"] if args.final else ["train", "valid"]):
        process(rows, group, args.threshold, out, args.check)
    print("输出目录", out)
    print("图中依次为 VV、VH、真值、预测、误差。青=正确水体，橙=误报，粉=漏报，灰=忽略，深蓝=正确非水体。")


if __name__ == "__main__":
    main()
