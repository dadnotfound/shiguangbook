"""视觉分析模块 — GLM-4V API 调用"""
import os
import json
import re
import time
import requests
from lib.image_utils import encode_base64


def load_api_key() -> str:
    key = os.environ.get("GLM_API_KEY", "")
    if not key:
        env_path = os.path.expanduser("~/.hermes/.env")
        if os.path.isfile(env_path):
            with open(env_path) as f:
                for line in f:
                    line = line.strip()
                    if line.startswith("GLM_API_KEY="):
                        key = line.split("=", 1)[1].strip('"').strip("'")
                        break
    if not key:
        raise RuntimeError(
            "GLM_API_KEY not set. Please add it to ~/.hermes/.env: GLM_API_KEY=your_key"
        )
    return key


def build_prompt(config: dict) -> str:
    tags = config["tags"]
    tag_lines = []
    for key, info in tags.items():
        options_str = "/".join(info["options"])
        tag_lines.append(f'    "{key}": "{info["label"]}: 从 [{options_str}] 中选择"')
    tag_schema = ",\n".join(tag_lines)
    template = config["prompt"]["user_template"]
    return template.replace("{tag_schema}", tag_schema)


def parse_vision_response(response_text: str) -> dict:
    result = {
        "description": "",
        "tags": {},
        "error": None,
        "raw": response_text
    }
    text = response_text.strip()
    json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', text, re.DOTALL)
    if json_match:
        text = json_match.group(1)
    else:
        brace_start = text.find('{')
        brace_end = text.rfind('}')
        if brace_start != -1 and brace_end > brace_start:
            text = text[brace_start:brace_end + 1]
    try:
        data = json.loads(text)
        result["description"] = data.get("description", "")
        result["tags"] = data.get("tags", {})
    except (json.JSONDecodeError, ValueError) as e:
        result["error"] = f"JSON parse error: {e}"
    return result


def analyze_image(image_path: str, config: dict) -> dict:
    try:
        mime_type, base64_data = encode_base64(image_path)
    except Exception as e:
        return {
            "description": "", "tags": {},
            "error": f"Image encoding error: {e}", "raw": ""
        }
    api_key = load_api_key()
    api_base = config["model"]["api_base"]
    model = config["model"]["model"]
    user_prompt = build_prompt(config)
    system_prompt = config["prompt"]["system"]
    max_retries = config["model"].get("retry", 2)
    url = f"{api_base}/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": user_prompt},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:{mime_type};base64,{base64_data}"
                        }
                    }
                ]
            }
        ],
        "temperature": config["model"].get("temperature", 0.3),
        "max_tokens": config["model"].get("max_tokens", 1024)
    }
    last_error = None
    for attempt in range(max_retries + 1):
        try:
            resp = requests.post(url, headers=headers, json=payload, timeout=60)
            resp.raise_for_status()
            data = resp.json()
            content = data["choices"][0]["message"]["content"]
            result = parse_vision_response(content)
            return result
        except requests.exceptions.Timeout as e:
            last_error = f"API timeout (attempt {attempt + 1})"
            if attempt < max_retries:
                time.sleep(2 ** attempt)
        except requests.exceptions.RequestException as e:
            last_error = f"API error: {e}"
            if attempt < max_retries:
                time.sleep(2 ** attempt)
        except (KeyError, IndexError) as e:
            last_error = f"Unexpected API response format: {e}"
            break
    return {
        "description": "", "tags": {},
        "error": last_error or "Unknown error", "raw": ""
    }
