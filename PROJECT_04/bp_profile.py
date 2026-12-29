"""按课程第 15 例，重算机载后向场景的 Y = 0 m 剖面。

python bp_profile.py                  # 4 s，对照 data1
python bp_profile.py --seconds 2      # 选做。保持慢时间采样间隔，缩短孔径

只使用第 15 例中的五个仿真点。重算不依赖预存成像结果，最后才读取 data1 对照。
"""
import argparse
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
C, FC = 3e8, 1.57542e9              # 光速 (m/s)，GPS L1 载频 (Hz)
N = 10000                            # 10 MHz 采样的 1 ms 序列
T_FAST = np.arange(N) * 1e-7
TARGETS = np.array([[0., -250., 0.], [-250., 0., 0.], [0., 0., 0.],
                    [250., 0., 0.], [0., 250., 0.]])


def satellite(t):
    """按原程序的历书与坐标约定，计算 PRN 22 在局部东、北、天坐标系中的位置。"""
    lines = (DATA / "20160617.ALM").read_text(encoding="ascii").splitlines()
    first = next(i for i, s in enumerate(lines) if "for PRN-22 " in s)
    params = [float(s.split(":")[-1]) for s in lines[first+1:first+14]]
    prn, health, e, toe, inc, omdot, sqrt_a, om0, peri, m0, af0, _, _ = params
    assert prn == 22 and health == 0
    a, we = sqrt_a**2, 7.2921151467e-5
    # 原脚本将 2016-06-17 08:00 本地时刻换成周五零时，以周日起算。
    tk = 5 * 86400 + t - af0 - toe
    m = m0 + np.sqrt(3.986005e14 / a**3) * tk
    E = m
    for _ in range(10):
        E = m + e * np.sin(E)
    u = np.arctan2(np.sqrt(1 - e**2) * np.sin(E), np.cos(E) - e) + peri
    om = om0 + (omdot - we) * tk - we * toe
    r = a * (1 - e * np.cos(E))
    x, y = r * np.cos(u), r * np.sin(u)
    ecef = np.column_stack((x * np.cos(om) - y * np.cos(inc) * np.sin(om),
                            x * np.sin(om) + y * np.cos(inc) * np.cos(om),
                            y * np.sin(inc)))
    lat, lon = np.deg2rad([39.9804, 116.3476])
    h, re, rp = 50.1317, 6378137., 6356752.3142
    e2 = 1 - (rp / re)**2
    s, c, sl, cl = np.sin(lat), np.cos(lat), np.sin(lon), np.cos(lon)
    radius = re / np.sqrt(1 - e2 * s**2)
    origin = [(radius+h)*c*cl, (radius+h)*c*sl, (radius*(1-e2)+h)*s]
    rotation = np.array([[-sl, cl, 0], [-s*cl, -s*sl, c], [c*cl, c*sl, s]])
    return (ecef - origin) @ rotation.T


def signal(code, delay):
    """以原模拟器的分段常值码片和传播相位生成一个周期的接收序列。"""
    chip = np.floor((T_FAST - delay) / 1e-3 * 1023).astype(np.int32) % 1023
    return code[chip] * np.exp(-2j * np.pi * FC * delay)


def profile(seconds):
    # 与原教学模型一致，轨道选 PRN 22，直射与反射通道统一用第 1 组 C/A 码。
    code = np.loadtxt(DATA / "ca_chips.csv", delimiter=",", skiprows=1, usecols=0)
    assert code.size == 1023 and np.all(np.abs(code) == 1)
    t = np.arange(-500*seconds, 500*seconds + 1) / 1000.
    tx = satellite(t)
    rx = np.column_stack((np.full_like(t, -1000), -50 * t, np.full_like(t, 500)))
    x = np.arange(-500., 501., 5.)
    probe = np.zeros((x.size, 3))
    probe[:, 0] = x
    points = np.vstack((TARGETS, probe))
    accum = np.zeros_like(x, dtype=complex)
    for sat, aircraft in zip(tx, rx):
        # 前五点产生仿真回波，其余点仅用于取样并反投影。
        direct = np.linalg.norm(sat - aircraft)
        reflected = (np.linalg.norm(points - sat, axis=1) +
                     np.linalg.norm(points - aircraft, axis=1))
        reference = signal(code, direct / C)
        echo = sum(signal(code, path / C) for path in reflected[:5])
        corr = np.fft.ifft(np.conj(np.fft.fft(reference)) * np.fft.fft(echo))
        delay = (reflected[5:] - direct) / C
        col = np.floor(delay / (1e-3 / N) + 0.5).astype(int)
        accum += corr[col] * np.exp(2j * np.pi * FC * delay)
    amp = np.abs(accum)
    return x, amp / amp.max()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=int, choices=(2, 4), default=4)
    args = parser.parse_args()
    x, a = profile(args.seconds)
    # data1 已按整幅图归一化。为比较形状，对两条剖面各自按峰值归一化。
    with np.load(DATA / "gnss_bp.npz", allow_pickle=False) as f:
        assert np.array_equal(f["AxisX"].ravel(), x)
        row = np.flatnonzero(f["AxisY"].ravel() == 0).item()
        b = f["data1"][row, :]
    b = b / b.max()
    out = ROOT / "outputs"
    out.mkdir(exist_ok=True)
    filename = out / f"bp_{args.seconds}s.csv"
    np.savetxt(filename, np.column_stack((x, a, b)), delimiter=",", fmt=["%.0f","%.10g","%.10g"],
               comments="", header=f"x_m,bp_{args.seconds}s,data1_4s")
    print(f"机载后向，Y = 0 m，孔径 {args.seconds} s，{len(x)} 个采样点。")
    print(f"相对 data1 四秒剖面的最大绝对差 {np.max(np.abs(a-b)):.6g}。")
    print(filename)


if __name__ == "__main__":
    main()
