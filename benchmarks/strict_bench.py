"""THE SCOREBOARD. Same site, same task, first visit v repeat visit, live browser every time.
Records screenshots sent, model calls, tokens in/out, time (page + model), answer. Browser route only.
usage: strict_bench.py OUT PORT ARMS   ARMS = comma list of screenshots,snapshot,oldmem,fixedmem"""
import base64, sys, time
from common import *
from sites import SITES
out, port, arms = HERE / "runs" / sys.argv[1], int(sys.argv[2]), sys.argv[3].split(","); out.mkdir(parents=True, exist_ok=True)
f = out / f"strict-{port}.jsonl"; b = Camofox("strict", port); mem = {}
def shots(url, q):
    """Typical vision agent: look at the screen, scroll and look again, up to 4 looks."""
    t0 = time.time(); tab = http("POST", b.base + "/tabs", {"userId": b.user, "sessionKey": "b", "url": url})["tabId"]; n = tin = tout = 0; a = {"answer": "NOT_FOUND"}; ms = 0
    try:
        for look in range(4):
            png = urllib.request.urlopen(f"{b.base}/tabs/{tab}/screenshot?userId={b.user}", timeout=60).read()
            r = ask([{"role": "system", "content": ASK_SYS.replace("the text of a web page", "a screenshot of a web page")},
                     {"role": "user", "content": [{"type": "text", "text": "QUESTION: " + q}, {"type": "image_url", "image_url": {"url": "data:image/png;base64," + base64.b64encode(png).decode()}}]}])
            n += 1; tin += r["in"]; tout += r["out"]; ms += r["secs"]; a = parse(r["msg"].get("content"))
            if str(a.get("answer")) not in ("NOT_FOUND", "UNPARSED"): break
            http("POST", f"{b.base}/tabs/{tab}/scroll", {"userId": b.user, "direction": "down", "amount": 700})
    finally:
        try: http("DELETE", f"{b.base}/tabs/{tab}?userId={b.user}", timeout=20)
        except Exception: pass
    return {"answer": str(a.get("answer")), "shots": n, "calls": n, "in": tin, "out": tout, "model_s": round(ms, 2), "total_s": round(time.time() - t0, 2)}
def text_arm(arm, site, url, q, visit):
    t0 = time.time(); p = b.read(url); page_s = p["ready_s"]
    if p["error"]: return {"error": p["error"], "total_s": round(time.time() - t0, 2)}
    (out / f"{site}-{arm}-{port}-{visit}.txt").write_text(p.get("text") or ""); how = "read"
    if arm == "snapshot": r = qa(q, p["snapshot"][:80000])
    elif visit == 1:
        r = qa(q, p["text"][:80000]); mem[(arm, site)] = remember(p, r)
    elif arm == "oldmem":
        g = revisit_glance(mem[(arm, site)], p); r = {"answer": g["answer"], "in": 0, "out": 0, "secs": 0} if g["hit"] else qa(q, p["text"][:80000]); how = "remembered" if g["hit"] else "read"
    else: r = revisit_checked(mem[(arm, site)], p, q); how = r["rung"]
    calls = 0 if not r["in"] else 2 if how == "full read" and r["in"] > 1.02 * ntok(p["text"][:80000]) + 400 else 1
    return {"answer": r["answer"], "how": how, "shots": 0, "calls": calls, "in": r["in"], "out": r.get("out", 0), "model_s": r["secs"], "page_s": page_s, "total_s": round(page_s + r["secs"], 2)}
for visit in (1, 2):
    for site, url, q in SITES:
        for arm in arms:
            if arm != "screenshots" and visit == 2 and arm != "snapshot" and (arm, site) not in mem: r = {"error": "no first visit"}
            else:
                try: r = shots(url, q) if arm == "screenshots" else text_arm(arm, site, url, q, visit)
                except Exception as e: r = {"error": f"{type(e).__name__}: {e}"[:200]}
            r.update(site=site, arm=arm, visit=visit, port=port, at=time.strftime("%H:%M:%S"))
            open(f, "a").write(json.dumps(r, ensure_ascii=False) + "\n")
            print(f"v{visit} {site:13} {arm:11} shots={r.get('shots')} calls={r.get('calls')} in={r.get('in')} {r.get('total_s')}s [{r.get('how','')}] {str(r.get('answer'))[:70]!r} {r.get('error','')}", flush=True)
            time.sleep(1)
print("gate", b.gate_stats()); (out / f"held-{port}.json").write_text(json.dumps(b.held())); b.close()
