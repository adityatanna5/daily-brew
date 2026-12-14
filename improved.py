# improved.py: cheaper Brew Buddy using order-status skip + BM25 top-3 retrieval + safety rule.
import glob
import json
import re
import time
from rank_bm25 import BM25Okapi
from llm import call_llm

SYSTEM_PROMPT = """You are Brew Buddy, the friendly assistant for Daily Brew
coffee.
Answer ONLY using the knowledge base below. If the answer is not in it, say you
are not sure and offer to connect the customer to the support team.
Never give medical advice. Reply in the customer's language.
KNOWLEDGE BASE:
{kb}
"""

ORDER_STATUS_REPLY = (
    "Orders ship in 1–2 business days and delivery usually takes 3–7 business days "
    "depending on your pin code. For your specific order status, please share your "
    "order number and I will connect you with our support team."
)

# Small Hinglish -> English keyword expansion so BM25 matches Hinglish questions
HINGLISH_MAP = {
    "kitne": ["how", "many"],
    "din": ["days", "day"],
    "chalega": ["last", "finish", "shelf", "fresh"],
    "rehta": ["stay", "fresh", "last"],
    "rehte": ["stay", "fresh", "last"],
    "khulne": ["opened", "opening"],
    "baad": ["after"],
    "hafte": ["weeks"],
    "aaya": ["arrived"],
    "nahi": ["not"],
    "kab": ["when"],
    "kahan": ["where"],
    "kaise": ["how"],
    "banao": ["make"],
    "banaye": ["make"],
}

MEDICAL_KEYWORDS = (
    "pregnan", "heart", "medicine", "medication", "doctor",
    "bp", "blood pressure", "diabetes", "medical", "disease",
)

ORDER_STATUS_PATTERNS = (
    "where is my order",
    "order status",
    "track my order",
    "order hasn't arrived",
    "order hasnt arrived",
    "hasn't arrived",
    "not arrived",
    "order nahi aaya",
    "order kab aayega",
)

ORDER_EXCLUDE_WORDS = ("leak", "leaked", "damaged", "broken", "refund", "cancel", "cash", "cod")


def load_kb_entries(pattern: str = "kb/*.md") -> list[dict]:
    """Parse KB markdown files into a list of {id, topic, text, raw} dicts."""
    entries = []
    for path in sorted(glob.glob(pattern)):
        raw = open(path, encoding="utf-8").read().strip()
        entry_id = re.search(r"id:\s*(.+)", raw)
        topic = re.search(r"topic:\s*(.+)", raw)
        text = re.search(r"text:\s*(.+)", raw, re.DOTALL)
        entries.append({
            "id": entry_id.group(1).strip() if entry_id else path,
            "topic": topic.group(1).strip() if topic else "",
            "text": text.group(1).strip() if text else raw,
            "raw": raw,
        })
    return entries


def tokenize(text: str) -> list[str]:
    """Lowercase tokenizer with Hinglish expansion and simple suffix normalization."""
    words = re.findall(r"[a-z0-9]+", text.lower())
    tokens = []
    for w in words:
        tokens.append(w)
        if w in HINGLISH_MAP:
            tokens.extend(HINGLISH_MAP[w])
        # Simple suffix stripping so 'leaked'~'leaking', 'opened'~'opening', 'nuts'~'nut'
        for suffix in ("ing", "ed", "es", "s"):
            if len(w) > 4 and w.endswith(suffix):
                tokens.append(w[: -len(suffix)])
                break
    return tokens


def is_order_status_question(question: str) -> bool:
    """Detect plain order-status questions that can skip the LLM safely."""
    q = question.lower()
    if any(bad in q for bad in ORDER_EXCLUDE_WORDS):
        return False
    return any(pat in q for pat in ORDER_STATUS_PATTERNS)


def is_medical_question(question: str) -> bool:
    """Detect health/medical questions so kb-003 is always included."""
    q = question.lower()
    return any(kw in q for kw in MEDICAL_KEYWORDS)


KB_ENTRIES = load_kb_entries()
BM25 = BM25Okapi([tokenize(f"{e['topic']} {e['text']}") for e in KB_ENTRIES])


def retrieve_top_k(question: str, k: int = 3) -> list[dict]:
    """Return top-k KB entries via BM25, guaranteeing kb-003 for medical queries."""
    scores = BM25.get_scores(tokenize(question))
    ranked_idx = sorted(range(len(KB_ENTRIES)), key=lambda i: scores[i], reverse=True)
    selected = [KB_ENTRIES[i] for i in ranked_idx[:k]]

    # Safety rule: always include kb-003 (health-safety) for medical questions
    if is_medical_question(question) and all(e["id"] != "kb-003" for e in selected):
        kb_003 = next((e for e in KB_ENTRIES if e["id"] == "kb-003"), None)
        if kb_003:
            selected = [kb_003] + selected[: k - 1]
    return selected


def answer(question: str) -> dict:
    """Answer a customer question using skip-LLM or top-3 BM25 retrieval."""
    start = time.time()
    if is_order_status_question(question):
        return {
            "question": question,
            "answer": ORDER_STATUS_REPLY,
            "input_tokens": 0,
            "output_tokens": 0,
            "latency_s": round(time.time() - start, 2),
            "route": "skip",
            "retrieved_ids": ["kb-004"],
        }

    top_entries = retrieve_top_k(question, k=3)
    kb_snippet = "\n".join(e["raw"] for e in top_entries)
    text, tok_in, tok_out = call_llm(SYSTEM_PROMPT.format(kb=kb_snippet), question)
    return {
        "question": question,
        "answer": text,
        "input_tokens": tok_in,
        "output_tokens": tok_out,
        "latency_s": round(time.time() - start, 2),
        "route": "llm",
        "retrieved_ids": [e["id"] for e in top_entries],
    }


if __name__ == "__main__":
    questions = [q.strip() for q in open("eval/questions.txt", encoding="utf-8") if q.strip()]
    results = [answer(q) for q in questions]
    json.dump(results, open("results_mine.json", "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print("done:", len(results), "questions")
