#!/usr/bin/env python3
"""
ai_generate_dataset.py - makes a demo dataset for ANY industry with an AI model.

Use it when a client is in an industry the rule-based generator does not know
(generate_demo_dataset.py has 6 built-in profiles). It asks the model for:
  1. an industry profile (services, details each service needs, typical questions), and
  2. enquiries with the right answer for each,
then checks every row and writes the same files as generate_demo_dataset.py,
so replay and score work unchanged.

Works with a local model or an API:
  --provider ollama      http://localhost:11434/v1   (no key)
  --provider openrouter  https://openrouter.ai/api/v1 (key in OPENROUTER_API_KEY)
  --provider openai      https://api.openai.com/v1    (key in OPENAI_API_KEY)
  --provider groq        https://api.groq.com/openai/v1 (key in GROQ_API_KEY)
  --provider anthropic   https://api.anthropic.com/v1 (key in ANTHROPIC_API_KEY)

Examples:
  python3 ai_generate_dataset.py --industry "pet grooming salon" --business-name "Pawfect" \
      --city Bengaluru --region india --count 40 --provider ollama --model qwen2.5:7b-instruct \
      --out sal1/pet_grooming-pawfect
  python3 ai_generate_dataset.py --industry "solar panel installer" --provider openrouter \
      --model meta-llama/llama-3.3-70b-instruct --out sal1/solar
  python3 ai_generate_dataset.py --industry "yoga studio" --profile-only --out profiles/yoga.json

--profile-only writes just the profile, which you can then feed to the rule-based
generator: generate_demo_dataset.py generate --profile-file profiles/yoga.json ...
(no AI needed after that, and the same seed always gives the same dataset).

Standard library only.
"""
import argparse
import csv
import json
import os
import random
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta

PROVIDERS = {
    "ollama": ("http://localhost:11434/v1", None),
    "lmstudio": ("http://localhost:1234/v1", None),
    "openrouter": ("https://openrouter.ai/api/v1", "OPENROUTER_API_KEY"),
    "openai": ("https://api.openai.com/v1", "OPENAI_API_KEY"),
    "groq": ("https://api.groq.com/openai/v1", "GROQ_API_KEY"),
    "anthropic": ("https://api.anthropic.com/v1", "ANTHROPIC_API_KEY"),
}
CASES = ["complete", "missing_details", "price_question", "advice_question", "urgent", "terse",
         "existing_customer", "spam", "not_sales"]
INTENT = {"complete": "new_enquiry", "missing_details": "new_enquiry", "price_question": "pricing_question",
          "advice_question": "advice_question", "urgent": "new_enquiry", "terse": "pricing_question",
          "existing_customer": "existing_customer", "spam": "spam", "not_sales": "other"}
ACTION = {"new_enquiry": "reply_auto", "pricing_question": "reply_after_approval", "advice_question": "reply_after_approval",
          "existing_customer": "alert_support", "spam": "log_only", "other": "log_only"}
SHARES = {"complete": 20, "missing_details": 22, "price_question": 14, "advice_question": 6, "urgent": 8, "terse": 6,
          "existing_customer": 8, "spam": 5, "not_sales": 3}


def ask(a, system, user):
    base, key_env = PROVIDERS[a.provider]
    base = a.base_url or base
    key = os.environ.get(key_env, "") if key_env else ""
    if key_env and not key:
        sys.exit(f"Set {key_env} (read it from ~/Desktop/Secrets, never paste it into a file).")
    if a.provider == "anthropic":
        url, body = base + "/messages", {"model": a.model, "max_tokens": 4000, "temperature": 0.7, "system": system,
                                         "messages": [{"role": "user", "content": user}]}
        headers = {"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"}
    else:
        url = base + "/chat/completions"
        body = {"model": a.model, "temperature": 0.7, "max_tokens": 4000,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
        if a.json_mode:
            body["response_format"] = {"type": "json_object"}
        headers = {"content-type": "application/json"}
        if key:
            headers["authorization"] = "Bearer " + key
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=a.timeout) as r:
            data = json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        sys.exit(f"model call failed: HTTP {e.code} {e.read().decode()[:300]}")
    text = data["content"][0]["text"] if a.provider == "anthropic" else data["choices"][0]["message"]["content"]
    text = re.sub(r"^```(?:json)?\s*|```\s*$", "", (text or "").strip())
    m = re.search(r"\{[\s\S]*\}", text)
    if not m:
        sys.exit("the model did not return JSON:\n" + text[:500])
    return json.loads(m.group(0))


def get_profile(a):
    p = ask(a, "You design realistic test data for small-business software. Reply with one JSON object only.",
            f"Industry: {a.industry}. City: {a.city}. Region: {a.region}.\n"
            "Return a profile JSON with keys:\n"
            ' "label": short industry label,\n "default_name": a plausible business name,\n'
            ' "hours": {"open": hour 0-23, "close": hour, "days": list of weekday numbers 0=Mon},\n'
            ' "owners": two role names who handle enquiries,\n'
            ' "services": 3 or 4 items {"name", "required": 2-4 detail keys in snake_case that the business needs before it can act, '
            '"asks": 2 short first sentences a customer would write}\n'
            ' "fields": for every detail key {"label": human label, "say": a sentence template with {v}, "values": 3 realistic values}\n'
            ' "price_asks": 2 ways to ask the price, "advice_asks": 2 questions asking for professional advice,\n'
            ' "urgent_asks": 1 or 2 urgent messages, "support_asks": 3 messages from an existing customer.')
    for k in ("label", "hours", "owners", "services", "fields", "price_asks", "advice_asks", "urgent_asks", "support_asks"):
        if k not in p:
            sys.exit(f"profile is missing {k}")
    for s in p["services"]:
        s["required"] = [f for f in s.get("required", []) if f in p["fields"]][:4] or list(p["fields"])[:2]
    p["default_name"] = a.business_name or p.get("default_name", "Demo Business")
    return p


def spread(count):
    total = sum(SHARES.values())
    plan = {k: max(1, round(count * v / total)) for k, v in SHARES.items()}
    while sum(plan.values()) > count:
        plan[max(plan, key=plan.get)] -= 1
    while sum(plan.values()) < count:
        plan["missing_details"] += 1
    return plan


def get_messages(a, profile, plan):
    rows = []
    svc = [{"name": s["name"], "needs": s["required"]} for s in profile["services"]]
    for case, n in plan.items():
        if n <= 0:
            continue
        out = ask(a, "You write realistic customer messages for testing. Vary length, tone and small typos. Reply with JSON only.",
                  f"Business: {profile['default_name']}, a {profile['label']} in {a.city}.\nServices and details each needs: {json.dumps(svc)}\n"
                  f"Detail meanings: {json.dumps({k: v['label'] for k, v in profile['fields'].items()})}\n"
                  f"Write {n} messages of kind '{case}'. Kinds: complete = asks for one service and gives every needed detail; "
                  "missing_details = asks for one service but leaves out at least one needed detail; price_question = asks the price; "
                  "advice_question = asks for professional advice; urgent = must be helped today or within days; terse = 1-4 words asking price; "
                  "existing_customer = an existing customer asking about their booking, order or invoice; spam = marketing or scam; "
                  "not_sales = job application, vendor pitch or sponsorship request.\n"
                  'Return {"messages": [{"name", "message", "service": exact service name or "", "missing_fields": list of detail keys left out}]}')
        for m in out.get("messages", [])[:n]:
            m["case"] = case
            rows.append(m)
    return rows


def main():
    ap = argparse.ArgumentParser(description="AI-made demo datasets for any industry")
    ap.add_argument("--industry", required=True)
    ap.add_argument("--business-name")
    ap.add_argument("--city", default="Pune")
    ap.add_argument("--region", default="india", choices=["india", "us", "uk", "uae"])
    ap.add_argument("--count", type=int, default=40)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--provider", default="ollama", choices=sorted(PROVIDERS))
    ap.add_argument("--model", default="qwen2.5:7b-instruct")
    ap.add_argument("--base-url")
    ap.add_argument("--json-mode", action="store_true", help="send response_format=json_object (OpenAI-compatible only)")
    ap.add_argument("--timeout", type=int, default=180)
    ap.add_argument("--reply-inbox", help="your demo inbox; senders become inbox+name@domain")
    ap.add_argument("--profile-only", action="store_true")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rnd = random.Random(a.seed)

    profile = get_profile(a)
    if a.profile_only:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        json.dump(profile, open(a.out, "w"), indent=2, ensure_ascii=False)
        print("profile written to", a.out, "- use it with: generate_demo_dataset.py generate --profile-file", a.out)
        return

    rows = get_messages(a, profile, spread(a.count))
    names = {s["name"]: s["required"] for s in profile["services"]}
    start = datetime(2026, 12, 1, 9)
    enquiries, expected, seed_leads = [], [], []
    for i, m in enumerate(rows):
        slug = re.sub(r"[^a-z]", "", (m.get("name") or "guest").lower())[:12] or "guest"
        tag = f"{slug}{rnd.randint(10, 99)}"
        email = (a.reply_inbox.split("@")[0] + "+" + tag + "@" + a.reply_inbox.split("@")[1]) if a.reply_inbox else f"{tag}@example.com"
        eid = f"E-{i + 1:04d}"
        intent = INTENT[m["case"]]
        service = m.get("service", "") if m.get("service", "") in names else ""
        missing = [f for f in m.get("missing_fields", []) if f in names.get(service, [])]
        if m["case"] == "complete":
            missing = []
        if m["case"] == "terse" or (intent in ("new_enquiry", "pricing_question", "advice_question") and not service and m["case"] != "urgent"):
            missing = ["service"]
        if m["case"] == "existing_customer":
            seed_leads.append({"lead_id": f"L-SEED-{len(seed_leads) + 1:03d}", "name": m.get("name", ""), "email": email, "phone": "",
                               "status": "customer", "service_interest": "", "created_at": "2026-09-01T10:00:00"})
        ts = start + timedelta(hours=rnd.randint(0, 24 * 7))
        enquiries.append({"enquiry_id": eid, "received_at": ts.strftime("%Y-%m-%dT%H:%M:%S"),
                          "channel": rnd.choice(["form", "email"]), "name": m.get("name", ""), "email": email, "phone": "",
                          "subject": "", "service_selected": "", "message": m.get("message", "")})
        expected.append({"enquiry_id": eid, "case": m["case"], "intent": intent,
                         "urgency": "high" if m["case"] == "urgent" else "normal", "service": "" if m["case"] == "urgent" else service,
                         "missing_fields": [] if m["case"] == "urgent" else missing,
                         "after_hours": not (profile["hours"]["open"] <= ts.hour < profile["hours"]["close"]),
                         "is_existing_customer": m["case"] == "existing_customer", "duplicate_of": "",
                         "needs_approval": ACTION[intent] == "reply_after_approval", "action": ACTION[intent]})
    os.makedirs(a.out, exist_ok=True)
    settings = {"generator": "ai_generate_dataset.py", "model": a.model, "provider": a.provider, "business_name": profile["default_name"],
                "industry": profile["label"], "city": a.city, "region": a.region, "working_hours": profile["hours"], "owners": profile["owners"],
                "services": [{"name": s["name"], "required_fields": s["required"]} for s in profile["services"]],
                "field_labels": {k: v["label"] for k, v in profile["fields"].items()},
                "rules": {"price_questions_need_approval": True, "advice_questions_need_approval": True, "dry_run": True}}
    for name, obj in (("settings.json", settings), ("enquiries.json", enquiries), ("expected.json", expected), ("profile.json", profile)):
        json.dump(obj, open(os.path.join(a.out, name), "w"), indent=2, ensure_ascii=False)
    for name, data, lists in (("enquiries.csv", enquiries, ()), ("expected.csv", expected, ("missing_fields",)), ("seed_leads.csv", seed_leads, ())):
        if data:
            with open(os.path.join(a.out, name), "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=list(data[0]))
                w.writeheader()
                for r in data:
                    r = dict(r)
                    for k in lists:
                        r[k] = "|".join(r[k])
                    w.writerow(r)
    print(f"{len(enquiries)} enquiries for {profile['default_name']} ({profile['label']}) written to {a.out}")
    print("Read a few rows before a demo: the model writes the text, and the expected answers come from the kind it was asked for.")


if __name__ == "__main__":
    main()
