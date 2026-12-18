"""What does the browser's own cache give? Same 10 pages: A new browser each time; B the same browser going back. Counts bytes fetched, and times
the page-open alone and the memory check alone."""
import sys, time, json, statistics as st; from pathlib import Path
R = Path(__file__).resolve().parent; sys.path[:0] = [str(R.parent), str(R)]
import page_memory as pm
from sites import SITES
JS = """() => { const r=[...performance.getEntriesByType('navigation'),...performance.getEntriesByType('resource')]; return {n:r.length, net:r.reduce((a,x)=>a+(x.transferSize||0),0), doc:r[0].transferSize} }"""
U = [(s, u) for s, u, _ in SITES if s in ("wikipedia", "gh-release", "pypi", "bbc-news", "guardian", "gov-uk", "nhs", "mdn", "gutenberg", "bbc-food")]
rows = []
def go(b, s, u, tag):
    t = time.time(); b.page.goto(u, wait_until="domcontentloaded", timeout=45000); o = time.time() - t; w = pm.settle(b.page); text = b.page.evaluate("() => document.body.innerText"); j = b.page.evaluate(JS)
    rows.append(dict(site=s, tag=tag, open=round(o, 2), settle=w, kb=round(j["net"] / 1024), doc_kb=round(j["doc"] / 1024), files=j["n"])); print(rows[-1], flush=True); return text
keep = pm.Browser(); old = {}
for s, u in U: old[s] = go(keep, s, u, "1 same browser, first")
mem = []
for s, u in U:
    t = go(keep, s, u, "2 same browser, again"); a = time.perf_counter(); pm.changes([pm._h(l) for l in pm.lines_of(old[s])], [pm._h(l) for l in pm.lines_of(t)]); mem.append((time.perf_counter() - a) * 1000)
keep.close()
for s, u in U:
    b = pm.Browser(); go(b, s, u, "3 new browser each time"); b.close()
for t in sorted({r["tag"] for r in rows}): g = [r for r in rows if r["tag"] == t]; print(t, "| open median", st.median(r["open"] for r in g), "| settle", st.median(r["settle"] for r in g), "| KB fetched total", sum(r["kb"] for r in g), "| main page KB", sum(r["doc_kb"] for r in g), "| files", sum(r["files"] for r in g))
print("memory check ms median", round(st.median(mem), 1), "max", round(max(mem), 1))
