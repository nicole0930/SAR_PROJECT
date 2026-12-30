# SAR_PROJECT · 合成孔径雷达课程实验

从回波聚焦到目标识别、图像解译和导航卫星成像，四个项目各自独立。请选择一个问题，先看任务书，再按同一行的运行指南完成实验。

| 选题 | 课堂上要回答的问题 | 数据与运行指南 |
| --- | --- | --- |
| [01 · SAR 成像](PROJECT_01/TASK.md) | 距离徙动校正能让同一处海面亮点更清晰吗？ | [RADARSAT-1 实测回波](PROJECT_01/README.md) |
| [02 · SAR 目标识别](PROJECT_02/TASK.md) | 换一种特征能否减少一对易混类别的误判？ | [MSTAR 十类目标，共 5,172 张](PROJECT_02/README.md) |
| [03 · SAR 图像解译](PROJECT_03/TASK.md) | 暗区都是水吗？加入 VH 极化后误报与漏报如何变化？ | [Sen1Floods11，27 对影像与标注](PROJECT_03/README.md) |
| [04 · 导航卫星信号分析与 GNSS-SAR 仿真](PROJECT_04/TASK.md) | 同样五个点，为什么有时会连成条带？ | [GPS C/A 码、历书与四幅 BP 仿真图](PROJECT_04/README.md) |

**[四题参考答案与复现代码](solutions/README.md)**　可直接查看 [成像](solutions/PROJECT_01/README.md)、[目标识别](solutions/PROJECT_02/README.md)、[图像解译](solutions/PROJECT_03/README.md) 和 [GNSS-SAR 仿真](solutions/PROJECT_04/README.md) 的计算过程、结果表和课堂追问。建议先独立实验，再对照相同参数下的结果。

## 运行一个实验

用 **Code → Download ZIP** 下载并完整解压，或使用 Git 克隆仓库。建议使用 Python 3.11 或 3.12。只需进入所选题目的目录，安装该目录中的依赖。以第一题为例，先在仓库根目录打开终端。

```bash
cd PROJECT_01
python -m pip install -r requirements.txt
python focus.py
python focus.py --no-rcmc
```

- 01 和 04 的输入数据已放在相应目录。04 用 Python 复现一条成像剖面，同时保留原始 MATLAB 结果供比对。
- 02 在题目目录运行 `python -m zipfile -e soc.zip .` 解压样本，然后运行 `python starter.py`。
- 03 运行 `python download.py` 从数据提供方下载并逐份校验，再运行 `python build_lab.py` 生成本地交互页面，最后运行 `python water.py --check`。已有课程样本时可以[离线核对](PROJECT_03/README.md)。
- 每题的示例程序把输出保存在自己的 `outputs/` 目录。再次运行会更新同名结果，请单独保存每次实验的参数、关键图表和个人修改。

## 课堂汇报

**2027 年 1 月 5 日，个人或小组四选一。** 每位同学只参加一个项目，每组共同汇报一次。建议准备 5 至 6 页幻灯片，讲解 6 分钟，答疑 2 分钟。

用 1 分钟说明问题，2 分钟说清做法，3 分钟展示结果和分析。至少用一张对照图和一张结果表回答问题，并指出一个局限。请带好演示文稿、代码、关键参数和原始结果，注明参考来源和自己完成的部分。小组成员请说明分工。

| 评分项 | 核对内容 | 分值 |
| --- | --- | ---: |
| 问题与原理 | 说明研究问题及预期变化的物理或数学依据 | 20 |
| 实验设计 | 保持对照公平，记录参数、处理步骤与独立改动 | 30 |
| 结果与分析 | 用数据和图像支撑结论，分析反例和局限 | 30 |
| 表达与答辩 | 图表可读，解释清楚，个人贡献明确 | 20 |

## 数据来源与使用范围

各题的数据沿用各自的来源说明与使用条件。

- [加拿大航天局 RADARSAT-1](https://www.asc-csa.gc.ca/eng/satellites/radarsat1/data-access.asp) 的回波片段经过解码、裁切。Contains information licensed under the [Open Government Licence – Canada](https://open.canada.ca/en/open-government-licence-canada).
- [MSTAR 教学镜像](https://github.com/omae11/MSTAR-dataset) 的切片仅用于非商业研究和教育。请保留[许可声明](PROJECT_02/MSTAR_LICENSE.txt)，引用 MSTAR Public Release 及 [Ross 等人的论文](https://doi.org/10.1117/12.321859)。
- [Sen1Floods11](https://github.com/cloudtostreet/Sen1Floods11) 提供原始影像和人工标签。仓库提供[样本清单](PROJECT_03/Sen1Floods11/manifest.csv)与下载程序，原站许可及论文见[数据说明](PROJECT_03/README.md)。
- [GNSS-SAR 仿真](PROJECT_04/README.md)使用课程中的卫星历书、教学码片序列和五点场景结果。统计请使用随附矩阵及其物理坐标。
