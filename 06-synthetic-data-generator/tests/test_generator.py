"""Tests for synthetic data generator — Claude API mocked."""
import json
import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
SEED_CSV = Path(__file__).parent.parent / "seed_data" / "support_tickets.csv"


class TestJaccardSimilarity:
    def test_identical_strings(self):
        from main import jaccard_similarity
        assert jaccard_similarity("hello world", "hello world") == 1.0

    def test_completely_different(self):
        from main import jaccard_similarity
        assert jaccard_similarity("apple banana", "orange grape") == 0.0

    def test_partial_overlap(self):
        from main import jaccard_similarity
        score = jaccard_similarity("hello world foo", "hello world bar")
        assert 0.0 < score < 1.0

    def test_empty_strings(self):
        from main import jaccard_similarity
        assert jaccard_similarity("", "") == 0.0


class TestDuplicateFilter:
    def test_exact_duplicate_detected(self):
        from main import is_duplicate
        existing = ["I was charged twice for my subscription"]
        assert is_duplicate("I was charged twice for my subscription", existing, threshold=0.4)

    def test_unique_text_passes(self):
        from main import is_duplicate
        existing = ["I was charged twice for my subscription"]
        assert not is_duplicate("My shipment never arrived please help", existing, threshold=0.4)

    def test_near_duplicate_detected(self):
        from main import is_duplicate
        existing = ["My order was charged incorrectly twice this month"]
        near_dup = "My order was charged twice incorrectly this month please"
        assert is_duplicate(near_dup, existing, threshold=0.4)

    def test_empty_existing_list(self):
        from main import is_duplicate
        assert not is_duplicate("any text", [], threshold=0.4)


class TestGenerateBatch:
    def test_returns_list_of_dicts(self):
        from main import generate_batch
        batch = [{"text": "Sample ticket", "label": "Billing"}] * 3
        mock_content = MagicMock()
        mock_content.text = json.dumps(batch)
        mock_response = MagicMock()
        mock_response.content = [mock_content]
        mock_client = MagicMock()
        mock_client.messages.create.return_value = mock_response
        seed = [{"text": "I was charged twice", "label": "Billing"}]
        result = generate_batch(mock_client, seed, batch_size=3)
        assert isinstance(result, list)
        assert all("text" in r and "label" in r for r in result)

    def test_handles_invalid_json_gracefully(self):
        from main import generate_batch
        mock_content = MagicMock()
        mock_content.text = "not valid json"
        mock_response = MagicMock()
        mock_response.content = [mock_content]
        mock_client = MagicMock()
        mock_client.messages.create.return_value = mock_response
        seed = [{"text": "test", "label": "Billing"}]
        result = generate_batch(mock_client, seed, batch_size=3)
        assert result == []


class TestSeedData:
    def test_seed_csv_exists(self):
        assert SEED_CSV.exists()

    def test_seed_has_eight_rows(self):
        import pandas as pd
        df = pd.read_csv(SEED_CSV)
        assert len(df) == 8

    def test_seed_has_correct_columns(self):
        import pandas as pd
        df = pd.read_csv(SEED_CSV)
        assert "text" in df.columns
        assert "label" in df.columns

    def test_all_four_labels_present(self):
        import pandas as pd
        df = pd.read_csv(SEED_CSV)
        labels = set(df["label"].unique())
        assert {"Billing", "Technical", "Shipping", "Returns"} == labels
