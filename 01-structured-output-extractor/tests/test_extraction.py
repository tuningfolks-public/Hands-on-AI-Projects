"""Integration tests for extract() — Claude API is mocked."""
import json
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from schemas import Invoice, NewsArticle, Feedback


INVOICE_JSON = json.dumps({
    "invoice_number": "1042",
    "date": "2025-01-05",
    "vendor_name": "Acme Software Solutions",
    "total_amount": 4250.00,
    "due_date": "2025-01-20",
    "line_items": ["Software License $3500", "Implementation Support $500", "Training $250"],
    "currency": "USD",
})

ARTICLE_JSON = json.dumps({
    "title": "Anthropic Releases Claude 3.5 Sonnet",
    "author": "Sarah Chen",
    "publication_date": "2024-06-21",
    "source": "TechCrunch",
    "summary": "Anthropic releases Claude 3.5 Sonnet, outperforming GPT-4o on benchmarks.",
    "topics": ["AI", "LLM", "Anthropic", "Claude"],
    "sentiment": "positive",
})

FEEDBACK_JSON = json.dumps({
    "sentiment": "negative",
    "rating": 2.0,
    "topics": ["stability", "onboarding", "documentation"],
    "key_complaint": "iOS app crashes constantly",
    "key_praise": "Sync speed is impressive",
    "would_recommend": False,
})


def make_mock_client(json_str: str):
    fake_content = MagicMock()
    fake_content.text = json_str
    fake_response = MagicMock()
    fake_response.content = [fake_content]
    mock_client = MagicMock()
    mock_client.messages.create.return_value = fake_response
    return mock_client


class TestInvoiceExtraction:
    def test_extract_invoice_fields(self):
        from main import extract
        client = make_mock_client(INVOICE_JSON)
        result = extract(client, "invoice", "Invoice #1042 Total: $4250")
        assert isinstance(result, Invoice)
        assert result.invoice_number == "1042"
        assert result.total_amount == 4250.0
        assert result.vendor_name == "Acme Software Solutions"

    def test_extract_invoice_due_date(self):
        from main import extract
        client = make_mock_client(INVOICE_JSON)
        result = extract(client, "invoice", "Invoice text")
        assert result.due_date == "2025-01-20"

    def test_extract_invoice_line_items(self):
        from main import extract
        client = make_mock_client(INVOICE_JSON)
        result = extract(client, "invoice", "Invoice text")
        assert len(result.line_items) == 3


class TestArticleExtraction:
    def test_extract_article_fields(self):
        from main import extract
        client = make_mock_client(ARTICLE_JSON)
        result = extract(client, "article", "Article text")
        assert isinstance(result, NewsArticle)
        assert result.author == "Sarah Chen"
        assert result.sentiment == "positive"

    def test_extract_article_topics(self):
        from main import extract
        client = make_mock_client(ARTICLE_JSON)
        result = extract(client, "article", "Article text")
        assert "AI" in result.topics

    def test_extract_article_source(self):
        from main import extract
        client = make_mock_client(ARTICLE_JSON)
        result = extract(client, "article", "Article text")
        assert result.source == "TechCrunch"


class TestFeedbackExtraction:
    def test_extract_feedback_sentiment(self):
        from main import extract
        client = make_mock_client(FEEDBACK_JSON)
        result = extract(client, "feedback", "Feedback text")
        assert isinstance(result, Feedback)
        assert result.sentiment == "negative"

    def test_extract_feedback_rating(self):
        from main import extract
        client = make_mock_client(FEEDBACK_JSON)
        result = extract(client, "feedback", "Feedback text")
        assert result.rating == 2.0

    def test_extract_feedback_recommendation(self):
        from main import extract
        client = make_mock_client(FEEDBACK_JSON)
        result = extract(client, "feedback", "Feedback text")
        assert result.would_recommend is False


class TestRetryLogic:
    def test_retry_on_invalid_json(self):
        """First call returns bad JSON, second call returns valid JSON."""
        from main import extract

        bad_json = "not valid json at all"
        good_json = INVOICE_JSON

        fake_bad = MagicMock()
        fake_bad.text = bad_json
        fake_good = MagicMock()
        fake_good.text = good_json

        bad_response = MagicMock()
        bad_response.content = [fake_bad]
        good_response = MagicMock()
        good_response.content = [fake_good]

        mock_client = MagicMock()
        mock_client.messages.create.side_effect = [bad_response, good_response]

        result = extract(mock_client, "invoice", "Invoice text", retry=True)
        assert isinstance(result, Invoice)
        assert mock_client.messages.create.call_count == 2

    def test_no_retry_when_disabled(self):
        from main import extract
        from pydantic import ValidationError

        client = make_mock_client("not valid json")
        with pytest.raises(Exception):
            extract(client, "invoice", "text", retry=False)
