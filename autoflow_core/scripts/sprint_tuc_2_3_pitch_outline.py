"""Builds + deploys MIRAYA-PBO2-TUC2.3-PitchOutline workflow.

TUC-2.3: Receive brand brief → call TUC-2.2b semantic match → LLM generates
markdown pitch outline → send to founders Telegram + store to MongoDB.

Input (POST to webhook):
    { "brand_name": "...", "brief": "...", "budget_inr": 50000, "campaign_type": "..." }

Output:
    - Telegram message with formatted markdown pitch outline
    - MongoDB doc in pitch_outlines collection

Run:
    python3 autoflow_core/scripts/sprint_tuc_2_3_pitch_outline.py
    python3 autoflow_core/scripts/sprint_tuc_2_3_pitch_outline.py --activate
"""

import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "engine"))

import json, os, uuid
import requests
from dotenv import load_dotenv
from workflow_linter import lint_workflow, format_findings, ERR

load_dotenv(os.path.expanduser("~/Desktop/Secrets/autoflow/.env"))
N8N_API_KEY = os.getenv("N8N_API_KEY")
N8N_BASE    = "https://n8n.linkright.in"
HEADERS     = {"X-N8N-API-KEY": N8N_API_KEY, "Content-Type": "application/json"}

GROUP_TG_ID          = os.getenv("AURORA_GROUP_TG_ID", "-1003399716516")
LLM_POOL_WEBHOOK     = f"{N8N_BASE}/webhook/miraya-sub-llm-call-pool"
MONGO_INSERT_WEBHOOK = f"{N8N_BASE}/webhook/miraya-sub-mongo-raw-insert"
BRAND_MATCH_WEBHOOK  = f"{N8N_BASE}/webhook/miraya-tuc-2-2b-brand-match"

CRED = {
    "telegram": {"id": "T8XHKGUOBWGEgp01", "name": "telegram-sma-v2"},
}

PITCH_SYSTEM_PROMPT = (
    "You are a pitch writer for Miraya Media House, India's influencer marketing agency.\n\n"
    "Given a brand brief and a list of matched creators, write a concise markdown pitch outline.\n\n"
    "Structure:\n"
    "1. **Campaign Overview** — brand, goal, budget (2-3 lines)\n"
    "2. **Why Miraya** — 1-2 lines on our value prop for this specific brief\n"
    "3. **Recommended Creators** — for each creator: name, niche, follower range, why they fit (1 line each)\n"
    "4. **Suggested Campaign Format** — content type (Reels/Stories/YouTube), posting cadence, key message angle\n"
    "5. **Expected Outcomes** — estimated reach, engagement range, 1-2 KPIs\n"
    "6. **Next Steps** — 2-line CTA (30-min call to finalize)\n\n"
    "Rules:\n"
    "- Keep it under 400 words total\n"
    "- Use actual creator names from the input — never use placeholders\n"
    "- Tone: confident, data-backed, founder-to-founder\n"
    "- Return strict JSON only:\n"
    '{"pitch_markdown": "the full markdown outline", "headline": "one-line pitch headline"}'
)


def _id():
    return uuid.uuid4().hex[:10]


def _webhook(name, path, x, y):
    return {
        "parameters": {
            "path": path,
            "responseMode": "responseNode",
            "options": {},
        },
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.webhook", "typeVersion": 2,
        "webhookId": str(uuid.uuid4()),
        "position": [x, y],
    }


def _code(name, js, x, y, mode="runOnceForEachItem"):
    node = {
        "parameters": {"jsCode": js},
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.code", "typeVersion": 2,
        "position": [x, y],
    }
    if mode == "runOnceForAllItems":
        node["parameters"]["mode"] = mode
    return node


def _http_call(name, url, body_expr, x, y, continue_on_fail=False, timeout_ms=10000):
    node = {
        "parameters": {
            "method": "POST",
            "url": url,
            "sendHeaders": True,
            "headerParameters": {"parameters": [
                {"name": "Content-Type", "value": "application/json"}
            ]},
            "sendBody": True, "specifyBody": "json",
            "jsonBody": body_expr,
            "options": {"timeout": timeout_ms},
        },
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.httpRequest", "typeVersion": 4.2,
        "position": [x, y],
    }
    if continue_on_fail:
        node["continueOnFail"] = True
    return node


def _telegram_send(name, x, y):
    return {
        "parameters": {
            "chatId": GROUP_TG_ID,
            "text": "={{ $json.tg_message }}",
            "additionalFields": {"parse_mode": "Markdown"},
        },
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.telegram", "typeVersion": 1.2,
        "position": [x, y],
        "credentials": {"telegramApi": CRED["telegram"]},
        "continueOnFail": True,
    }


def _respond_webhook(name, x, y):
    return {
        "parameters": {
            "respondWith": "json",
            "responseBody": "={{ JSON.stringify({ ok: true, pitch_id: $json.pitch_id, headline: $json.headline }) }}",
            "options": {},
        },
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.respondToWebhook", "typeVersion": 1.1,
        "position": [x, y],
    }


# ── JavaScript ──────────────────────────────────────────────────────────────

VALIDATE_INPUT_JS = r"""
const body = $json.body || $json;
const brand_name   = body.brand_name   || '';
const brief        = body.brief        || '';
const budget_inr   = body.budget_inr   || 0;
const campaign_type = body.campaign_type || 'influencer campaign';

if (!brand_name || !brief) {
  throw new Error('Missing required fields: brand_name, brief');
}

return [{ json: {
  brand_name,
  brief,
  budget_inr: Number(budget_inr),
  campaign_type,
  pitch_id: 'pitch_' + Date.now(),
  created_at: new Date().toISOString(),
}}];
"""

BUILD_MATCH_BODY_JS = r"""
return [{ json: { brief: $json.brief } }];
"""

BUILD_LLM_BODY_JS = r"""
const input   = $('Validate_Input').first().json;
const matches = $json;

// matches from TUC-2.2b: array of { creator_id, name, handle, niche, similarity, ... }
const creators = Array.isArray(matches.matches)
  ? matches.matches
  : (Array.isArray(matches) ? matches : []);

return [{ json: {
  system_prompt: """ + json.dumps(PITCH_SYSTEM_PROMPT) + r""",
  user_input: {
    brand_name:    input.brand_name,
    brief:         input.brief,
    budget_inr:    input.budget_inr,
    campaign_type: input.campaign_type,
    matched_creators: creators.slice(0, 5).map(c => ({
      name:       c.name || c.creator_id,
      handle:     c.handle || '',
      niche:      c.niche || '',
      followers:  c.followers_k ? `${c.followers_k}k` : 'unknown',
      similarity: Math.round((c.similarity || 0) * 100) + '%',
    })),
  },
  expected_keys: ['pitch_markdown', 'headline'],
  vendor_override: 'cerebras',
  model_override: 'llama3.1-8b',
}}];
"""

PARSE_PITCH_JS = r"""
const input  = $('Validate_Input').first().json;
const llmRaw = $json;

let parsed = {};
try {
  const txt = typeof llmRaw.response === 'string' ? llmRaw.response : JSON.stringify(llmRaw);
  const match = txt.match(/\{[\s\S]*\}/);
  if (match) parsed = JSON.parse(match[0]);
} catch(e) {}

const pitchMd  = parsed.pitch_markdown || '_(LLM generation failed — please write manually)_';
const headline = parsed.headline || `Miraya x ${input.brand_name} — Influencer Campaign Proposal`;

const tgMsg =
  `📋 *Pitch Outline — ${input.brand_name}*\n` +
  `Budget: ₹${(input.budget_inr || 0).toLocaleString('en-IN')} | Type: ${input.campaign_type}\n\n` +
  pitchMd.slice(0, 3800);   // Telegram 4096 char limit

return [{ json: {
  ...input,
  pitch_markdown: pitchMd,
  headline,
  tg_message: tgMsg,
}}];
"""


def build_pitch_outline():
    nodes = []
    conns = {}

    def link(src, dst, src_output=0):
        conns.setdefault(src, {"main": []})
        while len(conns[src]["main"]) <= src_output:
            conns[src]["main"].append([])
        conns[src]["main"][src_output].append({"node": dst, "type": "main", "index": 0})

    # 1. Webhook — receives brand brief
    nodes.append(_webhook("Hook_BrandBrief", "miraya-tuc-2-3-pitch-outline", 0, 300))

    # 2. Validate + normalize input
    nodes.append(_code("Validate_Input", VALIDATE_INPUT_JS, 250, 300))
    link("Hook_BrandBrief", "Validate_Input")

    # 3. Call TUC-2.2b — get top 5 creator matches
    nodes.append(_code("Build_MatchBody", BUILD_MATCH_BODY_JS, 500, 300))
    link("Validate_Input", "Build_MatchBody")

    match_body = "={{ JSON.stringify($json) }}"
    nodes.append(_http_call("Call_CreatorMatch", BRAND_MATCH_WEBHOOK, match_body,
                            750, 300, continue_on_fail=True, timeout_ms=5000))
    link("Build_MatchBody", "Call_CreatorMatch")

    # 4. Build LLM body (merges brand input + creator matches)
    nodes.append(_code("Build_LLMBody", BUILD_LLM_BODY_JS, 1000, 300))
    link("Call_CreatorMatch", "Build_LLMBody")

    # 5. Call LLM pool — generate pitch markdown
    llm_body = "={{ JSON.stringify($json) }}"
    nodes.append(_http_call("LLM_GeneratePitch", LLM_POOL_WEBHOOK, llm_body,
                            1250, 300, continue_on_fail=True, timeout_ms=25000))
    link("Build_LLMBody", "LLM_GeneratePitch")

    # 6. Parse LLM response + build Telegram message
    nodes.append(_code("Parse_Pitch", PARSE_PITCH_JS, 1500, 300))
    link("LLM_GeneratePitch", "Parse_Pitch")

    # 7. Send to founders Telegram (parallel with store)
    nodes.append(_telegram_send("Send_PitchTelegram", 1750, 200))
    link("Parse_Pitch", "Send_PitchTelegram")

    # 8. Store to MongoDB pitch_outlines
    mongo_body = (
        '={{ JSON.stringify({'
        ' collection: "pitch_outlines",'
        ' source: "MIRAYA-PBO2-TUC2.3-PitchOutline",'
        ' doc: {'
        '   pitch_id: $json.pitch_id,'
        '   brand_name: $json.brand_name,'
        '   brief: $json.brief,'
        '   budget_inr: $json.budget_inr,'
        '   campaign_type: $json.campaign_type,'
        '   headline: $json.headline,'
        '   pitch_markdown: $json.pitch_markdown,'
        '   created_at: $json.created_at'
        ' }'
        ' }) }}'
    )
    nodes.append(_http_call("Store_PitchMongo", MONGO_INSERT_WEBHOOK, mongo_body,
                            1750, 400, continue_on_fail=True))
    link("Parse_Pitch", "Store_PitchMongo")

    # 9. Respond to caller
    nodes.append(_respond_webhook("Respond_OK", 2000, 300))
    link("Send_PitchTelegram", "Respond_OK")

    return {
        "name": "MIRAYA-PBO2-TUC2.3-PitchOutline",
        "nodes": nodes,
        "connections": conns,
        "settings": {"executionOrder": "v1"},
    }


def _lint(workflow):
    findings = lint_workflow(workflow)
    if any(f[0] == ERR for f in findings):
        print(f"❌ LINT — {workflow['name']}")
        print(format_findings(findings))
        return False
    print(format_findings(findings))
    return True


def _tag(wid):
    tags_resp = requests.get(f"{N8N_BASE}/api/v1/tags?limit=100", headers=HEADERS).json()
    tag_map = {t["name"]: t["id"] for t in tags_resp.get("data", [])}
    payload = [{"id": tag_map[n]} for n in ["MIRAYA", "PBO2"] if n in tag_map]
    requests.put(f"{N8N_BASE}/api/v1/workflows/{wid}/tags", headers=HEADERS, json=payload)


def deploy(workflow, activate=False):
    if not _lint(workflow):
        return None
    r = requests.post(f"{N8N_BASE}/api/v1/workflows", headers=HEADERS, json=workflow)
    if r.status_code != 200:
        print(f"❌ DEPLOY — {r.status_code} {r.text[:300]}")
        return None
    wid = r.json().get("id")
    print(f"✅ {wid}  {workflow['name']}")
    _tag(wid)
    if activate:
        a = requests.post(f"{N8N_BASE}/api/v1/workflows/{wid}/activate", headers=HEADERS).json()
        print(f"  activate active={a.get('active')}")
    return wid


def main():
    activate = "--activate" in sys.argv
    wf = build_pitch_outline()
    wid = deploy(wf, activate=activate)
    if not wid:
        sys.exit(1)
    print(f"\nPitchOutline TUC-2.3 workflow ID: {wid}")
    print(f"Webhook: POST {N8N_BASE}/webhook/miraya-tuc-2-3-pitch-outline")
    print(f'Payload: {{"brand_name":"...", "brief":"...", "budget_inr":50000, "campaign_type":"Reels"}}')


if __name__ == "__main__":
    main()
