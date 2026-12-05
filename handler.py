"""
RunPod serverless handler for Qwen4 on Ollama 0.40.21+.
Starts Ollama, pulls the model, then proxies chat requests.
"""
import os
import subprocess
import time
import json
import runpod
import requests
from threading import Thread

OLLAMA_PORT = 11434
OLLAMA_URL = f"http://127.0.0.1:{OLLAMA_PORT}"
MODEL = os.getenv("OLLAMA_MODEL", "qwen4")

def start_ollama():
    print("Starting Ollama server...")
    subprocess.Popen(["ollama", "serve"])

def wait_for_ollama(timeout=120):
    start = time.time()
    while time.time() - start < timeout:
        try:
            r = requests.get(f"{OLLAMA_URL}/api/tags", timeout=5)
            if r.status_code == 200:
                print("Ollama is healthy")
                return True
        except Exception:
            pass
        time.sleep(2)
    raise RuntimeError("Ollama failed to become healthy")

def ensure_model():
    """Pull the model if not already present."""
    print(f"Ensuring model {MODEL} is available...")
    try:
        r = requests.get(f"{OLLAMA_URL}/api/tags", timeout=10)
        models = [m.get("name", "") for m in r.json().get("models", [])]
        if any(MODEL in m for m in models):
            print(f"Model {MODEL} already present")
            return True
    except Exception as e:
        print(f"Tag check failed: {e}")

    # Pull the model
    print(f"Pulling {MODEL}...")
    try:
        r = requests.post(
            f"{OLLAMA_URL}/api/pull",
            json={"name": MODEL, "stream": False},
            timeout=1800,  # 30 min for large model
        )
        r.raise_for_status()
        print(f"Model {MODEL} pulled successfully")
        return True
    except Exception as e:
        print(f"Pull failed: {e}")
        return False

def handler(job):
    """Proxy a chat request to local Ollama."""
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
    # Pass through extra options
    for k in ("top_k", "repeat_penalty", "seed", "stop"):
        if k in inp:
            payload["options"][k] = inp[k]

    try:
        r = requests.post(
            f"{OLLAMA_URL}/api/chat",
            json=payload,
            timeout=300,
        )
        r.raise_for_status()
        return r.json()
    except Exception as e:
        return {"error": str(e)}

# Boot sequence
Thread(target=start_ollama, daemon=True).start()
wait_for_ollama()
ensure_model()

# Register handler
runpod.serverless.start({"handler": handler})
