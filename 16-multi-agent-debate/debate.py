from dataclasses import dataclass, field
from agents import ProponentAgent, OpponentAgent, JudgeAgent, DEFAULT_MODEL


@dataclass
class DebateRound:
    round_num: int
    proponent_arg: str
    opponent_arg: str


@dataclass
class Verdict:
    verdict: str          # "FOR" | "AGAINST" | "UNDECIDED"
    confidence: float
    reasoning: str
    strongest_for: str
    strongest_against: str
    key_uncertainty: str


def build_transcript(topic: str, rounds: list) -> str:
    lines = [f"=== DEBATE: {topic} ===\n"]
    for r in rounds:
        lines.append(f"[Round {r.round_num} — FOR]\n{r.proponent_arg}\n")
        if r.opponent_arg:
            lines.append(f"[Round {r.round_num} — AGAINST]\n{r.opponent_arg}\n")
    return "\n".join(lines)


class DebateSession:
    MAX_ROUNDS = 5

    def __init__(
        self,
        topic: str,
        pro_label: str = "this position",
        con_label: str = "this position",
        rounds: int = 3,
        model: str = DEFAULT_MODEL,
    ):
        self.topic = topic
        self.pro_label = pro_label
        self.con_label = con_label
        self.num_rounds = min(rounds, self.MAX_ROUNDS)
        self.model = model
        self.proponent = ProponentAgent(model)
        self.opponent = OpponentAgent(model)
        self.judge = JudgeAgent(model)

    def run(self, on_round=None) -> tuple:
        rounds: list[DebateRound] = []
        transcript = ""

        for i in range(1, self.num_rounds + 1):
            pro_arg = self.proponent.argue(self.topic, self.pro_label, transcript, i)

            current_round = DebateRound(round_num=i, proponent_arg=pro_arg, opponent_arg="")
            rounds.append(current_round)
            transcript = build_transcript(self.topic, rounds)

            con_arg = self.opponent.argue(self.topic, self.con_label, transcript, i)
            rounds[-1].opponent_arg = con_arg
            transcript = build_transcript(self.topic, rounds)

            if on_round:
                on_round(i, pro_arg, con_arg)

        raw = self.judge.evaluate(self.topic, transcript)
        verdict = Verdict(
            verdict=raw.get("verdict", "UNDECIDED").upper(),
            confidence=float(raw.get("confidence", 0.5)),
            reasoning=raw.get("reasoning", ""),
            strongest_for=raw.get("strongest_for", ""),
            strongest_against=raw.get("strongest_against", ""),
            key_uncertainty=raw.get("key_uncertainty", ""),
        )
        return rounds, verdict, transcript
