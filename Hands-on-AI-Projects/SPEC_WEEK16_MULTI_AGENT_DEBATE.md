# Product Spec — Week 16: Multi-Agent Debate
**Theme:** Multi-agent debate — two agents argue, third decides  
**Category:** Agents | **Complexity:** Medium | **Status:** Open  
**Folder:** `16-multi-agent-debate`  
**Ref:** Week 16 of 52 | Agents & Tools (Weeks 15–22)

---

## 1. Problem Statement

Many high-stakes decisions resist easy answers — hiring choices, technology tradeoffs, product strategy, treatment options. A single LLM asked to decide will typically anchor on the first framing it generates and rationalize toward it. It has no internal pressure to steelman opposing views.

Human decision-makers use adversarial processes precisely because of this: lawyers argue both sides, investment committees have a designated devil's advocate, academic peer review is structured disagreement. The insight is that **forcing explicit opposition surfaces assumptions the proposer never examined**.

This project brings that structure to AI: two specialist agents argue opposing positions across multiple rounds, then a third agent — who has seen the full transcript — renders a reasoned verdict.

---

## 2. What to Build

A CLI tool that runs a structured 3-agent debate on any topic or decision. The user supplies a question; the tool runs N rounds of argument; a judge agent reads the full transcript and delivers a final decision with reasoning.

```
python main.py --topic "Should we rewrite our monolith in microservices?" --rounds 3
```

Output: a live debate printed to terminal round-by-round, followed by the Judge's verdict with a confidence score and the single strongest argument from each side.

---

## 3. How It Works

```
User supplies topic/question
         │
         ▼
┌─────────────────────┐
│  Proponent Agent    │  — argues FOR (system prompt: "You are a persuasive advocate...")
│  claude-haiku       │  — each round: reads prior transcript, builds on own args,
└──────────┬──────────┘    rebuts opponent's last point
           │
           ▼
┌─────────────────────┐
│  Opponent Agent     │  — argues AGAINST (system prompt: "You are a rigorous critic...")
│  claude-haiku       │  — same structure, opposite position
└──────────┬──────────┘
           │
           ▼ (after N rounds)
┌─────────────────────┐
│  Judge Agent        │  — reads full debate transcript
│  claude-haiku       │  — evaluates argument quality, not just position
└──────────┬──────────┘  — returns structured JSON verdict
           │
           ▼
  Printed verdict + saved to debate_<slug>.md
```

### Debate Round Structure

Each round:
1. **Proponent speaks** — given: topic, their position, full prior transcript, word limit (150)
2. **Opponent speaks** — given: same context, their position, Proponent's new argument, word limit (150)

After all rounds:
3. **Judge evaluates** — given: full transcript, rubric, returns JSON verdict

---

## 4. Tech Stack

```
anthropic>=0.25
rich>=13.0
```

No external APIs beyond Anthropic. No vector DB. No web framework. Runs entirely in terminal.

---

## 5. File Structure

```
16-multi-agent-debate/
  main.py              # CLI entrypoint — parses args, runs DebateSession, prints verdict
  agents.py            # ProponentAgent, OpponentAgent, JudgeAgent classes
  debate.py            # DebateRound dataclass, DebateSession orchestrator
  topics/
    microservices.txt  # "Should we rewrite our monolith as microservices?"
    hire_decision.txt  # "Should we hire a generalist or a specialist for this role?"
    launch_now.txt     # "Should we launch this feature now or wait for V2?"
  requirements.txt
  README.md
  tests/
    __init__.py
    conftest.py
    test_agents.py     # Test each agent generates non-empty argument, stays in role
    test_debate.py     # Test round sequencing, transcript accumulation, verdict parsing
    test_topics.py     # Test all 3 sample topic files exist and are non-empty
  case-study.html      # Google/Deloitte consulting-style case study
```

---

## 6. Agent Designs

### ProponentAgent

```python
SYSTEM = """You are a persuasive advocate assigned to argue FOR the given position.
Your job is not to be balanced — it is to make the strongest possible case FOR your side.
Be specific, use concrete reasoning, and directly rebut your opponent's last argument.
Keep your response under 150 words."""
```

**Input each round:**
- The topic/question
- Full debate transcript so far
- Instruction: "It is your turn to argue FOR [position]. Respond to the opponent's last point."

### OpponentAgent

```python
SYSTEM = """You are a rigorous critic assigned to argue AGAINST the given position.
Find the weakest assumptions, highlight risks, and propose alternative framings.
Directly rebut the proponent's last argument with specifics.
Keep your response under 150 words."""
```

### JudgeAgent

```python
SYSTEM = """You are an impartial judge evaluating a structured debate.
Do not pick a side based on your own opinion. Evaluate the quality of arguments made.
Consider: use of evidence, logical consistency, rebuttal effectiveness, and practical relevance.
Return a JSON object with this exact structure:
{
  "verdict": "FOR" | "AGAINST" | "UNDECIDED",
  "confidence": 0.0–1.0,
  "reasoning": "2–3 sentence explanation",
  "strongest_for": "single best argument made by the Proponent",
  "strongest_against": "single best argument made by the Opponent",
  "key_uncertainty": "what would change this verdict"
}"""
```

---

## 7. Implementation Notes

### debate.py

```python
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

class DebateSession:
    def __init__(self, topic: str, pro_position: str, con_position: str, rounds: int = 3):
        ...
    def run(self, client) -> tuple[list[DebateRound], Verdict]:
        # Alternates proponent → opponent for N rounds
        # Builds transcript string after each round
        # Calls judge with full transcript
        # Returns rounds + verdict
```

### Transcript Format

Passed to each agent and the judge as a string:

```
=== DEBATE: Should we rewrite our monolith in microservices? ===

[Round 1 — Proponent]
Microservices enable independent deployability...

[Round 1 — Opponent]
The operational complexity of microservices at early stage...

[Round 2 — Proponent]
...
```

### main.py CLI

```
python main.py --topic "Should we migrate to microservices?" --rounds 3
python main.py --file topics/hire_decision.txt --rounds 2
python main.py --topic "X" --rounds 3 --pro "migrate now" --con "stay monolith"
```

- `--topic` — inline topic string
- `--file` — read topic from a .txt file
- `--rounds` — number of debate rounds (default: 3, max: 5)
- `--pro` — optional: explicit FOR position label
- `--con` — optional: explicit AGAINST position label

### Output (Rich terminal)

```
┌─────────────────────────────────────────────────────────────┐
│  DEBATE: Should we rewrite our monolith in microservices?   │
│  Rounds: 3  │  Models: claude-haiku-4-5-20251001            │
└─────────────────────────────────────────────────────────────┘

── Round 1 ──────────────────────────────────────────────────

[FOR]  Microservices enable teams to deploy independently,
       scaling only the services that need it. This reduces
       blast radius of failures and enables...

[AGAINST]  At your current scale, the operational overhead
           of service meshes, distributed tracing, and
           inter-service auth will cost more than...

── Round 2 ──────────────────────────────────────────────────
...

══ JUDGE'S VERDICT ══════════════════════════════════════════

  Decision:    AGAINST  (confidence: 0.74)

  Reasoning:   The Opponent consistently grounded arguments
               in operational reality and premature scaling
               costs. The Proponent's benefits are real but
               apply at a later growth stage.

  Strongest FOR:      Independent deployability reduces
                      coordination overhead between teams.
  Strongest AGAINST:  Distributed systems debugging at
                      <50 engineers creates more problems
                      than it solves.
  Key uncertainty:    Team size and current deployment
                      frequency would change this verdict.

✓ Full debate saved to debate_microservices.md
```

### Saved Markdown Output

`debate_<slug>.md` contains the full transcript + verdict in clean Markdown — shareable, version-controllable, useful as an audit trail for the decision.

---

## 8. Sample Topics (topics/ files)

### microservices.txt
```
Should we rewrite our monolith as microservices?

Context: A 4-year-old SaaS product, 3 backend engineers, 50k monthly active users,
occasional performance issues in the billing module, 2-week sprint cycles.
Current stack: Django monolith on a single Postgres DB.
```

### hire_decision.txt
```
Should we hire a generalist or a deep specialist for our next engineering hire?

Context: Early-stage startup, 8-person team, building an AI data pipeline product.
Current team skews generalist. Budget for one senior hire. 18-month runway.
Immediate need: ML pipeline reliability. 6-month need: customer-facing API.
```

### launch_now.txt
```
Should we launch this feature now or wait for the V2 redesign?

Context: A user-requested CSV export feature. V1 works but is slow for files >10k rows.
V2 redesign would be faster but needs 6 more weeks. Three enterprise prospects
are waiting on this before signing. Competitor launched similar feature last month.
```

---

## 9. Test Cases

### test_agents.py
- `test_proponent_returns_string`: mock Claude, assert non-empty string returned
- `test_opponent_returns_string`: same for opponent
- `test_judge_returns_valid_json`: mock Claude returns judge JSON, assert Verdict parses correctly
- `test_judge_handles_malformed_json`: mock bad JSON, assert retry or graceful error
- `test_verdict_confidence_in_range`: assert 0.0 ≤ confidence ≤ 1.0
- `test_verdict_field_values`: assert verdict is one of FOR/AGAINST/UNDECIDED

### test_debate.py
- `test_round_count_respected`: mock agents, run 3 rounds, assert len(rounds) == 3
- `test_transcript_accumulates`: after round 2, transcript contains round 1 content
- `test_proponent_sees_opponent_arg`: assert opponent's round 1 arg appears in proponent's round 2 prompt
- `test_output_file_saved`: assert debate_*.md is written after session
- `test_max_rounds_enforced`: --rounds 6 should cap at 5

### test_topics.py
- `test_all_topic_files_exist`: microservices.txt, hire_decision.txt, launch_now.txt
- `test_topic_files_non_empty`: each > 50 chars
- `test_topic_files_readable`: open and read without error

---

## 10. Cost Estimate

| Component | Calls per run | Approx tokens | Approx cost |
|---|---|---|---|
| Proponent (3 rounds) | 3 | ~300 in / 150 out each | ~$0.0003 |
| Opponent (3 rounds) | 3 | ~400 in / 150 out each | ~$0.0004 |
| Judge (1 call) | 1 | ~1,200 in / 200 out | ~$0.0005 |
| **Total per debate** | **7** | **~3,500 tokens** | **~$0.0012** |

Haiku pricing as of 2025. A full demo run costs less than $0.002.

---

## 11. Where This Pattern Applies

| Domain | Example Question |
|---|---|
| Engineering | Rebuild vs refactor? TypeScript migration now or later? |
| Hiring | Generalist vs specialist? Internal promotion vs external hire? |
| Product | Ship MVP now vs wait for polish? Feature A vs Feature B for Q3? |
| Business | Enter market X vs double down on market Y? |
| Medical (educational) | Treatment A vs B given patient profile? |
| Legal / compliance | Settle vs litigate? Disclose now vs wait for counsel? |

---

## 12. Key Learnings This Project Teaches

1. **Multi-agent orchestration** — how to pass shared context (transcript) between independent agent instances without a framework
2. **Role-locked system prompts** — how system prompt design determines whether an agent stays in character across a long conversation
3. **Structured JSON from judge agents** — reliable verdict parsing with retry logic, same pattern as Project 01
4. **Transcript as shared state** — the debate transcript is the "database" — no vector store, no external state
5. **Adversarial prompting for quality** — forcing two agents to disagree is a prompting technique, not just an architecture choice

---

## 13. README (3 lines)

```
Run any decision through a structured debate: two AI agents argue for and against, a judge decides.
Forces adversarial reasoning on high-stakes questions — hire decisions, tech tradeoffs, strategy calls.
python main.py --topic "Should we rewrite our monolith?" --rounds 3
```

---

## 14. Build Order Within Project

1. `agents.py` — three agent classes with system prompts
2. `debate.py` — DebateSession + transcript builder
3. `main.py` — CLI wiring
4. `topics/` — three sample .txt files
5. `tests/` — all test files (mocked Claude)
6. `case-study.html` — following the Project 01 template

---

*Spec written: 2026-05-26 | Author: Claude Sonnet 4.6 | Status: Ready for implementation*
