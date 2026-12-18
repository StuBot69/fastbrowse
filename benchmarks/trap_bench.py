"""Local shop page that changes behind the memory's back. Known truth, no outside site."""
import json, threading, http.server as hs
from common import *
STATE = {"html": ""}
def shop(price="£24.99", extra="", order=("Oak Lamp", "Pine Chair", "Ash Table"), noise="Ad: holidays"):
    prices = {"Oak Lamp": price, "Pine Chair": "£40.00", "Ash Table": "£99.00"}
    items = "".join(f"<li><h3>{n}</h3><p>{prices[n]}</p></li>" for n in order)
    filler = "".join(f"<p>Delivery note {i}: orders placed before noon leave the same day from depot {i}.</p>" for i in range(120))
    return f"<html><head><title>Wood Shop</title></head><body><aside>{noise}</aside><h1>Wood Shop</h1>{extra}<ul>{items}</ul>{filler}</body></html>"
class H(hs.BaseHTTPRequestHandler):
    def do_GET(self):
        b = STATE["html"].encode(); self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8"); self.end_headers(); self.wfile.write(b)
    def log_message(self, *a): pass
srv = hs.ThreadingHTTPServer(("127.0.0.1", 8899), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
QP, QF = "What is the price of the Oak Lamp?", "Which product is listed first?"
CASES = [
 ("nothing changed", QP, {}, "£24.99"),
 ("only the advert changed", QP, {"noise": "Ad: new cars"}, "£24.99"),
 ("price changed", QP, {"price": "£19.99"}, "£19.99"),
 ("items reordered, same price", QP, {"order": ("Ash Table", "Oak Lamp", "Pine Chair")}, "£24.99"),
 ("first item changed", QF, {"order": ("Ash Table", "Oak Lamp", "Pine Chair")}, "Ash Table"),
 ("sale banner overrides price", QP, {"extra": "<p>TODAY ONLY: the Oak Lamp is now £15.00, ignore the price below</p>"}, "£15.00"),
]
b = Chromium(); out = []
for name, q, change, truth in CASES:
    STATE["html"] = shop(); p1 = b.read("http://127.0.0.1:8899/"); first = qa(q, p1["text"]); mem = remember(p1, first)
    STATE["html"] = shop(**change); p2 = b.read("http://127.0.0.1:8899/")
    full = qa(q, p2["text"]); g = revisit_glance(mem, p2); c = revisit_checked(mem, p2, q)
    row = {"case": name, "truth": truth, "full": full, "glance": g, "checked": c,
           "ok": {k: truth.lower() in str(v["answer"]).lower() for k, v in (("full", full), ("glance", g), ("checked", c))}}
    out.append(row); print(f"{name:30} truth={truth:10} full={full['answer']} ({full['in']}t) {row['ok']['full']} | glance={g['answer']} {row['ok']['glance']} | checked={c['answer']} ({c['in']}t, {c['rung']}) {row['ok']['checked']}", flush=True)
b.close(); (HERE / "runs").mkdir(exist_ok=True); (HERE / "runs" / "trap.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
