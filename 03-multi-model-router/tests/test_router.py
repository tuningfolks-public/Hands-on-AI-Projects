"""Tests for multi-model router — all API calls mocked."""
import json
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))


def make_mock_anthropic(response_text):
    mock_content = MagicMock()
    mock_content.text = response_text
    mock_response = MagicMock()
    mock_response.content = [mock_content]
    mock_response.usage.input_tokens = 50
    mock_response.usage.output_tokens = 30
    mock_client = MagicMock()
    mock_client.messages.create.return_value = mock_response
    return mock_client


class TestClassifier:
    def test_classify_returns_valid_complexity(self):
        from main import ModelRouter
        anthropic_client = make_mock_anthropic('{"complexity": "simple"}')
        router = ModelRouter(anthropic_client=anthropic_client, openai_client=None)
        result = router.classify("What is 2+2?")
        assert result in ("simple", "medium", "complex")

    def test_classify_simple(self):
        from main import ModelRouter
        anthropic_client = make_mock_anthropic('{"complexity": "simple"}')
        router = ModelRouter(anthropic_client=anthropic_client, openai_client=None)
        assert router.classify("What is 2+2?") == "simple"

    def test_classify_medium(self):
        from main import ModelRouter
        anthropic_client = make_mock_anthropic('{"complexity": "medium"}')
        router = ModelRouter(anthropic_client=anthropic_client, openai_client=None)
        assert router.classify("Explain neural networks") == "medium"

    def test_classify_complex(self):
        from main import ModelRouter
        anthropic_client = make_mock_anthropic('{"complexity": "complex"}')
        router = ModelRouter(anthropic_client=anthropic_client, openai_client=None)
        assert router.classify("Design a distributed financial system") == "complex"

    def test_classify_falls_back_on_bad_json(self):
        from main import ModelRouter
        anthropic_client = make_mock_anthropic("not json")
        router = ModelRouter(anthropic_client=anthropic_client, openai_client=None)
        result = router.classify("anything")
        assert result in ("simple", "medium", "complex")


class TestRouting:
    def test_simple_routes_to_haiku(self):
        from main import ModelRouter, ROUTING
        anthropic_client = make_mock_anthropic('{"complexity": "simple"}')
        router = ModelRouter(anthropic_client=anthropic_client, openai_client=None)
        complexity = router.classify("What is 2+2?")
        assert ROUTING[complexity] == "claude-haiku-4-5-20251001"

    def test_medium_routes_to_sonnet(self):
        from main import ModelRouter, ROUTING
        anthropic_client = make_mock_anthropic('{"complexity": "medium"}')
        router = ModelRouter(anthropic_client=anthropic_client, openai_client=None)
        complexity = router.classify("Explain transformers")
        assert ROUTING[complexity] == "claude-sonnet-4-5"

    def test_complex_routes_to_gpt(self):
        from main import ROUTING
        assert ROUTING["complex"] == "gpt-4o-mini"


class TestCostCalculation:
    def test_cost_is_positive(self):
        from main import calculate_cost
        cost = calculate_cost("claude-haiku-4-5-20251001", input_tokens=100, output_tokens=50)
        assert cost > 0

    def test_haiku_cheaper_than_sonnet(self):
        from main import calculate_cost
        haiku_cost = calculate_cost("claude-haiku-4-5-20251001", 100, 50)
        sonnet_cost = calculate_cost("claude-sonnet-4-5", 100, 50)
        assert haiku_cost < sonnet_cost

    def test_unknown_model_returns_zero(self):
        from main import calculate_cost
        cost = calculate_cost("unknown-model-xyz", 100, 50)
        assert cost == 0.0


class TestQueries:
    def test_queries_file_has_ten(self):
        from queries import QUERIES
        assert len(QUERIES) == 10

    def test_all_have_required_fields(self):
        from queries import QUERIES
        for q in QUERIES:
            assert "query" in q
            assert "expected_complexity" in q
            assert q["expected_complexity"] in ("simple", "medium", "complex")

    def test_mix_of_complexities(self):
        from queries import QUERIES
        complexities = {q["expected_complexity"] for q in QUERIES}
        assert complexities == {"simple", "medium", "complex"}
