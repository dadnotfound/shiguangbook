"""输出模块 — JSON 序列化与飞书 Markdown 生成"""
import os
import json
from datetime import datetime, timezone, timedelta

CST = timezone(timedelta(hours=8))

_LABEL_MAP = {
    "tone": "色调", "shot": "景别", "setting": "场景",
    "mood": "情绪", "people": "人数", "scene_type": "场景类型"
}

def save_sidecar_json(image_path: str, result: dict, output_dir: str = None) -> str:
    base_name = os.path.splitext(os.path.basename(image_path))[0]
    json_name = f"{base_name}.json"
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)
        json_path = os.path.join(output_dir, json_name)
    else:
        json_path = os.path.join(os.path.dirname(image_path) or '.', json_name)
    record = {
        "image": os.path.basename(image_path),
        "source": {
            "type": "local",
            "path": os.path.abspath(image_path)
        },
        "description": result.get("description", ""),
        "tags": result.get("tags", {}),
        "analyzed_at": datetime.now(CST).isoformat(),
        "model": "glm-4v"
    }
    if result.get("error"):
        record["error"] = result["error"]
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(record, f, ensure_ascii=False, indent=2)
    return json_path

def generate_feishu_markdown(result: dict) -> str:
    lines = []
    desc = result.get("description", "") or "（无数据）"
    lines.append("> 🎬 **场景描述**")
    lines.append(f"> {desc}")
    lines.append("")
    tags = result.get("tags", {})
    lines.append("| 维度 | 标签 |")
    lines.append("|------|------|")
    if tags:
        for key, value in tags.items():
            label = _LABEL_MAP.get(key, key)
            lines.append(f"| {label} | {value} |")
    else:
        lines.append("| — | 无数据 |")
    lines.append("")
    return "\n".join(lines)
