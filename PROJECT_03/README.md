# PROJECT 03 · SAR 图像解译

[本题任务书](TASK.md) · [返回选题](../README.md)

**暗区都是水吗？** 从 Sentinel-1 两种极化的影像出发，沿着一段水体边界找出误报与漏报，再检验加入 VH 通道能否改善原来的 VV 阈值判读。

## 运行实验

建议使用 Python 3.11 或 3.12。在本目录打开终端，依次运行以下命令。

```bash
python -m pip install -r requirements.txt
python download.py
python build_lab.py
python water.py --check
```

1. `download.py` 只用 Python 标准库，从原站取回 27 对 GeoTIFF，共约 45.4 MB。每份文件最多尝试三次，核验 SHA-256 后才保存。中断后重新运行即可，已有且正确的文件会跳过。
2. 用浏览器打开生成的 `outputs/水体阈值实验.html`。在印度和巴拉圭两幅训练切片上拖动滑块，观察从 −17 dB 调到 −13 dB 后哪些区域改变了分类。仓库中的 `lab_template.html` 是空模板，不能单独使用。
3. `water.py --check` 检查训练与验证数据并运行单极化基线。在 `outputs/water_-17dB/valid/metrics.csv` 中查看最后一行 `TOTAL`。同目录的对照图从左到右依次为 VV、VH、人工标注、预测、误差图。青色为正确水体，橙色为误报，粉色为漏报，深蓝为正确非水体，灰色为忽略区。

如果已有课程实验包，可把其中 `Sen1Floods11/S1Hand` 和 `Sen1Floods11/LabelHand` 两个目录复制到本题的 `Sen1Floods11/` 下，运行 `python download.py --check-only` 离线核对，随后直接执行后两条命令。

## 设计对照

- 查看训练样本的 VH 分布。把 `water.py` 复制成 `dual.py`，在 `predict()` 内保持 VV 阈值不变，加入一个 VH 条件。说明为何要求两项同时成立，或为何满足任一项即可。预测只能使用雷达影像。
- 在验证组上执行 `python dual.py --check`，至少对照两种候选 VH 阈值。每次运行前另存上轮结果，以免同名输出被替换。记录阈值和水体 IoU，确定最终规则。
- 锁定规则后再运行下面两条命令，普通测试组和玻利维亚组分别报告。保留一处误报和一处漏报的图号、像素位置以及 VV、VH 读数。

```bash
python water.py --final --check
python dual.py --final --check
```

每幅图为 512 × 512 像元。输入是 dB 值，人工标签中 1 表示水体，0 表示非水体。标签为 −1 或任一波段非有限的像元不计分。保留有效的无水样本，先按组累加混淆计数，再计算指标。分母为零时指标未定义。一次观测中的水体可能包含常年水面，不能据此计算新增淹没面积。

## 教学子集与来源

[课程清单](Sen1Floods11/manifest.csv)记录了文件名、分组和校验值。按 [Sen1Floods11 v1.1 官方划分](https://github.com/cloudtostreet/Sen1Floods11/blob/master/docs/README.md) 中各 CSV 的顺序选择同名的 S1Hand 影像和 LabelHand 人工标签。

| 分组 | 选取方式 | 对数 |
| --- | --- | ---: |
| train | 加纳、印度、巴拉圭各取前 4 对 | 12 |
| valid | 上述三地各取前 2 对，跳过全为忽略标签的 Ghana_5079 后顺延 | 6 |
| test | 上述三地各取前 2 对 | 6 |
| bolivia | 取玻利维亚组前 3 对 | 3 |

数据由 [Cloud to Street](https://github.com/cloudtostreet/Sen1Floods11) 提供。官方目录将[影像](https://storage.googleapis.com/sen1floods11/v1.1/catalog/sen1floods11_hand_labeled_source/collection.json)和[标签](https://storage.googleapis.com/sen1floods11/v1.1/catalog/sen1floods11_hand_labeled_label/collection.json)的许可均标为 `proprietary`。仓库只提供课程清单和处理代码。下载的影像、标签及包含样本的本地页面请留在本机，另行公开前请核实授权。

汇报请引用 Bonafilia, D., Tellman, B., Anderson, T., & Issenberg, E. (2020). [Sen1Floods11: A Georeferenced Dataset to Train and Test Deep Learning Flood Algorithms for Sentinel-1](https://openaccess.thecvf.com/content_CVPRW_2020/html/w11/Bonafilia_Sen1Floods11_A_Georeferenced_Dataset_to_Train_and_Test_Deep_Learning_CVPRW_2020_paper.html). IEEE/CVF CVPR Workshops.
