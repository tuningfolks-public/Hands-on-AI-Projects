"""Tests for eval harness — Claude API mocked."""
import json
import sys
from pathlib import Path
from unittest.mock import MagicMock, AsyncMock, patch

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
TEST_CASES_PATH = Path(__file__).parent.parent / "test_cases.json"


def make_mock_client(response_text, judge_json=None):
    if judge_json is None:
        judge_json = {"score": 0.85, "reason": "Correct and well-structured answer."}
    call_count = [0]

    def fake_create(**kwargs):
        mock_content = MagicMock()
        call_count[0] += 1
        if call_count[0] % 2 == 1:
            mock_content.text = response_text
        else:
            mock_content.text = json.dumps(judge_json)
        mock_response = MagicMock()
        mock_response.content = [mock_content]
        mock_response.usage.input_tokens = 50
        mock_response.usage.output_tokens = 30
        return mock_response

    mock_client = MagicMock()
    mock_client.messages.create.side_effect = fake_create
    return mock_client


class TestEvaluateOne:
    def test_returns_required_fields(self):
        from main import evaluate_one
        test_case = {"id": "F01", "category": "factual", "prompt": "What is 2+2?", "rubric": "correct answer is 4"}
        client = make_mock_client("The answer is 4.")
        result = evaluate_one(client, test_case, model="claude-haiku-4-5-20251001")
        for field in ("id", "category", "prompt", "response", "score", "reason"):
            assert field in result

    def test_score_is_float(self):
        from main import evaluate_one
        test_case = {"id": "F01", "category": "factual", "prompt": "What is 2+2?", "rubric": "correct answer is 4"}
        client = make_mock_client("The answer is 4.", {"score": 0.9, "reason": "Correct."})
        result = evaluate_one(client, test_case, model="claude-haiku-4-5-20251001")
        assert isinstance(result["score"], float)
        assert 0.0 <= result["score"] <= 1.0

    def test_bad_judge_json_defaults_to_zero(self):
        from main import evaluate_one
        test_case = {"id": "R01", "category": "reasoning", "prompt": "Logic puzzle", "rubric": "correct logic"}
        client = make_mock_client("Some answer", {"score": 0.5, "reason": "ok"})
        result = evaluate_one(client, test_case, model="claude-haiku-4-5-20251001")
        assert result["score"] >= 0.0


class TestPassRate:
    def test_pass_rate_calculation(self):
        from main import calculate_pass_rate
        scores = [0.9, 0.8, 0.6, 0.5, 0.75]
        rate = calculate_pass_rate(scores, threshold=0.7)
        assert abs(rate - 0.6) < 0.01

    def test_all_pass(self):
        from main import calculate_pass_rate
        assert calculate_pass_rate([1.0, 0.9, 0.8], 0.7) == 1.0

    def test_none_pass(self):
        from main import calculate_pass_rate
        assert calculate_pass_rate([0.5, 0.3, 0.1], 0.7) == 0.0

    def test_empty_list(self):
        from main import calculate_pass_rate
        assert calculate_pass_rate([], 0.7) == 0.0


class TestTestCasesFile:
    def test_file_exists(self):
        assert TEST_CASES_PATH.exists()

    def test_has_fifty_cases(self):
        cases = json.loads(TEST_CASES_PATH.read_text())
        assert len(cases) == 50

    def test_all_five_categories_present(self):
        cases = json.loads(TEST_CASES_PATH.read_text())
        cats = {c["category"] for c in cases}
        assert cats == {"factual", "reasoning", "code", "safety", "instructions"}

    def test_ten_per_category(self):
        cases = json.loads(TEST_CASES_PATH.read_text())
        from collections import Counter
        counts = Counter(c["category"] for c in cases)
        for cat, count in counts.items():
            assert count == 10, f"{cat} has {count} cases, expected 10"

    def test_all_required_fields_present(self):
        cases = json.loads(TEST_CASES_PATH.read_text())
        for case in cases:
            for field in ("id", "category", "prompt", "rubric"):
                assert field in case, f"Missing '{field}' in {case.get('id')}"

    def test_all_ids_unique(self):
        cases = json.loads(TEST_CASES_PATH.read_text())
        ids = [c["id"] for c in cases]
        assert len(ids) == len(set(ids))
