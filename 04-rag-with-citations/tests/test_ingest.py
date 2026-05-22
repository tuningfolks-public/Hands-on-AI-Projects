"""Tests for chunking and ingestion — no API or DB calls needed."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
DOCS_DIR = Path(__file__).parent.parent / "docs"


class TestChunking:
    def test_short_text_returns_single_chunk(self):
        from ingest import chunk_text
        text = "This is a short piece of text."
        chunks = chunk_text(text, chunk_size=400, overlap=50)
        assert len(chunks) == 1
        assert chunks[0] == text

    def test_long_text_splits_into_multiple_chunks(self):
        from ingest import chunk_text
        words = ["word"] * 900
        text = " ".join(words)
        chunks = chunk_text(text, chunk_size=400, overlap=50)
        assert len(chunks) > 1

    def test_chunks_have_overlap(self):
        from ingest import chunk_text
        words = [f"word{i}" for i in range(500)]
        text = " ".join(words)
        chunks = chunk_text(text, chunk_size=400, overlap=50)
        last_words_chunk0 = set(chunks[0].split()[-50:])
        first_words_chunk1 = set(chunks[1].split()[:50])
        assert len(last_words_chunk0 & first_words_chunk1) > 0

    def test_empty_text_returns_single_chunk(self):
        from ingest import chunk_text
        chunks = chunk_text("", chunk_size=400, overlap=50)
        assert len(chunks) == 1

    def test_exact_chunk_size_text(self):
        from ingest import chunk_text
        words = ["w"] * 400
        text = " ".join(words)
        chunks = chunk_text(text, chunk_size=400, overlap=50)
        assert len(chunks) == 1


class TestDocuments:
    def test_all_three_docs_exist(self):
        for name in ("attention_is_all_you_need.txt", "gpt4_technical_report.txt", "claude_model_card.txt"):
            assert (DOCS_DIR / name).exists(), f"Missing: {name}"

    def test_docs_are_non_empty(self):
        for path in DOCS_DIR.glob("*.txt"):
            assert len(path.read_text().strip()) > 200, f"{path.name} is too short"

    def test_attention_doc_covers_transformer(self):
        text = (DOCS_DIR / "attention_is_all_you_need.txt").read_text().lower()
        assert "transformer" in text
        assert "attention" in text

    def test_gpt4_doc_covers_capabilities(self):
        text = (DOCS_DIR / "gpt4_technical_report.txt").read_text().lower()
        assert "gpt-4" in text or "gpt4" in text

    def test_claude_doc_covers_safety(self):
        text = (DOCS_DIR / "claude_model_card.txt").read_text().lower()
        assert "claude" in text
        assert "safety" in text or "harmless" in text
