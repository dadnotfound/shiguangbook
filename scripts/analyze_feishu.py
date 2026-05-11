#!/usr/bin/env python3
"""飞书文档图片分析脚本

用法:
    python3 analyze_feishu.py <飞书文档URL或token> --movie "电影名"
    python3 analyze_feishu.py <飞书文档URL或token> --movie "电影名" --dry-run
"""

import os
import re
import sys
import json
import argparse
import subprocess
import tempfile
import shutil
from pathlib import Path
from urllib.parse import urlparse

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent
sys.path.insert(0, str(SKILL_DIR))

import yaml
from lib.image_utils import download_image
from lib.vision import analyze_image
from lib.output import save_sidecar_json, generate_feishu_markdown


def extract_doc_token(url_or_token: str) -> str:
    if url_or_token.startswith("http"):
        parsed = urlparse(url_or_token)
        path = parsed.path.strip("/")
        parts = path.split("/")
        if "docs" in parts:
            idx = parts.index("docs")
            if idx + 1 < len(parts):
                return parts[idx + 1]
    return url_or_token


def read_doc_markdown(doc_token: str) -> str:
    env = os.environ.copy()
    env.setdefault("LARK_CLI_NO_PROXY", "1")
    result = subprocess.run(
        ["lark-cli", "doc", "get", doc_token],
        capture_output=True, text=True, timeout=30, env=env
    )
    if result.returncode != 0:
        raise RuntimeError(f"lark-cli failed: {result.stderr.strip()}")
    return result.stdout


def extract_image_tokens(markdown: str) -> list:
    pattern = r'<image\s+token="([^"]+)"[^>]*/>'
    return re.findall(pattern, markdown)


def download_feishu_image(token: str, dest_dir: str) -> str:
    env = os.environ.copy()
    env.setdefault("LARK_CLI_NO_PROXY", "1")
    dest_path = os.path.join(dest_dir, f"{token}.png")
    subprocess.run(
        ["lark-cli", "doc", "image", "download", token, "--output", dest_path],
        capture_output=True, text=True, timeout=30, env=env, check=True
    )
    return dest_path


def update_doc_markdown(doc_token: str, markdown: str):
    env = os.environ.copy()
    env.setdefault("LARK_CLI_NO_PROXY", "1")
    with tempfile.NamedTemporaryFile(mode='w', suffix='.md', delete=False) as f:
        f.write(markdown)
        tmp_path = f.name
    try:
        subprocess.run(
            ["lark-cli", "doc", "update", doc_token, "--file", tmp_path],
            capture_output=True, text=True, timeout=30, env=env, check=True
        )
    finally:
        os.unlink(tmp_path)


def insert_analysis_after_image(markdown: str, token: str, feishu_md: str) -> str:
    pattern = rf'(<image\s+token="{re.escape(token)}"\s*/>)'
    replacement = rf'\1\n\n{feishu_md}\n'
    return re.sub(pattern, replacement, markdown, count=1)


def main():
    parser = argparse.ArgumentParser(
        description="分析飞书文档中的图片，生成场景描述和标签"
    )
    parser.add_argument("doc", help="飞书文档 URL 或 token")
    parser.add_argument("--movie", required=True, help="电影名称（用于输出目录）")
    parser.add_argument(
        "--config", default=str(SKILL_DIR / "config.yaml"),
        help="配置文件路径"
    )
    parser.add_argument("--dry-run", action="store_true", help="仅分析不写回飞书")
    parser.add_argument("--force", action="store_true", help="强制重新分析已有 JSON 的图片")
    args = parser.parse_args()

    config_path = os.path.expanduser(args.config)
    if not os.path.isfile(config_path):
        print(f"错误: 配置文件不存在: {config_path}")
        sys.exit(1)
    with open(config_path) as f:
        config = yaml.safe_load(f)

    doc_token = extract_doc_token(args.doc)
    print(f"文档 token: {doc_token}")

    print("读取文档...")
    try:
        markdown = read_doc_markdown(doc_token)
    except RuntimeError as e:
        print(f"错误: {e}")
        sys.exit(1)

    image_tokens = extract_image_tokens(markdown)
    print(f"找到 {len(image_tokens)} 张图片")

    if not image_tokens:
        print("文档中没有图片。")
        return

    temp_dir = os.path.expanduser(config["feishu"]["temp_dir"])
    output_base = os.path.expanduser(config["feishu"]["output_base"])
    movie_dir = os.path.join(output_base, args.movie)
    os.makedirs(temp_dir, exist_ok=True)
    os.makedirs(movie_dir, exist_ok=True)

    success = 0
    failed = 0
    skipped = 0

    for i, token in enumerate(image_tokens, 1):
        img_name = f"image_{i:03d}.png"
        json_path = os.path.join(movie_dir, f"image_{i:03d}.json")

        if os.path.exists(json_path) and not args.force:
            print(f"[{i}/{len(image_tokens)}] {img_name} ... 跳过（已有 JSON）")
            skipped += 1
            continue

        print(f"[{i}/{len(image_tokens)}] {img_name} ... ", end="", flush=True)

        try:
            img_path = download_feishu_image(token, temp_dir)
            result = analyze_image(img_path, config)

            if result.get("error"):
                print(f"失败: {result['error']}")
                failed += 1
            else:
                print("完成")
                success += 1

            save_sidecar_json(img_path, result, output_dir=movie_dir)

            if not args.dry_run and not result.get("error"):
                feishu_md = generate_feishu_markdown(result)
                markdown = insert_analysis_after_image(markdown, token, feishu_md)

            if os.path.exists(img_path):
                os.unlink(img_path)

        except Exception as e:
            print(f"异常: {e}")
            failed += 1

    if not args.dry_run and success > 0:
        print("写回飞书文档...")
        try:
            update_doc_markdown(doc_token, markdown)
            print("文档已更新。")
        except Exception as e:
            print(f"写回失败: {e}")

    try:
        shutil.rmtree(temp_dir, ignore_errors=True)
    except Exception:
        pass

    print(f"\n完成: {success} 成功, {failed} 失败, {skipped} 跳过")
    if not args.dry_run:
        print(f"本地 JSON: {movie_dir}")


if __name__ == "__main__":
    main()
