"""End-to-end test harness — walks every MIRAYA webhook with mock data,
inspects n8n execution data to verify each node ran correctly.

Avoids real-world side-effects: Gmail and Telegram sends are tested only with
placeholder targets (workflows must accept body-injected chat_id / to_email,
so a real send is gated by missing real recipient).

Output: per-TUC pass/fail with node-level error details.
"""
import json
import os
import time
import requests
from dotenv import load_dotenv

load_dotenv(os.path.expanduser("~/Desktop/Secrets/autoflow/.env"))
N8N_API_KEY = os.getenv("N8N_API_KEY")
B = "https://n8n.linkright.in"
H = {"X-N8N-API-KEY": N8N_API_KEY}
WH = lambda p: f"{B}/webhook/{p}"

WORKFLOW_IDS = {
    # path -> workflow_id  (for execution inspection)
    "miraya-sub-ai-classify":        "2Fr743BnSmCfvKlm",
    "miraya-sub-llm-call-pool":      "vNwoFT1HqXHKKyHL",
    "miraya-sub-mongo-raw-insert":   "T7wTP3FMD7evEtQc",
    "miraya-sub-sheet-upsert":       "sdBfMv9w41zeonXs",
    "miraya-sub-telegram-approval":  "GkAvz3eg5KF4ERS4",
    "miraya-tuc-1-1b-lead-scoring":  "bYtadtyR7vSKbOJL",
    "miraya-tuc-1-1d-sheet-sync":    "sONVfyz4mm2UUQpo",
    "miraya-tuc-1-2a-linkedin-csv":  "oYR5MbvxW0ecaUXY",
    "miraya-tuc-1-2b-draft-gen":     "BJFlFg3r5GwvJZbe",
    "miraya-tuc-1-2c-send-approval": "2LpETu8YIei4ytrm",
    "miraya-tuc-1-2d-gmail-send":    "XpbSrN8OvIh9a0DO",
    "miraya-tuc-1-3b-intent-classify":"pN0Qg1BidavXOvGu",
    "miraya-tuc-1-3c-hot-reply-alert":"5sOgVzVSb9NXriwa",
    "miraya-tuc-2-1a-creator-paste":  "ou5qhTkwe2Q37UKx",
    "miraya-tuc-2-2a-creator-embeddings":"fAmpBTRFslJHQl3A",
    "miraya-tuc-2-2b-brand-match":   "gbVBNLqzXpAoxjYK",
    "miraya-tuc-3-1a-content-approval":"HzsZxV6TyefZbbtz",
    "miraya-tuc-3-1b-content-decision":"Sho97UE7oUNYGTCk",
}

# Mock test cases. Skip Gmail-send (1.2d) — would emit real email.
TESTS = [
    {
        "name": "sub-mongo-raw-insert",
        "path": "miraya-sub-mongo-raw-insert",
        "body": {"collection": "e2e_test", "source": "e2e_harness",
                 "doc": {"external_id": "e2e-001", "title": "Mock test doc"}},
        "expect_http_ok": True,
        "skip_reason": None,
    },
    {
        "name": "sub-ai-classify (pool)",
        "path": "miraya-sub-ai-classify",
        "body": {
            "system_prompt": "Return JSON: relevant (bool), reason (string).",
            "user_input": {"title": "AI startup hiring marketing leader"},
            "expected_keys": ["relevant", "reason"],
        },
        "expect_http_ok": True,
    },
    {
        "name": "TUC 1.1b lead scoring",
        "path": "miraya-tuc-1-1b-lead-scoring",
        "body": {"external_id": "e2e-lead-001",
                 "title": "Mamaearth Series D $50M funding for influencer push",
                 "description": "D2C brand expanding influencer marketing spend in India"},
        "expect_http_ok": True,
    },
    {
        "name": "TUC 1.2b draft gen",
        "path": "miraya-tuc-1-2b-draft-gen",
        "body": {"external_id": "e2e-lead-001",
                 "name": "Mock Founder",
                 "headline": "Founder at Mock Tech",
                 "company": "MockTech Inc",
                 "posts": ["Excited about scaling D2C marketing"]},
        "expect_http_ok": True,
    },
    {
        "name": "TUC 1.3b intent classify",
        "path": "miraya-tuc-1-3b-intent-classify",
        "body": {"from_email": "founder@mocktech.io",
                 "subject": "Re: collab",
                 "text": "Yes, I'm interested. Can we hop on a 15 min call this week?"},
        "expect_http_ok": True,
    },
    {
        "name": "TUC 2.2a creator embeddings",
        "path": "miraya-tuc-2-2a-creator-embeddings",
        "body": {"creator": {"creator_id": "c-e2e-001",
                              "name": "Mock Creator",
                              "handle": "@mockcreator",
                              "niche": "fitness",
                              "notes": "Bangalore-based fitness coach, 250k IG"}},
        "expect_http_ok": True,
    },
    {
        "name": "TUC 2.2b brand→creator match",
        "path": "miraya-tuc-2-2b-brand-match",
        "body": {"brief": "looking for fitness creators in Bangalore", "niche": "fitness",
                 "sheet_id": "PLACEHOLDER_E2E", "sheet_tab": "Creators"},
        "expect_http_ok": True,
        "expect_node_error_ok": ["Read sheet"],  # placeholder sheet ID; node fail expected
    },
    {
        "name": "TUC 1.2c send approval (Telegram)",
        "path": "miraya-tuc-1-2c-send-approval",
        "body": {"subject": "[E2E test]", "body": "mock draft body", "external_id": "e2e-lead-001"},
        "expect_http_ok": True,
        "expect_node_error_ok": ["Send Card"],  # placeholder chat_id; Telegram will reject
    },
    {
        "name": "TUC 1.3c hot reply alert",
        "path": "miraya-tuc-1-3c-hot-reply-alert",
        "body": {"chat_id": "0", "from_email": "x@y.com", "subject": "s", "text": "t", "intent": "POSITIVE"},
        "expect_http_ok": True,
        "expect_node_error_ok": ["Send Alert"],  # invalid chat_id → 400 from TG
    },
    # Skipped: 1.2d Gmail-send (real email side-effect)
]


def fetch_latest_exec(workflow_id, n=1, retries=4):
    for _ in range(retries):
        r = requests.get(f"{B}/api/v1/executions",
                         headers=H,
                         params={"workflowId": workflow_id, "limit": n, "includeData": "true"},
                         timeout=20)
        if r.status_code == 200:
            data = r.json().get("data", [])
            if data:
                return data[0]
        time.sleep(1.5)
    return None


def walk_nodes(ex):
    """Return [{node, ok, error?}]."""
    rd = (ex.get("data") or {}).get("resultData") or {}
    runs = rd.get("runData") or {}
    out = []
    for node, items in runs.items():
        for run in items[:1]:
            if isinstance(run, dict) and run.get("error"):
                msg = (run["error"].get("message") or "")[:160]
                out.append({"node": node, "ok": False, "error": msg})
            else:
                out.append({"node": node, "ok": True})
    return out


def run_test(t):
    name = t["name"]
    path = t["path"]
    wid = WORKFLOW_IDS[path]
    print(f"\n=== {name} ===")
    try:
        r = requests.post(WH(path), json=t["body"], timeout=60)
        status = r.status_code
        body_preview = (r.text or "")[:200].replace("\n", " ")
        print(f"  HTTP {status}  body: {body_preview}")
    except Exception as e:
        print(f"  ❌ POST failed: {e}")
        return {"name": name, "pass": False, "reason": f"POST {e}"}

    # Allow execution to land
    time.sleep(2)
    ex = fetch_latest_exec(wid)
    if not ex:
        return {"name": name, "pass": False, "reason": "no execution found"}

    nodes = walk_nodes(ex)
    ok_nodes = [n["node"] for n in nodes if n["ok"]]
    err_nodes = [n for n in nodes if not n["ok"]]
    allowed_errs = set(t.get("expect_node_error_ok", []))

    blocking_errs = [n for n in err_nodes if n["node"] not in allowed_errs]
    expected_errs = [n for n in err_nodes if n["node"] in allowed_errs]

    print(f"  ✓ {len(ok_nodes)} ok nodes")
    if expected_errs:
        print(f"  ⚠ {len(expected_errs)} expected errors (placeholder data):")
        for n in expected_errs:
            print(f"      {n['node']}: {n['error']}")
    if blocking_errs:
        print(f"  🔴 {len(blocking_errs)} BLOCKING errors:")
        for n in blocking_errs:
            print(f"      {n['node']}: {n['error']}")

    passed = (status == 200 and not blocking_errs)
    return {
        "name": name,
        "pass": passed,
        "http_status": status,
        "ok_nodes": ok_nodes,
        "blocking_errors": blocking_errs,
        "expected_errors": expected_errs,
    }


def main():
    results = []
    for t in TESTS:
        if t.get("skip_reason"):
            print(f"\n=== SKIPPED {t['name']}: {t['skip_reason']} ===")
            continue
        results.append(run_test(t))
        time.sleep(1)

    print("\n\n════════ E2E REPORT ════════")
    passed = sum(1 for r in results if r["pass"])
    total = len(results)
    print(f"Passed: {passed} / {total}")
    print()
    for r in results:
        sym = "✅" if r["pass"] else "❌"
        extras = ""
        if r.get("blocking_errors"):
            extras = f"  blocking={len(r['blocking_errors'])}"
        if r.get("expected_errors"):
            extras += f"  expected={len(r['expected_errors'])}"
        print(f"  {sym} {r['name']:40s} HTTP {r.get('http_status'):>3}  ok={len(r.get('ok_nodes', []))}{extras}")

    with open("/tmp/e2e_results.json", "w") as f:
        json.dump(results, f, indent=2, default=str)
    print("\nDetails saved → /tmp/e2e_results.json")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
