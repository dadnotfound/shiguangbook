import os
import sys
import json
import tempfile

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL_DIR)

from lib.output import save_sidecar_json, generate_feishu_markdown

SAMPLE_RESULT = {
    "description": "一个温暖的午后，阳光透过树叶洒在地面。",
    "tags": {
        "tone": "暖",
        "shot": "中景",
        "setting": "室外日景",
        "mood": "平静",
        "people": "单人",
        "scene_type": "城市街头"
    }
}

SAMPLE_ERROR_RESULT = {
    "description": "",
    "tags": {},
    "error": "API timeout after 3 retries"
}

def test_save_sidecar_json_same_dir(tmp_path):
    img = tmp_path / "demo.jpg"
    img.write_text("fake image data")
    path = save_sidecar_json(str(img), SAMPLE_RESULT)
    assert path.endswith(".json")
    assert os.path.exists(path)
    with open(path) as f:
        data = json.load(f)
    assert data["image"] == "demo.jpg"
    assert data["description"] == SAMPLE_RESULT["description"]
    assert data["tags"] == SAMPLE_RESULT["tags"]
    assert "analyzed_at" in data
    assert data["model"] == "glm-4v"

def test_save_sidecar_json_output_dir(tmp_path):
    img = tmp_path / "photo.png"
    img.write_text("fake")
    out_dir = tmp_path / "analysis"
    out_dir.mkdir()
    path = save_sidecar_json(str(img), SAMPLE_RESULT, output_dir=str(out_dir))
    assert str(out_dir) in path
    assert os.path.exists(path)

def test_save_sidecar_json_error_result(tmp_path):
    img = tmp_path / "corrupt.jpg"
    img.write_text("bad data")
    path = save_sidecar_json(str(img), SAMPLE_ERROR_RESULT)
    with open(path) as f:
        data = json.load(f)
    assert data["error"] == SAMPLE_ERROR_RESULT["error"]
    assert data["description"] == ""

def test_generate_feishu_markdown():
    md = generate_feishu_markdown(SAMPLE_RESULT)
    assert "场景描述" in md
    assert SAMPLE_RESULT["description"] in md
    assert "| 维度 | 标签 |" in md
    assert "暖" in md
    assert "中景" in md
    assert "室外日景" in md

def test_generate_feishu_markdown_empty():
    empty = {"description": "", "tags": {}}
    md = generate_feishu_markdown(empty)
    assert "场景描述" in md
