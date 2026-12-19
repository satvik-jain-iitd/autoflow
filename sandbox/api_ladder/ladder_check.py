#!/usr/bin/env python3
"""API ladder: does a free API model sort enquiries as well as the workflow does today?

It asks the same question CORE SUB 53 asks (the locked 205-message exam from the examples pilot) to one free
Groq model, cheapest first, and scores the answer the same way the pilot scored the box (same functions).

Commands (Python 3.9+, no extra packages):
  selftest                         checks every cost guard against a pretend Groq; must print SELFTEST PASS
  run --model M --out DIR          asks the exam to model M; safe to run again, it goes on where it stopped
      [--max-calls N]              stop after N calls in this run (keeps one run short)
  report DIR                       calls no model: writes DIR/report.md with the score of every model in DIR

Cost guards (Satvik, 17 Dec 2026: "limits lagalo ai cost ki properly"):
  1. Only the three free Groq models below. Any other model name is refused before a call.
  2. The first call of every run is a 1-token check. If Groq's day limit for the model is above 1,000 requests,
     the account may be on a paid plan, so the run stops. Nothing that could cost money runs.
  3. At most 95 calls and 180,000 tokens per model per day (the free plan allows 100 and 200,000).
     Groq's own "remaining" count is also read; the run stops when it is 3 or less.
  4. One call every 7 seconds (the free plan allows 10 a minute).
  5. A file named STOP in DIR stops the run before the next call.
  6. HTTP 429: wait what Groq asks (up to 2 minutes) and try again, 3 tries at most; else stop for today.
  7. The key comes from the GROQ_API_KEY environment variable and is never printed or written.

The pass mark was fixed on 17 Dec 2026, before the first run: at least 87.3% right (179 of 205, today's workflow)
and no more than 1 worst mistake. Do not move it.
"""
import argparse
import datetime
import hashlib
import http.server
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
PILOT = os.path.join(os.path.dirname(HERE), "examples_pilot")
sys.path.insert(0, PILOT)
from examples_check import parse_intent, with_cue, worst, usable  # noqa: E402  (the same scoring as the pilot)

VERSION = "1.0 (17 Dec 2026)"
# Paid mode (Satvik's yes, 19 Dec 2026): LADDER_PAID=openrouter sends the same model through OpenRouter, pinned to the
# Groq provider (as clients get it), and stops when the money spent reaches LADDER_SPEND_CAP_USD (default 0.50).
PAID = os.environ.get("LADDER_PAID", "") == "openrouter"
PAID_MODELS = ["openai/gpt-oss-20b"]
PAID_PROVIDER = os.environ.get("LADDER_PROVIDER", "groq")
SPEND_CAP = float(os.environ.get("LADDER_SPEND_CAP_USD", "0.50"))
if PAID:
    BASE = os.environ.get("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1").rstrip("/")
else:
    BASE = os.environ.get("GROQ_BASE_URL", "https://api.groq.com/openai/v1").rstrip("/")
FREE_LADDER = ["openai/gpt-oss-20b", "openai/gpt-oss-120b", "qwen/qwen3.8-27b"]   # cheapest first
PAID_PRICE = {"openai/gpt-oss-20b": (0.17, 0.36), "openai/gpt-oss-120b": (0.33, 0.71), "qwen/qwen3.8-27b": (0.80, 4.00)}  # $ per 1M tokens in, out (Groq, Dec 2026); for the report only
USD_INR = 95
PASS = {"right_share": 0.873, "worst": 1}       # fixed 17 Dec 2026, before the first run
CAP_CALLS, CAP_TOKENS, MIN_REMAINING = (1500, 3000000, 3) if PAID else (95, 180000, 3)
FREE_PLAN_MAX_RPD = 1000
SPACING = float(os.environ.get("LADDER_SPACING", "1.5" if PAID else "7"))
REASON_ROOM = 400                               # thinking tokens count against the answer limit
BREAK = os.environ.get("LADDER_BREAK", "")      # selftest only: switches one guard off to prove the test catches it


class Stop(Exception):
    pass


def say(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def today():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")


def slug(model):
    return re.sub(r"[^a-z0-9]+", "_", model.lower()).strip("_")


def load_exam():
    data = os.path.join(PILOT, "data")
    lock = json.load(open(os.path.join(data, "LOCK.json")))
    if hashlib.sha256(open(os.path.join(data, "exam.json"), "rb").read()).hexdigest() != lock["exam_sha256"]:
        raise SystemExit("data/exam.json is not the locked file. Do not edit it.")
    exam = json.load(open(os.path.join(data, "exam.json")))
    cues = json.load(open(os.path.join(data, "cues.json")))["cues"]
    return usable(exam["rows"]), cues


def ledger_path(out):
    # LADDER_LEDGER: one day ledger shared by every runner and the guard proxy, so their calls add up to one budget.
    return os.environ.get("LADDER_LEDGER") or os.path.join(out, "ledger.json")


def read_ledger(out):
    p = ledger_path(out)
    return json.load(open(p)) if os.path.exists(p) else {}


def add_ledger(out, model, tokens, cost=0.0):
    led = read_ledger(out)
    d = led.setdefault(today(), {}).setdefault(model, {"calls": 0, "tokens": 0})
    d["calls"] += 1
    d["tokens"] += tokens
    if cost:
        d["cost_usd"] = round(d.get("cost_usd", 0.0) + cost, 6)
    json.dump(led, open(ledger_path(out), "w"), indent=1)
    return d


def spent(out):
    """Money spent in paid mode so far, over every day and model in the ledger."""
    return sum(v.get("cost_usd", 0.0) for day in read_ledger(out).values() for v in day.values())


def api_key():
    k = os.environ.get("OPENROUTER_API_KEY" if PAID else "GROQ_API_KEY")
    if not k:
        raise SystemExit(("OPENROUTER_API_KEY" if PAID else "GROQ_API_KEY") + " is not set.")
    return k


def paid_body(body):
    """OpenRouter spelling of the same request, pinned to one provider, with the cost reported back."""
    b = dict(body)
    eff = b.pop("reasoning_effort", None)
    if eff and eff != "none":
        b["reasoning"] = {"effort": eff}
    if "max_completion_tokens" in b:
        b["max_tokens"] = b.pop("max_completion_tokens")
    b["provider"] = {"order": [PAID_PROVIDER], "allow_fallbacks": False}
    b["usage"] = {"include": True}
    return b


def check_budget(out, model):
    if PAID and BREAK != "spend" and spent(out) >= SPEND_CAP:
        raise Stop("money cap reached: $%.4f spent of $%.2f" % (spent(out), SPEND_CAP))
    d = read_ledger(out).get(today(), {}).get(model, {"calls": 0, "tokens": 0})
    if BREAK != "cap" and d["calls"] >= CAP_CALLS:
        raise Stop("day cap reached: %d calls to %s today" % (d["calls"], model))
    if d["tokens"] >= CAP_TOKENS:
        raise Stop("day cap reached: %d tokens to %s today" % (d["tokens"], model))


def post(body, key, timeout=90):
    req = urllib.request.Request(BASE + "/chat/completions", data=json.dumps(body).encode(), method="POST",
                                 headers={"Authorization": "Bearer " + key, "Content-Type": "application/json",
                                          "User-Agent": "autoflow-ladder/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.load(r), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read()[:300].decode("utf-8", "replace"), dict(e.headers)


def hdr(h, name):
    for k, v in h.items():
        if k.lower() == name:
            return v
    return None


def seconds(v):
    """Groq sends times like '2m59.56s', '7.66s' or '120'."""
    if v is None:
        return None
    m = re.fullmatch(r"(?:(\d+)h)?(?:(\d+)m)?(?:([\d.]+)s?)?", str(v).strip())
    if not m or not any(m.groups()):
        return None
    h, mi, s = m.groups()
    return int(h or 0) * 3600 + int(mi or 0) * 60 + float(s or 0)


def call(body, key, out, model, last):
    """One call with every guard. Returns (json, headers). `last` holds the time of the previous call."""
    for attempt in range(3):
        if os.path.exists(os.path.join(out, "STOP")):
            raise Stop("STOP file found")
        check_budget(out, model)
        wait = SPACING - (time.time() - last[0])
        if wait > 0 and BREAK != "pace":
            time.sleep(wait)
        last[0] = time.time()
        st, d, h = post(paid_body(body) if PAID else body, key)
        if st == 200:
            u = d.get("usage") or {}
            cost = 0.0
            if PAID:
                cost = float(u.get("cost") or 0) or (int(u.get("prompt_tokens") or 0) / 1e6 * PAID_PRICE[model][0]
                                                     + int(u.get("completion_tokens") or 0) / 1e6 * PAID_PRICE[model][1])
                prov = str(d.get("provider") or PAID_PROVIDER).lower()
                if PAID_PROVIDER not in prov:
                    add_ledger(out, model, int(u.get("total_tokens") or 0), cost)
                    raise Stop("answered by provider %s, not %s" % (prov, PAID_PROVIDER))
            add_ledger(out, model, int(u.get("total_tokens") or 0), cost)
            left = hdr(h, "x-ratelimit-remaining-requests")
            if left is not None and int(float(left)) <= MIN_REMAINING:
                raise Stop("Groq says only %s calls are left today for %s (resets in %s)"
                           % (left, model, hdr(h, "x-ratelimit-reset-requests")), (d, h))
            return d, h
        if st == 429:
            ra = seconds(hdr(h, "retry-after"))
            if ra is None or ra > 120:
                raise Stop("Groq limit reached (HTTP 429), retry after %s" % hdr(h, "retry-after"))
            say("  HTTP 429, waiting %.0f s" % ra)
            time.sleep(ra + 1)
            continue
        if st in (401, 403, 404):
            raise Stop("HTTP %d: %s" % (st, str(d)[:120]))
        say("  HTTP %s, trying again in 10 s" % st)
        time.sleep(10)
    raise Stop("3 tries failed")


def body_for(model, q, max_tokens=None):
    b = {"model": model, "temperature": q.get("temperature", 0), "seed": 7,
         "messages": [{"role": "system", "content": q["system"]}, {"role": "user", "content": q["user"]}],
         "max_completion_tokens": max_tokens or (q.get("max_tokens", 400) + REASON_ROOM)}
    if q.get("json"):
        b["response_format"] = {"type": "json_object"}
    if model.startswith("openai/gpt-oss"):
        b["reasoning_effort"] = "low"
    return b


def body_of(model, r):
    """The exact request a step's build sends (steps.js prepare saves it as "body"), else one made from llm_request."""
    if "body" in r:
        b = dict(r["body"])
        if b.get("model") != model:
            raise SystemExit("Refused: the saved request names model %s, not %s." % (b.get("model"), model))
        b["max_tokens"] = min(int(b.get("max_tokens") or 800), 4000)
        b["seed"] = 7
        return b
    return body_for(model, r["llm"])


def cmd_run(a):
    if PAID and a.model not in PAID_MODELS:
        raise SystemExit("Refused: paid mode allows only %s." % PAID_MODELS)
    if not PAID and a.model not in FREE_LADDER:
        raise SystemExit("Refused: %s is not one of the free models %s. A paid model needs Satvik's yes and a cost note first."
                         % (a.model, FREE_LADDER))
    key = api_key()
    os.makedirs(a.out, exist_ok=True)
    if getattr(a, "requests", None):          # another AI step: requests made by steps.js prepare
        rows = [json.loads(l) for l in open(a.requests, encoding="utf-8") if l.strip()]
    else:
        rows, _ = load_exam()
    path = os.path.join(a.out, slug(a.model) + ".jsonl")
    have = {json.loads(l)["id"] for l in open(path, encoding="utf-8")} if os.path.exists(path) else set()
    todo = [r for r in rows if r["id"] not in have]
    if not todo:
        say("all %d exam messages are done for %s" % (len(rows), a.model))
        return 0
    last = [0.0]
    try:
        if PAID:
            say("paid mode: %s through OpenRouter, provider %s only; spent $%.4f of the $%.2f cap" % (a.model, PAID_PROVIDER, spent(a.out), SPEND_CAP))
        # guard 2: a 1-token check that the account is on the free plan (free mode only)
        probe = None if PAID else body_for(a.model, {"system": "Reply with OK.", "user": "OK"}, max_tokens=1)
        if probe:
            probe.pop("reasoning_effort", None)
            _, h = call(probe, key, a.out, a.model, last)
            rpd = hdr(h, "x-ratelimit-limit-requests")
            if BREAK != "plan" and (rpd is None or int(float(rpd)) > FREE_PLAN_MAX_RPD):
                raise Stop("the day limit for %s is %s requests: the account may be on a paid plan. Nothing more runs."
                           % (a.model, rpd))
            say("free plan check ok: %s requests a day for %s; %s left" % (rpd, a.model, hdr(h, "x-ratelimit-remaining-requests")))
        n = 0
        with open(path, "a", encoding="utf-8") as f:
            for r in todo:
                if a.max_calls and n >= a.max_calls:
                    say("stopped after %d calls (--max-calls)" % n)
                    break
                t0 = time.time()
                try:
                    d, h = call(body_of(a.model, r), key, a.out, a.model, last)
                except Stop as s:
                    if len(s.args) > 1:                       # the answer came back; keep it, then stop
                        d, h = s.args[1]
                        write_row(f, r, d, t0)
                        n += 1
                    raise
                write_row(f, r, d, t0)
                n += 1
                if n % 10 == 0:
                    say("  %d done (%d of %d for this model)" % (n, len(have) + n, len(rows)))
    except Stop as s:
        say("STOPPED: %s" % s.args[0])
        return 3
    say("run done for %s" % a.model)
    return 0


def write_row(f, r, d, t0):
    if "gold" in r and "state" in r:          # another AI step: keep the whole reply for the step's own reader
        f.write(json.dumps({"id": r["id"], "resp": {k: d.get(k) for k in ("choices", "usage", "model")},
                            "sec": round(time.time() - t0, 2)}, ensure_ascii=False) + "\n")
        f.flush()
        return
    ch = (d.get("choices") or [{}])[0]
    text = (ch.get("message") or {}).get("content") or ""
    u = d.get("usage") or {}
    f.write(json.dumps({"id": r["id"], "intent": parse_intent(text), "raw": text[:2000], "finish": ch.get("finish_reason"),
                        "model_used": d.get("model"), "tokens_in": u.get("prompt_tokens"), "tokens_out": u.get("completion_tokens"),
                        "sec": round(time.time() - t0, 2)}, ensure_ascii=False) + "\n")
    f.flush()


def score_model(rows, cues, answers):
    done = [r for r in rows if r["id"] in answers]
    right = w = unknown = 0
    for r in done:
        got = with_cue(answers[r["id"]]["intent"], cues.get(r["id"]))
        right += got == r["gold"]
        w += worst(r["gold"], got)
        unknown += answers[r["id"]]["intent"] == "unknown"
    total = len(rows)
    complete = len(done) == total
    ok = complete and right / total >= PASS["right_share"] and w <= PASS["worst"]
    return {"done": len(done), "total": total, "right": right, "worst": w, "unknown": unknown,
            "verdict": ("PASS" if ok else "NOT PASSED") if complete else "NOT FINISHED"}


def cmd_report(a):
    rows, cues = load_exam()
    lines = ["# API ladder report (%s)" % VERSION, "",
             "Exam: the locked 205-message enquiry exam (examples pilot), scored like the box run of 15 Dec.",
             "Pass mark, fixed 17 Dec 2026 before the first run: at least 87.3%% right and no more than %d worst mistake." % PASS["worst"], "",
             "| Model | Done | Right | Worst mistakes | No JSON | Tokens in / out | Same calls on a paid plan | Verdict |",
             "|---|---|---|---|---|---|---|---|",
             "| Workflow today (qwen3.5:2b on the box, 15 Dec) | 205 of 205 | 179 (87.3%) | 1 | 0 | - | - | the bar |"]
    out = {}
    for m in FREE_LADDER:
        p = os.path.join(a.dir, slug(m) + ".jsonl")
        if not os.path.exists(p):
            continue
        ans = {}
        for l in open(p, encoding="utf-8"):
            x = json.loads(l)
            ans[x["id"]] = x
        s = score_model(rows, cues, ans)
        ti = sum(x.get("tokens_in") or 0 for x in ans.values())
        to = sum(x.get("tokens_out") or 0 for x in ans.values())
        pi, po = PAID_PRICE[m]
        usd = ti / 1e6 * pi + to / 1e6 * po
        s.update({"tokens_in": ti, "tokens_out": to, "paid_usd": round(usd, 4)})
        out[m] = s
        lines.append("| %s (free) | %d of %d | %d (%.1f%%) | %d | %d | %d / %d | $%.4f (Rs %.2f) | %s |" % (
            m, s["done"], s["total"], s["right"], 100.0 * s["right"] / s["total"], s["worst"], s["unknown"], ti, to,
            usd, usd * USD_INR, s["verdict"]))
    lines += ["", "Real money spent: $0 (free plan; the run stops if the account looks paid).",
              "Right is counted out of all 205, so a model that is not finished cannot pass yet."]
    open(os.path.join(a.dir, "report.md"), "w").write("\n".join(lines) + "\n")
    json.dump(out, open(os.path.join(a.dir, "scores.json"), "w"), indent=1)
    print("\n".join(lines))
    return 0


# ----------------------------------------------------------------------------- selftest with a pretend Groq
class Fake:
    rpd, remaining, n, status = 100, 100, 0, 200


def fake_server():
    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *x):
            pass

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            Fake.n += 1
            Fake.remaining -= 1
            if Fake.status != 200:
                self.send_response(Fake.status)
                self.send_header("retry-after", "600")
                self.end_headers()
                self.wfile.write(b'{"error":"limit"}')
                return
            user = body["messages"][-1]["content"].lower()
            intent = "pricing_question" if "price" in user or "cost" in user else "new_enquiry"
            out = json.dumps({"choices": [{"message": {"content": json.dumps({"intent": intent})}, "finish_reason": "stop"}],
                              "model": body["model"], "usage": {"prompt_tokens": 300, "completion_tokens": 50, "total_tokens": 350}}).encode()
            self.send_response(200)
            self.send_header("x-ratelimit-limit-requests", str(Fake.rpd))
            self.send_header("x-ratelimit-remaining-requests", str(Fake.remaining))
            self.send_header("x-ratelimit-reset-requests", "14m24s")
            self.end_headers()
            self.wfile.write(out)
    s = http.server.HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


def cmd_selftest(a):
    global BASE, SPACING
    import shutil
    import tempfile
    srv = fake_server()
    BASE = "http://127.0.0.1:%d" % srv.server_port
    SPACING = 0.0
    os.environ["GROQ_API_KEY"] = "test-key-not-real"
    bad = []

    def check(name, ok):
        print(("ok   " if ok else "FAIL ") + name)
        if not ok:
            bad.append(name)

    def run(model, out, max_calls=0):
        return cmd_run(argparse.Namespace(model=model, out=out, max_calls=max_calls, requests=None))

    tmp = tempfile.mkdtemp()
    try:
        rows, cues = load_exam()
        check("the exam is the locked file with 205 messages", len(rows) == 205)
        # the same measure as the box: the 15 Dec chat answers must score 179 right and 1 worst
        box = os.path.join(PILOT, "results_box", "2026-12-15_pilot1", "pilot1.chat.jsonl")
        ans = {json.loads(l)["id"]: json.loads(l) for l in open(box, encoding="utf-8")}
        s = score_model(rows, cues, ans)
        check("scoring the 15 Dec box answers gives 179 right, 1 worst (the bar)", (s["right"], s["worst"]) == (179, 1))
        check("the bar itself passes the pass mark", s["verdict"] == "PASS")
        try:
            run("meta-llama/llama-3.3-70b-instruct", tmp)
            check("a model that is not free is refused", False)
        except SystemExit as e:
            check("a model that is not free is refused", "Refused" in str(e) and Fake.n == 0)
        Fake.rpd, Fake.remaining, Fake.n = 500000, 500000, 0
        rc = run("openai/gpt-oss-20b", os.path.join(tmp, "paid"))
        check("an account that looks paid stops after the 1-token check", rc == 3 and Fake.n == 1)
        out = os.path.join(tmp, "a")
        Fake.rpd, Fake.remaining, Fake.n = 100, 100, 0
        rc = run("openai/gpt-oss-20b", out, max_calls=5)
        lines = open(os.path.join(out, "openai_gpt_oss_20b.jsonl")).read().splitlines()
        check("--max-calls stops after 5 answers", rc == 0 and len(lines) == 5 and Fake.n == 6)
        rc = run("openai/gpt-oss-20b", out, max_calls=5)
        lines = open(os.path.join(out, "openai_gpt_oss_20b.jsonl")).read().splitlines()
        check("a second run goes on where it stopped (no message asked twice)", len(lines) == 10 and len({json.loads(l)["id"] for l in lines}) == 10)
        led = read_ledger(out)[today()]["openai/gpt-oss-20b"]
        check("every call is in the day ledger, the checks included", led["calls"] == Fake.n and led["tokens"] == 350 * Fake.n)
        before = Fake.n
        rc = run("openai/gpt-oss-20b", out)
        led = read_ledger(out)[today()]["openai/gpt-oss-20b"]
        check("the day cap stops at %d calls for one model" % CAP_CALLS, rc == 3 and led["calls"] == CAP_CALLS)
        out2 = os.path.join(tmp, "b")
        Fake.remaining, Fake.n = 10, 0
        rc = run("openai/gpt-oss-120b", out2)
        check("the run stops when Groq says 3 or fewer calls are left", rc == 3 and Fake.remaining == MIN_REMAINING)
        out3 = os.path.join(tmp, "c")
        os.makedirs(out3)
        open(os.path.join(out3, "STOP"), "w").close()
        Fake.remaining, Fake.n = 100, 0
        rc = run("openai/gpt-oss-20b", out3)
        check("a STOP file stops the run before any call", rc == 3 and Fake.n == 0)
        out4 = os.path.join(tmp, "d")
        Fake.status, Fake.n = 429, 0
        rc = run("openai/gpt-oss-20b", out4)
        Fake.status = 200
        check("HTTP 429 with a long wait stops for today after one call", rc == 3 and Fake.n == 1)
        out5 = os.path.join(tmp, "e")
        os.makedirs(out5)
        rq = os.path.join(out5, "requests.jsonl")
        with open(rq, "w") as f:
            for i in range(3):
                f.write(json.dumps({"id": "R%d" % i, "gold": "x", "state": {}, "llm": {"system": "s", "user": "what is the price", "json": True, "max_tokens": 120}}) + "\n")
        Fake.remaining, Fake.n = 100, 0
        rc = cmd_run(argparse.Namespace(model="openai/gpt-oss-20b", out=out5, max_calls=0, requests=rq))
        got = [json.loads(l) for l in open(os.path.join(out5, "openai_gpt_oss_20b.jsonl"))]
        check("another step's requests: each whole reply is kept, with the same guards", rc == 0 and len(got) == 3 and got[0]["resp"]["choices"] and Fake.n == 4)
        built = {"id": "X", "gold": "x", "state": {}, "body": {"model": "openai/gpt-oss-20b", "max_tokens": 520, "reasoning_effort": "low", "messages": []}}
        check("a saved build request is sent as it is (model, thinking, room)", body_of("openai/gpt-oss-20b", built)["reasoning_effort"] == "low" and body_of("openai/gpt-oss-20b", built)["max_tokens"] == 520)
        try:
            body_of("openai/gpt-oss-120b", built)
            check("a saved request for another model is refused", False)
        except SystemExit:
            check("a saved request for another model is refused", True)
        body = body_for("openai/gpt-oss-20b", rows[0]["llm"])
        check("gpt-oss gets reasoning_effort low and room for thinking",
              body.get("reasoning_effort") == "low" and body["max_completion_tokens"] == rows[0]["llm"]["max_tokens"] + REASON_ROOM)
        check("the key is not written to any result file",
              not any("test-key-not-real" in open(os.path.join(dp, fn), errors="ignore").read()
                      for dp, _, fns in os.walk(tmp) for fn in fns))
        check("time strings from Groq are read", seconds("2m59.56s") == 179.56 and seconds("7.66s") == 7.66 and seconds("120") == 120)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        srv.shutdown()
    print("SELFTEST " + ("PASS" if not bad else "FAIL (%d)" % len(bad)))
    return 0 if not bad else 1


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("selftest")
    r = sub.add_parser("run")
    r.add_argument("--model", required=True)
    r.add_argument("--out", required=True)
    r.add_argument("--max-calls", type=int, default=0)
    r.add_argument("--requests", help="requests.jsonl from steps.js prepare (any AI step); default: the SAL-1 exam")
    rp = sub.add_parser("report")
    rp.add_argument("dir")
    a = p.parse_args()
    return {"selftest": cmd_selftest, "run": cmd_run, "report": cmd_report}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
