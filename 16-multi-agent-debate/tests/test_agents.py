"""Unit tests for agent classes — ollama.chat is fully mocked."""
import json
import sys
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))


def make_ollama_response(text: str) -> dict:
    return {"message": {"content": text}}


VALID_VERDICT = json.dumps({
    "verdict": "AGAINST",
    "confidence": 0.72,
    "reasoning": "The opponent grounded arguments in operational reality.",
    "strongest_for": "Cost savings of $595k annually are undeniable.",
    "strongest_against": "The 35% failure rate hits the most vulnerable customers.",
    "key_uncertainty": "Churn impact of AI failures vs. cost savings.",
})


class TestProponentAgent:
    def test_returns_non_empty_string(self):
        from agents import ProponentAgent
        with patch("agents.ollama.chat", return_value=make_ollama_response("This is a strong argument FOR.")):
            agent = ProponentAgent(model="llama3.2")
            result = agent.argue("Should we do X?", "doing X", "", round_num=1)
        assert isinstance(result, str)
        assert len(result) > 0

    def test_includes_topic_in_call(self):
        from agents import ProponentAgent
        with patch("agents.ollama.chat", return_value=make_ollama_response("arg")) as mock_chat:
            agent = ProponentAgent()
            agent.argue("Replace the support team?", "replacing the team", "", round_num=1)
            call_args = mock_chat.call_args
            messages = call_args.kwargs["messages"]
            user_msg = next(m["content"] for m in messages if m["role"] == "user")
            assert "Replace the support team?" in user_msg

    def test_includes_transcript_when_provided(self):
        from agents import ProponentAgent
        with patch("agents.ollama.chat", return_value=make_ollama_response("rebuttal")) as mock_chat:
            agent = ProponentAgent()
            agent.argue("Topic", "position", transcript="[Round 1 — AGAINST]\nOpponent said X.", round_num=2)
            call_args = mock_chat.call_args
            messages = call_args.kwargs["messages"]
            user_msg = next(m["content"] for m in messages if m["role"] == "user")
            assert "Round 1" in user_msg

    def test_system_prompt_contains_for(self):
        from agents import ProponentAgent
        with patch("agents.ollama.chat", return_value=make_ollama_response("arg")) as mock_chat:
            agent = ProponentAgent()
            agent.argue("Topic", "position", "", round_num=1)
            messages = mock_chat.call_args.kwargs["messages"]
            system_msg = next(m["content"] for m in messages if m["role"] == "system")
            assert "FOR" in system_msg


class TestOpponentAgent:
    def test_returns_non_empty_string(self):
        from agents import OpponentAgent
        with patch("agents.ollama.chat", return_value=make_ollama_response("Strong argument AGAINST.")):
            agent = OpponentAgent(model="llama3.2")
            result = agent.argue("Should we do X?", "doing X", "", round_num=1)
        assert isinstance(result, str)
        assert len(result) > 0

    def test_system_prompt_contains_against(self):
        from agents import OpponentAgent
        with patch("agents.ollama.chat", return_value=make_ollama_response("arg")) as mock_chat:
            agent = OpponentAgent()
            agent.argue("Topic", "position", "", round_num=1)
            messages = mock_chat.call_args.kwargs["messages"]
            system_msg = next(m["content"] for m in messages if m["role"] == "system")
            assert "AGAINST" in system_msg

    def test_transcript_passed_to_model(self):
        from agents import OpponentAgent
        with patch("agents.ollama.chat", return_value=make_ollama_response("counter")) as mock_chat:
            agent = OpponentAgent()
            agent.argue("Topic", "position", transcript="[Round 1 — FOR]\nProponent said Y.", round_num=2)
            user_msg = next(
                m["content"] for m in mock_chat.call_args.kwargs["messages"] if m["role"] == "user"
            )
            assert "FOR" in user_msg


class TestJudgeAgent:
    def test_returns_valid_verdict_dict(self):
        from agents import JudgeAgent
        with patch("agents.ollama.chat", return_value=make_ollama_response(VALID_VERDICT)):
            agent = JudgeAgent()
            result = agent.evaluate("Should we do X?", "transcript here")
        assert isinstance(result, dict)
        assert result["verdict"] == "AGAINST"
        assert result["confidence"] == 0.72

    def test_verdict_has_all_required_keys(self):
        from agents import JudgeAgent
        with patch("agents.ollama.chat", return_value=make_ollama_response(VALID_VERDICT)):
            agent = JudgeAgent()
            result = agent.evaluate("Topic", "transcript")
        for key in ("verdict", "confidence", "reasoning", "strongest_for", "strongest_against", "key_uncertainty"):
            assert key in result

    def test_retries_on_bad_json(self):
        from agents import JudgeAgent
        bad_response = make_ollama_response("This is not JSON at all.")
        good_response = make_ollama_response(VALID_VERDICT)
        with patch("agents.ollama.chat", side_effect=[bad_response, good_response]) as mock_chat:
            agent = JudgeAgent()
            result = agent.evaluate("Topic", "transcript")
        assert mock_chat.call_count == 2
        assert result["verdict"] == "AGAINST"

    def test_strips_markdown_fences(self):
        from agents import JudgeAgent
        fenced = f"```json\n{VALID_VERDICT}\n```"
        with patch("agents.ollama.chat", return_value=make_ollama_response(fenced)):
            agent = JudgeAgent()
            result = agent.evaluate("Topic", "transcript")
        assert result["verdict"] == "AGAINST"

    def test_confidence_is_float(self):
        from agents import JudgeAgent
        with patch("agents.ollama.chat", return_value=make_ollama_response(VALID_VERDICT)):
            agent = JudgeAgent()
            result = agent.evaluate("Topic", "transcript")
        assert isinstance(result["confidence"], float)
