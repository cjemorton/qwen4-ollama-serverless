"""
RunPod serverless handler for Qwen4 on Ollama 0.40.21+.
Registers immediately, pulls model in background.
"""
import os
import subprocess
import time
import runpod
import requests
from threading import Thread

OLLAMA_PORT = 11434
OLLAMA_URL = f"http://127.0.0.1:{OLLAMA_PORT}"
MODEL = os.getenv("OLLAMA_MODEL", "qwen4")

model_ready = False
model_error = None

def start_ollama():
    print("Starting Ollama server...", flush=True)
    subprocess.Popen(["ollama", "serve"])

def wait_for_ollama(timeout=120):
    start = time.time()
    while time.time() - start < timeout:
        try:
            r = requests.get(f"{OLLAMA_URL}/api/tags", timeout=5)
            if r.status_code == 200:
                print("Ollama is healthy", flush=True)
                return True
        except Exception:
            pass
        time.sleep(2)
    raise RuntimeError("Ollama failed to become healthy")

def ensure_model():
    global model_ready, model_error
    print(f"Ensuring model {MODEL} is available...", flush=True)
    try:
        wait_for_ollama()
        r = requests.get(f"{OLLAMA_URL}/api/tags", timeout=10)
        models = [m.get("name", "") for m in r.json().get("models", [])]
        if any(MODEL in m for m in models):
            print(f"Model {MODEL} already present", flush=True)
            model_ready = True
            return
        print(f"Pulling {MODEL}...", flush=True)
        r = requests.post(
            f"{OLLAMA_URL}/api/pull",
            json={"name": MODEL, "stream": False},
            timeout=1800,
        )
        r.raise_for_status()
        print(f"Model {MODEL} pulled successfully", flush=True)
        model_ready = True
    except Exception as e:
        model_error = str(e)
        print(f"Model setup failed: {e}", flush=True)

def handler(job):
    if model_error:
        return {"error": f"model setup failed: {model_error}"}
    if not model_ready:
        return {"error": "model still loading, retry shortly"}

    inp = job.get("input", {})
    messages = inp.get("messages", [])
    if not messages:
        return {"error": "messages required"}

    payload = {
        "model": MODEL,
        "messages": messages,
        "stream": False,
        "options": {
            "temperature": inp.get("temperature", 0.7),
            "top_p": inp.get("top_p", 0.9),
            "num_predict": inp.get("max_tokens", 512),
        },
    }
    for k in ("top_k", "repeat_penalty", "seed", "stop"):
        if k in inp:
            payload["options"][k] = inp[k]

    try:
        r = requests.post(f"{OLLAMA_URL}/api/chat", json=payload, timeout=300)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"error": str(e)}

# Start Ollama + model pull in background, register handler immediately
Thread(target=start_ollama, daemon=True).start()
Thread(target=ensure_model, daemon=True).start()
runpod.serverless.start({"handler": handler})
