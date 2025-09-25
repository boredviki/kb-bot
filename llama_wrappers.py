# llama_wrappers.py
import os, requests, json

# Hosted API config (replace with real values if you use hosted Llama API)
LLAMA_API_KEY = os.getenv("LLAMA_API_KEY")
LLAMA_API_URL = "https://api.llama.com/v1/generate"  # placeholder endpoint

# Ollama config
OLLAMA_BASE = "http://localhost:11434"
OLLAMA_MODEL = "llama3"

def call_hosted_llama(prompt, model="llama-3-70b-instruct", max_tokens=512, temperature=0.2):
    headers = {"Authorization": f"Bearer {LLAMA_API_KEY}", "Content-Type": "application/json"}
    payload = {"model": model, "input": prompt, "max_tokens": max_tokens, "temperature": temperature}
    resp = requests.post(LLAMA_API_URL, json=payload, headers=headers, timeout=60)
    resp.raise_for_status()
    j = resp.json()
    return j.get("output") or j.get("text") or str(j)

def call_ollama_local(prompt, model=OLLAMA_MODEL, max_tokens=512, temperature=0.2):
    url = f"{OLLAMA_BASE}/api/generate"
    data = {"model": model, "prompt": prompt, "options": {"temperature": temperature, "num_predict": max_tokens}}
    resp = requests.post(url, json=data, timeout=120, stream=True)
    resp.raise_for_status()
    out = ""
    for line in resp.iter_lines():
        if line:
            part = line.decode("utf-8")
            if '"response":' in part:
                out += json.loads(part)["response"]  # safe JSON parse
    return out.strip()

# Aliases for compatibility with chat.py
ask_llama = call_ollama_local  # Always use local Llama (Ollama) for offline
ask_llama_local = call_ollama_local