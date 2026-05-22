import os, time
from fastapi import FastAPI
from fastapi.responses import StreamingResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import anthropic

app = FastAPI()
client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

SYSTEMS = {
    "assistant": "You are a helpful, concise assistant. Use Markdown formatting.",
    "code":      "You are an expert code reviewer. Review for bugs, clarity, and performance. Use Markdown with code blocks.",
    "summarizer":"You are a summarizer. Distill the key points into bullet points. Use Markdown.",
}

class PromptRequest(BaseModel):
    prompt: str
    system: str = "assistant"

@app.post("/stream")
async def stream(req: PromptRequest):
    system_prompt = SYSTEMS.get(req.system, SYSTEMS["assistant"])

    def generate():
        start = time.time()
        tokens = 0
        with client.messages.stream(
            model="claude-haiku-4-5-20251001",
            max_tokens=1024,
            system=system_prompt,
            messages=[{"role": "user", "content": req.prompt}],
        ) as stream:
            for text in stream.text_stream:
                tokens += len(text.split())
                yield f"data: {text}\n\n"
        elapsed = round(time.time() - start, 1)
        yield f"data: __DONE__{tokens}__{elapsed}__\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")

@app.get("/", response_class=HTMLResponse)
async def index():
    return open("static/index.html").read()

app.mount("/static", StaticFiles(directory="static"), name="static")
