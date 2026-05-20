"""Verify sample files exist and contain expected content."""
from pathlib import Path

SAMPLES = Path(__file__).parent.parent / "samples"


def test_invoice_sample_exists():
    assert (SAMPLES / "invoice.txt").exists()


def test_article_sample_exists():
    assert (SAMPLES / "article.txt").exists()


def test_feedback_sample_exists():
    assert (SAMPLES / "feedback.txt").exists()


def test_invoice_contains_key_fields():
    text = (SAMPLES / "invoice.txt").read_text()
    assert "Invoice" in text
    assert "$" in text
    assert "Due" in text


def test_article_contains_key_fields():
    text = (SAMPLES / "article.txt").read_text()
    assert "Anthropic" in text or "Claude" in text


def test_feedback_contains_key_fields():
    text = (SAMPLES / "feedback.txt").read_text()
    assert any(word in text for word in ["Rating", "rating", "review", "Review"])


def test_all_samples_non_empty():
    for name in ("invoice.txt", "article.txt", "feedback.txt"):
        content = (SAMPLES / name).read_text().strip()
        assert len(content) > 50, f"{name} is too short"
