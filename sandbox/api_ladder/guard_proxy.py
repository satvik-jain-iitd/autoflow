#!/usr/bin/env python3
"""guard_proxy.py - a local stand-in for the Groq address, for whole-system replays on a throwaway n8n.

The sandbox n8n's Config points settings.ai.base_url at http://127.0.0.1:5800/v1. Every model call of every workflow
then passes the same cost guards as ladder_check.py: free Groq models only, the 1-token paid-plan check once a day,
95 calls and 180,000 tokens per model per day, one call every 7 seconds, a STOP file, HTTP 429 handled.
Answers are cached by the exact request, so a replay run twice costs nothing the second time.
The real key comes from GROQ_API_KEY; the key n8n sends is ignored. Demo data only.

    GROQ_API_KEY=... python3 guard_proxy.py --out results/proxy   (port 5800, 127.0.0.1 only)
"""
import argparse
import hashlib
import http.server
import json
import os
import sys
import threading

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ladder_check as L  # noqa: E402

LOCK = threading.Lock()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--port", type=int, default=5800)
    a = ap.parse_args()
    key = os.environ.get("GROQ_API_KEY")
    if not key:
        raise SystemExit("GROQ_API_KEY is not set.")
    os.makedirs(a.out, exist_ok=True)
    cache_path = os.path.join(a.out, "cache.jsonl")
    cache = {}
    if os.path.exists(cache_path):
        for l in open(cache_path, encoding="utf-8"):
            x = json.loads(l)
            cache[x["k"]] = x["resp"]
    checked = set()
    last = [0.0]

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *x):
            pass

        def reply(self, code, obj):
            b = json.dumps(obj).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
            model = body.get("model")
            if model not in L.FREE_LADDER:
                return self.reply(403, {"error": {"message": "guard: %s is not a free model on the list" % model}})
            k = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
            with LOCK:                                  # one call at a time, like the box rule
                if k in cache:
                    return self.reply(200, cache[k])
                try:
                    if (L.today(), model) not in checked:
                        probe = {"model": model, "max_tokens": 1, "messages": [{"role": "user", "content": "OK"}]}
                        _, h = L.call(probe, key, a.out, model, last)
                        rpd = L.hdr(h, "x-ratelimit-limit-requests")
                        if rpd is None or int(float(rpd)) > L.FREE_PLAN_MAX_RPD:
                            open(os.path.join(a.out, "STOP"), "w").write("account may be paid\n")
                            return self.reply(429, {"error": {"message": "guard: account may be on a paid plan; stopped"}})
                        checked.add((L.today(), model))
                    b = dict(body)
                    b["max_tokens"] = min(int(b.get("max_tokens") or 800), 4000)
                    d, _ = L.call(b, key, a.out, model, last)
                except L.Stop as s:
                    if len(s.args) > 1:
                        d = s.args[1][0]
                    else:
                        return self.reply(429, {"error": {"message": "guard: " + s.args[0]}})
                resp = {x: d.get(x) for x in ("id", "object", "model", "choices", "usage")}
                cache[k] = resp
                with open(cache_path, "a", encoding="utf-8") as f:
                    f.write(json.dumps({"k": k, "resp": resp}) + "\n")
                return self.reply(200, resp)

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", a.port), H)
    print("guard proxy on http://127.0.0.1:%d/v1 (free models only)" % a.port, flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
