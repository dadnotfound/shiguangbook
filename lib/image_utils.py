"""图片工具函数 — 格式检测、base64编码、下载、扫描"""
import os
import base64
import urllib.request
from pathlib import Path

_MAGIC_SIGNATURES = {
    b'\xff\xd8\xff': 'image/jpeg',
    b'\x89PNG\r\n\x1a\n': 'image/png',
    b'GIF87a': 'image/gif',
    b'GIF89a': 'image/gif',
    b'RIFF': 'image/webp',
    b'BM': 'image/bmp',
}

_IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp', '.tiff', '.tif'}


def is_image(path: str) -> bool:
    """通过 magic bytes 判断文件是否为图片。"""
    try:
        with open(path, 'rb') as f:
            header = f.read(12)
    except (OSError, IOError):
        return False

    if len(header) == 0:
        return False

    if header[:4] == b'RIFF' and len(header) >= 12 and header[8:12] == b'WEBP':
        return True

    for magic in _MAGIC_SIGNATURES:
        if header.startswith(magic):
            return True

    return False


def encode_base64(path: str) -> tuple:
    """将图片文件编码为 base64。返回 (mime_type, base64_string)。"""
    if not os.path.isfile(path):
        raise FileNotFoundError(f"图片文件不存在: {path}")

    mime = "image/jpeg"
    try:
        with open(path, 'rb') as f:
            header = f.read(12)
        for magic, mt in _MAGIC_SIGNATURES.items():
            if header.startswith(magic):
                mime = mt
                break
        if header[:4] == b'RIFF' and len(header) >= 12 and header[8:12] == b'WEBP':
            mime = 'image/webp'
    except Exception:
        pass

    with open(path, 'rb') as f:
        data = base64.b64encode(f.read()).decode('utf-8')

    return mime, data


def download_image(url: str, dest: str) -> str:
    """下载图片到本地。返回目标路径。"""
    os.makedirs(os.path.dirname(dest) or '.', exist_ok=True)
    urllib.request.urlretrieve(url, dest)
    return dest


def list_images(dir_path: str, recursive: bool = False) -> list:
    """扫描目录中的图片文件。返回绝对路径列表。"""
    images = []
    base = Path(dir_path)
    if not base.is_dir():
        return images

    pattern = "**/*" if recursive else "*"
    for f in base.glob(pattern):
        if f.is_file() and f.suffix.lower() in _IMAGE_EXTENSIONS:
            images.append(str(f.absolute()))

    return sorted(images)
