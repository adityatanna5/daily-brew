# Daily Brew – Take-home (Part B + Part __)

## Run in under 5 minutes
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # add your key
python baseline.py     # -> results_baseline.json
python improved.py     # -> results_mine.json
python evaluate.py     # -> prints results table
```

## Part B results
(Filled by Phase 1. Show cost formula: cost = (in_tokens/1e6 × price_in + out_tokens/1e6 × price_out) × USD_TO_INR)

| Version | Avg input tokens | Avg output tokens | Est. cost / 1,000 Q (₹) | Avg latency (s) | Good answers (/15) |
|---|---|---|---|---|---|
| Baseline | | | | | |
| Mine | | | | | |

## Why I chose this approach
## Bonus: Dubai / second country
## What I'd do next with another week
