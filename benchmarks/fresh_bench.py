"""Pages never used while building the memory. usage: fresh_bench.py own | fresh_bench.py gate PORT
own = FastBrowse's own browser. gate = the SAME page_memory.py with a camofox-browser server (gate on) at PORT as the browser.
Tokens and answers only: both sides share one model, so times are not comparable."""
import json, os, shutil, sys, time
from pathlib import Path
R = Path(__file__).resolve().parent; sys.path[:0] = [str(R.parent), str(R)]; who = sys.argv[1]; PORT = int(sys.argv[2]) if who == "gate" else 0
from common import LLM, MODEL
os.environ.setdefault("FASTBROWSE_TEXT_URL", LLM + "/v1/chat/completions"); os.environ.setdefault("FASTBROWSE_TEXT_MODEL", MODEL)
(R / "runs").mkdir(exist_ok=True); os.environ["FASTBROWSE_MEMORY_DIR"] = str(R / f"runs/fresh-memory-{who}"); shutil.rmtree(os.environ["FASTBROWSE_MEMORY_DIR"], ignore_errors=True)
import page_memory as pm
from common import Camofox
SITES = [("rust", "https://www.rust-lang.org/", "What is the current stable version of Rust?"),
 ("node-rel", "https://nodejs.org/en/about/previous-releases", "Which Node.js major version is the newest listed?"),
 ("debian", "https://www.debian.org/releases/stable/", "What is the codename of the stable release?"),
 ("wiki-nevis", "https://en.wikipedia.org/wiki/Ben_Nevis", "How high is Ben Nevis in metres?"),
 ("wiki-main", "https://en.wikipedia.org/wiki/Main_Page", "How many articles does English Wikipedia have?"),
 ("gov-wage", "https://www.gov.uk/national-minimum-wage-rates", "What is the current National Living Wage for people aged 21 and over?"),
 ("gov-vat", "https://www.gov.uk/vat-rates", "What is the standard rate of VAT?"),
 ("met-glasgow", "https://weather.metoffice.gov.uk/forecast/gcuvz3bch", "What is the highest temperature forecast for today?"),
 ("crates", "https://lib.rs/crates/serde", "What is the latest version of serde?"),
 ("npm-reg", "https://www.npmjs.com/package/react", "What is the latest version of the react package?"),
 ("quotes", "https://quotes.toscrape.com/", "Who is the first quote by?"),
 ("gh-repo", "https://github.com/ollama/ollama", "How many stars does this repository have?"),
 ("ecb", "https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html", "What is the euro reference rate for the pound sterling?"),
 ("nhs-flu", "https://www.nhs.uk/conditions/flu/", "How long does it usually take to feel better from flu?")]
class OnGate:
    def __init__(self): self.b = Camofox("gate", PORT)
    def open(self, url, view=False):
        p = self.b.read(url)
        self.text = p.get("text") or ""
        return dict(url=url, text=self.text, title=p.get("title") or "", final_url=p.get("final_url"), status=None, error=p["error"], ready_s=p["ready_s"], view=p.get("snapshot"))
    def close(self): print("gate", self.b.gate_stats()); self.b.close()
class OnOwn(pm.Browser):
    def open(self, url, view=False): p = super().open(url, view); self.text = p["text"]; return p
rd = pm.Reader(OnOwn() if who == "own" else OnGate()); rows = []
for visit in (1, 2):
    for site, url, q in SITES:
        a = rd.ask(url, q); ref = pm.ask_text(q, rd.browser.text[:80000]) if visit == 2 and a["ok"] else None
        rows.append(dict(visit=visit, site=site, ok=a["ok"], how=a["how"], tokens=a["in"], ready=a["ready_s"], answer=a["answer"], ref=ref and ref["answer"], full=ref and ref["in"], err=a.get("error")))
        print(json.dumps(rows[-1], ensure_ascii=False)[:380], flush=True); time.sleep(1)
(R / f"runs/fresh-{who}.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False)); rd.close()
for v in (1, 2): r = [x for x in rows if x["visit"] == v]; print("TOTAL", who, v, "ok", sum(x["ok"] for x in r), "tokens", sum(x["tokens"] for x in r), "fresh read would be", sum(x["full"] or 0 for x in r))
