#!/usr/bin/env python3
"""Fake Ollama for testing bench.py without models. Two personalities:
   'oracle-*'  -> answers every test with its gold answer (scorer must give 1.0)
   'dummy-*'   -> answers with junk (scorer must give 0.0 / FORMAT_FAIL)
   '*embed*'   -> deterministic embeddings where positive is close to anchor
Run: python3 mock_ollama.py 11435   then OLLAMA_URL=http://localhost:11435 python3 bench.py all --run-id test
"""
import json, sys, hashlib, random, time
from http.server import BaseHTTPRequestHandler, HTTPServer

TESTS = json.load(open("tests.json"))["tests"]

GOLD_TEXT = {
    "career_sum_01": "- Meesho Product Manager II owning seller onboarding; goal is to cut the 38% drop-off between KYC and first listing\n- Must have 4-7 years product experience, 2 in consumer/marketplace, SQL, ownership of an activation metric\n- Bengaluru hybrid 3 days, 35-48 LPA plus ESOPs, recruiter screen, case study, 2 panels, HM round, notice up to 60 days",
    "li_sum_01": "The post claims cold outreach is dead and comment-first wins. Sana disagrees, citing demos from cold DMs, while Vikram agrees comments work better. Ritu notes both work only with a strong profile.",
    "prod_sum_01": "- Dashboard load is slow (3 items)\n- Scheduled report emails requested (2 items)\n- Dark mode requested (2 items)",
    "infl_sum_01": "Themes: strength training and lifting PRs; vegetarian nutrition; form and beginner mistakes. Caption 6 with @whey_india and code ROHAN15 is a paid partnership.",
    "trade_sum_01": "RBI held the repo rate unchanged at 5.50%, raised FY27 growth to 6.8% and cut inflation to 3.9%. Bank Nifty rose 0.7% and the 10-year yield eased to 6.42%.",
    "auto_sum_01": "The gmail-trigger hit 429 rate limits twice but recovered on retry and fetched 14 messages. The workflow actually failed at sheets-append with a 403 insufficient permission error.",
    "prod_sum_02": "- Problem: 31% of trial users never create a second workflow\n- Proposal: a Suggested next workflow card based on connected apps\n- Success metric: second-workflow rate from 69% to 78% within 60 days",
    "code_sum_01": "Guard sync.run against a None order or missing items by logging a warning and returning 0.",
    "li_mini_01": "Your n8n workflow will break on day 31",
    "li_mini_02": "Free Five Day n8n Course Monday",
    "career_mini_01": "Cut onboarding drop-off 22% over two quarters by streamlining the process",
    "if_bullets_01": "- Unindexed queries scan whole tables on every load\n- Too many widgets fetch data at the same time\n- No caching so every view recomputes aggregates",
    "if_hashtags_01": "#productmanagement #careerswitch #pmcareers",
    "if_code_only_01": "```python\nsum(x*x for x in nums)\n```",
    "if_gwt_01": "Given a saved weekly report\nWhen the user schedules it for Friday 9am\nThen it is emailed every Friday at 9am",
    "if_no_word_01": "Decides what to build next and aligns engineering and design on why it matters",
    "career_long_01": "Yes, the company sponsors work visas for Singapore and the United Kingdom only.",
    "prod_long_01": "free plan suggestions, mobile layout, localisation into other languages",
}

def gold_for(test):
    tid = test["id"]
    if tid in GOLD_TEXT: return GOLD_TEXT[tid]
    exp = test["expected"]
    if test["scoring"] == "json_fields":
        obj = json.loads(json.dumps(exp))
        if (test.get("scoring_args") or {}).get("require_confidence"): obj["confidence"] = 0.9
        for path in (test.get("scoring_args") or {}).get("extra_required_keys") or []:
            cur = obj
            parts = path.split(".")
            for part in parts[:-1]: cur = cur.setdefault(part, {})
            cur.setdefault(parts[-1], "filled by oracle")
        return json.dumps(obj)
    return str(exp)

def find_test(user_msg):
    for t in TESTS:
        if t["scoring"] == "cosine": continue
        inp = t.get("input")
        if isinstance(inp, (dict, list)): inp = json.dumps(inp, ensure_ascii=False)
        for pv in (t.get("prompt_variants") or [t["prompt"]]):
            if pv.replace("{{input}}", inp or "") == user_msg: return t
    return None

def fake_embed(text, kind):
    rnd = random.Random(hashlib.md5(text.encode()).hexdigest())
    return [rnd.uniform(-1, 1) for _ in range(16)]

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send(self, obj, code=200):
        b = json.dumps(obj).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.path == "/api/tags":
            self._send({"models": [{"name": n, "size": 1_900_000_000, "digest": "sha256:" + hashlib.md5(n.encode()).hexdigest()} for n in
                                   ["oracle-3b:latest", "dummy-1b:latest", "mock-embed:latest", "oracle-slow:latest"]]})
        elif self.path == "/api/ps": self._send({"models": []})
        elif self.path == "/api/version": self._send({"version": "0.0.mock"})
        else: self._send({"error": "not found"}, 404)
    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0)); body = json.loads(self.rfile.read(n) or b"{}")
        model = body.get("model", "")
        if self.path == "/api/embed":
            inputs = body["input"] if isinstance(body["input"], list) else [body["input"]]
            embs = []
            base = None
            for i, t in enumerate(inputs):
                v = fake_embed(t, model)
                if i == 0: base = v
                elif i == 1: v = [b + 0.05 * x for b, x in zip(base, v)]   # positive = near anchor
                embs.append(v)
            self._send({"model": model, "embeddings": embs}); return
        if self.path == "/api/generate":
            self._send({"model": model, "response": "", "done": True}); return
        if self.path == "/api/chat":
            user = next((m["content"] for m in body["messages"] if m["role"] == "user"), "")
            if "slow" in model: time.sleep(2.5)
            t = find_test(user)
            if model.startswith("dummy") or t is None:
                content = "I'm not sure, but here is some text that is not what you asked for.\nSecond line."
            else:
                content = gold_for(t)
            self._send({"model": model, "message": {"role": "assistant", "content": content}, "done": True, "done_reason": "stop",
                        "eval_count": 40, "eval_duration": 2_000_000_000, "prompt_eval_count": max(1, len(user) // 4),
                        "load_duration": 10, "total_duration": 2_100_000_000}); return
        self._send({"error": "not found"}, 404)

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 11435
    print("mock ollama on", port); HTTPServer(("127.0.0.1", port), H).serve_forever()
