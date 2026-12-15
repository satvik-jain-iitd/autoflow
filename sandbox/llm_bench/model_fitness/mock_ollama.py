#!/usr/bin/env python3
"""mock_ollama.py - a pretend Ollama for testing the test runner itself. It calls no real model.

    python3 mock_ollama.py 11999 &
    OLLAMA_HOST_URL=http://127.0.0.1:11999 python3 ollama_model_test.py run --profile full --out /tmp/mock_run.jsonl

Pretend models: mock-good:2b and mock-vision:4b give the good answer from tests.json, mock-bad:1b gives a wrong one,
mock-think:2b answers only when thinking is switched off, mock-embed is an embedding model, mock-s1:0.8b is a decision model.
"""
import hashlib
import json
import sys
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

import ollama_model_test as T

TESTS = T.load_tests()
MODELS = {"mock-bad:1b": (0.8, ["completion"]), "mock-good:2b": (1.5, ["completion"]), "mock-think:2b": (1.6, ["completion", "thinking"]),
          "mock-vision:4b": (3.1, ["completion", "vision"]), "mock-embed:latest": (0.3, ["embedding"]), "mock-s1:0.8b": (0.6, ["decision"])}
BY_PROMPT, BY_STATE, LOADED = {}, {}, {}
for g in TESTS["groups"]:
    for cs in g["cases"]:
        if not g["kind"].startswith("embed"):
            BY_PROMPT[T.build_messages(TESTS, g, cs)[1]["content"] + cs.get("image", "")] = (g, cs)
        if g.get("s1"):
            BY_STATE[T.render(g.get("s1_state", "{{input}}"), T.case_vars(g, cs))] = (g, cs)


def vec(text):
    v = [0.0] * 128
    t = " " + text.lower() + " "
    for i in range(len(t) - 2):
        v[int(hashlib.md5(t[i:i + 3].encode()).hexdigest(), 16) % 128] += 1.0
    return v


def answer(model, messages, think):
    first = next(m for m in messages if m["role"] == "user")
    user, img = first["content"], (first.get("images") or [""])[0]
    if isinstance(user, list):
        user, img = user[0]["text"], user[1]["image_url"]["url"].split(",")[-1]
    user += next((k for k, v in TESTS["images"].items() if v == img), "")
    g, cs = BY_PROMPT.get(user, (None, None))
    if g is None:
        return "I do not know this prompt."
    if "bad" in model or ("think" in model and think is not False):
        return "" if "think" in model else ("{}" if g.get("json") else "I am not sure, maybe 42.")
    ideal = cs["ideal"]
    if g["kind"] == "agent":
        return ideal[min(sum(1 for m in messages if m["role"] == "assistant"), len(ideal) - 1)]
    return ideal if isinstance(ideal, str) else json.dumps(ideal, ensure_ascii=False)


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, obj, code=200):
        data = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/api/tags":
            self.send({"models": [{"name": n, "size": int(s * 1024 ** 3)} for n, (s, _) in MODELS.items()]})
        elif self.path == "/api/ps":
            self.send({"models": [{"name": n, "model": n, "size": int(MODELS[n][0] * 1.4 * 1024 ** 3), "context_length": 4096} for n in LOADED]})
        elif self.path == "/api/version":
            self.send({"version": "mock-0.41.0"})
        else:
            self.send({"error": "not found"}, 404)

    def do_POST(self):
        b = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        m = b.get("model", "")
        if self.path == "/api/show":
            return self.send({"capabilities": MODELS.get(m, (0, []))[1]})
        if b.get("keep_alive") == 0:
            LOADED.pop(m, None)
            return self.send({"done": True})
        if self.path.startswith("/api/"):
            LOADED[m] = 1
        time.sleep(0.01)
        dur = {"total_duration": 420000000, "load_duration": 20000000, "eval_count": 40, "eval_duration": 400000000, "prompt_eval_count": 200, "done_reason": "stop"}
        if self.path == "/api/generate":
            return self.send(dict(dur, response="New Delhi is the capital."))
        if self.path == "/api/embed":
            texts = b["input"] if isinstance(b["input"], list) else [b["input"]]
            return self.send({"embeddings": [vec(t) for t in texts]})
        if self.path == "/api/chat":
            text = answer(m, b["messages"], b.get("think"))
            msg = {"role": "assistant", "content": text}
            if "think" in m and not text:
                msg["thinking"] = "I am thinking for a long time..."
            return self.send(dict(dur, message=msg))
        if self.path == "/v1/chat/completions":
            return self.send({"choices": [{"message": {"content": answer(m, b["messages"], False)}}], "usage": {"prompt_tokens": 200, "completion_tokens": 40, "cost": 0.0001}})
        if self.path == "/v1/systemone":
            g, cs = BY_STATE.get(b.get("state"), (None, None))
            if g is None or "decision" not in MODELS.get(m, (0, []))[1]:
                return self.send({"error": "not a decision model or unknown state"}, 404)
            ans = {}
            for q in g["s1"]:
                want = T.dig(cs["ideal"], q["field"]) if isinstance(cs["ideal"], dict) else None
                if q["type"] == "choice":
                    ans[q["name"]] = {"type": "choice", "choice": want, "confidence": 0.9}
                else:
                    ans[q["name"]] = {"type": "noul", "noul": 0.95 if want == q["yes"] else 0.05}
            return self.send({"model": m, "answers": ans, "usage": {"input_tokens": 100, "output_tokens": 0}})
        self.send({"error": "not found"}, 404)


if __name__ == "__main__":
    HTTPServer(("127.0.0.1", int(sys.argv[1]) if len(sys.argv) > 1 else 11999), H).serve_forever()
