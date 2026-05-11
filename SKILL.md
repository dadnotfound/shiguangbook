---
name: document-image-analyzer
description: 使用 GLM-4V 视觉模型分析文档中的图片，生成场景描述和结构化标签 JSON。支持飞书云文档和本地文件夹两种来源，标签维度通过 config.yaml 配置驱动。触发条件：用户说「分析这些图片」「给文档图片打标签」「分析飞书文档里的图」等。
version: 1.0.0
author: Hermes Agent
---

# Document Image Analyzer — 通用文档图片分析器

从文档中提取图片，调用 GLM-4V 视觉模型分析，输出结构化 JSON。

## 触发条件

用户说「分析这些图片」「给文档图片打标签」「分析飞书文档里的图」等。

## 前置依赖

- **智谱 GLM-4V API**：`GLM_API_KEY` 在 `~/.hermes/.env` 中配置
- **飞书 CLI**（仅飞书来源需要）：`lark-cli` 已安装配置
- **Python venv**：本技能自带的 venv（`venv/bin/python3`）

## 使用方式

### 本地文件夹

```bash
cd ~/.hermes/skills/devops/document-image-analyzer
venv/bin/python3 scripts/analyze_local.py /path/to/images
venv/bin/python3 scripts/analyze_local.py /path/to/images --recursive --output /out/dir
venv/bin/python3 scripts/analyze_local.py /path/to/images --dry-run --limit 5
```

参数：
- `dir`：图片文件夹路径（必填）
- `--recursive`：递归扫描子目录
- `--output`：JSON 输出目录（默认与图片同目录）
- `--overwrite`：覆盖已有 JSON
- `--limit N`：限制分析数量（0=不限制）
- `--dry-run`：仅列出图片不分析
- `--config`：配置文件路径（默认 ../config.yaml）

### 飞书文档

```bash
cd ~/.hermes/skills/devops/document-image-analyzer
venv/bin/python3 scripts/analyze_feishu.py <飞书文档URL或token> --movie "电影名"
venv/bin/python3 scripts/analyze_feishu.py <token> --movie "电影名" --dry-run
```

参数：
- `doc`：飞书文档 URL 或 token（必填）
- `--movie`：电影名称，用于输出目录（必填）
- `--dry-run`：仅分析不写回飞书
- `--force`：强制重新分析已有 JSON 的图片
- `--config`：配置文件路径

## 工作原理

1. 提取图片（lark-cli 或 文件夹扫描）
2. 调用 GLM-4V API 分析（base64 编码 + 结构化 prompt）
3. 输出结构化 JSON（本地旁车或飞书文档 Markdown）

## 输出格式

### 本地 JSON

```json
{
  "image": "demo.jpg",
  "source": { "type": "local", "path": "/abs/path/demo.jpg" },
  "description": "场景描述（80-150字）",
  "tags": {
    "tone": "暖", "shot": "中景", "setting": "室外黄昏",
    "mood": "平静", "people": "双人", "scene_type": "城市街头"
  },
  "analyzed_at": "2026-05-11T10:30:00+08:00",
  "model": "glm-4v"
}
```

### 飞书文档

图片下方插入引用块和标签表格：

```
> 🎬 **场景描述**
> 描述文字...

| 维度 | 标签 |
|------|------|
| 色调 | 暖 |
| 景别 | 中景 |
| ...  | ...  |
```

## 标签维度

默认 6 维，在 `config.yaml` 的 `tags:` 段配置，可任意增删。

| 字段 | 中文 | 可选值 |
|------|------|--------|
| tone | 色调 | 暖/冷/中性/黑白/高饱和/低饱和 |
| shot | 景别 | 特写/近景/中景/全景/远景 |
| setting | 场景 | 室内/室外+日景/夜景/黄昏/黎明 |
| mood | 情绪 | 平静/紧张/温馨/悲伤/欢快/压抑/浪漫/史诗/神秘/惊悚 |
| people | 人数 | 单人/双人/三人/群像/无人 |
| scene_type | 场景类型 | 城市/自然/乡村/室内住宅/公共空间/舞台/交通工具/其他 |

## 特性

- **配置驱动**：换场景只需改 config.yaml，脚本零改动
- **断点续传**：已有 JSON 的图片自动跳过，删 JSON 或 `--force`/`--overwrite` 可强制重新分析
- **错误容错**：单张失败不中断，失败图片记录 error 字段
- **Ctrl+C 安全**：每张图即时写入，不丢已完成结果
- **dry-run 模式**：仅分析不写入

## 扩展指南

| 扩展需求 | 操作 | 改动量 |
|----------|------|--------|
| 新图片来源（PDF/网页） | 复制最近脚本 → 改提取逻辑 | ~100 行 |
| 新视觉模型（千问VL/GPT-4V） | lib/vision.py 加函数 + CLI 参数 | ~50 行 |
| 新标签维度 | 改 config.yaml tags + prompt | 0 行代码 |
| 新输出格式（CSV/数据库） | lib/output.py 加函数 | ~30 行 |

## 已知限制

- 依赖 GLM-4V API（每张图 ~0.01 元）
- 飞书来源需 lark-cli 已认证
- 代理环境需 `LARK_CLI_NO_PROXY=1`
- 不支持人物识别、视频帧提取

## 文件结构

```
document-image-analyzer/
├── SKILL.md              ← 本文件
├── config.yaml           ← 全局配置（模型、标签维度、prompt）
├── lib/
│   ├── __init__.py
│   ├── image_utils.py    ← 图片检测、base64编码、下载、扫描
│   ├── vision.py         ← GLM-4V API 调用（prompt构建、响应解析、重试）
│   └── output.py         ← JSON 写入、飞书 Markdown 生成
├── scripts/
│   ├── analyze_local.py  ← 本地文件夹分析
│   └── analyze_feishu.py ← 飞书文档分析
├── tests/
│   ├── __init__.py
│   ├── test_image_utils.py     ← 7 tests
│   ├── test_vision.py          ← 5 tests
│   ├── test_output.py          ← 5 tests
│   ├── test_analyze_local.py   ← 2 tests
│   └── test_analyze_feishu.py  ← 14 tests
└── venv/                 ← Python 虚拟环境 (requests, pyyaml)
```

## 环境

所有脚本必须使用本技能的 venv：

```
~/.hermes/skills/devops/document-image-analyzer/venv/bin/python3 your_script.py
```
