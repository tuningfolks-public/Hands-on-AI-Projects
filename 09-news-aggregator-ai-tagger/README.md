# AI News Aggregator + Tagger

Fetch AI news from 5 RSS sources in parallel, classify each item into a category, generate a 2-sentence summary, and extract keyword tags — all powered by Claude Haiku.

```bash
pip install -r requirements.txt
python main.py
```

Output saved to `output/` as both JSON and a rendered HTML digest.

## Sources
| Source | Feed |
|--------|------|
| Anthropic | anthropic.com/news/rss |
| Hugging Face | huggingface.co/blog/feed.xml |
| OpenAI | openai.com/news/rss.xml |
| TechCrunch AI | techcrunch.com/tag/artificial-intelligence/feed/ |
| Google AI Blog | feedburner |

## Categories
`model` · `research` · `tool` · `safety` · `product` · `other`

## Adding sources
Add entries to `RSS_SOURCES` in `sources.py`. Both RSS 2.0 and Atom formats are supported.
