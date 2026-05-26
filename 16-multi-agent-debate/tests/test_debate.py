"""Tests for DebateSession orchestration — all ollama calls mocked."""
import json
import sys
from pathlib import Path
from unittest.mock import patch, MagicMock, call

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

MOCK_VERDICT_JSON = json.dumps({
    "verdict": "FOR",
    "confidence": 0.68,
    "reasoning": "The proponent made more concrete economic arguments.",
    "strongest_for": "Cost savings justify the transition.",
    "strongest_against": "The 35% failure risk is concentrated on high-value customers.",
    "key_uncertainty": "Actual churn impact is unknown without live data.",
})


def make_response(text: str) -> dict:
    return {"message": {"content": text}}


class TestBuildTranscript:
    def test_includes_topic(self):
        from debate import build_transcript, DebateRound
        r = DebateRound(round_num=1, proponent_arg="Arg for", opponent_arg="Arg against")
        transcript = build_transcript("Should we do X?", [r])
        assert "Should we do X?" in transcript

    def test_includes_both_arguments(self):
        from debate import build_transcript, DebateRound
        r = DebateRound(round_num=1, proponent_arg="Strong FOR argument", opponent_arg="Strong AGAINST argument")
        transcript = build_transcript("Topic", [r])
        assert "Strong FOR argument" in transcript
        assert "Strong AGAINST argument" in transcript

    def test_round_labels_present(self):
        from debate import build_transcript, DebateRound
        r = DebateRound(round_num=2, proponent_arg="pro", opponent_arg="con")
        transcript = build_transcript("Topic", [r])
        assert "Round 2" in transcript
        assert "FOR" in transcript
        assert "AGAINST" in transcript


class TestDebateSession:
    def _run_session(self, rounds=2):
        responses = []
        for _ in range(rounds):
            responses.append(make_response("Proponent argument here."))
            responses.append(make_response("Opponent argument here."))
        responses.append(make_response(MOCK_VERDICT_JSON))

        with patch("agents.ollama.chat", side_effect=responses):
            from debate import DebateSession
            session = DebateSession("Should we do X?", "doing X", "doing X", rounds=rounds)
            return session.run()

    def test_correct_number_of_rounds_returned(self):
        debate_rounds, verdict, _ = self._run_session(rounds=2)
        assert len(debate_rounds) == 2

    def test_each_round_has_both_arguments(self):
        debate_rounds, _, _ = self._run_session(rounds=2)
        for r in debate_rounds:
            assert r.proponent_arg == "Proponent argument here."
            assert r.opponent_arg == "Opponent argument here."

    def test_verdict_parsed_correctly(self):
        _, verdict, _ = self._run_session(rounds=2)
        assert verdict.verdict == "FOR"
        assert verdict.confidence == 0.68
        assert "economic" in verdict.reasoning

    def test_transcript_returned(self):
        _, _, transcript = self._run_session(rounds=2)
        assert isinstance(transcript, str)
        assert len(transcript) > 0

    def test_max_rounds_capped_at_5(self):
        from debate import DebateSession
        session = DebateSession("Topic", rounds=99)
        assert session.num_rounds == 5

    def test_min_rounds_is_1(self):
        responses = [
            make_response("Pro arg."),
            make_response("Con arg."),
            make_response(MOCK_VERDICT_JSON),
        ]
        with patch("agents.ollama.chat", side_effect=responses):
            from debate import DebateSession
            session = DebateSession("Topic", rounds=1)
            debate_rounds, _, _ = session.run()
        assert len(debate_rounds) == 1

    def test_on_round_callback_called(self):
        responses = [
            make_response("Pro."), make_response("Con."),
            make_response("Pro."), make_response("Con."),
            make_response(MOCK_VERDICT_JSON),
        ]
        called_with = []
        def on_round(num, pro, con):
            called_with.append(num)

        with patch("agents.ollama.chat", side_effect=responses):
            from debate import DebateSession
            session = DebateSession("Topic", rounds=2)
            session.run(on_round=on_round)

        assert called_with == [1, 2]

    def test_round_numbers_sequential(self):
        debate_rounds, _, _ = self._run_session(rounds=3)
        for i, r in enumerate(debate_rounds, start=1):
            assert r.round_num == i
