#!/usr/bin/env python3
"""Proves ladder_check.py paid mode against a pretend OpenRouter: the money cap, Groq-only routing, the OpenRouter
spelling of the request, and that only the allowed model runs. Prints PASS or FAIL. Costs nothing."""
import http.server
import json
import os
import subprocess
import sys
import tempfile
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
SEEN = []
STATE = {"provider": "Groq"}


class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *x):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        SEEN.append(body)
        out = json.dumps({"choices": [{"message": {"content": "{\"intent\": \"new_enquiry\"}"}, "finish_reason": "stop"}],
                          "model": body["model"], "provider": STATE["provider"],
                          "usage": {"prompt_tokens": 400, "completion_tokens": 150, "total_tokens": 550, "cost": 0.01}}).encode()
        self.send_response(200)
        self.end_headers()
        self.wfile.write(out)


srv = http.server.HTTPServer(("127.0.0.1", 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
tmp = tempfile.mkdtemp()
req = os.path.join(tmp, "requests.jsonl")
with open(req, "w") as f:
    for i in range(10):
        f.write(json.dumps({"id": "R%d" % i, "gold": "x", "state": {}, "body": {
            "model": "openai/gpt-oss-20b", "max_tokens": 800, "reasoning_effort": "low",
            "messages": [{"role": "user", "content": "hi %d" % i}]}}) + "\n")
env = dict(os.environ, LADDER_PAID="openrouter", OPENROUTER_BASE_URL="http://127.0.0.1:%d" % srv.server_port,
           OPENROUTER_API_KEY="test-key-not-real", LADDER_SPEND_CAP_USD="0.035", LADDER_SPACING="0",
           NO_PROXY="127.0.0.1", no_proxy="127.0.0.1")
env.pop("LADDER_LEDGER", None)
bad = []


def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        bad.append(name)


def run(model, out):
    return subprocess.run([sys.executable, "-I", os.path.join(HERE, "ladder_check.py"), "run", "--model", model,
                           "--requests", req, "--out", out], env=env, capture_output=True, text=True)


r = run("openai/gpt-oss-120b", os.path.join(tmp, "a"))
check("paid mode refuses any model but gpt-oss-20b, with no call", r.returncode != 0 and not SEEN)
out = os.path.join(tmp, "b")
r = run("openai/gpt-oss-20b", out)
answers = open(os.path.join(out, "openai_gpt_oss_20b.jsonl")).read().splitlines()
check("the money cap stops the run: 4 calls at $0.01 reach the $0.035 cap", len(SEEN) == 4 and len(answers) == 4 and "money cap" in r.stdout)
b = SEEN[0]
check("every call is pinned to the Groq provider with no fallback", all(x.get("provider") == {"order": ["groq"], "allow_fallbacks": False} for x in SEEN))
check("thinking is sent the OpenRouter way (reasoning effort low)", b.get("reasoning") == {"effort": "low"} and "reasoning_effort" not in b)
check("the cost is asked for on every call", b.get("usage") == {"include": True})
led = json.load(open(os.path.join(out, "ledger.json")))
check("the ledger adds up the money", abs(sum(v.get("cost_usd", 0) for d in led.values() for v in d.values()) - 0.04) < 1e-9)
n = len(SEEN)
r = run("openai/gpt-oss-20b", out)
check("a second run stops before any call once the cap is reached", len(SEEN) == n and "money cap" in r.stdout)
STATE["provider"] = "DeepInfra"
out2 = os.path.join(tmp, "c")
r = run("openai/gpt-oss-20b", out2)
check("an answer from another provider stops the run", len(SEEN) == n + 1 and "not groq" in r.stdout)
check("the key is not written to any result file",
      not any("test-key-not-real" in open(os.path.join(dp, fn), errors="ignore").read() for dp, _, fns in os.walk(tmp) for fn in fns))
srv.shutdown()
print("PAID MODE TEST " + ("PASS" if not bad else "FAIL (%d)" % len(bad)))
sys.exit(1 if bad else 0)
