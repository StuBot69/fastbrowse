# FastBrowse

**A browser for AI agents that remembers pages, so it doesn't pay to read them twice.**

Most browser agents give the AI the whole page on every visit, even when nothing has changed. FastBrowse reads a page once, keeps a short note and the passage each answer came from, then checks on the next visit, without AI, whether that passage still stands.

## Measured

18 live websites, one question each, local Qwen4 35B-A3B model, December 2026.

| | Tokens read by the AI | Time |
|---|---|---|
| Usual agent page view, every visit | 229,460 | 513 s |
| FastBrowse, first visit | 71,672 (69% fewer) | 339 s |
| FastBrowse, repeat visit | **10,610 (95% fewer)** | **57 s** |

- All 18 repeat answers agreed with a fresh full read.
- **14 websites never used while building it:** 53,268 tokens on the first visit, 1,238 on the repeat (98% fewer). 13 of 14 answered; for the other, the model said the page didn't have the answer.
- **Repeat page opens:** 3.7 s → 0.4 s, and data fetched 7.5 MB → 1.5 MB, from the browser's own cache while it stays open. The memory check takes about 4 ms.

Method, raw results and scripts: [`benchmarks/`](benchmarks/). Check the sums with `python3 benchmarks/totals.py`.

## Try it

```bash
git clone https://github.com/StuBot69/fastbrowse.git && cd fastbrowse
./setup.sh
.venv/bin/python fb.py read https://en.wikipedia.org/wiki/Lodestone --ask "What is it made of?"
.venv/bin/python fb.py read https://en.wikipedia.org/wiki/Lodestone --ask "What is it made of?"   # second time: from memory
```

To let an agent use it: `fb mcp` gives any MCP harness an `open_page` tool.

## How it works

1. **First visit:** plain text, about a third of the usual page view. A note and the source passage are kept.
2. **Repeat visit:** the page is opened live and compared with ordinary code.
3. **Passage unchanged:** the saved answer is reused and the AI isn't called.
4. **Something relevant changed:** the AI reads only the changed parts, or the whole page when context matters.

Answers that can't be traced to words on the page aren't kept. Error pages and bot checks are never remembered. Questions about "today", "current" or "next" are read again on a new day.

## Honest limits

- Small tests: 18 + 14 live sites, one question each. Not a broad benchmark.
- The speed-up from the browser cache only happens while the browser stays open (`fb mcp`), not with one-off `fb read` calls.
- It doesn't yet check `robots.txt`, and saved pages don't expire yet. Both are planned, together with a visit limit per site.
- Needs a small text model for notes (local or any OpenAI-compatible endpoint). Without one, it still works but sends the whole text every time.
- It doesn't try to get round bot checks or sign-in walls. If a site blocks it, it reports that.
- Tested on macOS with Camoufox and Chromium.

## Works with

[BotLeash](https://github.com/StuBot69/camofox-browser/tree/botleash), which holds anything an agent tries to send until a person says yes. They're separate tools, and FastBrowse can use BotLeash's browser.

## Other tools in this repo: eyes-first image hunting

FastBrowse began as a picture-finding browser that looks with a vision model instead of sending the page's code to an LLM. Those commands are still here.

### Commands (`fb.py`)

| command | what |
|---|---|
| `fb hunt --ask "..." [--site pixabay\|pexels\|unsplash\|deviantart\|commons] [--verify "..."] [--out runs/NAME]` | eyes-first hunt + download + vision receipt |
| `fb replay --tape runs/NAME --href <url> [--ask ...]` | blind replay of a learned href (no hunt, hybrid gate) |
| `fb verify <file> --ask "..."` | eyes on a file: YES/NO + sentence |
| `fb read <url> [--full] [--ask "..."]` | read a page; repeats give a saved note + what changed, or reuse an answer whose passage still stands |
| `fb mcp` | the same as an `open_page` tool for any MCP harness |
| `fb sites` | learned site knowledge + stale flags |
| `fb rules` | the 16 hard-won rules |
| `fb doctor` | health check: venv, browsers, vision endpoints |

### Vision (optional, degrades gracefully)

Eyes-first hunting needs an OpenAI-compatible vision endpoint. We call the
primary endpoint "Jasper" and the fallback "Groq" in logs — role names,
not machines. Bring your own:

```bash
cp .env.example .env   # then fill in your endpoints
.venv/bin/python fb.py doctor   # confirms what is reachable
```

No endpoint (or `FASTBROWSE_NO_VISION=1`) → hunt falls back to
first-result, receipt reports `SKIP`. Nothing crashes; the report says
what wasn't verified. Reference setup: Qwen2.5-VL-7B on llama.cpp on your
own box (~21s/look, local = electricity, not tokens).

Other knobs: `FASTBROWSE_PICS_DIR` (default `~/Downloads/pictures`),
`FASTBROWSE_ENGINE` (`camofox` or `chromium`).

### How image hunting works (30 seconds)

1. **Learn**: search → consent sweep → `grid_hunt` (badged thumbnails,
   vision verdicts PICK/SCROLL/STOP, pre-look overlay sweep +
   layout-shift tripwire) → photo page → tolerant download (rule 15) →
   `vision_check` receipt. Selectors land in `phase5/sites/<domain>/`.
2. **Replay blind**: learned href + TEXT gate (Jaccard ≥0.95) with dHash
   second opinion. Both fail = drift → `needs_relearn` flag, one
   snapshot, stop. Either passes = noise, carry on.
3. **Report**: every run writes `run-report.json` — step times,
   `planner_bytes`, `est_observation_tokens` (bytes/4, the cost a naive
   agent WOULD have paid), `llm_calls: 0`, vision verdict.

### Layout

- `fb.py`, `fb_config.py`, `setup.sh`, `requirements.txt` — packaging
- `phase1/` measure · `phase2/` sentinel · `phase3/` site profiles
- `phase4/blind.py` — blind runner + hybrid drift gate
- `phase5/` — `grid_hunt.py`, `pixabay_suite.py`, `sydney_suite.py`,
  `learn.py` (headed human drive), `replay.py`, `sites/`, `runs/`
- `phase6/hover.py` — hover physics · `human_mouse.py` — Bezier mouse
- `REPORT.md` — full numbers + rules · `phase*/RESULTS.md` — per-phase

Run bulk (`profile/`, `downloads/`, raw `events.json`, browser
binaries) is gitignored — reports + action maps are the memory.

## Licence

MIT. Uses Playwright (Apache 2.0) and optionally Camoufox (MPL 2.0).
