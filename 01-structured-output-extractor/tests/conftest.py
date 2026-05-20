import pytest
from pathlib import Path

SAMPLES_DIR = Path(__file__).parent.parent / "samples"


@pytest.fixture
def invoice_text():
    return (SAMPLES_DIR / "invoice.txt").read_text()


@pytest.fixture
def article_text():
    return (SAMPLES_DIR / "article.txt").read_text()


@pytest.fixture
def feedback_text():
    return (SAMPLES_DIR / "feedback.txt").read_text()


@pytest.fixture
def mock_claude_response(monkeypatch):
    """Return a factory that patches anthropic.Anthropic.messages.create with a fixed JSON string."""
    import anthropic

    def _make(json_str: str):
        class FakeContent:
            text = json_str

        class FakeResponse:
            content = [FakeContent()]

        class FakeMessages:
            def create(self, **kwargs):
                return FakeResponse()

        class FakeClient:
            messages = FakeMessages()

        monkeypatch.setattr(anthropic, "Anthropic", lambda **kw: FakeClient())
        return FakeClient()

    return _make
