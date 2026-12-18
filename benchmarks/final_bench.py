"""Headline numbers for the finished page_memory.py: same 18 sites and questions, live, nothing else running. First visit, then repeat.
Total time = page ready + model. After each timed repeat, an untimed fresh full read of the same page is the reference answer."""
import json, os, shutil, sys, time
from pathlib import Path
R = Path(__file__).resolve().parent; sys.path[:0] = [str(R.parent), str(R)]
from common import LLM, MODEL
os.environ.update(FASTBROWSE_TEXT_URL=LLM + "/v1/chat/completions", FASTBROWSE_TEXT_MODEL=MODEL, FASTBROWSE_TEXT_EXTRA='{"chat_template_kwargs": {"enable_thinking": false}, "cache_prompt": false}', FASTBROWSE_MEMORY_DIR=str(R / "runs/final-memory"))
(R / "runs").mkdir(exist_ok=True); shutil.rmtree(R / "runs/final-memory", ignore_errors=True)
import page_memory as pm
from sites import SITES
rd = pm.Reader(); out = open(R / "runs/final.jsonl", "w")
for visit in (1, 2):
    for site, url, q in SITES:
        if site in ("openlibrary", "stackoverflow"): continue
        t0 = time.time(); a = rd.ask(url, q); s = round(time.time() - t0, 2); ref = None
        if visit == 2 and a["ok"]:
            ref = pm.ask_text(q, rd.browser.page.evaluate("() => document.body.innerText")[:80000])["answer"]
        row = dict(visit=visit, site=site, ok=a["ok"], how=a["how"], tokens=a["in"], out=a["out"], ready=a["ready_s"], total=s, answer=a["answer"], ref=ref, err=a.get("error"))
        out.write(json.dumps(row, ensure_ascii=False) + "\n"); out.flush(); print(json.dumps(row, ensure_ascii=False)[:420], flush=True); time.sleep(1)
rd.close()
