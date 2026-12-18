"""The finished page_memory.py on live pages: first visit, then repeat. Notes, answers, page-ready time, and whether the quick wait missed any text
compared with waiting 3 s longer."""
import json, os, sys, time, shutil
from pathlib import Path
R = Path(__file__).resolve().parent; sys.path[:0] = [str(R.parent), str(R)]
from common import LLM, MODEL
os.environ["FASTBROWSE_TEXT_URL"] = LLM + "/v1/chat/completions"; os.environ["FASTBROWSE_TEXT_MODEL"] = MODEL
os.environ["FASTBROWSE_TEXT_EXTRA"] = '{"chat_template_kwargs": {"enable_thinking": false}}'; os.environ["FASTBROWSE_MEMORY_DIR"] = str(R / "runs/live-memory")
(R / "runs").mkdir(exist_ok=True); shutil.rmtree(R / "runs/live-memory", ignore_errors=True)
import page_memory as pm
from sites import SITES
rd = pm.Reader(); out = open(R / "runs" / "live-real.jsonl", "w")
for visit in (1, 2):
    for site, url, q in SITES:
        if site in ("openlibrary", "stackoverflow"): continue
        n = rd.read(url); later = ""
        if n["ok"]: rd.browser.page.wait_for_timeout(3000); later = rd.browser.page.evaluate("() => document.body.innerText")
        a = rd.ask(url, q)
        full = len(later); shown = len(n["text"])
        missed = None
        if visit == 1 and later: A, B = pm.lines_of(n["text"]), pm.lines_of(later[:pm.CAP]); missed = len(pm.changes(A, B)[0]), len(B)
        row = dict(visit=visit, site=site, ok=n["ok"], how=n["how"], ready=n["ready_s"], shown=shown, page=full, missed=missed, answer=a["answer"], ans_how=a["how"], ans_in=a["in"], ans_ready=a["ready_s"], err=a.get("error"))
        out.write(json.dumps(row, ensure_ascii=False) + "\n"); out.flush(); print(json.dumps(row, ensure_ascii=False)[:400], flush=True)
f = rd.read("https://www.gov.uk/bank-holidays", full=True); print("FULL VIEW", f["ok"], len(f["text"]), [l.strip() for l in f["text"].splitlines() if "cotland" in l or "Northern" in l][:8]); rd.close()
