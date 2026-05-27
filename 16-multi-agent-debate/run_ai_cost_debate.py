"""
Debate: Should developers abandon proprietary AI APIs for open-source local models?

Architecture:
  Proponent  → Mistral 7B (Ollama, local, free)
  Opponent   → Mistral 7B (Ollama, local, free)
  Judge      → GPT-4o-mini (OpenAI, higher reasoning quality for verdict)

Output:
  - Rich terminal debate transcript
  - output/debate_ai_cost_crisis.md   — full transcript
  - output/blog_ai_cost_crisis.html   — tech blog post ready for website
"""
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.rule import Rule
from rich.text import Text

from agents import ProponentAgent, OpponentAgent, OpenAIJudgeAgent
from debate import DebateSession, DebateRound, Verdict, build_transcript

console = Console()
OUTPUT_DIR = Path(__file__).parent / "output"
OUTPUT_DIR.mkdir(exist_ok=True)
TOPIC_FILE = Path(__file__).parent / "topics" / "ai_api_cost_crisis.txt"

ROUNDS = 3
DEBATE_MODEL = "mistral"
JUDGE_MODEL = "gpt-4o-mini"


# ── Terminal display ───────────────────────────────────────────────────────────

def print_header(topic_excerpt: str) -> None:
    console.print()
    console.print(Panel(
        f"[bold white]{topic_excerpt}[/bold white]\n\n"
        f"[dim]Proponent + Opponent:[/dim] [cyan]Mistral 7B (Ollama — local)[/cyan]\n"
        f"[dim]Judge:[/dim]              [green]GPT-4o-mini (OpenAI)[/green]\n"
        f"[dim]Rounds:[/dim]             {ROUNDS}",
        title="[bold cyan]Multi-Agent Debate — AI API Cost Crisis[/bold cyan]",
        border_style="cyan",
        padding=(1, 2),
    ))
    console.print()


def print_round(round_num: int, pro: str, con: str) -> None:
    console.print(Rule(f"[bold]Round {round_num} of {ROUNDS}[/bold]", style="dim"))
    console.print(Panel(
        Text(pro, style="white"),
        title=f"[bold green]FOR — Migrate to Open Source[/bold green]  [dim](Mistral)[/dim]",
        border_style="green",
        padding=(1, 2),
    ))
    console.print(Panel(
        Text(con, style="white"),
        title=f"[bold red]AGAINST — Keep Proprietary APIs[/bold red]  [dim](Mistral)[/dim]",
        border_style="red",
        padding=(1, 2),
    ))


def print_verdict(verdict: Verdict) -> None:
    color = {"FOR": "green", "AGAINST": "red", "UNDECIDED": "yellow"}.get(verdict.verdict, "white")
    console.print()
    console.print(Rule("[bold]GPT-4o-mini VERDICT[/bold]", style="bold white"))
    console.print()
    console.print(f"  [bold]Decision:[/bold]    [{color}]{verdict.verdict}[/{color}]  "
                  f"(confidence: {verdict.confidence:.0%})  [dim]judged by GPT-4o-mini[/dim]")
    console.print()
    console.print(f"  [bold]Reasoning:[/bold]   {verdict.reasoning}")
    console.print()
    console.print(f"  [bold]Strongest FOR:[/bold]     {verdict.strongest_for}")
    console.print(f"  [bold]Strongest AGAINST:[/bold] {verdict.strongest_against}")
    console.print()
    console.print(f"  [dim]Key uncertainty:[/dim] {verdict.key_uncertainty}")
    console.print()


# ── HTML blog generator ────────────────────────────────────────────────────────

def generate_blog_html(topic: str, rounds: list, verdict: Verdict, transcript: str) -> str:
    ts = datetime.now(timezone.utc).strftime("%B %d, %Y")
    verdict_color = {"FOR": "#057A55", "AGAINST": "#DC2626", "UNDECIDED": "#D97706"}.get(verdict.verdict, "#374151")
    verdict_bg    = {"FOR": "#ECFDF5", "AGAINST": "#FEF2F2", "UNDECIDED": "#FFFBEB"}.get(verdict.verdict, "#F9FAFB")
    verdict_label = {
        "FOR":       "Verdict: Migrate to Open Source",
        "AGAINST":   "Verdict: Keep Proprietary APIs",
        "UNDECIDED": "Verdict: Undecided",
    }.get(verdict.verdict, verdict.verdict)

    rounds_html = ""
    for r in rounds:
        rounds_html += f"""
        <div class="round">
          <div class="round-label">Round {r.round_num}</div>
          <div class="argument for">
            <div class="arg-header">
              <span class="badge badge-for">FOR — Migrate to Open Source</span>
              <span class="model-tag">Mistral 7B (local)</span>
            </div>
            <p>{r.proponent_arg}</p>
          </div>
          <div class="argument against">
            <div class="arg-header">
              <span class="badge badge-against">AGAINST — Keep Proprietary APIs</span>
              <span class="model-tag">Mistral 7B (local)</span>
            </div>
            <p>{r.opponent_arg}</p>
          </div>
        </div>"""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Should Developers Abandon AI APIs? A Multi-Agent Debate | TuningFolks</title>
  <style>
    *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
    :root {{
      --blue:       #1A56DB;
      --blue-dark:  #0033A0;
      --green:      #057A55;
      --red:        #DC2626;
      --gray-50:    #F9FAFB;
      --gray-100:   #F3F4F6;
      --gray-200:   #E5E7EB;
      --gray-500:   #6B7280;
      --gray-700:   #374151;
      --gray-900:   #111827;
      --font:       'Inter', 'Segoe UI', system-ui, sans-serif;
      --mono:       'JetBrains Mono', 'Fira Code', monospace;
    }}
    body {{ font-family: var(--font); color: var(--gray-900); background: #fff; line-height: 1.7; font-size: 16px; }}
    a {{ color: var(--blue); }}

    /* ── Top bar ── */
    .topbar {{ background: var(--blue-dark); color: rgba(255,255,255,0.8); font-size: 12px;
               padding: 8px 0; letter-spacing: .06em; text-transform: uppercase; }}
    .topbar .inner {{ max-width: 800px; margin: 0 auto; padding: 0 24px;
                      display: flex; justify-content: space-between; }}
    .topbar-brand {{ color: #fff; font-weight: 700; }}

    /* ── Article ── */
    article {{ max-width: 800px; margin: 0 auto; padding: 0 24px 80px; }}

    /* ── Hero ── */
    .hero {{ padding: 56px 0 40px; border-bottom: 1px solid var(--gray-200); margin-bottom: 40px; }}
    .hero-eyebrow {{ font-size: 12px; font-weight: 700; letter-spacing: .1em; text-transform: uppercase;
                     color: var(--blue); margin-bottom: 16px; }}
    .hero h1 {{ font-size: clamp(24px, 4vw, 40px); font-weight: 800; line-height: 1.15;
                color: var(--gray-900); margin-bottom: 16px; }}
    .hero-sub {{ font-size: 18px; color: var(--gray-500); margin-bottom: 24px; }}
    .meta {{ display: flex; gap: 20px; flex-wrap: wrap; font-size: 13px; color: var(--gray-500); }}
    .meta strong {{ color: var(--gray-700); }}
    .tags {{ display: flex; gap: 8px; flex-wrap: wrap; margin-top: 16px; }}
    .tag {{ background: var(--gray-100); color: var(--gray-700); border-radius: 4px;
             padding: 3px 10px; font-size: 12px; font-weight: 600; }}

    /* ── Context box ── */
    .context-box {{ background: var(--gray-50); border: 1px solid var(--gray-200);
                    border-left: 4px solid var(--blue); border-radius: 4px;
                    padding: 24px 28px; margin: 32px 0; }}
    .context-box h3 {{ font-size: 12px; font-weight: 700; text-transform: uppercase;
                       letter-spacing: .08em; color: var(--gray-500); margin-bottom: 12px; }}
    .context-box ul {{ padding-left: 20px; color: var(--gray-700); font-size: 14px; }}
    .context-box ul li {{ margin-bottom: 6px; }}

    /* ── Setup strip ── */
    .setup-strip {{ display: grid; grid-template-columns: repeat(3, 1fr);
                    gap: 0; border: 1px solid var(--gray-200); border-radius: 8px;
                    margin: 32px 0; overflow: hidden; }}
    .setup-cell {{ padding: 16px 20px; border-right: 1px solid var(--gray-200); text-align: center; }}
    .setup-cell:last-child {{ border-right: none; }}
    .setup-label {{ font-size: 11px; font-weight: 700; text-transform: uppercase;
                    letter-spacing: .08em; color: var(--gray-500); margin-bottom: 6px; }}
    .setup-value {{ font-size: 14px; font-weight: 700; color: var(--gray-900); font-family: var(--mono); }}
    .setup-note {{ font-size: 11px; color: var(--gray-500); margin-top: 3px; }}

    /* ── Section headings ── */
    h2 {{ font-size: 22px; font-weight: 800; margin: 48px 0 20px; color: var(--gray-900); }}
    h2::before {{ content: ''; display: block; width: 32px; height: 3px;
                  background: var(--blue); margin-bottom: 10px; }}

    /* ── Rounds ── */
    .round {{ margin-bottom: 40px; }}
    .round-label {{ font-size: 12px; font-weight: 700; text-transform: uppercase;
                    letter-spacing: .1em; color: var(--gray-500); margin-bottom: 16px; }}
    .argument {{ border-radius: 8px; padding: 20px 24px; margin-bottom: 12px; }}
    .argument.for {{ background: #F0FDF4; border: 1px solid #BBF7D0; }}
    .argument.against {{ background: #FEF2F2; border: 1px solid #FECACA; }}
    .arg-header {{ display: flex; align-items: center; gap: 10px; margin-bottom: 10px; flex-wrap: wrap; }}
    .badge {{ font-size: 11px; font-weight: 700; padding: 3px 10px; border-radius: 4px; text-transform: uppercase; letter-spacing: .06em; }}
    .badge-for {{ background: #DCFCE7; color: var(--green); }}
    .badge-against {{ background: #FEE2E2; color: var(--red); }}
    .model-tag {{ font-size: 11px; color: var(--gray-500); font-family: var(--mono); }}
    .argument p {{ font-size: 15px; color: var(--gray-700); line-height: 1.7; }}

    /* ── Verdict ── */
    .verdict-box {{ background: {verdict_bg}; border: 2px solid {verdict_color};
                    border-radius: 12px; padding: 32px 36px; margin: 40px 0; }}
    .verdict-eyebrow {{ font-size: 11px; font-weight: 700; text-transform: uppercase;
                        letter-spacing: .1em; color: {verdict_color}; margin-bottom: 12px; }}
    .verdict-decision {{ font-size: 28px; font-weight: 800; color: {verdict_color}; margin-bottom: 4px; }}
    .verdict-confidence {{ font-size: 14px; color: var(--gray-500); margin-bottom: 20px; }}
    .verdict-reasoning {{ font-size: 16px; color: var(--gray-700); line-height: 1.7;
                          border-top: 1px solid {verdict_color}33; padding-top: 20px; margin-bottom: 20px; }}
    .strongest-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 20px; }}
    .strongest-card {{ padding: 16px; border-radius: 6px; }}
    .strongest-card.for {{ background: #DCFCE7; }}
    .strongest-card.against {{ background: #FEE2E2; }}
    .strongest-card .label {{ font-size: 11px; font-weight: 700; text-transform: uppercase;
                               letter-spacing: .06em; margin-bottom: 6px; }}
    .strongest-card.for .label {{ color: var(--green); }}
    .strongest-card.against .label {{ color: var(--red); }}
    .strongest-card p {{ font-size: 13px; color: var(--gray-700); line-height: 1.6; }}
    .uncertainty {{ background: #FFFBEB; border: 1px solid #FDE68A; border-radius: 6px;
                    padding: 12px 16px; font-size: 13px; color: #92400E; }}
    .uncertainty strong {{ font-weight: 700; }}
    .judge-credit {{ font-size: 12px; color: var(--gray-500); margin-top: 16px;
                     font-family: var(--mono); text-align: right; }}

    /* ── Takeaways ── */
    .takeaway-list {{ list-style: none; display: flex; flex-direction: column; gap: 12px; }}
    .takeaway-list li {{ padding: 16px 20px; background: var(--gray-50);
                         border: 1px solid var(--gray-200); border-radius: 6px;
                         display: flex; gap: 14px; align-items: flex-start; font-size: 15px; color: var(--gray-700); }}
    .takeaway-list li::before {{ content: attr(data-num); flex-shrink: 0; width: 24px; height: 24px;
                                  background: var(--blue-dark); color: #fff; border-radius: 50%;
                                  display: flex; align-items: center; justify-content: center;
                                  font-size: 12px; font-weight: 700; }}

    /* ── Footer ── */
    .footer {{ background: var(--gray-900); color: rgba(255,255,255,.5); padding: 32px 0;
               font-size: 13px; margin-top: 80px; }}
    .footer .inner {{ max-width: 800px; margin: 0 auto; padding: 0 24px;
                      display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; }}
    .footer-brand {{ color: #fff; font-weight: 700; }}

    @media (max-width: 600px) {{
      .setup-strip {{ grid-template-columns: 1fr; }}
      .strongest-grid {{ grid-template-columns: 1fr; }}
    }}
  </style>
</head>
<body>

<div class="topbar">
  <div class="inner">
    <span class="topbar-brand">TuningFolks</span>
    <span>AI Research · Multi-Agent Debate Series</span>
  </div>
</div>

<article>
  <div class="hero">
    <div class="hero-eyebrow">Tech Blog · Multi-Agent Debate · {ts}</div>
    <h1>Should Developers Abandon AI APIs After Microsoft's Mass Access Revocation?</h1>
    <p class="hero-sub">
      Two Mistral 7B agents argue both sides. GPT-4o-mini delivers the verdict.
      This is what adversarial AI reasoning looks like applied to a question every dev team is asking right now.
    </p>
    <div class="meta">
      <span><strong>Author:</strong> TuningFolks AI Research</span>
      <span><strong>Published:</strong> {ts}</span>
      <span><strong>Read time:</strong> ~5 min</span>
    </div>
    <div class="tags">
      <span class="tag">#AIAPIs</span>
      <span class="tag">#OpenSource</span>
      <span class="tag">#Ollama</span>
      <span class="tag">#Mistral</span>
      <span class="tag">#DeveloperTools</span>
      <span class="tag">#MicrosoftAzure</span>
      <span class="tag">#MultiAgentAI</span>
    </div>
  </div>

  <div class="context-box">
    <h3>Context — What Triggered This Debate</h3>
    <ul>
      <li>Microsoft revoked Azure OpenAI API access for thousands of developers without prior warning in May 2026</li>
      <li>OpenAI raised GPT-4o pricing 40%; Anthropic moved Claude Sonnet to a higher tier</li>
      <li>Mistral 7B &amp; Llama 3.1 8B now run locally via Ollama — <strong>$0/month, no keys, no revocation risk</strong></li>
      <li>Quality gap: GPT-4o scores ~88% on MMLU vs Mistral 7B at ~63% — but does it matter for most tasks?</li>
      <li>Enterprise compliance teams flagging external API data exposure as a regulatory risk</li>
    </ul>
  </div>

  <div class="setup-strip">
    <div class="setup-cell">
      <div class="setup-label">Proponent &amp; Opponent</div>
      <div class="setup-value">Mistral 7B</div>
      <div class="setup-note">Ollama · local · free</div>
    </div>
    <div class="setup-cell">
      <div class="setup-label">Judge</div>
      <div class="setup-value">GPT-4o-mini</div>
      <div class="setup-note">OpenAI · higher reasoning</div>
    </div>
    <div class="setup-cell">
      <div class="setup-label">Rounds</div>
      <div class="setup-value">{ROUNDS}</div>
      <div class="setup-note">~{ROUNDS * 300} words of argument</div>
    </div>
  </div>

  <h2>The Debate</h2>
  {rounds_html}

  <h2>GPT-4o-mini's Verdict</h2>
  <div class="verdict-box">
    <div class="verdict-eyebrow">Independent Judgment by GPT-4o-mini · OpenAI</div>
    <div class="verdict-decision">{verdict_label}</div>
    <div class="verdict-confidence">Confidence: {verdict.confidence:.0%}</div>
    <div class="verdict-reasoning">{verdict.reasoning}</div>
    <div class="strongest-grid">
      <div class="strongest-card for">
        <div class="label">Strongest argument FOR migration</div>
        <p>{verdict.strongest_for}</p>
      </div>
      <div class="strongest-card against">
        <div class="label">Strongest argument AGAINST migration</div>
        <p>{verdict.strongest_against}</p>
      </div>
    </div>
    <div class="uncertainty">
      <strong>Key uncertainty:</strong> {verdict.key_uncertainty}
    </div>
    <div class="judge-credit">Judged by {JUDGE_MODEL} · OpenAI · structured JSON output</div>
  </div>

  <h2>Key Takeaways for Developers</h2>
  <ul class="takeaway-list">
    <li data-num="1">Vendor access risk is now a real architectural concern — Microsoft's revocation proves no contract guarantees uptime of API access.</li>
    <li data-num="2">Mistral 7B via Ollama handles 80% of typical developer tasks at $0 cost — the quality gap matters most for complex reasoning, not CRUD-adjacent prompts.</li>
    <li data-num="3">A hybrid strategy reduces risk: use local models for sensitive data and non-critical tasks, frontier APIs only where quality differential justifies cost and exposure.</li>
    <li data-num="4">Multi-agent adversarial reasoning surfaces tradeoffs that a single-model prompt misses — this debate structure itself is the pattern worth adopting.</li>
    <li data-num="5">The right answer depends on your task complexity, data sensitivity, and runway — this debate shows why one-size-fits-all advice is wrong.</li>
  </ul>

  <div style="margin-top:48px; padding:24px; background:var(--gray-50); border:1px solid var(--gray-200); border-radius:8px; font-size:14px; color:var(--gray-700);">
    <strong>Replicate this debate</strong> — this post was generated by the
    <a href="https://github.com/tuningfolks-public/Hands-on-AI-Projects/tree/main/16-multi-agent-debate">
    TuningFolks Multi-Agent Debate project</a>.
    Run it on any decision: <code style="font-family:var(--mono); background:var(--gray-100); padding:2px 6px; border-radius:3px;">python run_ai_cost_debate.py</code>
  </div>
</article>

<div class="footer">
  <div class="inner">
    <span class="footer-brand">TuningFolks</span>
    <span>Generated {ts} · Mistral 7B (Ollama) · GPT-4o-mini (OpenAI) · github.com/tuningfolks-public/Hands-on-AI-Projects</span>
  </div>
</div>

</body>
</html>"""


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    if not os.environ.get("OPENAI_API_KEY"):
        console.print("[red]Error:[/red] OPENAI_API_KEY not set. The judge requires OpenAI.\n"
                      "  export OPENAI_API_KEY='sk-...'")
        sys.exit(1)

    topic = TOPIC_FILE.read_text(encoding="utf-8").strip()
    topic_excerpt = topic.split("\n")[0]

    print_header(topic_excerpt)

    console.print("[dim]Initialising agents...[/dim]")
    proponent = ProponentAgent(model=DEBATE_MODEL)
    opponent  = OpponentAgent(model=DEBATE_MODEL)
    judge     = OpenAIJudgeAgent(model=JUDGE_MODEL)

    # Run debate manually so we can use the OpenAI judge
    from debate import DebateRound, build_transcript, Verdict
    rounds = []
    transcript = ""

    for i in range(1, ROUNDS + 1):
        console.print(f"\n[dim]Round {i}: asking Mistral to argue FOR...[/dim]")
        pro_arg = proponent.argue(topic, "migrating to open-source local models", transcript, i)

        current = DebateRound(round_num=i, proponent_arg=pro_arg, opponent_arg="")
        rounds.append(current)
        transcript = build_transcript(topic, rounds)

        console.print(f"[dim]Round {i}: asking Mistral to argue AGAINST...[/dim]")
        con_arg = opponent.argue(topic, "migrating to open-source local models", transcript, i)
        rounds[-1].opponent_arg = con_arg
        transcript = build_transcript(topic, rounds)

        print_round(i, pro_arg, con_arg)

    console.print(f"\n[dim]Sending full transcript to {JUDGE_MODEL} for verdict...[/dim]\n")
    raw_verdict = judge.evaluate(topic, transcript)
    verdict = Verdict(
        verdict=raw_verdict.get("verdict", "UNDECIDED").upper(),
        confidence=float(raw_verdict.get("confidence", 0.5)),
        reasoning=raw_verdict.get("reasoning", ""),
        strongest_for=raw_verdict.get("strongest_for", ""),
        strongest_against=raw_verdict.get("strongest_against", ""),
        key_uncertainty=raw_verdict.get("key_uncertainty", ""),
    )

    print_verdict(verdict)

    # Save markdown transcript
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    md_path = OUTPUT_DIR / f"debate_ai_cost_crisis_{ts}.md"
    md_lines = [
        "# Debate: Should Developers Abandon Proprietary AI APIs?\n",
        f"_Generated: {ts} UTC_\n",
        f"_Proponent + Opponent: {DEBATE_MODEL} (Ollama)_\n",
        f"_Judge: {JUDGE_MODEL} (OpenAI)_\n\n",
        transcript,
        "\n---\n## Verdict\n",
        f"**Decision:** {verdict.verdict} (confidence: {verdict.confidence:.0%})\n",
        f"**Reasoning:** {verdict.reasoning}\n",
        f"**Strongest FOR:** {verdict.strongest_for}\n",
        f"**Strongest AGAINST:** {verdict.strongest_against}\n",
        f"**Key uncertainty:** {verdict.key_uncertainty}\n",
    ]
    md_path.write_text("\n".join(md_lines), encoding="utf-8")

    # Save HTML blog
    html_path = OUTPUT_DIR / f"blog_ai_cost_crisis_{ts}.html"
    html_path.write_text(generate_blog_html(topic, rounds, verdict, transcript), encoding="utf-8")

    console.print(f"[dim]Saved:[/dim] [green]{md_path.name}[/green]")
    console.print(f"[dim]Saved:[/dim] [green]{html_path.name}[/green]  ← open in browser for tech blog\n")


if __name__ == "__main__":
    main()
