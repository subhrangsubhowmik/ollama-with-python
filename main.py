from datetime import datetime
from fastapi import FastAPI
from pydantic import BaseModel
from ollama import Client

app = FastAPI()
ollama_client = Client(host="http://127.0.0.1:11434")

OPTIONS = {
    "num_ctx": 1024,
    "num_predict": 150,
    "num_thread": 2,
}


def get_local_time() -> str:
    """Return the current local date and time on this computer."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


TOOLS = {"get_local_time": get_local_time}


class PromptRequest(BaseModel):
    prompt: str


@app.post("/ask")
def ask(body: PromptRequest):
    messages = [{"role": "user", "content": body.prompt}]
    print(f"[1] Received prompt: {body.prompt!r}", flush=True)
    first = ollama_client.chat(
        model="qwen2.5:0.5b",
        messages=messages,
        tools=list(TOOLS.values()),
        options=OPTIONS,
    )
    msg = first["message"]
    tool_calls = msg.get("tool_calls") or []

    if not tool_calls:
        return {"reply": msg.get("content", "")}

    messages.append(msg)
    for call in tool_calls:
        fn_name = call["function"]["name"]
        fn_args = call["function"].get("arguments") or {}
        fn = TOOLS.get(fn_name)
        result = str(fn(**fn_args)) if fn else f"Unknown tool: {fn_name}"
        messages.append({"role": "tool", "content": result})

    final = ollama_client.chat(
        model="qwen2.5:0.5b",
        messages=messages,
        options=OPTIONS,
    )
    return {"reply": final["message"].get("content", "")}
