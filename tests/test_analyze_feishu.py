"""Tests for analyze_feishu.py — unit tests for functions and integration test via mock."""

import os
import sys
import json
import tempfile
from unittest.mock import patch, MagicMock
from pathlib import Path

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS_DIR = os.path.join(SKILL_DIR, "scripts")
sys.path.insert(0, SKILL_DIR)

# Import functions from the script module
import importlib.util
spec = importlib.util.spec_from_file_location(
    "analyze_feishu", os.path.join(SCRIPTS_DIR, "analyze_feishu.py")
)
analyze_feishu = importlib.util.module_from_spec(spec)
spec.loader.exec_module(analyze_feishu)


class TestExtractDocToken:
    def test_url_with_docs_path(self):
        url = "https://example.feishu.cn/docs/dG9rZW4xMjM0NTY3ODkwYWJjZGVm"
        result = analyze_feishu.extract_doc_token(url)
        assert result == "dG9rZW4xMjM0NTY3ODkwYWJjZGVm"

    def test_url_without_docs(self):
        # URLs without /docs/ in path return as-is (not a doc URL)
        url = "https://example.feishu.cn/wiki/abc123"
        result = analyze_feishu.extract_doc_token(url)
        assert result == url

    def test_plain_token(self):
        token = "abc123plain"
        result = analyze_feishu.extract_doc_token(token)
        assert result == "abc123plain"


class TestExtractImageTokens:
    def test_single_image(self):
        md = 'some text <image token="abc123" /> more text'
        result = analyze_feishu.extract_image_tokens(md)
        assert result == ["abc123"]

    def test_multiple_images(self):
        md = '<image token="tok1" /><image token="tok2" /><image token="tok3" />'
        result = analyze_feishu.extract_image_tokens(md)
        assert result == ["tok1", "tok2", "tok3"]

    def test_no_images(self):
        md = "just plain markdown text"
        result = analyze_feishu.extract_image_tokens(md)
        assert result == []

    def test_image_with_attributes(self):
        md = '<image token="img-xyz" width="800" height="600" />'
        result = analyze_feishu.extract_image_tokens(md)
        assert result == ["img-xyz"]

    def test_image_no_space_before_slash(self):
        md = '<image token="tok"/>'
        result = analyze_feishu.extract_image_tokens(md)
        assert result == ["tok"]


class TestInsertAnalysisAfterImage:
    def test_insert_after_match(self):
        md = 'before\n<image token="abc123" />\nafter'
        feishu_md = "> **分析结果**"
        result = analyze_feishu.insert_analysis_after_image(md, "abc123", feishu_md)
        assert '<image token="abc123" />' in result
        assert feishu_md in result
        # Analysis should appear after the image tag
        idx_img = result.index('<image token="abc123" />')
        idx_analysis = result.index(feishu_md)
        assert idx_analysis > idx_img

    def test_insert_only_first_match(self):
        md = '<image token="dup" /> keep <image token="dup" />'
        feishu_md = "> analysis"
        result = analyze_feishu.insert_analysis_after_image(md, "dup", feishu_md)
        assert result.count(feishu_md) == 1


class TestReadDocMarkdown:
    def test_read_success(self):
        mock_result = MagicMock()
        mock_result.returncode = 0
        mock_result.stdout = "mock markdown content"
        with patch("subprocess.run", return_value=mock_result) as mock_run:
            result = analyze_feishu.read_doc_markdown("test-token")
            assert result == "mock markdown content"
            mock_run.assert_called_once()
            args = mock_run.call_args[0][0]
            assert args[0] == "lark-cli"
            assert "test-token" in args

    def test_read_failure(self):
        mock_result = MagicMock()
        mock_result.returncode = 1
        mock_result.stderr = "permission denied"
        with patch("subprocess.run", return_value=mock_result):
            try:
                analyze_feishu.read_doc_markdown("bad-token")
                assert False, "Should have raised RuntimeError"
            except RuntimeError as e:
                assert "lark-cli failed" in str(e)


class TestDownloadFeishuImage:
    def test_download_success(self, tmp_path):
        dest_dir = str(tmp_path)
        with patch("subprocess.run") as mock_run:
            mock_run.return_value.returncode = 0
            result = analyze_feishu.download_feishu_image("img-token", dest_dir)
            expected_path = os.path.join(dest_dir, "img-token.png")
            assert result == expected_path
            mock_run.assert_called_once()
            args = mock_run.call_args[0][0]
            assert "img-token" in args


class TestUpdateDocMarkdown:
    def test_update_writes_temp_file_and_calls_lark(self):
        with patch("subprocess.run") as mock_run, \
             patch("tempfile.NamedTemporaryFile") as mock_tmp, \
             patch("os.unlink") as mock_unlink:
            mock_tmp.return_value.__enter__.return_value.name = "/tmp/test.md"
            mock_tmp.return_value.name = "/tmp/test.md"
            analyze_feishu.update_doc_markdown("doc-tok", "# Hello")
            mock_run.assert_called_once()
