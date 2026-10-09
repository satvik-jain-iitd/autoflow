"""Builds + deploys MIRAYA-AURORA-R2-Drafter workflow.

R2 = Drafter: every 30min query scout_leads for hot undrafted leads (fit_score >= 7),
generate a personalised outreach draft via LLM, send to founders Telegram for review.
Human-in-loop: Sanika approves/skips — NO auto-send ever.

Run:
    python3 autoflow_core/scripts/sprint_aurora_r2_drafter.py
    python3 autoflow_core/scripts/sprint_aurora_r2_drafter.py --activate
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

GROUP_TG_ID       = os.getenv("AURORA_GROUP_TG_ID", "-1003399716516")
LLM_POOL_WEBHOOK  = f"{N8N_BASE}/webhook/miraya-sub-llm-call-pool"

CRED = {
    "telegram": {"id": "T8XHKGUOBWGEgp01", "name": "telegram-sma-v2"},
    "mongodb":  {"id": "ZId1p3cgYHjx3EM3", "name": "MongoDB account"},
}

DRAFTER_SYSTEM_PROMPT = (
    "You are an outreach assistant for Miraya Media House, India's influencer marketing agency.\n\n"
    "Given a lead (company, category, signal, reason), write a SHORT personalised cold outreach DM (3-4 sentences).\n\n"
    "Rules:\n"
    "- Open by referencing the specific signal (funding, launch, expansion)\n"
    "- Position Miraya as the go-to influencer partner for the Indian market\n"
    "- One concrete value prop (e.g. 'we run performance influencer campaigns across beauty/D2C with measurable ROAS')\n"
    "- Soft CTA: 15-min call to explore fit\n"
    "- Tone: warm, founder-to-founder, not salesy\n"
    "- Do NOT use placeholders like [Name] or [Company] — use the actual company name\n\n"
    "Return strict JSON only:\n"
    '{"draft_text": "the full outreach message", "subject": "email subject line if email, else empty string"}'
)


def _id():
    return uuid.uuid4().hex[:10]


def _schedule_30min(name, x, y):
    return {
        "parameters": {
            "rule": {"interval": [{"field": "minutes", "minutesInterval": 30}]},
        },
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.scheduleTrigger", "typeVersion": 1.2,
        "position": [x, y],
    }


def _mongo_find(name, collection, query_expr, limit, x, y, sort_expr=None):
    options = {}
    if sort_expr:
        options["sort"] = sort_expr
    return {
        "parameters": {
            "operation": "find",
            "collection": collection,
            "query": query_expr,
            "limit": limit,
            "options": options,
        },
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.mongoDb", "typeVersion": 1,
        "position": [x, y],
        "credentials": {"mongoDb": CRED["mongodb"]},
        "continueOnFail": True,
        "alwaysOutputData": True,
    }


def _mongo_update(name, collection, update_key, x, y):
    return {
        "parameters": {
            "operation": "update",
            "collection": collection,
            "updateKey": update_key,
            "options": {},
        },
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.mongoDb", "typeVersion": 1,
        "position": [x, y],
        "credentials": {"mongoDb": CRED["mongodb"]},
        "continueOnFail": True,
    }


def _split_batches(name, x, y):
    return {
        "parameters": {"batchSize": 1, "options": {}},
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.splitInBatches", "typeVersion": 3,
        "position": [x, y],
    }


def _code(name, js, x, y):
    return {
        "parameters": {"jsCode": js},
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.code", "typeVersion": 2,
        "position": [x, y],
    }


def _http_llm(name, x, y):
    llm_body = (
        '={{ JSON.stringify({'
        f' system_prompt: {json.dumps(DRAFTER_SYSTEM_PROMPT)},'
        ' user_input: {'
        '   company_name: $json.company_name,'
        '   category: $json.category,'
        '   signal: $json.signal,'
        '   reason: $json.reason,'
        '   source: $json.source'
        ' },'
        ' expected_keys: ["draft_text","subject"],'
        ' vendor_override: "cerebras",'
        ' model_override: "llama3.1-8b"'
        ' }) }}'
    )
    return {
        "parameters": {
            "method": "POST",
            "url": LLM_POOL_WEBHOOK,
            "sendHeaders": True,
            "headerParameters": {"parameters": [
                {"name": "Content-Type", "value": "application/json"}
            ]},
            "sendBody": True, "specifyBody": "json",
            "jsonBody": llm_body,
            "options": {"timeout": 25000},
        },
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.httpRequest", "typeVersion": 4.2,
        "position": [x, y],
        "continueOnFail": True,
    }


def _telegram_send(name, x, y):
    return {
        "parameters": {
            "chatId": GROUP_TG_ID,
            "text": "={{ $json.tg_review_message }}",
            "additionalFields": {
                "parse_mode": "Markdown",
                "reply_markup": "={{ $json.tg_keyboard }}",
            },
        },
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.telegram", "typeVersion": 1.2,
        "position": [x, y],
        "credentials": {"telegramApi": CRED["telegram"]},
        "continueOnFail": True,
    }


# ── JavaScript ─────────────────────────────────────────────────────────────────

MERGE_DRAFT_JS = r"""
const lead = $('Split_Leads').item.json;
const llmRaw = $json;

let parsed = {};
try {
  const txt = typeof llmRaw.response === 'string' ? llmRaw.response : JSON.stringify(llmRaw);
  const match = txt.match(/\{[\s\S]*\}/);
  if (match) parsed = JSON.parse(match[0]);
} catch(e) {}

const draftText = parsed.draft_text || '(LLM draft generation failed — please write manually)';
const subject   = parsed.subject || '';
const stars = '⭐'.repeat(Math.min(Math.round((lead.fit_score || 0) / 2), 5));

const reviewMsg =
  `✍️ *Outreach Draft — ${lead.company_name || '?'}*\n` +
  `Category: ${lead.category || '?'} | Score: ${lead.fit_score}/10 ${stars}\n` +
  `Signal: ${lead.signal || '?'} | Source: ${lead.source || '?'}\n\n` +
  `*Draft:*\n${draftText}\n\n` +
  (subject ? `*Subject:* ${subject}\n\n` : '') +
  `📰 ${lead.url}`;

const keyboard = JSON.stringify({
  inline_keyboard: [[
    { text: '✅ Approve', callback_data: `approve_draft:${lead.url}` },
    { text: '❌ Skip',    callback_data: `skip_draft:${lead.url}` },
  ]]
});

return [{ json: {
  url: lead.url,
  drafted: true,
  draft_text: draftText,
  draft_subject: subject,
  tg_review_message: reviewMsg,
  tg_keyboard: keyboard,
}}];
"""

FILTER_REAL_LEADS_JS = r"""
// Filter out the dummy empty item that alwaysOutputData emits when 0 results
const items = $input.all().filter(i => i.json && i.json.url && i.json.url !== '__empty__' && i.json.fit_score >= 7);
if (!items.length) return [];
return items;
"""


def build_drafter():
    nodes = []
    conns = {}

    def link(src, dst, si=0):
        conns.setdefault(src, {"main": []})
        while len(conns[src]["main"]) <= si:
            conns[src]["main"].append([])
        conns[src]["main"][si].append({"node": dst, "type": "main", "index": 0})

    # 1. Schedule every 30 min
    nodes.append(_schedule_30min("Trigger_Schedule", 0, 300))

    # 2. Query undrafted hot leads from MongoDB
    query = '={{ JSON.stringify({"fit_score": {"$gte": 7}, "status": "new", "drafted": {"$ne": true}}) }}'
    nodes.append(_mongo_find(
        "Query_UndraftedLeads", "scout_leads", query, 5, 250, 300,
        sort_expr='{"fit_score": -1}',
    ))
    link("Trigger_Schedule", "Query_UndraftedLeads")

    # 3. Filter out empty placeholder items
    filter_node = _code("Filter_RealLeads", FILTER_REAL_LEADS_JS, 500, 300)
    filter_node["parameters"]["mode"] = "runOnceForAllItems"
    nodes.append(filter_node)
    link("Query_UndraftedLeads", "Filter_RealLeads")

    # 4. Split one lead at a time
    nodes.append(_split_batches("Split_Leads", 750, 300))
    link("Filter_RealLeads", "Split_Leads")

    # 5. LLM generate draft
    nodes.append(_http_llm("LLM_GenerateDraft", 1000, 300))
    link("Split_Leads", "LLM_GenerateDraft")

    # 6. Merge LLM result + build review message
    nodes.append(_code("Merge_DraftResult", MERGE_DRAFT_JS, 1250, 300))
    link("LLM_GenerateDraft", "Merge_DraftResult")

    # 7. Mark drafted in MongoDB (update before sending — avoids duplicates on retry)
    nodes.append(_mongo_update("Mark_Drafted", "scout_leads", "url", 1500, 300))
    link("Merge_DraftResult", "Mark_Drafted")

    # 8. Send to founders group for review
    nodes.append(_telegram_send("Send_DraftReview", 1750, 300))
    link("Mark_Drafted", "Send_DraftReview")

    # 9. Loop back for next lead
    link("Send_DraftReview", "Split_Leads")

    return {
        "name": "MIRAYA-AURORA-R2-Drafter",
        "nodes": nodes,
        "connections": conns,
        "settings": {"executionOrder": "v1"},
    }


def deploy(workflow, activate=False):
    findings = lint_workflow(workflow)
    if any(f[0] == ERR for f in findings):
        print(f"❌ LINT — {workflow['name']}")
        print(format_findings(findings))
        return None
    print(format_findings(findings))
    r = requests.post(f"{N8N_BASE}/api/v1/workflows", headers=HEADERS, json=workflow)
    if r.status_code != 200:
        print(f"❌ DEPLOY — {r.status_code} {r.text[:300]}")
        return None
    wid = r.json().get("id")
    print(f"✅ {wid}  {workflow['name']}")

    tags_resp = requests.get(f"{N8N_BASE}/api/v1/tags?limit=100", headers=HEADERS).json()
    tag_map = {t["name"]: t["id"] for t in tags_resp.get("data", [])}
    payload = [{"id": tag_map[n]} for n in ["MIRAYA", "MIRAYA-AURORA", "R2"] if n in tag_map]
    requests.put(f"{N8N_BASE}/api/v1/workflows/{wid}/tags", headers=HEADERS, json=payload)

    if activate:
        a = requests.post(f"{N8N_BASE}/api/v1/workflows/{wid}/activate", headers=HEADERS).json()
        print(f"  activate active={a.get('active')}")

    return wid


def main():
    activate = "--activate" in sys.argv
    wf = build_drafter()
    wid = deploy(wf, activate=activate)
    if not wid:
        sys.exit(1)
    print(f"\nDrafter R2 workflow ID: {wid}")


if __name__ == "__main__":
    main()
