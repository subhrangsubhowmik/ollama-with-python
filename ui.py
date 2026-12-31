import json
import threading
import tkinter as tk
import uuid
from pathlib import Path
from urllib.request import Request, urlopen


# Configure the API endpoint and create the initial session.
API_URL = "http://127.0.0.1:8000/ask"
SESSION_ID_FILE = Path(__file__).with_name(".session_id")


def load_session_id() -> str:
    try:
        return str(uuid.UUID(SESSION_ID_FILE.read_text(encoding="utf-8").strip()))
    except (FileNotFoundError, ValueError, UnicodeError):
        new_session_id = str(uuid.uuid4())
        SESSION_ID_FILE.write_text(new_session_id, encoding="utf-8")
        return new_session_id


session_id = load_session_id()


def call_api(prompt: str, request_session_id: str) -> str:
    # Send the prompt and session ID to the FastAPI server.
    payload = json.dumps({
        "session_id": request_session_id,
        "prompt": prompt,
    }).encode("utf-8")
    request = Request(
        API_URL,
        data=payload,
        headers={"Content-Type": "application/json"},
    )
    with urlopen(request, timeout=360) as response:
        data = json.loads(response.read().decode("utf-8"))
        return data["reply"]


def on_send() -> None:
    # Read and validate the user's prompt.
    prompt = input_box.get("1.0", tk.END).strip()
    if not prompt:
        return

    # Capture the session ID so a request cannot switch sessions mid-run.
    request_session_id = session_id
    send_btn.config(state=tk.DISABLED)
    new_session_btn.config(state=tk.DISABLED)
    output_box.delete("1.0", tk.END)
    output_box.insert(tk.END, "Thinking...")

    def worker() -> None:
        # Run the API request outside the Tkinter UI thread.
        try:
            reply = call_api(prompt, request_session_id)
        except Exception as exc:
            reply = f"Error: {exc}"
        root.after(0, show_reply, reply)

    threading.Thread(target=worker, daemon=True).start()


def show_reply(text: str) -> None:
    # Replace the loading message, clear the input, and restore controls.
    output_box.delete("1.0", tk.END)
    output_box.insert(tk.END, text)
    input_box.delete("1.0", tk.END)
    send_btn.config(state=tk.NORMAL)
    new_session_btn.config(state=tk.NORMAL)


def start_new_session() -> None:
    # Reset the session ID and clear both text boxes.
    global session_id
    session_id = str(uuid.uuid4())
    SESSION_ID_FILE.write_text(session_id, encoding="utf-8")
    session_label.config(text=f"Session: {session_id}…")
    input_box.delete("1.0", tk.END)
    output_box.delete("1.0", tk.END)
    output_box.insert(tk.END, "New session started.")


# Create the main application window.
root = tk.Tk()
root.title("Test Bot")
root.geometry("520x360")

# Display the active session ID on the left.
session_label = tk.Label(root, text=f"Session: {session_id}…")
session_label.pack(anchor=tk.W, padx=10, pady=(10, 4))

# Create the prompt input box.
input_box = tk.Text(root, height=5)
input_box.pack(fill=tk.X, padx=10, pady=(10, 4))

# Align the Send and New Session buttons to the left.
button_frame = tk.Frame(root)
button_frame.pack(fill=tk.X, padx=10, pady=4)

send_btn = tk.Button(button_frame, text="Send", command=on_send)
send_btn.pack(side=tk.LEFT, padx=(0, 4))

new_session_btn = tk.Button(
    button_frame,
    text="New Session",
    command=start_new_session,
)
new_session_btn.pack(side=tk.LEFT, padx=4)

# Display the model response.
output_box = tk.Text(root, height=11, wrap=tk.WORD, padx=8, pady=8)
output_box.pack(fill=tk.BOTH, expand=True, padx=10, pady=(4, 10))

root.mainloop()