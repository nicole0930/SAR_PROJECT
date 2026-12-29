"""PROJECT 01  RADARSAT-1 实测回波的距离多普勒成像示例。

运行 python focus.py 或 python focus.py --no-rcmc。完整解压后再运行。
输出图按距离行、方位列排列，.npy 为同尺寸线性幅度，可用 np.load 读取。
仅用于本题的局部斜距图像，未作地理编码、辐射定标或运动目标补偿。
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
C, V, F0 = 2.9979e8, 7062., 5.300e9      # 光速、有效速度 (m/s)，载频 (Hz)
FS, PRF = 32.317e6, 1256.98             # 距离、方位采样率 (Hz)
TR, KR = 41.75e-6, 0.72135e12           # 脉宽 (s)，距离调频率的绝对值 (Hz/s)
FD = -7056.                             # 基带估计约 486 Hz，取 −6 个 PRF 的模糊支
NA, NR = 2304, 3456                    # 两维 FFT 的长度，含补零
LAMBDA = C / F0
DR = C / (2 * FS)
RC = C * 0.0065956 / 2 + (1049 + 1024) * DR  # 选定区域中心斜距 (m)


def read_echo():
    with np.load(HERE / 'echo.npz', allow_pickle=False) as file:
        iq = file['iq'].astype(np.float32)
        gain = file['agc_db'].astype(np.float32).reshape(-1, 1)
    assert iq.shape == (1536, 2048, 2) and gain.shape == (1536, 1)
    z = iq[:, :, 0] + 1j * iq[:, :, 1]         # 内部采用方位行、距离列
    assert np.sum(iq**2, dtype=np.float64) == 254136456
    return z * 10.**((gain-15.) / 20.)         # 补偿逐行衰减，去掉公共增益


def focus(use_rcmc=True):
    z = read_echo()
    na, nr = z.shape
    ta = np.arange(na)[:, None] / PRF
    fa = np.fft.fftfreq(NA, 1/PRF)[:, None]    # 移频后的基带方位频率
    fr = np.fft.fftfreq(NR, 1/FS)[None, :]
    R = RC + (np.arange(nr) - nr//2) * DR
    # 方位移频，随后按方位做 FFT。与距离匹配滤波可交换次序。
    z *= np.exp(-2j*np.pi*FD*ta).astype('complex64')
    rd = np.fft.fft(z, n=NA, axis=0).astype('complex64')
    del z

    # 距离压缩。该数据的 I+jQ 约定对应下调频参考信号。
    t = (np.arange(NR) - NR//2) / FS
    pulse = np.where(np.abs(t) < TR/2, np.exp(-1j*np.pi*KR*t**2), 0.)
    hr = np.conj(np.fft.fft(np.fft.ifftshift(pulse))).astype('complex64')

    # 参考斜距近似。对每个方位频率，D 表示斜视角余弦，Dc 为中心值。
    b = (LAMBDA/(2*V))**2
    D = np.sqrt(1 - b * (FD + fa)**2)
    Dc = np.sqrt(1 - b * FD**2)
    delta_r = RC * (Dc/D - 1)                  # 距离徙动量 (m)

    # 距离匹配滤波和距离徙动校正（RCMC）均在距离频域实现。
    # 分批处理方位频率行，避免一次分配多个完整二维相位矩阵。
    for start in range(0, NA, 128):
        rows = slice(start, start+128)
        block = np.fft.fft(rd[rows], n=NR, axis=1)
        block *= hr
        if use_rcmc:
            block *= np.exp(4j*np.pi*fr*delta_r[rows]/C)
        rd[rows] = np.fft.ifft(block, axis=1)[:, :nr]

    # 方位压缩。保留非线性相位进行匹配，去掉参考相位中的常数项与线性项。
    phi = 4*np.pi/LAMBDA * Dc * (D - Dc + b*FD*fa/Dc)
    win = (np.abs(fa) < 490) * (0.70 + 0.30*np.cos(np.pi*fa/490))
    for start in range(0, NA, 128):
        rows = slice(start, start+128)
        rd[rows] *= win[rows] * np.exp(1j*phi[rows]*R)
    img = np.fft.ifft(rd, axis=0)[:na, :nr]
    return np.abs(img.T).astype(np.float32)     # 对外统一成距离行、方位列


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--no-rcmc', action='store_true', help='仅关闭距离徙动校正')
    args = parser.parse_args()
    name = 'off' if args.no_rcmc else 'on'
    amplitude = focus(not args.no_rcmc)
    out = HERE/'outputs'
    out.mkdir(exist_ok=True)
    np.save(out/f'{name}.npy', amplitude)
    # 两种方案共用 18 至 85 dB 的显示范围。测量须使用未裁剪的线性幅度。
    db = 20*np.log10(np.maximum(amplitude, 1e-8))
    image = np.uint8(np.clip((db-18.) / (85.-18.), 0., 1.) * 255)
    Image.fromarray(image).save(out/f'{name}.png')
    print(f'RCMC {name}，距离 × 方位 = {amplitude.shape}，结果在 {out}')
    # 学生任务：在两种结果的同一窗口比较局部幅度对比度和方位剖面。
    # 应用相同像素范围并记录坐标，避免整幅图边缘的不完整孔径区。


if __name__ == '__main__':
    main()
