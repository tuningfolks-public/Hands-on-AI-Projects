import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.rule import Rule
from rich.text import Text

from agents import DEFAULT_MODEL
from debate import DebateSession, Verdict

console = Console()
OUTPUT_DIR = Path(__file__).parent / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

TOPICS_DIR = Path(__file__).parent / "topics"

# Default pro/con labels when not supplied by user
DEFAULT_PRO = "implementing this change"
DEFAULT_CON = "implementing this change"


def print_round(round_num: int, pro_arg: str, con_arg: str) -> None:
    console.print(Rule(f"[bold]Round {round_num}[/bold]", style="dim"))
    console.print(Panel(
        Text(pro_arg, style="white"),
        title="[bold green]FOR[/bold green]",
        border_style="green",
        padding=(1, 2),
    ))
    console.print(Panel(
        Text(con_arg, style="white"),
        title="[bold red]AGAINST[/bold red]",
        border_style="red",
        padding=(1, 2),
    ))


def print_verdict(verdict: Verdict) -> None:
    color = {"FOR": "green", "AGAINST": "red", "UNDECIDED": "yellow"}.get(verdict.verdict, "white")
    pct = int(verdict.confidence * 100)

    console.print()
    console.print(Rule("[bold]JUDGE'S VERDICT[/bold]", style="bold white"))
    console.print()
    console.print(f"  [bold]Decision:[/bold]    [{color}]{verdict.verdict}[/{color}]  (confidence: {verdict.confidence:.0%})")
    console.print()
    console.print(f"  [bold]Reasoning:[/bold]   {verdict.reasoning}")
    console.print()
    console.print(f"  [bold]Strongest FOR:[/bold]     {verdict.strongest_for}")
    console.print(f"  [bold]Strongest AGAINST:[/bold] {verdict.strongest_against}")
    console.print()
    console.print(f"  [bold dim]Key uncertainty:[/bold dim] [dim]{verdict.key_uncertainty}[/dim]")
    console.print()


def save_debate(topic: str, rounds, verdict: Verdict, transcript: str) -> Path:
    slug = topic[:40].lower().replace(" ", "_").replace("?", "").replace("/", "_")
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    path = OUTPUT_DIR / f"debate_{slug}_{ts}.md"

    lines = [
        f"# Debate: {topic}",
        f"_Generated: {ts} UTC | Model: {DEFAULT_MODEL}_\n",
        transcript,
        "\n---\n",
        "## Judge's Verdict\n",
        f"**Decision:** {verdict.verdict} (confidence: {verdict.confidence:.0%})\n",
        f"**Reasoning:** {verdict.reasoning}\n",
        f"**Strongest FOR:** {verdict.strongest_for}\n",
        f"**Strongest AGAINST:** {verdict.strongest_against}\n",
        f"**Key uncertainty:** {verdict.key_uncertainty}\n",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def load_topic(path: str) -> str:
    return Path(path).read_text(encoding="utf-8").strip()


def main():
    parser = argparse.ArgumentParser(
        description="Multi-agent debate: two agents argue, a judge decides."
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--topic", type=str, help="Debate topic as a string")
    group.add_argument("--file", type=str, help="Path to a .txt topic file")
    parser.add_argument("--rounds", type=int, default=3, help="Number of debate rounds (default: 3, max: 5)")
    parser.add_argument("--pro", type=str, default=None, help="Label for the FOR position")
    parser.add_argument("--con", type=str, default=None, help="Label for the AGAINST position")
    parser.add_argument("--model", type=str, default=DEFAULT_MODEL, help=f"Ollama model to use (default: {DEFAULT_MODEL})")
    args = parser.parse_args()

    topic = load_topic(args.file) if args.file else args.topic
    pro_label = args.pro or topic
    con_label = args.con or topic
    rounds = max(1, min(args.rounds, 5))

    console.print()
    console.print(Panel(
        f"[bold]{topic}[/bold]\n\n"
        f"[dim]Rounds: {rounds}  |  Model: {args.model}  |  FOR vs AGAINST[/dim]",
        title="[bold cyan]Multi-Agent Debate[/bold cyan]",
        border_style="cyan",
        padding=(1, 2),
    ))
    console.print()

    session = DebateSession(
        topic=topic,
        pro_label=pro_label,
        con_label=con_label,
        rounds=rounds,
        model=args.model,
    )

    debate_rounds, verdict, transcript = session.run(on_round=print_round)
    print_verdict(verdict)

    path = save_debate(topic, debate_rounds, verdict, transcript)
    console.print(f"[dim]Full debate saved to:[/dim] {path.name}\n")


if __name__ == "__main__":
    main()
