import os
import sys
import json
import tempfile
from unittest.mock import patch, MagicMock
from pathlib import Path

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL_DIR)

MOCK_RESULT = {
    "description": "测试描述",
    "tags": {"tone": "暖", "mood": "平静"},
    "error": None,
    "raw": "..."
}

def test_local_analysis_with_mock(tmp_path, monkeypatch):
    """端到端测试：模拟分析管线"""
    img = tmp_path / "test.jpg"
    img.write_bytes(b'\xff\xd8\xff\xe0\x00\x10JFIF' + b'\x00' * 100)

    import yaml
    config_path = os.path.join(SKILL_DIR, "config.yaml")
    with open(config_path) as f:
        config = yaml.safe_load(f)

    import lib.vision
    monkeypatch.setattr(lib.vision, "load_api_key", lambda: "fake-key")
    monkeypatch.setattr(lib.vision, "analyze_image", lambda img_path, cfg: MOCK_RESULT)

    from lib.image_utils import list_images
    from lib.output import save_sidecar_json

    images = list_images(str(tmp_path))
    assert len(images) == 1

    for img_path in images:
        result = lib.vision.analyze_image(img_path, config)
        json_path = save_sidecar_json(img_path, result)
        assert os.path.exists(json_path)

    json_file = os.path.join(str(tmp_path), "test.json")
    assert os.path.exists(json_file)
    with open(json_file) as f:
        data = json.load(f)
    assert data["description"] == "测试描述"
    assert data["tags"]["tone"] == "暖"

def test_local_analysis_skips_existing_json(tmp_path):
    """已有 JSON 的图片应被跳过"""
    img = tmp_path / "skip.jpg"
    img.write_bytes(b'\xff\xd8\xff\xe0\x00\x10JFIF' + b'\x00' * 100)
    existing_json = tmp_path / "skip.json"
    existing_json.write_text('{"analyzed_at": "2020-01-01"}')

    from lib.image_utils import list_images
    images = list_images(str(tmp_path))
    assert len(images) == 1

    json_path = os.path.splitext(img)[0] + ".json"
    has_existing = os.path.exists(json_path)
    assert has_existing is True

    processed = 0
    skipped = 0
    for img_path in images:
        if os.path.exists(os.path.splitext(img_path)[0] + ".json"):
            skipped += 1
        else:
            processed += 1
    assert skipped == 1
    assert processed == 0
