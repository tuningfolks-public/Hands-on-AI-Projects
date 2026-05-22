"""Tests for news aggregator — feedparser and Claude API mocked."""
import json
import sqlite3
import sys
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))


def make_mock_claude(category="model", summary="A summary of the article."):
    mock_content = MagicMock()
    mock_content.text = json.dumps({"category": category, "summary": summary})
    mock_response = MagicMock()
    mock_response.content = [mock_content]
    mock_client = MagicMock()
    mock_client.messages.create.return_value = mock_response
    return mock_client


class TestDatabase:
    def test_init_db_creates_table(self):
        from main import init_db
        conn = sqlite3.connect(":memory:")
        init_db(conn)
        cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='articles'")
        assert cursor.fetchone() is not None
        conn.close()

    def test_is_seen_returns_false_for_new_url(self):
        from main import init_db, is_seen
        conn = sqlite3.connect(":memory:")
        init_db(conn)
        assert not is_seen(conn, "https://example.com/article1")
        conn.close()

    def test_is_seen_returns_true_after_insert(self):
        from main import init_db, is_seen
        conn = sqlite3.connect(":memory:")
        init_db(conn)
        conn.execute(
            "INSERT INTO articles (title, url, source, category, summary, published_at) VALUES (?,?,?,?,?,?)",
            ("Test", "https://example.com/article1", "Test", "model", "summary", "2024-01-01")
        )
        conn.commit()
        assert is_seen(conn, "https://example.com/article1")
        conn.close()


class TestClassifyArticle:
    def test_returns_category_and_summary(self):
        from main import classify_article
        client = make_mock_claude(category="research", summary="This paper introduces a new model.")
        result = classify_article(client, "New Model Released", "Researchers announce breakthrough.")
        assert result["category"] == "research"
        assert "summary" in result

    def test_category_is_valid(self):
        from main import classify_article, VALID_CATEGORIES
        client = make_mock_claude(category="tool")
        result = classify_article(client, "New Tool", "A new developer tool.")
        assert result["category"] in VALID_CATEGORIES


class TestSources:
    def test_five_feeds_defined(self):
        from sources import RSS_FEEDS
        assert len(RSS_FEEDS) == 5

    def test_all_have_name_and_url(self):
        from sources import RSS_FEEDS
        for feed in RSS_FEEDS:
            assert "name" in feed
            assert "url" in feed

    def test_all_urls_are_strings(self):
        from sources import RSS_FEEDS
        for feed in RSS_FEEDS:
            assert isinstance(feed["url"], str)
            assert feed["url"].startswith("http")
