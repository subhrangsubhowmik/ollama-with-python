from datetime import datetime
import json
import time
from pathlib import Path

from fastapi import FastAPI
from ollama import Client
from pydantic import BaseModel


# Store sessions in a file beside this server script.
SESSION_FILE = Path(__file__).with_name("sessions.txt")
SESSION_TTL = 8 * 60 * 60  # Keep session history for eight hours.

# Initialize the FastAPI application and Ollama client.
app = FastAPI()
ollama_client = Client(host="http://127.0.0.1:11434")

# Limit context and output length for faster local responses.
OPTIONS = {
    "num_ctx": 1024,
    "num_predict": 150,
    "num_thread": 2,
}


def load_sessions() -> dict:
    # Load all saved sessions, or return an empty dictionary if none exist.
    if not SESSION_FILE.exists():
        return {}
    return json.loads(SESSION_FILE.read_text(encoding="utf-8"))


def save_sessions(sessions: dict) -> None:
    # Persist session history with readable JSON formatting.
    SESSION_FILE.write_text(json.dumps(sessions, indent=2), encoding="utf-8")


def get_local_time() -> str:
    # Return the current local date and time.
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


# Register functions that the model may call.
TOOLS = {"get_local_time": get_local_time}


class PromptRequest(BaseModel):
    session_id: str
    prompt: str


@app.post("/ask")
def ask(body: PromptRequest) -> dict:
    # Load the existing conversation history for this session.
    sessions = load_sessions()
    session = sessions.get(body.session_id)
    now = time.time()

    if session is None or now - session["last_seen"] >= SESSION_TTL:
        messages = []
    else:
        messages = session["messages"]

    # Append the user's message before sending it to Ollama.
    messages.append({"role": "user", "content": body.prompt})
    print(f"[1] Received prompt: {body.prompt!r}", flush=True)

    # Make the initial model request.
    first = ollama_client.chat(
        model="qwen2.5:0.5b",
        messages=messages,
        tools=list(TOOLS.values()),
        options=OPTIONS,
    )
    first_message = first["message"]
    tool_calls = first_message.get("tool_calls") or []

    # Return directly when the model does not request a tool.
    if not tool_calls:
        content = first_message.get("content", "")
        messages.append({"role": "assistant", "content": content})
        sessions[body.session_id] = {
            "messages": messages,
            "last_seen": time.time(),
        }
        save_sessions(sessions)
        return {"reply": content}

    # Keep the assistant tool-call message before adding tool responses.
    messages.append(first_message)

    # Execute each requested tool and append its result.
    for call in tool_calls:
        fn_name = call["function"]["name"]
        fn_args = call["function"].get("arguments") or {}
        fn = TOOLS.get(fn_name)
        result = str(fn(**fn_args)) if fn else f"Unknown tool: {fn_name}"
        messages.append({"role": "tool", "content": result})

    # Request the final response after tool execution.
    final = ollama_client.chat(
        model="qwen2.5:0.5b",
        messages=messages,
        options=OPTIONS,
    )
    final_message = final["message"]
    content = final_message.get("content", "")
    role = final_message.get("role", "assistant")

    # Save the completed assistant response to the session.
    messages.append({"role": role, "content": content})
    sessions[body.session_id] = {
        "messages": messages,
        "last_seen": time.time(),
    }
    save_sessions(sessions)
    return {"reply": content}