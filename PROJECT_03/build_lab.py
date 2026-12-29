"""使用两对已下载的训练切片生成本地交互页面。"""
import base64

import numpy as np

from water import HERE, inventory, load_pair


def encode(row):
    vv, _, label, valid = load_pair(row, check_hash=True)
    # 使用 0.5 dB 量化并保留下溢位，用 66 个值分别编码非水体和水体。
    code = np.clip(np.floor(2 * np.nan_to_num(vv)) + 65, 0, 65).astype("uint8")
    code[label == 1] += 66
    code[~valid] = 132
    return base64.b64encode(code.tobytes()).decode("ascii")


def main():
    html = (HERE / "lab_template.html").read_text(encoding="utf-8")
    rows = {r["image"]: r for r in inventory() if r["split"] == "train"}
    for placeholder, chip in [("__INDIA__", "India_285297"), ("__PARAGUAY__", "Paraguay_721886")]:
        try:
            payload = encode(rows[chip + "_S1Hand.tif"])
        except (FileNotFoundError, ValueError) as exc:
            raise SystemExit(f"请先运行 python download.py。{exc}") from exc
        html = html.replace(placeholder, payload)
    out = HERE / "outputs" / "水体阈值实验.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(html, encoding="utf-8")
    print("请在本机浏览器打开", out)


if __name__ == "__main__":
    main()
