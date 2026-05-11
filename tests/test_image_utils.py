import os
import sys
import tempfile

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL_DIR)

from lib.image_utils import is_image, list_images, encode_base64

def test_is_image_jpg():
    with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as f:
        f.write(b'\xff\xd8\xff\xe0\x00\x10JFIF')  # JPEG magic bytes
        path = f.name
    try:
        assert is_image(path) is True
    finally:
        os.unlink(path)

def test_is_image_png():
    with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
        f.write(b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR')  # PNG magic bytes
        path = f.name
    try:
        assert is_image(path) is True
    finally:
        os.unlink(path)

def test_is_image_text():
    with tempfile.NamedTemporaryFile(suffix='.txt', delete=False) as f:
        f.write(b'hello world')
        path = f.name
    try:
        assert is_image(path) is False
    finally:
        os.unlink(path)

def test_is_image_empty():
    with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as f:
        path = f.name
    try:
        assert is_image(path) is False
    finally:
        os.unlink(path)

def test_list_images(tmp_path):
    (tmp_path / "a.jpg").write_text("fake")
    (tmp_path / "b.png").write_text("fake")
    (tmp_path / "c.txt").write_text("fake")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "d.jpeg").write_text("fake")

    images = list_images(str(tmp_path), recursive=False)
    assert len(images) == 2
    assert any("a.jpg" in p for p in images)
    assert any("b.png" in p for p in images)

def test_list_images_recursive(tmp_path):
    (tmp_path / "a.jpg").write_text("fake")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "d.jpeg").write_text("fake")

    images = list_images(str(tmp_path), recursive=True)
    assert len(images) == 2

def test_list_images_no_images(tmp_path):
    (tmp_path / "readme.txt").write_text("hello")
    images = list_images(str(tmp_path))
    assert images == []
