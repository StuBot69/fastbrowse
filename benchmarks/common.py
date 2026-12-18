"""Shared bits: a camofox-browser server, plain Chromium, the model server, page memory.
Set BENCH_LLM to your OpenAI-compatible llama.cpp server (it must also answer /tokenize) and BENCH_MODEL to its model name."""
import hashlib, os, json, re, time, urllib.request, urllib.error, uuid
from pathlib import Path

LLM = os.environ.get("BENCH_LLM", "http://127.0.0.1:8080").rstrip("/")
MODEL = os.environ.get("BENCH_MODEL", "qwen4")
HERE = Path(__file__).resolve().parent


def http(method, url, body=None, timeout=90):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read()
    return json.loads(raw) if raw else {}


def ntok(text):
    """Exact count with the model's own tokenizer."""
    for left in (2, 1, 0):      # the link to the model server can drop; counting is safe to repeat
        try: return len(http("POST", LLM + "/tokenize", {"content": text})["tokens"])
        except urllib.error.URLError:
            if not left: raise
            time.sleep(3)


def ask(messages, max_tokens=400, tools=None):
    """One model call, prompt cache off so repeat timings are not flattered."""
    body = {"model": MODEL, "messages": messages, "max_tokens": max_tokens, "temperature": 0,
            "cache_prompt": False, "chat_template_kwargs": {"enable_thinking": False}}
    if tools:
        body["tools"] = tools
    for wait in (5, 20, 60, None):      # the link can drop; only the successful try is timed
        t0 = time.time()
        try: d = http("POST", LLM + "/v1/chat/completions", body, timeout=600); break
        except urllib.error.HTTPError: raise
        except OSError:
            if wait is None: raise
            print("  (link to the model server dropped, trying again)", flush=True); time.sleep(wait)
    u = d["usage"]
    return {"msg": d["choices"][0]["message"], "secs": round(time.time() - t0, 2),
            "in": u["prompt_tokens"], "out": u["completion_tokens"],
            "finish": d["choices"][0]["finish_reason"]}


class Camofox:
    """REST client for one camofox-browser server. One user = one browser session."""
    def __init__(self, name, port):
        self.name, self.base = name, f"http://127.0.0.1:{port}"
        self.user = f"bench-{uuid.uuid4().hex[:8]}"

    def read(self, url):
        t0 = time.time()
        out = {"url": url, "error": None}
        tab = None
        try:
            r = http("POST", self.base + "/tabs", {"userId": self.user, "sessionKey": "b", "url": url})
            tab = r.get("tabId")
            out["open_s"] = round(time.time() - t0, 2)
            s = http("GET", f"{self.base}/tabs/{tab}/snapshot?userId={self.user}")
            out["ready_s"] = round(time.time() - t0, 2)
            out.update(snapshot=s.get("snapshot") or "", final_url=s.get("url"),
                       truncated=s.get("truncated"), total_chars=s.get("totalChars"))
            e = http("POST", f"{self.base}/tabs/{tab}/evaluate", {"userId": self.user, "expression":
                     "({title: document.title, text: document.body ? document.body.innerText : ''})"})
            v = e.get("result") or {}
            out.update(title=v.get("title", ""), text=v.get("text", ""))
        except urllib.error.HTTPError as e:
            out["error"] = f"HTTP {e.code} {e.read()[:200].decode(errors='replace')}"
        except Exception as e:
            out["error"] = f"{type(e).__name__}: {e}"[:250]
        finally:
            if tab:
                try:
                    http("DELETE", f"{self.base}/tabs/{tab}?userId={self.user}", timeout=20)
                except Exception:
                    pass
        out.setdefault("ready_s", round(time.time() - t0, 2))
        return out

    def held(self):
        try:
            return http("GET", self.base + "/egress-gate/audit?limit=500")["entries"]
        except Exception as e:
            return [{"error": str(e)}]

    def gate_stats(self):
        try:
            return http("GET", self.base + "/egress-gate/stats")
        except Exception as e:
            return {"error": str(e)}

    def close(self):
        try:
            http("DELETE", f"{self.base}/sessions/{self.user}")
        except Exception:
            pass


class Chromium:
    """Ordinary headless Chromium through Playwright, default settings, one context."""
    name = "chromium"

    def __init__(self):
        from playwright.sync_api import sync_playwright
        self.pw = sync_playwright().start()
        self.br = self.pw.chromium.launch()
        self.ctx = self.br.new_context(viewport={"width": 1280, "height": 800})

    def read(self, url):
        t0 = time.time()
        out = {"url": url, "error": None}
        page = self.ctx.new_page()
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=30000)
            out["open_s"] = round(time.time() - t0, 2)
            page.wait_for_timeout(1500)
            out["snapshot"] = page.locator("body").aria_snapshot(timeout=15000)[:80000]
            out["ready_s"] = round(time.time() - t0, 2)
            out.update(final_url=page.url, title=page.title(),
                       text=page.evaluate("document.body.innerText"))
        except Exception as e:
            out["error"] = f"{type(e).__name__}: {e}"[:250]
        finally:
            page.close()
        out.setdefault("ready_s", round(time.time() - t0, 2))
        return out

    def gate_stats(self):
        return {}

    def held(self):
        return []

    def close(self):
        self.br.close(); self.pw.stop()


# ---------------------------------------------------------------- page memory
def lines_of(text):
    return [re.sub(r"\s+", " ", l).strip() for l in text.splitlines() if l.strip()]


def norm(s):
    return re.sub(r"[^\w£$%.]+", " ", (s or "").lower()).strip()


ASK_SYS = ("You answer one question from the text of a web page. Reply with JSON only: "
           '{"answer": "<short answer>", "evidence": "<the exact line of the page that holds the answer>"}. '
           'If the text does not contain the answer, reply {"answer": "NOT_FOUND", "evidence": ""}.')


def parse(content):
    m = re.search(r"\{.*\}", content or "", re.S)
    try:
        return json.loads(m.group(0))
    except Exception:
        return {"answer": "UNPARSED", "evidence": "", "raw": (content or "")[:300]}


def qa(question, page_text):
    r = ask([{"role": "system", "content": ASK_SYS},
             {"role": "user", "content": f"PAGE:\n{page_text}\n\nQUESTION: {question}"}])
    a = parse(r["msg"].get("content"))
    return {"answer": str(a.get("answer")), "evidence": str(a.get("evidence") or ""),
            "in": r["in"], "out": r["out"], "secs": r["secs"]}


def locate(evidence, lines):
    """Index of the page line holding the evidence, or None.
    Multi-line evidence: the last of its lines (the value usually follows its label)."""
    parts = lines_of(evidence)
    if len(parts) > 1:
        want = [norm(x) for x in parts]
        for i in range(len(lines) - len(want) + 1):
            if [norm(x) for x in lines[i:i + len(want)]] == want:
                return i + len(want) - 1
        evidence = parts[-1]
    e = norm(evidence)
    if len(e) < 2:
        return None
    for i, l in enumerate(lines):
        if norm(l) == e:
            return i
    for i, l in enumerate(lines):
        if len(e) >= 6 and (e in norm(l)):
            return i
    return None


ORDER = re.compile(r"\b(first|latest|newest|top|next|current|most recent|number (1|one))\b", re.I)


def above(ls, i):
    """Fingerprint of everything above line i, ignoring digits (counters and clocks tick all the time)."""
    return hashlib.sha1("\n".join(re.sub(r"\d+", "#", l) for l in ls[:i]).encode()).hexdigest()[:12]


def remember(page, first):
    """What is kept after a first visit: address, title, answer, where it sat, and line hashes."""
    ls = lines_of(page["text"])
    i = locate(first["evidence"], ls)
    return {"url": page["final_url"], "title": page["title"], "answer": first["answer"],
            "spot": None if i is None else ls[max(0, i - 1): i + 2],
            "above": None if i is None else above(ls, max(0, i - 1)),
            "hashes": sorted({hashlib.sha1(l.encode()).hexdigest()[:12] for l in ls})}


def revisit_glance(mem, page):
    """EXISTING FastBrowse rule (glance.py rung 1): same address and title -> trust memory."""
    ok = page["final_url"].split("#")[0] == mem["url"].split("#")[0] and page["title"] == mem["title"]
    return {"hit": ok, "answer": mem["answer"] if ok else None, "in": 0, "secs": 0.0}


STOP = {"what", "which", "when", "does", "this", "that", "with", "from", "page", "listed", "current",
        "first", "next", "most", "title", "name", "date", "number", "usually", "take", "long"}


def revisit_checked(mem, page, question):
    """PROTOTYPE: look at the remembered spot; if it moved, read only the changed lines;
    if that has no answer, read the page in full."""
    t0 = time.time()
    ls = lines_of(page["text"])
    spot = mem["spot"]
    known = set(mem["hashes"])
    new = [i for i, l in enumerate(ls) if hashlib.sha1(l.encode()).hexdigest()[:12] not in known]
    if spot:
        n = len(spot)
        at = next((i for i in range(len(ls) - n + 1) if ls[i:i + n] == spot), None)
        if at is not None and ORDER.search(question) and above(ls, at) != mem.get("above"):
            at = None       # "first/latest/number 1" also depends on what sits above: something moved, so do not reuse
            r = qa(question, page["text"][:80000])
            return {"rung": "order changed, full read", "answer": r["answer"], "in": r["in"], "out": r["out"],
                    "secs": round(time.time() - t0, 2)}
        if at is not None:
            # spot unchanged: trust it, unless a NEW line talks about the same subject
            # (a sale banner, a correction). Then show the model the spot and those lines.
            subject = {w for w in re.findall(r"[a-z]{4,}", question.lower())} - STOP
            rel = [i for i in new if subject & set(re.findall(r"[a-z]{4,}", ls[i].lower()))][:40]
            if not rel:
                return {"rung": "spot unchanged", "answer": mem["answer"], "in": 0, "out": 0,
                        "secs": round(time.time() - t0, 3)}
            r = qa(question, "\n".join(ls[j] for j in sorted(set(rel) | set(range(at, at + n)))))
            if r["answer"] not in ("NOT_FOUND", "UNPARSED"):
                return {"rung": "spot + related new lines", "answer": r["answer"], "in": r["in"],
                        "out": r["out"], "secs": round(time.time() - t0, 2)}
    keep = sorted({j for i in new for j in range(max(0, i - 1), min(len(ls), i + 2))})
    spent_in = spent_out = 0
    if spot and new and len(keep) < 0.6 * len(ls):
        r = qa(question, "\n".join(ls[j] for j in keep))
        spent_in, spent_out = r["in"], r["out"]
        if r["answer"] not in ("NOT_FOUND", "UNPARSED"):
            return {"rung": "changed lines", "answer": r["answer"], "in": spent_in, "out": spent_out,
                    "secs": round(time.time() - t0, 2)}
    r = qa(question, page["text"][:80000])
    return {"rung": "full read", "answer": r["answer"], "in": spent_in + r["in"],
            "out": spent_out + r["out"], "secs": round(time.time() - t0, 2)}
