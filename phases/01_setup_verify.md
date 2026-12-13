# Phase 1: Setup & verify (30 min)
Tasks:
1. Check the folder structure matches AGENTS.md. Create venv, `pip install -r requirements.txt`.
2. Verify `.env` exists with a working key (ask me if not). Run a 1-line smoke test of `call_llm("You are a test","Say hi")` and print tokens in/out.
3. Confirm `kb/` has kb-001..kb-018 and that kb-001..005 match the assignment text exactly.
4. Run `python baseline.py` -> `results_baseline.json`. Show me 2 answers + token counts.
5. `git init`, make first commit (confirm .env is NOT staged).
Stop and report. Mention if provider free-tier rate limits cause errors (add small sleep/retry in a focused edit if needed).
