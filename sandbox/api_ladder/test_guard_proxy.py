#!/usr/bin/env python3
"""Proves guard_proxy.py against a pretend Groq: free models only, the paid-plan check, the cache. Prints PASS or FAIL."""
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ladder_check as L  # noqa: E402

srv = L.fake_server()
fake = "http://127.0.0.1:%d" % srv.server_port
tmp = tempfile.mkdtemp()
env = dict(os.environ, GROQ_BASE_URL=fake, LADDER_SPACING="0", GROQ_API_KEY="test-key-not-real", NO_PROXY="127.0.0.1", no_proxy="127.0.0.1")
p = subprocess.Popen([sys.executable, "-I", os.path.join(os.path.dirname(os.path.abspath(__file__)), "guard_proxy.py"), "--out", tmp, "--port", "5899"], env=env)
time.sleep(1.5)
op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
bad = []


def ask(model, text="what is the price"):
    r = urllib.request.Request("http://127.0.0.1:5899/v1/chat/completions", method="POST", headers={"Content-Type": "application/json", "Authorization": "Bearer fake"},
                               data=json.dumps({"model": model, "max_tokens": 50, "messages": [{"role": "user", "content": text}]}).encode())
    try:
        with op.open(r, timeout=20) as x:
            return x.status, json.load(x)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()


def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name)
    if not ok:
        bad.append(name)


try:
    st, _ = ask("meta-llama/llama-3.3-70b-instruct")
    check("a model that is not free is refused, no call made", st == 403 and L.Fake.n == 0)
    st, d = ask("openai/gpt-oss-20b")
    check("a free model answers (after the 1-token plan check)", st == 200 and d["choices"] and L.Fake.n == 2)
    st, d = ask("openai/gpt-oss-20b")
    check("the same request again comes from the cache (no call)", st == 200 and L.Fake.n == 2)
    st, d = ask("openai/gpt-oss-20b", "a new question")
    check("a new request is one call", st == 200 and L.Fake.n == 3)
    led = json.load(open(os.path.join(tmp, "ledger.json")))
    check("every call is in the day ledger", sum(v["calls"] for v in list(led.values())[0].values()) == 3)
finally:
    p.terminate()
    srv.shutdown()
print("PROXY TEST " + ("PASS" if not bad else "FAIL (%d)" % len(bad)))
sys.exit(1 if bad else 0)
