"""Tests for image captioning pipeline — Claude API mocked."""
import base64
import json
import sys
import tempfile
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent.parent))
IMAGES_DIR = Path(__file__).parent.parent / "images"
EXPECTED_IMAGES = ["office_desk.png", "street_market.png", "cat_window.png", "chart_data.png", "book_cover.png"]


class TestResizeIfNeeded:
    def test_large_image_is_resized(self):
        from main import resize_if_needed
        img = Image.new("RGB", (2048, 1536))
        resized = resize_if_needed(img, max_px=1024)
        assert max(resized.size) <= 1024

    def test_small_image_unchanged(self):
        from main import resize_if_needed
        img = Image.new("RGB", (640, 480))
        resized = resize_if_needed(img, max_px=1024)
        assert resized.size == (640, 480)

    def test_aspect_ratio_preserved(self):
        from main import resize_if_needed
        img = Image.new("RGB", (2000, 1000))
        resized = resize_if_needed(img, max_px=1000)
        w, h = resized.size
        assert abs(w / h - 2.0) < 0.01


class TestEncodeImage:
    def test_returns_base64_string(self):
        from main import encode_image
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
            img = Image.new("RGB", (100, 100), "red")
            img.save(f.name)
            result = encode_image(Path(f.name))
        assert isinstance(result, str)
        base64.b64decode(result)  # should not raise

    def test_non_empty_output(self):
        from main import encode_image
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
            img = Image.new("RGB", (50, 50), "blue")
            img.save(f.name)
            result = encode_image(Path(f.name))
        assert len(result) > 0


class TestCaptionImage:
    def _make_client(self, json_payload):
        mock_content = MagicMock()
        mock_content.text = json.dumps(json_payload)
        mock_response = MagicMock()
        mock_response.content = [mock_content]
        mock_client = MagicMock()
        mock_client.messages.create.return_value = mock_response
        return mock_client

    def test_returns_dict_with_required_fields(self):
        from main import caption_image
        payload = {
            "objects": ["laptop", "coffee"],
            "dominant_colors": ["brown", "grey"],
            "mood": "productive",
            "has_text": False,
            "extracted_text": None,
            "one_line_caption": "A busy office desk."
        }
        client = self._make_client(payload)
        result = caption_image(client, "base64data", "image/png")
        assert "one_line_caption" in result
        assert "objects" in result
        assert "has_text" in result

    def test_objects_is_list(self):
        from main import caption_image
        payload = {"objects": ["a", "b"], "dominant_colors": ["red"], "mood": "calm",
                   "has_text": True, "extracted_text": "hello", "one_line_caption": "test"}
        client = self._make_client(payload)
        result = caption_image(client, "b64", "image/png")
        assert isinstance(result["objects"], list)


class TestSampleImages:
    def test_all_five_images_exist(self):
        for name in EXPECTED_IMAGES:
            assert (IMAGES_DIR / name).exists(), f"Missing: {name}"

    def test_all_images_are_valid_png(self):
        for name in EXPECTED_IMAGES:
            img = Image.open(IMAGES_DIR / name)
            assert img.format == "PNG"

    def test_all_images_non_zero_size(self):
        for name in EXPECTED_IMAGES:
            path = IMAGES_DIR / name
            assert path.stat().st_size > 0
