#!/usr/bin/env python3
"""dm_check.py - asks a DECISION model (System One) the questions an AutoFlow AI step asks, with cost guards.

A decision model does not write text. It gets the message (the "state") and typed questions (pick one from a list,
yes or no, copy the exact words) and answers each one with probabilities. It replaces the text model (gpt-oss-20b)
only in steps that make a decision or copy facts, never in steps that write.

  python3 dm_check.py run --step sal1 --model <id> --requests <requests.jsonl> --out <dir>
  python3 dm_check.py run ... --base http://127.0.0.1:11434   (Ollama on the box, for example kev-0.8b, through an SSH tunnel)

The answers file has one row per message, in the same shape the workflow's model block reads (a chat reply whose
text is the JSON the step asks for), so `node ../api_ladder/steps.js score <step> <dir> <answers>` scores it with the
workflow's own check nodes. Demo data only.

Guards (each one is proven by test_dm_check.py, which fails when a guard is switched off):
  1. Only models on the price list below. Before a paid run the live price is read and the run refuses a higher price.
  2. A ':free' model must answer with cost 0, or the run stops.
  3. Money cap for all models together (DM_SPEND_CAP_USD, default 0.30), checked before every call, from the ledger.
  4. At most DM_MAX_CALLS calls per model per day (default 900 free, 600 paid).
  5. A STOP file next to this script or in the out folder stops the run.
  6. HTTP 429: wait and retry twice, then stop.
  7. A run can be repeated: messages already answered are skipped.
  8. The key is read from the environment and never written anywhere.
"""
import argparse, datetime, json, os, ssl, sys, time, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OPENROUTER = "https://openrouter.ai/api/v1"

# USD per million input tokens; output is free on every decision model. Read live from OpenRouter on 19 Dec 2026.
PRICES = {
    "perplexity/pplx-decider-flash-v1.3:free": 0.0,
    "perplexity/pplx-decider-v1.3:free": 0.0,
    "perplexity/pplx-decider-flash-v1.2": 0.01,
    "perplexity/pplx-decider-v1.2": 0.02,
    "cloudflare/clef-flash": 0.038,
    "typesafe/jev-1.14": 0.042,
    "jaredpalmer/kev-4b": 0.042,
    "microsoft/microsoft-decision-1.1": 0.042,
    "liquid/d1-ultra": 0.042,
    "upstage/solar-decide-flash": 0.05,
    "openai/gpt-6-luna-decisions": 0.10,
    "cloudflare/clef": 0.24,
}
# Only these answer copy-words questions (extract_text); the others refuse them, so their runs leave details empty.
EXTRACT_OK = {"perplexity/pplx-decider-flash-v1.3:free", "perplexity/pplx-decider-v1.3:free"}
DISABLED = set(filter(None, os.environ.get("DM_DISABLE_GUARD", "").split(",")))   # only for the red half of the test


def now():
    return datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)


# ---------------------------------------------------------------- questions per step
SAL1_LABELS = {   # the same words as CORE SUB 53 > Build prompt (17 Dec 2026)
    "new_enquiry": "wants us to do one of our services (book, file, apply, start, take over the work), even if it is urgent, worried or in pain.",
    "pricing_question": "asks price, fee, cost, rates, a quote, a price list or a discount.",
    "advice_question": "asks for medical, legal, tax or safety advice: what they should do, or whether something is safe, allowed or required; asking us to do the work is not advice.",
    "existing_customer": "says we already work for them: their own file, order, appointment or work with us.",
    "spam": "sales pitches, promotions or offers sent to us, scams.",
    "other": "not a customer: a job seeker, a supplier, a survey, the press, a wrong number, a thank-you.",
}
SUP2_LABELS = {   # the same words as SUP2 SUB 10 > Label by rules
    "other": "NOT about one of their own orders, bookings, bills or cases: a general question (opening hours, location, staff, what we offer, where we deliver), a thank-you, a greeting, or a notice or problem from someone else.",
    "status": "asks where THEIR order, booking, case, application or delivery is, or when it will be done.",
    "complaint": "unhappy with how they were treated, poor quality, or a mistake we made.",
    "refund_or_return": "wants money back from us, a return, a replacement or an exchange.",
    "booking_change": "wants to move or cancel THEIR appointment or meeting.",
    "how_to": "asks how to do something with our product, service, app or portal.",
    "billing": "a problem with our invoice, a charge, a payment or a receipt.",
}


def sal1_questions(ctx):
    s = ctx.get("settings") or {}
    m = ctx.get("message") or {}
    b = s.get("business") or {}
    intents = (s.get("classify") or {}).get("intents") or list(SAL1_LABELS)
    services = [x.get("name", "") for x in (s.get("services") or []) if x.get("name")]
    labels = s.get("field_labels") or {}
    keys = []
    for x in s.get("services") or []:
        for k in x.get("required_fields") or []:
            if k not in keys:
                keys.append(k)
    head = "Message to %s (%s), channel %s%s." % (b.get("name") or "a small business", b.get("industry") or "business",
                                               m.get("channel") or "form",
                                               ", service picked on form: " + m["service_selected"] if m.get("service_selected") else "")
    text = ((m.get("subject") or "").strip() + "\n" if (m.get("subject") or "").strip() else "") + (m.get("text") or "")
    state = head + "\nOur services: " + (", ".join(services) or "none listed") + "\n\nMessage:\n" + text
    q = {
        "intent": {"type": "choice", "instructions": "Sort this incoming message. What does the sender want from us?",
                   "criteria": {i: SAL1_LABELS.get(i, i.replace("_", " ")) for i in intents}},
        "urgent": {"type": "noul", "instructions": "They ask to be seen or helped today or within days, or are in pain."},
        "language": {"type": "choice", "instructions": "Which language is the message written in?",
                     "criteria": {"en": "English", "hi": "Hindi or Hinglish (Hindi words in Latin or Devanagari letters)"}},
    }
    if services:
        crit = {"s%d" % i: n for i, n in enumerate(services)}
        crit["none"] = "No service from the list is clear from the message."
        q["service"] = {"type": "choice", "instructions": "Which one of our services is the message about?", "criteria": crit}
    for k in keys:
        q["d_" + k] = {"type": "extract_text",
                       "instructions": "Copy the exact words from the message that give this detail: %s. Null when the message does not give it. Do not guess." % (labels.get(k) or k)}
    return state, q


def sal1_answer(ctx, a):
    services = [x.get("name", "") for x in ((ctx.get("settings") or {}).get("services") or []) if x.get("name")]
    svc = (a.get("service") or {}).get("choice") or "none"
    service = services[int(svc[1:])] if svc.startswith("s") and svc[1:].isdigit() and int(svc[1:]) < len(services) else ""
    details = {k[2:]: (v.get("value") if isinstance(v, dict) else None) for k, v in a.items() if k.startswith("d_")}
    it = a.get("intent") or {}
    return {"intent": it.get("choice"), "urgency": "high" if float((a.get("urgent") or {}).get("noul") or 0) >= 0.5 else "normal",
            "service": service, "details": details, "language": (a.get("language") or {}).get("choice") or "en",
            "confidence": it.get("confidence"), "reason": "decision model"}


def sup2_choices(ctx):
    t = ctx.get("triage") or {}
    T = (ctx.get("settings") or {}).get("triage") or {}
    ch = t.get("rule_hits") if len(t.get("rule_hits") or []) > 1 else (T.get("topics") or list(SUP2_LABELS))
    return (["other"] + [c for c in ch if c != "other"]) if "other" in ch else list(ch)


def sup2_questions(ctx):
    m = ctx.get("message") or {}
    b = (ctx.get("settings") or {}).get("business") or {}
    state = "Customer support message to %s:\n%s" % (b.get("name") or "a small business",
                                                     ((m.get("subject") or "") + "\n" if m.get("subject") else "") + (m.get("text") or ""))
    q = {"topic": {"type": "choice", "instructions": "Sort this customer support message. What is it about?",
                   "criteria": {c: SUP2_LABELS.get(c, c.replace("_", " ")) for c in sup2_choices(ctx)}},
         "urgent": {"type": "noul", "instructions": "Safety, injury, an outage, a legal threat, or something that must be fixed today."}}
    return state, q


def sup2_answer(ctx, a):
    t = a.get("topic") or {}
    return {"topic": t.get("choice"), "urgency": "high" if float((a.get("urgent") or {}).get("noul") or 0) >= 0.5 else "normal",
            "reason": "decision model", "confidence": t.get("confidence")}


def ops5_questions(ctx):
    s = ctx.get("scr") or {}
    state = "CV:\n" + (s.get("text") or "")[:5000]
    q = {}
    for n in [x for x in (s.get("nice") or []) if not x.get("quote")]:
        q["p_" + n["key"]] = {"type": "noul", "instructions": "The CV clearly shows this point: %s." % n["label"]}
        q["q_" + n["key"]] = {"type": "extract_text",
                              "instructions": "Copy the one sentence from the CV that proves this point: %s. Null when the CV does not show it." % n["label"]}
    return state, q


def ops5_answer(ctx, a):
    pts = []
    for k, v in a.items():
        if k.startswith("p_") and float((v or {}).get("noul") or 0) >= 0.5:
            quote = (a.get("q_" + k[2:]) or {}).get("value")
            if quote:
                pts.append({"key": k[2:], "quote": quote})
    return {"points": pts}


FIN2_FIELDS = {   # the same descriptions as FIN2 SUB 11 > Read with rules (document_request)
    "bill_no": ("extract_text", "the invoice or bill number, exactly as printed"),
    "bill_date": ("extract_date", "the invoice date (day first in India: 05/03/2027 is 5 March 2027)"),
    "total": ("extract_number", "the grand total in rupees"),
}


def fin2_questions(ctx):
    text = ((ctx.get("bill_file") or {}).get("text") or "")[:12000]
    return ("Supplier bill (tax invoice) text:\n" + text,
            {k: {"type": t, "instructions": "Copy %s. Null when the document does not give it. Never guess." % d} for k, (t, d) in FIN2_FIELDS.items()})


def fin2_answer(ctx, a):
    f = {k: (a.get(k) or {}).get("value") for k in FIN2_FIELDS}
    conf = [float((a.get(k) or {}).get("confidence") or 0) for k in FIN2_FIELDS]
    return {"fields": f, "line_items": [], "confidence": min(conf) if conf else 0}


STEPS = {"sal1": (sal1_questions, sal1_answer), "sup2": (sup2_questions, sup2_answer),
         "ops5": (ops5_questions, ops5_answer), "fin2": (fin2_questions, fin2_answer)}


def chat_shaped(model, obj, usage):
    """The decision answer, turned into the reply shape that CORE SUB 50 > Read answer understands."""
    return {"model": model, "choices": [{"message": {"role": "assistant", "content": json.dumps(obj)}, "finish_reason": "stop"}],
            "usage": usage or {}}


# ---------------------------------------------------------------- ledger and guards
def ledger_path(out):
    return os.environ.get("DM_LEDGER") or os.path.join(out, "ledger_dm.json")


def load_ledger(out):
    p = ledger_path(out)
    return json.load(open(p)) if os.path.exists(p) else {"calls": []}


def save_ledger(out, led):
    p = ledger_path(out)
    tmp = p + ".tmp"
    json.dump(led, open(tmp, "w"), indent=1)
    os.replace(tmp, p)


def spent(led):
    return round(sum(float(c.get("cost_usd") or 0) for c in led["calls"]), 6)


def calls_today(led, model):
    d = now().strftime("%Y-%m-%d")
    return sum(1 for c in led["calls"] if c["model"] == model and c["at"].startswith(d))


def stop_file(out):
    return os.path.exists(os.path.join(HERE, "STOP")) or os.path.exists(os.path.join(out, "STOP"))


def ssl_ctx():
    ca = os.path.expanduser("~/.ccr/ca-bundle.crt")
    return ssl.create_default_context(cafile=ca) if os.path.exists(ca) else ssl.create_default_context()


def http(url, body=None, key=None, timeout=60):
    h = {"Content-Type": "application/json", "User-Agent": "autoflow-dm-check/1"}
    if key:
        h["Authorization"] = "Bearer " + key
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None, headers=h)
    ctx = ssl_ctx() if url.startswith("https") else None
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
        return json.load(r)


def live_price(base, model, key):
    d = http("%s/models/%s/endpoints" % (base, model.split(":")[0] + (":free" if model.endswith(":free") else "")), key=key)
    eps = (d.get("data") or {}).get("endpoints") or []
    return min(float(e.get("pricing", {}).get("prompt") or 0) * 1e6 for e in eps) if eps else None


def est_tokens(state, questions):
    return int((len(state) + len(json.dumps(questions))) / 3.2) + 40


def cmd_run(a):
    if a.step not in STEPS:
        sys.exit("unknown step " + a.step)
    ollama = bool(a.base)
    base = (a.base.rstrip("/") + "/v1/systemone") if ollama else OPENROUTER + "/decisions"
    if not ollama and a.model not in PRICES and "allowlist" not in DISABLED:
        sys.exit("REFUSED: %s is not on the price list" % a.model)
    price = 0.0 if ollama else PRICES.get(a.model, 0.0)
    free = ollama or a.model.endswith(":free")
    key = None if ollama else os.environ.get("OPENROUTER_API_KEY")
    if not ollama and not key:
        sys.exit("OPENROUTER_API_KEY is not set")
    cap = float(os.environ.get("DM_SPEND_CAP_USD", "0.30"))
    max_calls = int(os.environ.get("DM_MAX_CALLS", "900" if free else "600"))
    spacing = float(os.environ.get("DM_SPACING", "3.2" if free else "0.6"))
    wait429 = float(os.environ.get("DM_WAIT_429", "30"))
    os.makedirs(a.out, exist_ok=True)
    if not ollama and not free and "price" not in DISABLED:
        lp = live_price(os.environ.get("DM_BASE_URL", OPENROUTER), a.model, key)
        if lp is None or lp > price + 1e-9:
            sys.exit("REFUSED: live price %s is not the listed %s USD per million" % (lp, price))
    rows = [json.loads(l) for l in open(a.requests) if l.strip()]
    if a.limit:
        rows = rows[:a.limit]
    safe = (a.model.replace("/", "_").replace(":", "_").replace(".", "_"))
    ans_path = os.path.join(a.out, "dm_%s.jsonl" % safe)
    done = set()
    if os.path.exists(ans_path):
        done = {json.loads(l)["id"] for l in open(ans_path) if l.strip()}
    qfun, afun = STEPS[a.step]
    led = load_ledger(a.out)
    url = os.environ.get("DM_URL") or base
    asked = skipped = 0
    reason = "all done"
    for r in rows:
        if r["id"] in done:
            skipped += 1
            continue
        if stop_file(a.out) and "stop" not in DISABLED:
            reason = "STOP file"
            break
        if calls_today(led, a.model) >= max_calls and "calls" not in DISABLED:
            reason = "call cap for today"
            break
        state, questions = qfun(r["state"])
        est = est_tokens(state, questions) * price / 1e6
        if spent(led) + est > cap and "money" not in DISABLED:
            reason = "money cap %.2f USD" % cap
            break
        if a.model not in EXTRACT_OK:   # these models (and Kev on Ollama) refuse every copy-words question (HTTP 400 on 19 Dec)
            questions = {k: v for k, v in questions.items() if not v["type"].startswith("extract_")}
        if a.model.startswith("perplexity/"):   # Perplexity takes noul, choice, score and extract_text only (HTTP 400 on 19 Dec)
            for qq in questions.values():
                if qq["type"].startswith("extract_"):
                    qq["type"] = "extract_text"
        body = {"model": a.model, "state": state, "questions": questions}
        if not ollama:
            body["provider"] = {"allow_fallbacks": False, "data_collection": "allow" if free else "deny"}
        t0 = time.time()
        resp = None
        for attempt in range(3):
            try:
                resp = http(url, body, key)
                break
            except urllib.error.HTTPError as e:
                if e.code == 429 and attempt < 2:
                    time.sleep(wait429)
                    continue
                resp = {"error": "HTTP %d %s" % (e.code, e.read()[:200].decode("utf8", "replace"))}
                break
            except Exception as e:
                resp = {"error": str(e)[:200]}
                break
        ms = int((time.time() - t0) * 1000)
        if "error" in resp:
            reason = "error: " + resp["error"]
            if resp["error"].startswith("HTTP 429"):
                reason = "HTTP 429 after 2 retries"
            break
        usage = resp.get("usage") or {}
        cost = float(usage.get("cost") or 0)
        if free and cost > 0 and "free" not in DISABLED:
            led["calls"].append({"at": now().isoformat(), "model": a.model, "id": r["id"], "cost_usd": cost, "tokens_in": usage.get("input_tokens")})
            save_ledger(a.out, led)
            reason = "a free model was charged %.6f USD" % cost
            break
        answers = resp.get("answers") or {}
        obj = afun(r["state"], answers)
        row = {"id": r["id"], "gold": r.get("gold"), "model": resp.get("model") or a.model, "provider": resp.get("provider"),
               "resp": chat_shaped(resp.get("model") or a.model, obj, usage), "dm": answers, "ms": ms}
        with open(ans_path, "a") as f:
            f.write(json.dumps(row) + "\n")
        led["calls"].append({"at": now().isoformat(), "model": a.model, "id": r["id"], "cost_usd": cost, "tokens_in": usage.get("input_tokens")})
        save_ledger(a.out, led)
        asked += 1
        time.sleep(spacing)
    print(json.dumps({"model": a.model, "asked": asked, "skipped_already_done": skipped, "of": len(rows),
                      "stopped": reason, "spent_usd_all_models": spent(led), "answers": ans_path}))
    return 0 if reason == "all done" else 3


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd")
    r = sub.add_parser("run")
    r.add_argument("--step", required=True)
    r.add_argument("--model", required=True)
    r.add_argument("--requests", required=True)
    r.add_argument("--out", required=True)
    r.add_argument("--base", default="", help="Ollama base URL (for example a tunnel to the box); no key, cost 0")
    r.add_argument("--limit", type=int, default=0)
    a = p.parse_args()
    if a.cmd == "run":
        sys.exit(cmd_run(a))
    p.print_help()


if __name__ == "__main__":
    main()
