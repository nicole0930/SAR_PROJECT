"""按 manifest.csv 从 Sen1Floods11 官方存储桶下载 27 对雷达影像和手工标签。"""
import argparse
import csv
import hashlib
from http.client import HTTPException
from pathlib import Path
import re
import sys
import tempfile
import time
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent / "Sen1Floods11"
BASE = "https://storage.googleapis.com/sen1floods11/v1.1/data/flood_events/HandLabeled/"
LAYERS = (("image", "S1Hand"), ("label", "LabelHand"))


def inventory():
    with (ROOT / "manifest.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if len(rows) != 27 or len({r["image"] for r in rows}) != 27:
        raise ValueError("教学清单应含 27 对互不重复的文件")
    for row in rows:
        if row["label"] != row["image"].replace("_S1Hand", "_LabelHand"):
            raise ValueError("影像与标签编号不对应")
        for key, layer in LAYERS:
            name, checksum = row[key], row[key + "_sha256"]
            if not re.fullmatch(r"[A-Za-z]+_\d+_" + layer + r"\.tif", name):
                raise ValueError(f"清单中的文件名有误 {name!r}")
            if not re.fullmatch(r"[a-f0-9]{64}", checksum):
                raise ValueError(f"清单中的 SHA-256 有误 {name}")
            yield layer, name, checksum


def download_one(layer, name, expected, check_only=False):
    path = ROOT / layer / name
    if path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == expected:
        return "校验通过，跳过"
    if check_only:
        raise ValueError("文件缺失或 SHA-256 不符")

    path.parent.mkdir(parents=True, exist_ok=True)
    url = BASE + layer + "/" + name
    for attempt in range(1, 4):
        try:
            with urlopen(url, timeout=45) as response:
                data = response.read()
            if hashlib.sha256(data).hexdigest() != expected:
                raise ValueError("下载内容的 SHA-256 不符")
            break
        except (OSError, HTTPException, ValueError) as exc:
            if attempt == 3:
                raise
            print(f"{name} 第 {attempt} 次下载失败，稍后重试。{exc}", file=sys.stderr)
            time.sleep(2 ** attempt)

    # 文件核对无误才放入正式目录，网络中断不会覆盖本地原文件。
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        staged = Path(tmp) / name
        staged.write_bytes(data)
        staged.replace(path)
    return "下载并校验完成"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-only", action="store_true", help="仅核验本地文件，不联网")
    args = parser.parse_args()
    files = list(inventory())
    errors = []
    for index, (layer, name, digest) in enumerate(files, start=1):
        try:
            status = download_one(layer, name, digest, args.check_only)
        except (OSError, HTTPException, ValueError) as exc:
            errors.append(name)
            status = f"未通过。{exc}"
        print(f"[{index:02d}/{len(files)}] {name}  {status}", flush=True)
    if errors:
        sys.exit(f"{len(errors)} 个文件未通过校验。请检查网络或本地目录后重新运行 python download.py。")
    print("27 对影像与标签已就绪。可运行 python build_lab.py 或 python water.py --check。")


if __name__ == "__main__":
    main()
