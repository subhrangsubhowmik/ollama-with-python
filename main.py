from datetime import datetime
from fastapi import FastAPI
from pydantic import BaseModel
from ollama import Client


import json
import time
from pathlib import Path

SESSION_FILE = Path(__file__).with_name("sessions.txt")
SESSION_TTL = 8 * 60 * 60  # 8 hours


def load_sessions():
    if not SESSION_FILE.exists():
        return {}
    return json.loads(SESSION_FILE.read_text(encoding="utf-8"))


def save_sessions(sessions):
    SESSION_FILE.write_text(json.dumps(sessions, indent=2), encoding="utf-8",)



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
    session_id: str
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

    """messages.append(msg)"""

    sessions = load_sessions()
    session = sessions.get(body.session_id)
    now = time.time()

    if session is None or now - session["last_seen"] >= SESSION_TTL:
        messages = []
    else:
        messages = session["messages"]

    messages.append({"role": "user", "content": body.prompt})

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
    final_msg = final["message"]
    final_msg = final["message"]
    content = final_msg.get("content", "") if isinstance(final_msg, dict) else (final_msg.content or "")
    role = final_msg.get("role", "assistant") if isinstance(final_msg, dict) else (final_msg.role or "assistant")
    messages.append({"role": role, "content": content})

    sessions[body.session_id] = {
        "messages": messages,
        "last_seen": time.time(),
    }
    save_sessions(sessions)
    return {"reply": final_msg.get("content", "")}
    
