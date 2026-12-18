# Benchmarks

The scripts and raw results behind the numbers in the main README. December 2026, macOS, Camoufox 156.0.1-beta.36, local Qwen4 35B-A3B (llama.cpp) for the notes and answers.

## Check the sums yourself (no browser, no model)

```bash
python3 benchmarks/totals.py
```

## Results

| File | What it holds | README claim |
|---|---|---|
| `results/strict.jsonl` | Usual agent page view (`arm: snapshot`), screenshots, and earlier memory builds, 20 sites, first and repeat visit | 229,460 tokens, 513 s |
| `results/final.jsonl` | The finished page memory, 18 sites: first visit, repeat visit, and a fresh full read after each repeat (`ref`) | 71,672 → 10,610 tokens; 339 s → 57 s; repeat answers agree |
| `results/fresh-own.json` | 14 websites never used while building it | 53,268 → 1,238 tokens; 13 of 14 answered |
| `results/live-real.jsonl` | Page-ready times, and whether the quick wait missed any text | |

The page cache figures (3.7 s → 0.4 s, 7.5 MB → 1.5 MB, memory check about 4 ms) come from `cache_test.py`, which prints them and saves no file.

## Re-run them

You need a llama.cpp server with an OpenAI-compatible API (it must also answer `/tokenize`). Set:

```bash
export BENCH_LLM=http://127.0.0.1:8080   # your model server
export BENCH_MODEL=qwen4                  # its model name
```

| Script | What it does |
|---|---|
| `final_bench.py` | Headline run: 18 sites, first visit then repeat |
| `fresh_bench.py own` | 14 unseen sites through FastBrowse's own browser |
| `fresh_bench.py gate PORT` | The same, with a camofox-browser server (its gate on) at `PORT` as the browser |
| `strict_bench.py OUT PORT ARMS` | Screenshots v usual page view v memory, through a camofox-browser server |
| `cache_test.py` | What the browser's own cache saves on a repeat open |
| `trap_bench.py` | A local shop page that changes behind the memory's back (price change, sale banner, reorder) |
| `live_real.py` | Page-ready times and missed text |
| `mcp_check.py` | Starts `fb mcp` as a harness would and opens a page twice |

New runs go to `benchmarks/runs/`, which git ignores. Live websites change, so your answers and token counts will differ a little.

## Limits

- One question per site, 18 + 14 sites. Small, not a broad benchmark.
- One model and one machine. Times depend heavily on both.
- Page text saved during the runs is not published (it belongs to the websites).
- Before publishing, these scripts were tidied (settings instead of fixed addresses, neutral names). They were checked to compile and to reproduce the totals from the results, not re-run end to end.
