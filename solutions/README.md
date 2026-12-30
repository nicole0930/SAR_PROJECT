# SAR 课程项目参考答案

[返回课程首页](../README.md)

四份答案都给出了实验步骤、计算代码、对照结果、选做实验和课堂追问。每道题给出一种可复现的做法。自选窗口、图像特征或判水规则变了，结果也可能变化。核对时先确认输入和计算条件。

| 参考解答 | 本次实验得到了什么结果？ | 复现脚本 |
| --- | --- | --- |
| [01 · SAR 成像](PROJECT_01/README.md) | 校正前后亮点峰位相同。第 818 行中心五列的能量占比从 26.61% 升至 97.75%。 | [solve.py](PROJECT_01/solve.py) |
| [02 · SAR 目标识别](PROJECT_02/README.md) | 新特征将测试准确率从 45.61% 提高到 51.55%，但 BMP2 召回率从 32.31% 降到 28.72%。 | [solve.py](PROJECT_02/solve.py) |
| [03 · SAR 图像解译](PROJECT_03/README.md) | 加入 VH 判据后，水体 IoU 在普通组从 0.6836 降至 0.6252，在玻利维亚组从 0.4603 升至 0.8407。 | [solve.py](PROJECT_03/solve.py) |
| [04 · GNSS-SAR 仿真](PROJECT_04/README.md) | 地面后向改为前向后，水平线上达到 −3 dB 的点数从 11 降至 7，二维窗口内却从 32 增至 131。 | [solve.py](PROJECT_04/solve.py) |

## 复现一题

在仓库根目录打开终端，只运行所选题目对应的命令。代码使用原题依赖，建议使用 Python 3.11 或 3.12。例题的结果表和图在各自的 `results/` 目录，重新运行会更新同名文件。

### 01　成像

```bash
python -m pip install -r PROJECT_01/requirements.txt
python solutions/PROJECT_01/solve.py
```

先看[同一视野的成像对照](PROJECT_01/results/comparison.png)，再用[逐列幅度](PROJECT_01/results/profile.csv)核算能量占比。两次成像只切换距离徙动校正。

### 02　目标识别

```bash
python -m pip install -r PROJECT_02/requirements.txt
python solutions/PROJECT_02/solve.py
```

脚本自动在临时目录解压课程样本。对照[验证与测试汇总](PROJECT_02/results/summary.csv)和[测试混淆矩阵](PROJECT_02/results/confusion.png)，按真实类别逐行核查误判去向。带样本的特征对照图和逐张预测在本机的 `solutions/PROJECT_02/results/outputs/` 生成。

### 03　图像解译

```bash
python -m pip install -r PROJECT_03/requirements.txt
python PROJECT_03/download.py
python solutions/PROJECT_03/solve.py
```

[分组指标](PROJECT_03/results/metrics.csv)和[误报、漏报坐标](PROJECT_03/results/points.csv)可直接查看。含原始影像或人工标注的对照图在本机的 `solutions/PROJECT_03/outputs/` 生成。已有 27 对课程数据时，可按[解答中的说明](PROJECT_03/README.md)指定存放位置，跳过下载。

### 04　导航卫星信号与成像仿真

```bash
python -m pip install -r PROJECT_04/requirements.txt
python solutions/PROJECT_04/solve.py
```

先用[重算剖面](PROJECT_04/results/bp.csv)核对机载后向成像，再结合[地面观测对照图](PROJECT_04/results/ground.png)和[两点连线上的采样结果](PROJECT_04/results/links.csv)解释条带现象。
