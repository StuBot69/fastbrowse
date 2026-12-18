"""Prints the README tables from the files in results/. No browser, no model: anyone can check the sums.
usage: python3 benchmarks/totals.py"""
import json
from pathlib import Path
R = Path(__file__).resolve().parent / "results"
rows = lambda f: [json.loads(l) for l in open(R / f)]
final = rows("final.jsonl"); sites = {r["site"] for r in final}
usual = [r for r in rows("strict.jsonl") if r["arm"] == "snapshot" and r["visit"] == 1 and r["site"] in sites]
print(f"{len(sites)} live websites, one question each\n")
print(f"{'':32}{'tokens':>10}{'time':>9}")
print(f"{'Usual agent page view':32}{sum(r['in'] for r in usual):>10,}{round(sum(r['total_s'] for r in usual)):>8}s")
for v, name in ((1, "FastBrowse, first visit"), (2, "FastBrowse, repeat visit")):
    x = [r for r in final if r["visit"] == v]
    print(f"{name:32}{sum(r['tokens'] for r in x):>10,}{round(sum(r['total'] for r in x)):>8}s")
rep = [r for r in final if r["visit"] == 2]
agree = sum(1 for r in rep if r["ok"] and r["ref"] is not None and r["answer"].strip().lower() == r["ref"].strip().lower())
print(f"\nRepeat answers word-for-word the same as a fresh full read: {agree} of {len(rep)} (the rest were checked by eye: same fact, other wording)")
fresh = json.loads((R / "fresh-own.json").read_text())
for v in (1, 2):
    x = [r for r in fresh if r["visit"] == v]
    print(f"14 unseen websites, visit {v}: {sum(r['tokens'] for r in x):,} tokens, {sum(r['ok'] for r in x)} of {len(x)} answered")
