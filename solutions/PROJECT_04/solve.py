"""复现导航码相关、五点场景 BP 剖面、方向性和孔径时间对照。"""
import csv
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
OUT = HERE / "results"
sys.path.insert(0, str(HERE.parents[1] / "PROJECT_04"))
import bp_profile as bp
import gnss_lab as lab
from figures import plot_correlations, plot_geometry, plot_profiles

THRESHOLD = 10 ** (-3 / 20)  # A 为幅度。四幅图各自按整幅图的峰值归一。


def save(name, header, rows):
    with (OUT / name).open("w", newline="", encoding="utf-8") as stream:
        out = csv.writer(stream, lineterminator="\n")
        out.writerow(header.split())
        out.writerows(rows)


def code_peaks():
    lag, auto, cross = lab.correlations()
    chips = np.loadtxt(lab.DATA / "ca_chips.csv", delimiter=",", skiprows=1)
    ref = float(chips[:, 0] @ chips[:, 0])
    rows = []
    # 两条曲线使用同一参考值，保留幅度差异。
    for name, curve in [("R11", auto), ("R12", cross)]:
        j = np.argmax(np.abs(curve))
        rows.append([name, lag[j], round(abs(curve[j]) * ref), f"{abs(curve[j]):.10f}"])
    save("correlation_peaks.csv", "pair lag_chips abs_peak relative_to_R11", rows)
    side = round(abs(auto[lag != 0]).max() * ref)
    print(f"max |R12| / max |R11| = {abs(cross).max()/abs(auto).max():.8f}")
    print(f"Nonzero-lag autocorrelation peak magnitude = {side}")
    plot_correlations(OUT, lag, auto, cross)


def geometry_at_zero():
    # 与 bp.profile 一致，慢时间原点位于机载孔径中点。
    satellite = bp.satellite(np.array([0.0]))[0]
    rx = np.array([-1000., 0., 500.])
    direct = np.linalg.norm(satellite - rx)
    rows = []
    for p in bp.TARGETS:
        r1, r2 = np.linalg.norm(satellite - p), np.linalg.norm(p - rx)
        excess = r1 + r2 - direct
        delay = excess / bp.C
        lag = int(np.floor(delay / (1e-3 / bp.N) + 0.5))
        rows.append([int(p[0]), int(p[1]), f"{direct:.6f}", f"{r1:.6f}", f"{r2:.6f}",
                     f"{excess:.6f}", f"{1e6 * delay:.8f}", lag])
    save("paths.csv", "X_m Y_m direct_m sat_to_point_m point_to_rx_m excess_m delay_us lag_sample", rows)


def compare_apertures(x, saved_y0):
    # 本步骤只有一条剖面可比。这里才把每条剖面单独归一。
    ref = saved_y0 / saved_y0.max()
    x4, p4 = bp.profile(4)
    x2, p2 = bp.profile(2)
    np.testing.assert_array_equal(x, x4)
    np.testing.assert_array_equal(x, x2)
    error = abs(p4 - ref)
    print(f"4 s vs stored profile, max absolute error = {error.max():.8g}")
    print(f"2 s vs 4 s, max absolute difference = {abs(p2-p4).max():.6g}")
    save("bp.csv", "X_m saved_4s bp_4s abs_error bp_2s",
         ([int(xx), *[f"{a:.12g}" for a in row]] for xx, *row in zip(x, ref, p4, error, p2)))
    plot_profiles(OUT, x, ref, p4, p2)


def measure(x, y, maps):
    # 数组行号随 Y 递增；取反对角线 Y = -X 时直接查坐标。
    columns = np.flatnonzero(abs(x) <= 100)
    rows = np.flatnonzero(abs(y) <= 100)
    u = x[columns]
    horizontal = maps[:, np.flatnonzero(y == 0).item(), columns]
    diag_rows = np.searchsorted(y, -u)
    np.testing.assert_array_equal(y[diag_rows], -u)
    diagonal = maps[:, diag_rows, columns]
    box = maps[:, rows, :][:, :, columns]
    counts = [(a >= THRESHOLD).reshape(len(maps), -1).sum(axis=1)
              for a in (box, horizontal, diagonal)]
    save("counts.csv", "mode box_cells horizontal_cells diagonal_cells", zip(lab.MODES, *counts))
    print("Box / horizontal / diagonal")
    for name, *values in zip(lab.MODES, *counts):
        print(name, *values)
    save("cuts.csv", "X_m h1 h2 h3 h4 d1 d2 d3 d4",
         ([int(xx), *[f"{v:.9f}" for v in a]] for xx, *a in zip(u, *horizontal, *diagonal)))

    # 额外检查两对相邻目标之间各 51 个实际网格点，避免只凭中心窗口判断。
    pairs = []
    for sign in (1, -1):
        xs = x[(x >= 0) & (x <= 250)] * sign
        ys = sign * 250 - xs
        ix, iy = np.searchsorted(x, xs), np.searchsorted(y, ys)
        np.testing.assert_array_equal(x[ix], xs)
        np.testing.assert_array_equal(y[iy], ys)
        for name, trace in zip(lab.MODES, maps[:, iy, ix]):
            pairs.append((name, sign * 250, len(xs), int((trace >= THRESHOLD).sum()),
                          f"{trace.min():.8f}", f"{trace[len(xs)//2]:.8f}"))
    save("links.csv", "mode X_plus_Y_m n above_threshold min_amp midpoint_amp", pairs)
    plot_geometry(OUT, maps[2:], u, horizontal[2:], diagonal[2:], THRESHOLD)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    x, y, images = lab.load_modes()
    code_peaks()
    geometry_at_zero()
    measure(x, y, images)
    compare_apertures(x, images[0, np.flatnonzero(y == 0).item()])
