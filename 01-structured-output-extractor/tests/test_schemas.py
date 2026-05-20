"""Unit tests for Pydantic schemas — no API key required."""
import pytest
from pydantic import ValidationError
from schemas import Invoice, NewsArticle, Feedback


class TestInvoiceSchema:
    def test_minimal_invoice(self):
        inv = Invoice(invoice_number="1042")
        assert inv.invoice_number == "1042"
        assert inv.currency == "USD"
        assert inv.line_items == []

    def test_full_invoice(self):
        inv = Invoice(
            invoice_number="1042",
            date="2025-01-05",
            vendor_name="Acme Software",
            total_amount=4250.00,
            due_date="2025-01-20",
            line_items=["Software License $3500", "Support $500"],
            currency="USD",
        )
        assert inv.total_amount == 4250.00
        assert len(inv.line_items) == 2

    def test_invoice_from_json(self):
        raw = '{"invoice_number": "INV-99", "total_amount": 100.0}'
        inv = Invoice.model_validate_json(raw)
        assert inv.invoice_number == "INV-99"
        assert inv.total_amount == 100.0

    def test_invoice_missing_required_field(self):
        with pytest.raises(ValidationError):
            Invoice.model_validate_json('{"date": "2025-01-01"}')


class TestNewsArticleSchema:
    def test_minimal_article(self):
        art = NewsArticle(title="AI Breakthrough", summary="A major step forward.", sentiment="positive")
        assert art.topics == []
        assert art.sentiment == "positive"

    def test_full_article(self):
        art = NewsArticle(
            title="Claude 3.5 Released",
            author="Sarah Chen",
            publication_date="2024-06-21",
            source="TechCrunch",
            summary="Anthropic releases its most capable model.",
            topics=["AI", "LLM", "Anthropic"],
            sentiment="positive",
        )
        assert len(art.topics) == 3

    def test_article_from_json(self):
        raw = '{"title": "Test", "summary": "A test article.", "sentiment": "neutral"}'
        art = NewsArticle.model_validate_json(raw)
        assert art.title == "Test"

    def test_article_missing_required_fields(self):
        with pytest.raises(ValidationError):
            NewsArticle.model_validate_json('{"title": "No summary"}')


class TestFeedbackSchema:
    def test_minimal_feedback(self):
        fb = Feedback(sentiment="negative")
        assert fb.rating is None
        assert fb.topics == []

    def test_full_feedback(self):
        fb = Feedback(
            sentiment="negative",
            rating=2.0,
            topics=["stability", "onboarding"],
            key_complaint="App crashes on iOS",
            key_praise="Fast sync speed",
            would_recommend=False,
        )
        assert fb.would_recommend is False
        assert fb.rating == 2.0

    def test_feedback_rating_bounds(self):
        with pytest.raises(ValidationError):
            Feedback(sentiment="positive", rating=6.0)

        with pytest.raises(ValidationError):
            Feedback(sentiment="positive", rating=0.5)

    def test_feedback_from_json(self):
        raw = '{"sentiment": "positive", "rating": 4.5, "topics": ["speed"]}'
        fb = Feedback.model_validate_json(raw)
        assert fb.sentiment == "positive"
