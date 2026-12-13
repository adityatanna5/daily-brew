"""Prints the Part B results table from results_*.json. Real numbers only."""
import json, os
from dotenv import load_dotenv
load_dotenv()
PI = float(os.getenv("PRICE_IN_PER_M", 0)); PO = float(os.getenv("PRICE_OUT_PER_M", 0))
FX = float(os.getenv("USD_TO_INR", 85))

def stats(path, key):
    r = json.load(open(path, encoding="utf-8")); n = len(r)
    ai = sum(x["input_tokens"] for x in r) / n
    ao = sum(x["output_tokens"] for x in r) / n
    cost = (ai / 1e6 * PI + ao / 1e6 * PO) * FX * 1000   # ₹ per 1,000 questions
    lat = sum(x["latency_s"] for x in r) / n
    good = "TBD"
    if os.path.exists("eval/scores.json"):
        s = json.load(open("eval/scores.json")).get(key, {})
        vals = [v for v in s.values() if v is not None]
        if len(vals) == n: good = f"{sum(1 for v in vals if v)}/{n}"
    return ai, ao, cost, lat, good

print("| Version | Avg in tok | Avg out tok | ₹/1,000 Q | Avg latency (s) | Good |")
print("|---|---|---|---|---|---|")
for name, path, key in [("Baseline", "results_baseline.json", "baseline"), ("Mine", "results_mine.json", "mine")]:
    if os.path.exists(path):
        a = stats(path, key)
        print(f"| {name} | {a[0]:.0f} | {a[1]:.0f} | {a[2]:.2f} | {a[3]:.2f} | {a[4]} |")
