# Daily Brew – Take-home (Part B + Part C + Part A)

Built for the Daily Brew Tech Intern take-home assignment:
- **Part B (mandatory)**: Cost-optimized **Brew Buddy** customer assistant ([improved.py](improved.py)) compared against starter [baseline.py](baseline.py).
- **Part C**: Internal **"Where is my order?"** support lookup tool ([partC_order_tool/](partC_order_tool/)) using Python, SQLite, and Flask.
- **Part A**: Reusable **Product page template + date-gated offer banner** ([partA_product_page/](partA_product_page/)) using plain HTML/CSS/JS and JSON configs.

---

## Run in under 5 minutes

### 1. Setup & Part B (Brew Buddy)
```bash
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env   # add your real LLM_API_KEY and model/pricing values
python baseline.py     # -> results_baseline.json
python improved.py     # -> results_mine.json
python evaluate.py     # -> prints comparison table
```

> Note: Evaluation below ran on `LLM_MODEL_BIG=gemini-3.5-flash-lite` with `PRICE_IN_PER_M=0.30`, `PRICE_OUT_PER_M=2.50`, `USD_TO_INR=85`.

### 2. Part C ("Where is my order?" support tool)
```bash
python partC_order_tool/gen_data.py    # creates 1,000 orders + 40 tickets in partC_order_tool/data/
python partC_order_tool/load_db.py     # imports CSVs into indexed SQLite (partC_order_tool/orders.db)
python partC_order_tool/app.py         # open http://127.0.0.1:5050
```
Optional: run `python partC_order_tool/benchmark_100k.py` to measure `EXPLAIN QUERY PLAN` and timings on 100,000 orders.

### 3. Part A (Product page + offer banner)
```bash
python -m http.server 8000 --directory partA_product_page
```
Open:
- Classic: `http://127.0.0.1:8000/?product=classic-cold-brew&now=2026-12-20` (offer banner visible)
- Hazelnut + past date: `http://127.0.0.1:8000/?product=hazelnut-cold-brew&now=2026-11-15` (offer banner hidden)
- Future date: `http://127.0.0.1:8000/?product=classic-cold-brew&now=2027-01-05` (offer banner hidden)

---

## Part B results

Cost formula (in `evaluate.py`, matching `AGENTS.md`):

$$\text{Est. cost per 1,000 Q (₹)} = \left(\frac{\text{avg\_in}}{10^6} \times 0.30 + \frac{\text{avg\_out}}{10^6} \times 2.50\right) \times 85 \times 1000$$

| Version | Avg input tokens | Avg output tokens | Est. cost / 1,000 Q (₹) | Avg latency (s) | Good answers (/15) |
|---|---:|---:|---:|---:|---|
| Baseline | 1173 | 38 | 37.98 | 1.07 | 14/15 |
| Mine | 243 | 39 | 14.40 | 0.86 | 14/15 |

- **79.3% fewer input tokens** (1,173 → 243) and **62.1% lower cost per 1,000 questions** (₹37.98 → ₹14.40) at the same **14/15** hand-scored quality on `gemini-3.5-flash-lite`.

## Why I chose this approach
1. **Skip the LLM for plain order-status queries**: Questions like *"My order hasn't arrived"* match `is_order_status_question()` (excluding complaints/leaks/refunds/COD) and return a fixed `kb-004` handoff message asking for the order number—**0 tokens** and ~0 ms latency.
2. **BM25 top-3 retrieval (`rank_bm25`)**: Instead of pasting all 18 KB files (`~1,173` input tokens) into every prompt, `improved.py` parses each `kb-*.md` file into `{id, topic, text}` and sends only the top 3 entries (`~243` input tokens). A small `HINGLISH_MAP` + simple suffix normalization ensures Hinglish queries (*"kitne din chalega"*, *"khulne ke baad"*) retrieve `kb-001` and `kb-009` reliably.
3. **Medical safety rule**: Queries matching medical keywords (`pregnan*`, `heart`, `medicine`, `bp`, `diabetes`, etc.) always force `kb-003` into the top-3 context even if BM25 ranks other entries higher.
4. **Apples-to-apples prompt**: Uses the same system prompt wording as `baseline.py` plus `"Reply in the customer's language."` so cost/quality changes come cleanly from routing and retrieval.

## Bonus: Dubai / second country
To expand to Dubai (UAE) without duplicating prompts or code, country-specific settings live in JSON configs ([config/countries/in.json](config/countries/in.json) and [config/countries/ae.json](config/countries/ae.json)) containing `currency`, `languages`, `delivery_days`, `cod_limit`, `free_shipping_above`, `offers`, `support_hours`, and `kb_overlay_dir`:
- **Shared base KB + country overlay**: Keep product/brewing/safety entries (`kb-001`–`kb-003`, `kb-005`–`kb-012`) in a shared base KB, and load country-specific delivery, COD, shipping, and offer entries from `kb/countries/<cc>/` based on the active country config.
- **Dynamic prompt injection**: Inject country name, currency (`AED`), and support hours (`Sun–Fri 9 AM – 7 PM GST`) from the config JSON into the system prompt instead of hardcoding ₹ or IST.
- **Language handling**: Keep `"Reply in the customer's language"` (or detect Arabic script `[\u0600-\u06FF]` to route Arabic queries and translate/expand Arabic keywords alongside `HINGLISH_MAP`).

---

## Part C notes: Would search stay fast at 1 lakh (100,000) orders?
**Yes.** In `partC_order_tool/load_db.py`, SQLite builds B-tree indexes on `order_id` (primary key), `awb` (`idx_orders_awb`), `(customer_phone, created_at DESC)` (`idx_orders_phone_created`), and `(status, created_at)` (`idx_orders_status_created`). Single-customer lookups drop from $O(n)$ full table scans to $O(\log n)$ B-tree searches. In `app.py`, search inputs are normalized with `q.upper()` in Python rather than `UPPER(order_id)` in SQL so SQLite can actually use the indexes.

Measured on a generated **100,000-row** SQLite DB (`python partC_order_tool/benchmark_100k.py`):
- **By `order_id` (PK)**: `0.113 ms/query` — `SEARCH orders USING INDEX sqlite_autoindex_orders_1 (order_id=?)`
- **By `awb` (`idx_orders_awb`)**: `0.125 ms/query` — `SEARCH orders USING INDEX idx_orders_awb (awb=?)`
- **By `customer_phone` newest-first (`idx_orders_phone_created`)**: `0.112 ms/query` — `SEARCH orders USING INDEX idx_orders_phone_created (customer_phone=?)`
- **Flagged delayed shipments (`idx_orders_status_created`)**: `122.780 ms/query` (`21,959` matching rows) — `SEARCH orders USING INDEX idx_orders_status_created (status=? AND created_at<?)`

---

## Part A notes: Product page & safe live-store release plan
- Verified at **375 px** mobile viewport width (zero horizontal overflow, sticky buy bar, `<details>` FAQ accordions, computed `% OFF`, and date-gated offer banner tested with `?now=2026-12-20`, `?now=2026-11-15`, and `?now=2027-01-05`).
- **Safe live-store release plan**:
  1. **Staging / preview theme**: Deploy changes to an unpublished preview theme first and test `?product=...` across both products plus `?now=` past/active/future dates at 375 px mobile and desktop widths.
  2. **Pre-release checklist**: Verify JSON parses cleanly, `% OFF` matches `(mrp - price) / mrp`, images have `alt` text, and the page fails gracefully if a slug/config is missing.
  3. **Config-gated offer banner**: Keep offer dates and text in `config/offer.json` so marketing can disable or adjust a promo without touching HTML/JS.
  4. **Instant rollback**: Publish as a tagged release/theme snapshot; if anything breaks in production, revert the commit or switch back to the previous live theme version in one click.

---

## What I'd do next with another week
- **Part B**: Add small-vs-big model routing (`LLM_MODEL_SMALL` for simple FAQ lookups, `LLM_MODEL_BIG` for complex/angry/multi-part queries) with per-model cost tracking in `evaluate.py`; add unit tests for retrieval recall and medical safety overrides; normalize common Devanagari/Arabic queries.
- **Part C**: Persist support replies and ticket status updates (`open` → `closed`) in SQLite, add pagination on the delayed-orders panel for larger volumes, and wrap Flask queries in pytest integration tests.
- **Part A**: Add JSON schema validation in CI, an automated Playwright check asserting zero horizontal overflow at 375 px across all product slugs, and real WebP product photography with `srcset`.
