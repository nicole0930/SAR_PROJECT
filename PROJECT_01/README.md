# PROJECT 01　SAR 成像

[本题任务书](TASK.md) · [返回选题](../README.md)

在同一片海面上，用一处亮点检验距离徙动校正的作用。

## 第一次运行

在 focus.py 所在目录打开终端。建议使用 Python 3.12，已安装 NumPy 和 Pillow 时可跳过安装。若用 Python 作图，也可自行安装 matplotlib。

    python -m pip install -r requirements.txt
    python focus.py
    python focus.py --no-rcmc

两次分别开启、关闭距离徙动校正。outputs 下的 on 和 off 各有 .png 和 .npy。PNG 是统一色标的显示图，.npy 是线性幅度，行对应距离，列对应方位，形状为 2048 × 1536。重跑会更新同名文件。

## 材料

echo.npz 是从本课程的 RADARSAT-1 文件 DAT_01.001 中提取的 English Bay 第 1 块，原始方位行号 7769–9304、距离单元 1050–3097，均从 1 开始。无需原始大文件或其他项目。
数组 iq 的排列为方位、距离、I/Q 两通道，形状为 1536 × 2048 × 2，存储解码后的有符号量化值。agc_db 记录逐行增益信息。focus.py 读取复回波，补偿相对增益并以参考斜距近似处理该块。输出是未做地理编码、未辐射定标的局部斜距图像。
本项目按程序中的 I+jQ 约定构造下调频参考信号。方位频率移到基带后，程序用 −7056 Hz 的绝对中心参与几何计算。两次运行只改变距离徙动校正开关。参考程序为教学近似，请说明其适用范围。

## 自己的实验

1. 从 focus.py 中找到方位移频、距离匹配滤波、徙动校正和方位匹配滤波。在移频后方位频率 fa = −400 Hz、+400 Hz 处，用代码中的 delta_r 及 DR 表达式计算距离位移和采样数。delta_r 表示相对中心的距离偏移，校正时应抵消该偏移。
2. 另建 analysis.py。可用以下方式读入，不要从截断后的显示图取测量值。

    import numpy as np
    on = np.load('outputs/on.npy')
    off = np.load('outputs/off.npy')
    a = on[760:880, 810:930]
    b = off[760:880, 810:930]

上述示例窗口为 120 × 120 像素。Python 从 0 计数，切片不包含右端点。可以选别的亮点，但同一组对照要用相同的行列范围。再自选一个包含不同地物纹理的窗口。
3. 计算两个窗口在开、关校正时的线性幅度对比度，采用总体标准差（ddof=0）除以均值。在第一处窗口内固定一条穿过亮点的距离行，沿方位列叠画两条幅度剖面。写明取样位置、坐标、单位和归一化方式。如果分别归一化到各自峰值，曲线只能比较形状。
4. 汇报应能解释一项原理、展示亲自计算的数据并分析局限。亮斑可能有自身结构或运动，不能仅凭其表观宽度推断传感器的真实分辨率。

## 数据来源

本实验使用 Canadian Space Agency 提供的 RADARSAT-1 原始回波，课程预处理包括解码和截取 English Bay 局部数据。参见[加拿大航天局数据说明](https://www.asc-csa.gc.ca/eng/satellites/radarsat1/data-access.asp)和 [Cumming 与 Wong 教材配套资料](https://sar.ece.ubc.ca/SAR_Book/)。

Contains information licensed under the [Open Government Licence – Canada](https://open.canada.ca/en/open-government-licence-canada).
