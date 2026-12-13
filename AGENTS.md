# AGENTS.md – Daily Brew take-home

## Context
Take-home for a Tech Intern role. Made-up D2C coffee brand "Daily Brew". Deliverables: Part B (mandatory: make "Brew Buddy" AI assistant cheaper without making it worse, prove with numbers) + ONE of Part A (product page) or Part C (order-lookup tool for support). Full spec: `phases/` folder. Quality, honest measurement and clear thinking beat quantity.

## Structure
- `kb/` knowledge base, one entry per file (kb-001.md …). Entries 001–005 are given by the assignment; DO NOT edit their meaning.
- `llm.py` provider-agnostic `call_llm(system, user, model=None) -> (text, tokens_in, tokens_out)`; real provider token counts.
- `baseline.py` assignment starter (sends whole KB). Keep it working; do not delete.
- `improved.py` my cheaper version (to be built in Phase 1).
- `evaluate.py` computes the results table from results_*.json.
- `eval/questions.txt`, `eval/expected.md` 15 test questions + expected answers.
- `partA_product_page/` or `partC_order_tool/` (whichever I choose).
- `ai-logs/` raw AI session logs. `AI_NOTES.md` AI mistakes log.

## How to run
See README.md. Python 3.10+, `pip install -r requirements.txt`, copy `.env.example` to `.env`.

## Conventions
- Python, simple readable code, small functions, type hints where cheap, comments explaining WHY.
- No API keys in the repo, ever. Use `.env` (gitignored) and `.env.example`.
- Total API spend must stay well under ₹200: use a free tier / cheap model, run the 15-question eval sparingly, cache nothing sensitive.
- Report REAL measured numbers only. Never invent or estimate token counts, latency or scores.
- Cost formula: `(tok_in/1e6*PRICE_IN + tok_out/1e6*PRICE_OUT) * USD_TO_INR`.

## Do NOT
- Do not hard-code product content in HTML (Part A) – it must come from JSON.
- Do not commit `.env`, `.db`, or secrets.
- Do not fake results or "good answer" scores. I (the human) score answers by hand.
- Do not silently make big decisions: explain choices, and ASK me when ambiguous.
- Do not rewrite finished files wholesale; make focused edits.

## Working agreement (IMPORTANT – I'm evaluated on how I direct and check you)
- Work phase by phase from `phases/`. Stop at the end of each phase and summarise what you did + what I should verify.
- After each phase: tell me anything you were unsure about so I can log it in AI_NOTES.md.
- I must be able to explain every line. Keep code simple; explain non-obvious choices.
