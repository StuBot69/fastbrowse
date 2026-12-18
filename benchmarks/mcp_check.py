"""`fb mcp` for real, as a harness would start it: list tools, open a page twice, then full=true."""
import json, os, subprocess, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R / "benchmarks")); from common import LLM, MODEL
e = dict(os.environ, FASTBROWSE_TEXT_URL=LLM + "/v1/chat/completions", FASTBROWSE_TEXT_MODEL=MODEL, FASTBROWSE_TEXT_EXTRA='{"chat_template_kwargs": {"enable_thinking": false}}', FASTBROWSE_MEMORY_DIR=str(R / "benchmarks/runs/mcp-memory"))
p = subprocess.Popen([sys.executable, str(R / "fb.py"), "mcp"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env=e)
def call(i, m, **k):
    p.stdin.write(json.dumps({"jsonrpc": "2.0", "id": i, "method": m, "params": k}) + "\n"); p.stdin.flush(); return json.loads(p.stdout.readline())
print(call(1, "initialize")["result"]["serverInfo"], [t["name"] for t in call(2, "tools/list")["result"]["tools"]])
for i, a in enumerate(({"url": "https://www.gov.uk/bank-holidays"}, {"url": "https://www.gov.uk/bank-holidays"}, {"url": "https://www.gov.uk/bank-holidays", "full": True}, {"url": "https://www.gov.uk/no-such-page-xyz"}, {"url": "file:///etc/hosts"}), 3):
    r = call(i, "tools/call", name="open_page", arguments=a)["result"]; t = r["content"][0]["text"]; print(a, r["isError"], len(t), repr(t[:160]))
p.stdin.close(); print("exit", p.wait(30))
