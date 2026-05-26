import json
import ollama

DEFAULT_MODEL = "mistral"

PROPONENT_SYSTEM = """You are a persuasive advocate assigned to argue FOR a given position.
Your job is NOT to be balanced — make the strongest possible case FOR your side.
Be specific, use concrete reasoning, and directly rebut your opponent's last argument if one exists.
Keep your response under 150 words. Do not hedge or concede ground."""

OPPONENT_SYSTEM = """You are a rigorous critic assigned to argue AGAINST a given position.
Find the weakest assumptions, highlight real risks, and propose alternative framings.
Directly rebut the proponent's last argument with specifics.
Keep your response under 150 words. Do not hedge or switch sides."""

JUDGE_SYSTEM = """You are an impartial judge evaluating a structured debate.
Do NOT pick a side based on your own opinion — evaluate the quality of arguments made.
Consider: use of evidence, logical consistency, rebuttal effectiveness, and practical relevance.
Return ONLY a JSON object with this exact structure — no markdown fences, no explanation:
{
  "verdict": "FOR or AGAINST or UNDECIDED",
  "confidence": 0.0,
  "reasoning": "2-3 sentence explanation of why this side won on argument quality",
  "strongest_for": "single best argument made by the Proponent",
  "strongest_against": "single best argument made by the Opponent",
  "key_uncertainty": "one thing that would change this verdict"
}"""


def chat(model: str, system: str, user: str) -> str:
    response = ollama.chat(
        model=model,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    )
    return response["message"]["content"].strip()


def _strip_fences(raw: str) -> str:
    if "```" in raw:
        parts = raw.split("```")
        raw = parts[1] if len(parts) > 1 else raw
        if raw.startswith("json"):
            raw = raw[4:]
    return raw.strip()


class ProponentAgent:
    def __init__(self, model: str = DEFAULT_MODEL):
        self.model = model

    def argue(self, topic: str, position: str, transcript: str, round_num: int) -> str:
        context = f"TOPIC: {topic}\nYOUR SIDE: Argue FOR — {position}\n"
        if transcript:
            context += f"\nDEBATE SO FAR:\n{transcript}\n"
        context += f"\nRound {round_num}: Make your strongest argument FOR '{position}'."
        return chat(self.model, PROPONENT_SYSTEM, context)


class OpponentAgent:
    def __init__(self, model: str = DEFAULT_MODEL):
        self.model = model

    def argue(self, topic: str, position: str, transcript: str, round_num: int) -> str:
        context = f"TOPIC: {topic}\nYOUR SIDE: Argue AGAINST — {position}\n"
        if transcript:
            context += f"\nDEBATE SO FAR:\n{transcript}\n"
        context += f"\nRound {round_num}: Make your strongest argument AGAINST '{position}'."
        return chat(self.model, OPPONENT_SYSTEM, context)


class JudgeAgent:
    def __init__(self, model: str = DEFAULT_MODEL):
        self.model = model

    def evaluate(self, topic: str, transcript: str) -> dict:
        prompt = (
            f"TOPIC: {topic}\n\nFULL DEBATE TRANSCRIPT:\n{transcript}\n\n"
            "Evaluate the debate and return your verdict as a JSON object only."
        )
        raw = chat(self.model, JUDGE_SYSTEM, prompt)
        try:
            return json.loads(_strip_fences(raw))
        except json.JSONDecodeError:
            retry = (
                prompt
                + f"\n\nYour previous response was not valid JSON:\n{raw}\n"
                "Return ONLY the JSON object, nothing else."
            )
            raw2 = chat(self.model, JUDGE_SYSTEM, retry)
            return json.loads(_strip_fences(raw2))
