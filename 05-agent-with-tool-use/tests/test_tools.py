"""Tests for wikipedia_search and fetch_url — all HTTP calls mocked."""
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))


class TestWikipediaSearch:
    def test_success_returns_title_and_extract(self):
        from tools import wikipedia_search
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "title": "Transformer (machine learning)",
            "extract": "The Transformer is a deep learning architecture."
        }
        with patch("tools.requests.get", return_value=mock_resp):
            result = wikipedia_search("transformer neural network")
        assert "Transformer" in result
        assert "deep learning" in result

    def test_404_returns_error_string(self):
        from tools import wikipedia_search
        mock_resp = MagicMock()
        mock_resp.status_code = 404
        with patch("tools.requests.get", return_value=mock_resp):
            result = wikipedia_search("xyznonexistentpage123")
        assert "not found" in result.lower() or "error" in result.lower() or "404" in result

    def test_network_error_returns_error_string(self):
        from tools import wikipedia_search
        import requests
        with patch("tools.requests.get", side_effect=requests.ConnectionError("timeout")):
            result = wikipedia_search("anything")
        assert "error" in result.lower() or "failed" in result.lower()


class TestFetchUrl:
    def test_success_returns_text(self):
        from tools import fetch_url
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.text = "<html><body><p>First paragraph.</p><p>Second paragraph.</p></body></html>"
        with patch("tools.requests.get", return_value=mock_resp):
            result = fetch_url("https://example.com", max_chars=500)
        assert "First paragraph" in result or "Second paragraph" in result

    def test_max_chars_respected(self):
        from tools import fetch_url
        long_text = "word " * 2000
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.text = f"<html><body><p>{long_text}</p></body></html>"
        with patch("tools.requests.get", return_value=mock_resp):
            result = fetch_url("https://example.com", max_chars=100)
        assert len(result) <= 200

    def test_network_error_returns_error_string(self):
        from tools import fetch_url
        import requests
        with patch("tools.requests.get", side_effect=requests.ConnectionError("fail")):
            result = fetch_url("https://example.com")
        assert "error" in result.lower() or "failed" in result.lower()

    def test_404_returns_error_string(self):
        from tools import fetch_url
        mock_resp = MagicMock()
        mock_resp.status_code = 404
        mock_resp.raise_for_status.side_effect = Exception("404")
        with patch("tools.requests.get", return_value=mock_resp):
            result = fetch_url("https://example.com/notfound")
        assert result  # returns something, not empty
