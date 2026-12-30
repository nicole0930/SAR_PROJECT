"""PROJECT 01. Run from repository root: python solutions/PROJECT_01/solve.py"""
import csv
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE / "results"
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parents[1] / "PROJECT_01"))
import focus

# 行为距离，列为方位。三种尺寸的窗口共用中心，切片不包括右端点。
CENTERS = {"Sea": (820, 870), "Shore": (550, 300)}
ROW, COL = 818, 869
X = np.arange(810, 930)
INK, BLUE, RED = "#153146", "#00689D", "#C54818"
ACCENT = {"Sea": "#4CE4EC", "Shore": "#FFC65F"}


def save_table(name, headers, rows):
    with (OUT / name).open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(headers)
        writer.writerows(rows)


def displacement(fa):
    """与 focus.focus 中的参考斜距近似一致。"""
    b = (focus.LAMBDA / (2 * focus.V)) ** 2
    dc = np.sqrt(1 - b * focus.FD**2)
    d = np.sqrt(1 - b * (focus.FD + fa)**2)
    return focus.RC * (dc / d - 1)


def window(name, size):
    y, x = CENTERS[name]
    h = size // 2
    return y - h, y + h, x - h, x + h


def contrast(a):
    return a.std(dtype=np.float64, ddof=0) / a.mean(dtype=np.float64)


def font(size, bold=False):
    for path in (("DejaVuSans-Bold.ttf", "arialbd.ttf") if bold else
                 ("DejaVuSans.ttf", "arial.ttf")):
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)


def display(a):
    # 复用教学程序的 18 至 85 dB 显示范围，统计和剖面一律使用原始幅度。
    db = 20 * np.log10(np.maximum(a, 1e-8))
    return Image.fromarray(np.uint8(255 * np.clip((db - 18) / 67, 0, 1)))


def compare(images):
    fig = Image.new("RGB", (1160, 844), "white")
    draw = ImageDraw.Draw(fig)
    for j, (label, a) in enumerate(images.items()):
        left = 38 + j * 560
        draw.text((left, 19), "RCMC " + label.upper(), fill=(BLUE, RED)[j], font=font(30, True))
        scene = display(a[400:1000, 160:1060])
        fig.paste(scene.resize((540, 360), Image.Resampling.LANCZOS), (left, 66))
        for k, name in enumerate(CENTERS):
            i0, i1, j0, j1 = window(name, 120)
            x0, y0 = left + int((j0 - 160) * .6), 66 + int((i0 - 400) * .6)
            draw.rectangle((x0, y0, x0 + 71, y0 + 71), outline=ACCENT[name], width=3)
            draw.text((x0, y0 - 26), name, fill=ACCENT[name], font=font(19, True),
                      stroke_width=2, stroke_fill="black")
            x = left + k * 288
            draw.text((x, 451), name + "  /  120 x 120", fill=INK, font=font(20, True))
            crop = display(a[i0:i1, j0:j1]).resize((252, 252), Image.Resampling.NEAREST)
            fig.paste(crop, (x, 485))
            if name == "Sea":
                u = x + (COL + .5 - j0) * 2.1
                v = 485 + (ROW + .5 - i0) * 2.1
                draw.ellipse((u - 46, v - 35, u + 46, v + 35), outline=ACCENT[name], width=2)
                for start in (x, x + 230):
                    draw.line((start, v, start + 21, v), fill=ACCENT[name], width=3)
    draw.text((38, 762), "Range rows 400-999   /   Azimuth columns 160-1059", fill=INK, font=font(19))
    draw.text((38, 794), "Cyan marks on sea crops indicate row 818.", fill=INK, font=font(19))
    ramp = np.tile(np.linspace(0, 255, 360, dtype=np.uint8), (20, 1))
    fig.paste(Image.fromarray(ramp), (750, 764))
    draw.rectangle((750, 764, 1109, 783), outline=INK)
    for v in [18, 35, 52, 69, 85]:
        draw.text((750 + 359 * (v - 18) / 67, 800), str(v) + (" dB" if v == 85 else ""),
                  fill=INK, font=font(17), anchor="mm")
    fig.save(OUT / "comparison.png")


def profiles(lines):
    fig = Image.new("RGB", (1120, 470), "white")
    draw = ImageDraw.Draw(fig)
    draw.text((38, 16), "Row 818   /   Linear amplitude divided by each peak", fill=INK, font=font(25, True))
    draw.text((38, 56), "RCMC OFF", fill=BLUE, font=font(21, True))
    draw.text((204, 56), "RCMC ON", fill=RED, font=font(21, True))

    def px(j):
        return 84 + (j - X[0]) * 8.4

    for level in (0, .25, .50, .75, 1):
        y = 383 - 274 * level
        draw.line((84, y, px(X[-1]), y), fill="#C9D7DF", width=2)
        draw.text((69, y), f"{level:.2f}", fill=INK, font=font(17), anchor="rm")
    for j in (810, 830, 850, 869, 890, 910, 929):
        draw.text((px(j), 406), str(j), fill=INK, font=font(18), anchor="mm")
    draw.line((px(COL), 108, px(COL), 386), fill="#97A6B5", width=2)
    for p, color in zip(lines, (BLUE, RED)):
        pts = [(px(j), 383 - 274 * value) for j, value in zip(X, p / p.max())]
        draw.line(pts, fill=color, width=4)
    draw.text((580, 443), "Azimuth column (sample index)", fill=INK, font=font(20), anchor="mm")
    fig.save(OUT / "profile.png")


def main():
    OUT.mkdir(exist_ok=True)
    shifts = []
    for fa in (-400, 400):
        d = displacement(fa)
        shifts.append((fa, int(focus.FD + fa), f"{d:.6f}", f"{d/focus.DR:.6f}"))
    save_table("migration.csv", ["fa_Hz", "absolute_Hz", "delta_r_m", "delta_r_samples"], shifts)
    print("fa, FD + fa, delta_r (m), delta_r / DR", shifts)

    # 原成像函数只切换 use_rcmc。中间文件位于临时目录，不改动学生的实验输出。
    images = {}
    with TemporaryDirectory() as tmp:
        for label in ("off", "on"):
            fn = Path(tmp) / (label + ".npy")
            np.save(fn, focus.focus(use_rcmc=(label == "on")))
            images[label] = np.load(fn, allow_pickle=False)
            assert images[label].shape == (2048, 1536)
            assert np.isfinite(images[label]).all()

    metrics = []
    for name in CENTERS:
        for size in (60, 120, 180):
            i0, i1, j0, j1 = window(name, size)
            crops = [a[i0:i1, j0:j1] for a in images.values()]
            if name == "Sea" and size == 120:
                for crop in crops:
                    y, x = np.unravel_index(crop.argmax(), crop.shape)
                    assert (i0 + y, j0 + x) == (ROW, COL)
            metrics.append((name, size, i0, i1, j0, j1, *(f"{contrast(c):.6f}" for c in crops)))
    save_table("contrast.csv", ["region", "side", "row_start", "row_stop", "col_start", "col_stop",
                               "cv_off", "cv_on"], metrics)
    lines = [a[ROW, X].astype(np.float64) for a in images.values()]
    save_table("profile.csv", ["column", "amplitude_off", "amplitude_on"],
               ((j, f"{u:.9g}", f"{v:.9g}") for j, u, v in zip(X, *lines)))
    for label, p in zip(images, lines):
        energy = p**2
        ratio = energy[np.abs(X - COL) <= 2].sum() / energy.sum()
        print(f"{label}  peak={p.max():.2f}  column={X[p.argmax()]}  central 5 samples={ratio:.2%}")
    print("Contrast (off, on)", metrics)
    compare(images)
    profiles(lines)


if __name__ == "__main__":
    main()
