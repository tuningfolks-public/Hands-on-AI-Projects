#!/usr/bin/env python3
import argparse
import json
import os
import sys
from pathlib import Path

import anthropic
from rich.console import Console
from rich.table import Table
from rich.columns import Columns
from rich.panel import Panel
from rich.text import Text

from schemas import Invoice, NewsArticle, Feedback

console = Console()

SCHEMAS = {
    "invoice": Invoice,
    "article": NewsArticle,
    "feedback": Feedback,
}

SCHEMA_PROMPTS = {
    "invoice": "Extract all invoice fields from the following text. Return a JSON object matching the Invoice schema.",
    "article": "Extract metadata from the following news article. Return a JSON object matching the NewsArticle schema.",
    "feedback": "Analyze the following customer feedback and extract structured data. Return a JSON object matching the Feedback schema.",
}


def build_prompt(schema_name: str, schema_class, text: str) -> str:
    schema_json = json.dumps(schema_class.model_json_schema(), indent=2)
    instruction = SCHEMA_PROMPTS[schema_name]
    return f"""{instruction}

JSON Schema to follow:
{schema_json}

Text to extract from:
---
{text}
---

Return ONLY valid JSON, no explanation, no markdown fences."""


def extract(client: anthropic.Anthropic, schema_name: str, text: str, retry: bool = True):
    schema_class = SCHEMAS[schema_name]
    prompt = build_prompt(schema_name, schema_class, text)

    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}],
    )

    raw = response.content[0].text.strip()

    try:
        return schema_class.model_validate_json(raw)
    except Exception as e:
        if retry:
            console.print(f"[yellow]Validation failed, retrying with error context...[/yellow]")
            retry_prompt = prompt + f"\n\nPrevious attempt failed with error: {e}\nFix the JSON and return only valid JSON."
            retry_response = client.messages.create(
                model="claude-haiku-4-5-20251001",
                max_tokens=1024,
                messages=[{"role": "user", "content": retry_prompt}],
            )
            raw = retry_response.content[0].text.strip()
            return schema_class.model_validate_json(raw)
        raise


def render_output(text: str, result):
    excerpt = text[:300].strip()
    if len(text) > 300:
        excerpt += "..."

    raw_panel = Panel(
        Text(excerpt, style="dim"),
        title="[bold]Raw Input (excerpt)[/bold]",
        border_style="blue",
        width=50,
    )

    fields_table = Table(show_header=False, box=None, padding=(0, 1))
    fields_table.add_column("Field", style="bold cyan", no_wrap=True)
    fields_table.add_column("Value", style="green")

    for field_name, value in result.model_dump().items():
        if value is None:
            continue
        if isinstance(value, list):
            display = ", ".join(str(v) for v in value) if value else "—"
        elif isinstance(value, bool):
            display = "Yes" if value else "No"
        else:
            display = str(value)
        fields_table.add_row(field_name, display)

    fields_panel = Panel(
        fields_table,
        title="[bold]Extracted Fields[/bold]",
        border_style="green",
        width=50,
    )

    console.print(Columns([raw_panel, fields_panel]))


def main():
    parser = argparse.ArgumentParser(description="Extract structured data from freeform text using Claude + Pydantic")
    parser.add_argument("--schema", choices=list(SCHEMAS.keys()), required=True, help="Schema to extract: invoice, article, or feedback")
    parser.add_argument("--file", required=True, help="Path to the text file to extract from")
    args = parser.parse_args()

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        console.print("[red]Error:[/red] ANTHROPIC_API_KEY environment variable not set.")
        sys.exit(1)

    file_path = Path(args.file)
    if not file_path.exists():
        console.print(f"[red]Error:[/red] File not found: {args.file}")
        sys.exit(1)

    text = file_path.read_text(encoding="utf-8")
    client = anthropic.Anthropic(api_key=api_key)

    console.print(f"\n[bold]Extracting[/bold] [cyan]{args.schema}[/cyan] fields from [dim]{args.file}[/dim]...\n")

    with console.status("[bold green]Calling Claude..."):
        result = extract(client, args.schema, text)

    render_output(text, result)
    console.print()


if __name__ == "__main__":
    main()
