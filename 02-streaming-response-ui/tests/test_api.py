"""Tests for FastAPI streaming endpoint — Claude API is mocked."""
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))


def make_mock_stream(chunks):
    class FakeEvent:
        def __init__(self, text):
            self.type = "content_block_delta"
            self.delta = MagicMock()
            self.delta.text = text

    class FakeStream:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            pass

        def __iter__(self):
            for c in chunks:
                yield FakeEvent(c)

        @property
        def usage(self):
            u = MagicMock()
            u.input_tokens = 10
            u.output_tokens = 20
            return u

    return FakeStream()


class TestStreamEndpoint:
    def test_stream_returns_sse(self):
        from fastapi.testclient import TestClient
        with patch("anthropic.Anthropic") as MockAnthropicClass:
            mock_client = MagicMock()
            MockAnthropicClass.return_value = mock_client
            mock_client.messages.stream.return_value = make_mock_stream(["Hello", " world"])
            from main import app
            client = TestClient(app, raise_server_exceptions=False)
            response = client.post("/stream", json={"prompt": "Hi", "system": "assistant"})
            assert response.status_code == 200
            assert "text/event-stream" in response.headers.get("content-type", "")

    def test_missing_prompt_returns_error(self):
        from fastapi.testclient import TestClient
        with patch("anthropic.Anthropic"):
            from main import app
            client = TestClient(app, raise_server_exceptions=False)
            response = client.post("/stream", json={"system": "assistant"})
            assert response.status_code == 422

    def test_index_page_served(self):
        from fastapi.testclient import TestClient
        with patch("anthropic.Anthropic"):
            from main import app
            client = TestClient(app, raise_server_exceptions=False)
            response = client.get("/")
            assert response.status_code == 200

    def test_valid_system_prompts(self):
        import main
        for key in ("assistant", "reviewer", "summarizer"):
            assert key in main.SYSTEM_PROMPTS
            assert len(main.SYSTEM_PROMPTS[key]) > 10


class TestSystemPrompts:
    def test_all_three_prompts_defined(self):
        import main
        assert len(main.SYSTEM_PROMPTS) == 3

    def test_prompts_are_non_empty_strings(self):
        import main
        for k, v in main.SYSTEM_PROMPTS.items():
            assert isinstance(v, str)
            assert len(v) > 0
