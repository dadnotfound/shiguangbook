#!/usr/bin/env python3
"""本地文件夹图片分析脚本

用法:
    python3 analyze_local.py /path/to/images --config ../config.yaml
    python3 analyze_local.py /path/to/images --output /out/dir --recursive --limit 10
"""

import os
import sys
import argparse
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent
sys.path.insert(0, str(SKILL_DIR))

import yaml
from lib.image_utils import list_images
from lib.vision import analyze_image
from lib.output import save_sidecar_json


def main():
    parser = argparse.ArgumentParser(
        description="分析本地文件夹中的图片，生成旁车 JSON"
    )
    parser.add_argument("dir", help="图片文件夹路径")
    parser.add_argument(
        "--config", default=str(SKILL_DIR / "config.yaml"),
        help="配置文件路径 (默认: ../config.yaml)"
    )
    parser.add_argument(
        "--output", default=None,
        help="JSON 输出目录 (默认: 与图片同目录)"
    )
    parser.add_argument("--recursive", action="store_true", help="递归扫描子目录")
    parser.add_argument("--overwrite", action="store_true", help="覆盖已有的分析 JSON")
    parser.add_argument("--limit", type=int, default=0, help="限制分析图片数量 (0=不限制)")
    parser.add_argument("--dry-run", action="store_true", help="仅列出图片，不分析")
    args = parser.parse_args()

    config_path = os.path.expanduser(args.config)
    if not os.path.isfile(config_path):
        print(f"错误: 配置文件不存在: {config_path}")
        sys.exit(1)
    with open(config_path) as f:
        config = yaml.safe_load(f)

    image_dir = os.path.expanduser(args.dir)
    if not os.path.isdir(image_dir):
        print(f"错误: 目录不存在: {image_dir}")
        sys.exit(1)

    images = list_images(image_dir, recursive=args.recursive)
    if not images:
        print("未找到图片文件。")
        return

    print(f"找到 {len(images)} 张图片")

    if args.dry_run:
        for img in images:
            print(f"  {img}")
        return

    to_analyze = []
    skipped = 0
    for img in images:
        json_path = os.path.splitext(img)[0] + ".json"
        if os.path.exists(json_path) and not args.overwrite:
            skipped += 1
        else:
            to_analyze.append(img)

    if skipped > 0:
        print(f"跳过 {skipped} 张已有分析的图片（--overwrite 可覆盖）")

    if args.limit > 0:
        to_analyze = to_analyze[:args.limit]

    if not to_analyze:
        print("没有需要分析的图片。")
        return

    print(f"分析 {len(to_analyze)} 张图片...")

    success = 0
    failed = 0
    for i, img_path in enumerate(to_analyze, 1):
        name = os.path.basename(img_path)
        print(f"[{i}/{len(to_analyze)}] {name} ... ", end="", flush=True)
        result = analyze_image(img_path, config)
        if result.get("error"):
            print(f"失败: {result['error']}")
            failed += 1
        else:
            print("完成")
            success += 1
        save_sidecar_json(img_path, result, output_dir=args.output)

    print(f"\n完成: {success} 成功, {failed} 失败, {skipped} 跳过")


if __name__ == "__main__":
    main()
