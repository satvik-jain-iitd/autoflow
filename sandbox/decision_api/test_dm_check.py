#!/usr/bin/env python3
"""Proves every guard of dm_check.py against a fake OpenRouter on 127.0.0.1. No real call, no money.

  python3 test_dm_check.py                                   -> every check PASS
  DM_DISABLE_GUARD=money,free,stop,price,allowlist python3 test_dm_check.py   -> those checks FAIL (the red half)
"""
import http.server, json, os, shutil, subprocess, sys, tempfile, threading

HERE = os.path.dirname(os.path.abspath(__file__))
KEY = "test-key-not-real-123456"
FAKE = {"cost": 0.0, "429": 0, "price": 0.042, "calls": 0}


class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, obj):
        b = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        self._send(200, {"data": {"endpoints": [{"provider_name": "Fake", "pricing": {"prompt": str(FAKE["price"] / 1e6)}}]}})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        FAKE["calls"] += 1
        if FAKE["429"] > 0:
            FAKE["429"] -= 1
            return self._send(429, {"error": "slow down"})
        ans = {}
        for k, q in body["questions"].items():
            if q["type"] == "choice":
                first = list(q["criteria"])[0]
                pick = "s1" if "s1" in q["criteria"] else first
                ans[k] = {"type": "choice", "choice": pick, "probabilities": {pick: 0.9}, "confidence": 0.8}
            elif q["type"] == "noul":
                ans[k] = {"type": "noul", "noul": 0.7}
            else:
                ans[k] = {"type": q["type"], "value": "next Tuesday", "confidence": 0.9}
        self._send(200, {"model": body["model"], "provider": "Fake", "answers": ans,
                         "usage": {"input_tokens": 300, "output_tokens": 2, "cost": FAKE["cost"]}})


def requests_file(d, n=6):
    p = os.path.join(d, "requests.jsonl")
    with open(p, "w") as f:
        for i in range(n):
            ctx = {"settings": {"business": {"name": "Smile Dental", "industry": "dental clinic"},
                                "services": [{"name": "Cleaning", "required_fields": ["preferred_date"]}, {"name": "Braces"}],
                                "field_labels": {"preferred_date": "the day they want to come"}},
                   "message": {"text": "Can I come next Tuesday for braces? %d" % i, "channel": "form"}}
            f.write(json.dumps({"id": "M%d" % i, "gold": "new_enquiry", "state": ctx}) + "\n")
    return p


def run(port, out, req, model, extra=None):
    env = dict(os.environ, OPENROUTER_API_KEY=KEY, DM_URL="http://127.0.0.1:%d/decisions" % port,
               DM_BASE_URL="http://127.0.0.1:%d" % port, DM_SPACING="0", DM_WAIT_429="0", DM_LEDGER="")
    env.update(extra or {})
    p = subprocess.run([sys.executable, "-I", os.path.join(HERE, "dm_check.py"), "run", "--step", "sal1", "--model", model,
                        "--requests", req, "--out", out], capture_output=True, text=True, env=env)
    last = (p.stdout.strip().splitlines() or [""])[-1]
    try:
        info = json.loads(last)
    except Exception:
        info = {"raw": (p.stdout + p.stderr).strip()[-300:]}
    return p.returncode, info


def answers(out):
    fs = [f for f in os.listdir(out) if f.startswith("dm_") and f.endswith(".jsonl")]
    return [json.loads(l) for f in fs for l in open(os.path.join(out, f)) if l.strip()]


def main():
    srv = http.server.HTTPServer(("127.0.0.1", 0), H)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    results = []

    def check(name, ok, info=""):
        results.append((name, bool(ok)))
        print(("PASS " if ok else "FAIL ") + name + ("" if ok else "  " + str(info)[:200]))

    def fresh():
        d = tempfile.mkdtemp(prefix="dmtest_")
        return d, requests_file(d)

    # 1 allowlist
    d, req = fresh()
    code, info = run(port, d, req, "someone/unknown-decider")
    check("refuses a model that is not on the price list", code != 0 and not answers(d), info)

    # 2 money cap: 0.01 USD a call, cap 0.035 -> stops before the cap is passed by more than one call
    d, req = fresh(); FAKE.update(cost=0.01, price=0.042)
    code, info = run(port, d, req, "typesafe/jev-1.14", {"DM_SPEND_CAP_USD": "0.035"})
    n = len(answers(d))
    check("money cap stops the run", code != 0 and n == 4 and "money cap" in str(info.get("stopped")), (n, info))

    # 3 a free model that gets charged stops at once and keeps no answer
    d, req = fresh(); FAKE.update(cost=0.001)
    code, info = run(port, d, req, "perplexity/pplx-decider-flash-v1.3:free")
    check("a charged free model stops the run", code != 0 and len(answers(d)) == 0 and "free model was charged" in str(info.get("stopped")), info)

    # 4 STOP file
    d, req = fresh(); FAKE.update(cost=0.0)
    open(os.path.join(d, "STOP"), "w").close()
    code, info = run(port, d, req, "perplexity/pplx-decider-flash-v1.3:free")
    check("STOP file stops the run", code != 0 and len(answers(d)) == 0, info)

    # 5 live price higher than the list -> refused
    d, req = fresh(); FAKE.update(price=0.05)
    code, info = run(port, d, req, "typesafe/jev-1.14")
    check("refuses when the live price is higher than the list", code != 0 and len(answers(d)) == 0, info)
    FAKE.update(price=0.042)

    # 6 HTTP 429 twice then fine -> answered; three times -> stops
    d, req = fresh(); FAKE.update(**{"429": 2, "cost": 0.0})
    code, info = run(port, d, req, "perplexity/pplx-decider-flash-v1.3:free")
    check("HTTP 429 is waited out and retried", code == 0 and len(answers(d)) == 6, info)
    d, req = fresh(); FAKE.update(**{"429": 3})
    code, info = run(port, d, req, "perplexity/pplx-decider-flash-v1.3:free")
    check("HTTP 429 three times stops the run", code != 0 and "429" in str(info.get("stopped")), info)
    FAKE.update(**{"429": 0})

    # 7 a repeated run skips what is done
    d, req = fresh()
    run(port, d, req, "perplexity/pplx-decider-flash-v1.3:free")
    before = FAKE["calls"]
    code, info = run(port, d, req, "perplexity/pplx-decider-flash-v1.3:free")
    check("a repeated run asks nothing twice", FAKE["calls"] == before and info.get("skipped_already_done") == 6, info)

    # 8 the answer is turned into the step's JSON, inside a chat-shaped reply
    a = answers(d)[0]
    obj = json.loads(a["resp"]["choices"][0]["message"]["content"])
    check("answer becomes the step's JSON (service, urgency, details)",
          obj["service"] == "Braces" and obj["urgency"] == "high" and obj["details"].get("preferred_date") == "next Tuesday", obj)

    # 9 the key is never written
    leaked = []
    for root, _, files in os.walk(tempfile.gettempdir()):
        if os.path.basename(root).startswith("dmtest_"):
            for f in files:
                if KEY in open(os.path.join(root, f), errors="ignore").read():
                    leaked.append(f)
    check("the key is not written to any file", not leaked, leaked)

    for root in [os.path.join(tempfile.gettempdir(), x) for x in os.listdir(tempfile.gettempdir()) if x.startswith("dmtest_")]:
        shutil.rmtree(root, ignore_errors=True)
    srv.shutdown()
    bad = [n for n, ok in results if not ok]
    print("RESULT: %d of %d PASS" % (len(results) - len(bad), len(results)))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
