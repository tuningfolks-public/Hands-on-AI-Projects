import os, json, time
from pathlib import Path
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor, as_completed
import xml.etree.ElementTree as ET

import requests
import anthropic
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn

from sources import RSS_SOURCES, CATEGORIES

console = Console()
client  = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

OUTPUT_DIR = Path(__file__).parent / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

MAX_ITEMS_PER_FEED = 5  # limit to keep demo costs low
MAX_WORKERS        = 4


# ── RSS parsing ────────────────────────────────────────────────────────────────

def parse_rss(url: str, source: str) -> list[dict]:
    try:
        r = requests.get(url, timeout=10, headers={"User-Agent": "Mozilla/5.0"})
        r.raise_for_status()
        root = ET.fromstring(r.content)
        ns = {"atom": "http://www.w3.org/2005/Atom"}

        items = []
        # Standard RSS
        for item in root.findall(".//item")[:MAX_ITEMS_PER_FEED]:
            title = item.findtext("title", "").strip()
            link  = item.findtext("link", "").strip()
            desc  = item.findtext("description", "").strip()
            pub   = item.findtext("pubDate", "")
            items.append({"title": title, "url": link, "description": desc[:500], "published": pub, "source": source})

        # Atom
        if not items:
            for entry in root.findall(".//atom:entry", ns)[:MAX_ITEMS_PER_FEED]:
                title   = entry.findtext("atom:title", "", ns).strip()
                link_el = entry.find("atom:link", ns)
                link    = link_el.get("href", "") if link_el is not None else ""
                summary = entry.findtext("atom:summary", "", ns).strip()
                pub     = entry.findtext("atom:published", "", ns)
                items.append({"title": title, "url": link, "description": summary[:500], "published": pub, "source": source})

        return items
    except Exception as e:
        console.print(f"[red]Feed error ({source}): {e}[/red]")
        return []


def fetch_all_feeds() -> list[dict]:
    all_items = []
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as ex:
        futures = {ex.submit(parse_rss, s["url"], s["source"]): s for s in RSS_SOURCES}
        for fut in as_completed(futures):
            all_items.extend(fut.result())
    # Deduplicate by URL
    seen, unique = set(), []
    for item in all_items:
        if item["url"] and item["url"] not in seen:
            seen.add(item["url"])
            unique.append(item)
    return unique


# ── AI tagging ─────────────────────────────────────────────────────────────────

TAG_PROMPT = """Classify this AI news item. Return JSON only, no markdown.

Title: {title}
Description: {description}

Return:
{{
  "category": "<one of: {categories}>",
  "summary": "<2 sentence plain English summary>",
  "tags": ["<3 to 5 keyword tags>"]
}}"""


def tag_item(item: dict) -> dict:
    prompt = TAG_PROMPT.format(
        title=item["title"],
        description=item["description"][:300] or "(no description)",
        categories=", ".join(CATEGORIES),
    )
    msg = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=256,
        messages=[{"role": "user", "content": prompt}],
    )
    raw = msg.content[0].text.strip()
    # Strip fences
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    try:
        meta = json.loads(raw.strip())
        return {**item, **meta}
    except Exception:
        return {**item, "category": "other", "summary": item["title"], "tags": []}


def tag_all(items: list[dict]) -> list[dict]:
    results = []
    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), console=console) as prog:
        task = prog.add_task(f"Tagging {len(items)} items with Claude Haiku...", total=len(items))
        for item in items:
            prog.update(task, description=f"Tagging: {item['title'][:50]}…")
            tagged = tag_item(item)
            results.append(tagged)
            prog.advance(task)
    return results


# ── Rendering ──────────────────────────────────────────────────────────────────

CATEGORY_COLORS = {
    "model":    "magenta",
    "research": "blue",
    "tool":     "cyan",
    "safety":   "yellow",
    "product":  "green",
    "other":    "white",
}


def display_digest(items: list[dict]) -> None:
    t = Table(show_header=True, header_style="bold dim", border_style="dim", box=None, padding=(0, 1))
    t.add_column("Source", style="cyan", max_width=15)
    t.add_column("Category", max_width=12)
    t.add_column("Title", max_width=45)
    t.add_column("Summary", max_width=55)

    for item in items:
        cat   = item.get("category", "other")
        color = CATEGORY_COLORS.get(cat, "white")
        t.add_row(
            item.get("source", ""),
            f"[{color}]{cat}[/{color}]",
            item["title"][:60],
            item.get("summary", "")[:100],
        )
    console.print(t)


def save_digest(items: list[dict]) -> Path:
    ts   = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    path = OUTPUT_DIR / f"digest_{ts}.json"
    path.write_text(json.dumps(items, indent=2, ensure_ascii=False))
    return path


def render_html(items: list[dict]) -> Path:
    ts   = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    path = OUTPUT_DIR / f"digest_{ts}.html"

    cards = ""
    for item in items:
        cat   = item.get("category", "other")
        color_map = {"model":"#6c63ff","research":"#ff6b35","tool":"#3ecfcf","safety":"#ffd93d","product":"#ff4d91","other":"#888"}
        color = color_map.get(cat, "#888")
        tags  = " ".join(f'<span style="background:{color}22;color:{color};padding:.1rem .5rem;border-radius:999px;font-size:.7rem;font-weight:700;">{t}</span>' for t in item.get("tags", [])[:4])
        cards += f"""
<div style="background:#15151d;border:1px solid #2a2a3a;border-radius:12px;padding:1.5rem;margin-bottom:1rem;">
  <div style="display:flex;align-items:center;gap:.5rem;margin-bottom:.5rem;">
    <span style="background:{color}22;color:{color};padding:.2rem .6rem;border-radius:999px;font-size:.7rem;font-weight:700;">{cat}</span>
    <span style="color:#555;font-size:.8rem;">{item.get('source','')}</span>
  </div>
  <a href="{item.get('url','#')}" target="_blank" style="color:#e8e8f0;font-weight:700;font-size:1rem;text-decoration:none;">{item['title']}</a>
  <p style="color:#888;font-size:.875rem;margin:.5rem 0;">{item.get('summary','')}</p>
  <div style="display:flex;gap:.4rem;flex-wrap:wrap;">{tags}</div>
</div>"""

    html = f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="UTF-8"/><meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>AI News Digest — {ts}</title>
<style>body{{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;background:#0f0f13;color:#e8e8f0;max-width:800px;margin:0 auto;padding:2rem;}}</style>
</head>
<body>
<h1 style="margin-bottom:.5rem;">AI News Digest</h1>
<p style="color:#555;margin-bottom:2rem;">Generated {ts} UTC · {len(items)} items</p>
{cards}
</body>
</html>"""
    path.write_text(html, encoding="utf-8")
    return path


def main():
    console.print(Panel("[bold cyan]AI News Aggregator + Tagger[/bold cyan]\nFetches RSS feeds from major AI sources and tags each item with Claude Haiku.", expand=False))
    console.print(f"\n[dim]Sources:[/dim] {', '.join(s['source'] for s in RSS_SOURCES)}\n")

    console.print("[dim]Fetching feeds...[/dim]")
    items = fetch_all_feeds()
    console.print(f"[green]{len(items)} unique items fetched.[/green]\n")

    if not items:
        console.print("[red]No items fetched. Check feed URLs or network connection.[/red]")
        return

    tagged = tag_all(items)

    console.print("\n[bold]Today's AI Digest[/bold]\n")
    display_digest(tagged)

    json_path = save_digest(tagged)
    html_path = render_html(tagged)
    console.print(f"\n[dim]Saved:[/dim] {json_path.name}  {html_path.name}\n")


if __name__ == "__main__":
    main()
