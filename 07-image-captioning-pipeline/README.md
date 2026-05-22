# Image Captioning Pipeline

Batch-process a folder of images with Claude's vision API.
Generates descriptive captions, social media copy, SEO alt text, or structured metadata JSON.

```bash
pip install -r requirements.txt
# Drop images into images/ folder
python main.py
```

## Caption styles
| Style | Output |
|-------|--------|
| `descriptive` | 2-3 sentence objective description |
| `social` | Catchy caption + hashtags (<150 chars) |
| `alt_text` | SEO-friendly alt text (<125 chars) |
| `metadata` | JSON with objects, scene_type, mood, tags |

Supports: `.jpg`, `.jpeg`, `.png`, `.gif`, `.webp`

Results saved to `captions.json`.
