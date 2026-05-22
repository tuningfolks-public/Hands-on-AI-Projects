"""Tests for MCP tool functions — all external calls mocked."""
import os
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))


class TestGetWeather:
    def test_success_returns_formatted_string(self):
        from server import get_weather_data
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "current_condition": [{
                "temp_C": "22",
                "weatherDesc": [{"value": "Partly Cloudy"}],
                "humidity": "68",
                "windspeedKmph": "14"
            }]
        }
        with patch("server.requests.get", return_value=mock_resp):
            result = get_weather_data("Tokyo")
        assert "22" in result
        assert "Tokyo" in result

    def test_error_returns_graceful_message(self):
        from server import get_weather_data
        import requests
        with patch("server.requests.get", side_effect=requests.ConnectionError("timeout")):
            result = get_weather_data("Tokyo")
        assert "unavailable" in result.lower() or "error" in result.lower()


class TestGetStockPrice:
    def test_success_returns_formatted_string(self):
        from server import get_stock_data
        mock_ticker = MagicMock()
        mock_ticker.fast_info.last_price = 875.40
        mock_ticker.fast_info.day_high = 881.20
        mock_ticker.fast_info.day_low = 869.55
        mock_ticker.fast_info.market_cap = 2_160_000_000_000
        with patch("server.yf.Ticker", return_value=mock_ticker):
            result = get_stock_data("NVDA")
        assert "NVDA" in result
        assert "875" in result

    def test_error_returns_graceful_message(self):
        from server import get_stock_data
        with patch("server.yf.Ticker", side_effect=Exception("API error")):
            result = get_stock_data("INVALID")
        assert "unavailable" in result.lower() or "error" in result.lower()


class TestSearchNews:
    def test_no_api_key_returns_error(self):
        from server import search_news_data
        env = {k: v for k, v in os.environ.items() if k != "NEWS_API_KEY"}
        with patch.dict(os.environ, env, clear=True):
            result = search_news_data("Claude AI")
        assert "NEWS_API_KEY" in result

    def test_success_returns_article_list(self):
        from server import search_news_data
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "articles": [
                {"title": "Claude AI released", "source": {"name": "TechCrunch"},
                 "publishedAt": "2024-06-21", "description": "Anthropic releases new model."}
            ]
        }
        with patch("server.requests.get", return_value=mock_resp), \
             patch.dict(os.environ, {"NEWS_API_KEY": "test_key"}):
            result = search_news_data("Claude AI")
        assert "Claude AI released" in result

    def test_error_returns_graceful_message(self):
        from server import search_news_data
        import requests
        with patch("server.requests.get", side_effect=requests.ConnectionError("fail")), \
             patch.dict(os.environ, {"NEWS_API_KEY": "test_key"}):
            result = search_news_data("anything")
        assert "unavailable" in result.lower() or "error" in result.lower()


class TestServerModule:
    def test_tool_functions_are_callable(self):
        from server import get_weather_data, get_stock_data, search_news_data
        assert callable(get_weather_data)
        assert callable(get_stock_data)
        assert callable(search_news_data)

    def test_demo_transcript_exists(self):
        assert (Path(__file__).parent.parent / "demo_transcript.md").exists()
