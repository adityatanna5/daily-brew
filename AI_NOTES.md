# AI_NOTES

## 3 places the AI got something wrong or sub-optimal

1. **Part C `o.items` Jinja2 bug**
   - **What went wrong:** AI used `{{ o.items }}` and `{{ t.latest_order.items }}` in `partC_order_tool/templates/index.html`, rendering `<built-in method items of dict object ...>`.
   - **How I caught it:** Searched `9876500011` and `DL883355` in the browser and saw the method repr in the Items column.
   - **Fix:** Switched to bracket notation (`o['items']` and `t.latest_order['items']`).
   - **Log:** `ai-logs/session-main.md`

2. **`llm.py` truncation & hidden thinking tokens**
   - **What went wrong:** Early `llm.py` used `maxOutputTokens: 400`, read only `candidatesTokenCount` (ignoring `thoughtsTokenCount`), and only read `parts[0]` (truncating Q11).
   - **How I caught it:** Read `results_baseline.json` after Phase 1 and noticed 5 answers cut off mid-sentence.
   - **Fix:** Raised `maxOutputTokens` to `1024`, added `thoughtsTokenCount` to output token count, and joined response parts cleanly.
   - **Log:** `ai-logs/session-main.md`

3. **Mine Q2 missing 2–6°C**
   - **What went wrong:** Even with `kb-001` retrieved, `improved.py` Q2 omitted the 2–6°C refrigeration temperature (only mentioned 7 days).
   - **How I caught it:** Hand-scored all 15 answers against `eval/expected.md`.
   - **Fix:** Marked Mine Q2 `false` honestly (`14/15`) rather than inflating the score.
   - **Log:** `ai-logs/session-main.md`

## 1 decision I made against the AI's suggestion
- **AI suggested:** Pick either Part A or Part C ("a small thing done well beats a big thing half done").
- **I chose:** Build both Part C and Part A (one phase at a time, verifying each in the browser).
- **Why:** Wanted to demonstrate both backend SQLite/Flask indexing and frontend JSON-driven mobile UI while still checking every detail manually.