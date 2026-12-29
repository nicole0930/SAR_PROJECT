# PROJECT 02　SAR 目标识别

[本题任务书](TASK.md) · [返回选题](../README.md)

用相同的十类样本对比两种特征，观察最容易混淆的目标有没有发生变化。

## 第一次运行

先在本目录执行下面的命令，解压课程样本。若已存在 `soc/train` 和 `soc/test`，可跳过此步。

    python -m zipfile -e soc.zip .

在 starter.py 所在目录打开终端。建议使用 Python 3.12，依赖为 NumPy 和 Pillow。已有这两个库可以跳过安装。

    python -m pip install -r requirements.txt
    python starter.py


## 材料

soc/train 和 soc/test 存放本题用的十类 MSTAR 灰度切片。不要将文件名、路径、原图尺寸或类别目录作为特征。保持程序中的类别顺序、随机种子 42 和 96 × 96 中心裁剪不变。标签只用于拟合与计分。
开发阶段只使用原 train，程序按类留出约 20% 做验证。核对拟合 2196 张，验证 551 张。outputs/val 里的 split.csv 记录样本分组，行列顺序见 confusion.csv，逐张预测见 predictions.csv。图像路径相对于 soc。重复运行会更新同名结果。

## 自己的实验

1. 首先将 starter.py 复制为 method_b.py，在副本中改写 feature()。可使用分块梯度方向、局部对比度或自选的特征。只改表示方式，分类器仍用欧氏距离最近类中心。若需用样本做标准化拟合，只能从当前拟合集估计参数。
2. 运行 python method_b.py，对比 outputs/method_b/val 与 outputs/val。核对 split.csv 是否完全相同。自行计算宏平均 F1，检查一类的召回率。挑选错误样本时从验证集分析原因。
3. 在完成方法选择后，分别运行一次

    python starter.py --test
    python method_b.py --test

两者用原 train 的全部 2747 张拟合，在原 test 的 2425 张上评估。不得使用测试集反复调参。
4. 将两种方法的结果做成对照表，保留代码、参数、分组清单和原始输出。汇报时应能说明改动对应的代码，以及哪一项证据支持你的结论。

## 数据引用

MSTAR Public Release，课程镜像中的 soc 子集。原许可文本见 MSTAR_LICENSE.txt。仅用于本课程的非商业教学与研究，引用时请注明来源。该数据的各类训练和测试样本来自相同目标序列号，结论范围请据此说明。
参考文献　Ross et al. (1998). Standard SAR ATR evaluation experiments using the MSTAR public release data set. Proc. SPIE 3370, 566–573.

课程数据来自 [omae11 的 MSTAR 教学镜像](https://github.com/omae11/MSTAR-dataset)。请保留 [MSTAR 镜像许可声明](MSTAR_LICENSE.txt)，仅用于非商业教学和研究。文献 [Ross et al., 1998](https://doi.org/10.1117/12.321859)。
