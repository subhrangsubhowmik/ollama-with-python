import json
import threading
import tkinter as tk
from urllib.request import Request, urlopen

API_URL = "http://127.0.0.1:8000/ask"


def call_api(prompt: str) -> str:
    payload = json.dumps({"prompt": prompt}).encode("utf-8")
    req = Request(API_URL, data=payload, headers={"Content-Type": "application/json"})
    with urlopen(req, timeout=360) as resp:
        return json.loads(resp.read().decode("utf-8"))["reply"]


def on_send():
    prompt = input_box.get("1.0", tk.END).strip()
    if not prompt:
        return
    send_btn.config(state=tk.DISABLED)
    output_box.delete("1.0", tk.END)
    output_box.insert(tk.END, "Thinking...")

    def worker():
        try:
            reply = call_api(prompt)
        except Exception as exc:
            reply = f"Error: {exc}"
        root.after(0, show_reply, reply)

    threading.Thread(target=worker, daemon=True).start()


def show_reply(text: str):
    output_box.delete("1.0", tk.END)
    output_box.insert(tk.END, text)
    send_btn.config(state=tk.NORMAL)


root = tk.Tk()
root.title("Offline AI")
root.geometry("520x360")

input_box = tk.Text(root, height=5)
input_box.pack(fill=tk.X, padx=10, pady=(10, 4))

send_btn = tk.Button(root, text="Send", command=on_send)
send_btn.pack(pady=4)

output_box = tk.Text(root, height=11)
output_box.pack(fill=tk.BOTH, expand=True, padx=10, pady=(4, 10))

root.mainloop()
