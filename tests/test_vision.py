import os
import sys
import json
import tempfile

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL_DIR)

from lib.vision import build_prompt, parse_vision_response

SAMPLE_CONFIG = {
    "tags": {
        "tone": {"label": "色调", "options": ["暖", "冷"]},
        "mood": {"label": "情绪", "options": ["平静", "紧张"]},
    },
    "prompt": {
        "system": "你是一个视觉分析专家。",
        "user_template": "分析图片，输出JSON。标签维度: {tag_schema}"
    },
    "model": {
        "api_base": "https://open.bigmodel.cn/api/paas/v4",
        "model": "glm-4v",
        "temperature": 0.3,
        "max_tokens": 1024,
        "retry": 2
    }
}

def test_build_prompt_includes_tag_options():
    result = build_prompt(SAMPLE_CONFIG)
    assert "色调" in result
    assert "暖" in result
    assert "冷" in result
    assert "{tag_schema}" not in result

def test_parse_vision_response_valid_json():
    response = '{"description": "一个温暖的午后", "tags": {"tone": "暖", "mood": "平静"}}'
    result = parse_vision_response(response)
    assert result["description"] == "一个温暖的午后"
    assert result["tags"]["tone"] == "暖"
    assert result["error"] is None
    assert result["raw"] == response

def test_parse_vision_response_markdown_wrapped():
    response = '```json\n{"description": "测试", "tags": {"tone": "冷", "mood": "紧张"}}\n```'
    result = parse_vision_response(response)
    assert result["description"] == "测试"
    assert result["tags"]["tone"] == "冷"

def test_parse_vision_response_invalid():
    response = '抱歉，我无法分析这张图片。'
    result = parse_vision_response(response)
    assert result["error"] is not None
    assert result["description"] == ""
    assert result["tags"] == {}

def test_parse_vision_response_partial_json():
    response = '好的，分析结果如下：{"description": "测试描述", "tags": {"tone": "暖", "mood": "平静"}}'
    result = parse_vision_response(response)
    assert result["description"] == "测试描述"
