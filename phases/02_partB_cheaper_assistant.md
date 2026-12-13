# Phase 2: Part B – Make Brew Buddy cheaper and better (mandatory)
Goal: cut cost without making answers worse; prove with numbers.

## Recommended approach (explain why in README)
Combine:
1. **Skip the LLM** for plain order-status questions ("where is my order", "order nahi aaya") -> fixed hand-over-to-support message asking for the order number. Zero tokens.
2. **Retrieval**: BM25 (`rank_bm25`) over KB entries, send only top-3 entries. Handle Hinglish: add a small keyword/synonym map (kitne din->days/last, chalega->last, khulne->opened, fresh->storage…) or embeddings if cheap.
3. **Safety rule**: medical keywords (pregnan*, heart, medicine, BP, diabetes…) always include kb-003 even if BM25 misses it.
4. Same prompt wording as baseline (so quality differences come from retrieval only) + keep "answer ONLY from KB, never medical advice, reply in the customer's language".
(Bonus, only if time: model routing small vs big model; caching of identical questions.)

## Build
- `improved.py` reuses `load` helpers; exposes `answer(question)` returning the same dict shape as baseline (+ `route` field: "skip"/"llm", + `retrieved_ids`). Writes `results_mine.json`.
- Parse kb files into entries (id, topic, text) in a small function.
- `evaluate.py`: reads results_baseline.json and results_mine.json; prints a markdown table: avg input tokens, avg output tokens, est cost per 1,000 questions (₹) using the formula in AGENTS.md, avg latency. Add a `good` column read from `eval/scores.json` (I fill it by hand: {"1": true, ...}); if missing, print "TBD".
- Create `eval/scores.json` template with 15 keys = null for both versions.

## Bonus: LLM judge (optional)
Separate `judge.py`: ask the model whether each answer meets the expected line (yes/no). Report agreement with my manual scores. Label clearly as judge-generated.

## Bonus: Dubai paragraph
Add `config/countries/in.json` and `ae.json` (currency, language(s), delivery days, offers, support hours, KB overlay folder) and a short README paragraph: shared base KB + per-country overlay entries, country in system prompt, Arabic reply by detecting language, prices/currency from config not text.

## Done when
- Both result files exist with real numbers
- `python evaluate.py` prints the table
- I have hand-scored answers (human task) and can explain retrieval + the cost formula
STOP and report. Remind me to log AI mistakes.
