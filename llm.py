"""Provider-agnostic call_llm. Returns (answer_text, input_tokens, output_tokens).
Uses REAL token usage from the provider response. Only needs `requests`."""
import os, time, requests
from dotenv import load_dotenv
load_dotenv()

PROVIDER = os.getenv("LLM_PROVIDER", "gemini").lower()
KEY = os.getenv("LLM_API_KEY", "")
MODEL_BIG = os.getenv("LLM_MODEL_BIG", "gemini-2.0-flash")
MODEL_SMALL = os.getenv("LLM_MODEL_SMALL", MODEL_BIG)

def call_llm(system, user, model=None):
    model = model or MODEL_BIG
    if PROVIDER == "gemini":
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        gen_cfg = {"temperature": 0.2, "maxOutputTokens": 1500}
        # Disable thinking on models that support thinkingBudget so answers aren't truncated
        if "lite" not in model.lower():
            gen_cfg["thinkingConfig"] = {"thinkingBudget": 0}
        payload = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": gen_cfg,
        }
        for attempt in range(4):
            r = requests.post(url, params={"key": KEY}, timeout=60, json=payload)
            if r.status_code == 429 and attempt < 3:
                time.sleep(10 * (attempt + 1))
                continue
            break
        r.raise_for_status(); d = r.json()
        parts = d["candidates"][0]["content"].get("parts", [])
        text = "".join(p.get("text", "") for p in parts if not p.get("thought"))
        u = d.get("usageMetadata", {})
        out_tok = u.get("candidatesTokenCount", 0) + u.get("thoughtsTokenCount", 0)
        return text.strip(), u.get("promptTokenCount", 0), out_tok
    if PROVIDER in ("groq", "openai"):
        base = {"groq": "https://api.groq.com/openai/v1", "openai": "https://api.openai.com/v1"}[PROVIDER]
        r = requests.post(f"{base}/chat/completions", timeout=60,
            headers={"Authorization": f"Bearer {KEY}"},
            json={"model": model, "temperature": 0.2, "max_tokens": 400,
                  "messages": [{"role": "system", "content": system},
                               {"role": "user", "content": user}]})
        r.raise_for_status(); d = r.json()
        return (d["choices"][0]["message"]["content"].strip(),
                d["usage"]["prompt_tokens"], d["usage"]["completion_tokens"])
    if PROVIDER == "anthropic":
        r = requests.post("https://api.anthropic.com/v1/messages", timeout=60,
            headers={"x-api-key": KEY, "anthropic-version": "2023-06-01"},
            json={"model": model, "max_tokens": 400, "system": system,
                  "messages": [{"role": "user", "content": user}]})
        r.raise_for_status(); d = r.json()
        return (d["content"][0]["text"].strip(),
                d["usage"]["input_tokens"], d["usage"]["output_tokens"])
    raise ValueError(f"Unknown LLM_PROVIDER: {PROVIDER}")
