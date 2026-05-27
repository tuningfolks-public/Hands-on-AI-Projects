"""Tests for topic files — no API calls needed."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

TOPICS_DIR = Path(__file__).parent.parent / "topics"
EXPECTED_FILES = [
    "replace_support_team.txt",
    "build_vs_buy_llm.txt",
    "ship_black_box.txt",
    "ai_api_cost_crisis.txt",
]


class TestTopicFiles:
    def test_all_topic_files_exist(self):
        for fname in EXPECTED_FILES:
            assert (TOPICS_DIR / fname).exists(), f"Missing topic file: {fname}"

    def test_all_topic_files_non_empty(self):
        for fname in EXPECTED_FILES:
            content = (TOPICS_DIR / fname).read_text().strip()
            assert len(content) > 100, f"{fname} is too short"

    def test_all_topic_files_readable(self):
        for fname in EXPECTED_FILES:
            content = (TOPICS_DIR / fname).read_text(encoding="utf-8")
            assert isinstance(content, str)

    def test_replace_support_team_contains_key_context(self):
        content = (TOPICS_DIR / "replace_support_team.txt").read_text()
        assert any(word in content for word in ["support", "agent", "AI", "tickets"])

    def test_build_vs_buy_contains_key_context(self):
        content = (TOPICS_DIR / "build_vs_buy_llm.txt").read_text()
        assert any(word in content for word in ["LLM", "API", "model", "cost"])

    def test_ship_black_box_contains_key_context(self):
        content = (TOPICS_DIR / "ship_black_box.txt").read_text()
        assert any(word in content for word in ["AI", "model", "explain", "decision", "credit"])

    def test_topics_directory_exists(self):
        assert TOPICS_DIR.is_dir()

    def test_topics_count(self):
        txt_files = list(TOPICS_DIR.glob("*.txt"))
        assert len(txt_files) == 4

    def test_ai_api_cost_crisis_contains_key_context(self):
        content = (TOPICS_DIR / "ai_api_cost_crisis.txt").read_text()
        assert any(word in content for word in ["Microsoft", "API", "Ollama", "open-source"])
