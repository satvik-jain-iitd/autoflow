"""Builds + deploys PBO2 (creator matching, 3 TUCs) + PBO3 (campaign ops, 3 TUCs)
workflows for Miraya 12h sprint.

Vector search is stubbed for skeleton — a Code node returns top-5 mock matches
based on simple keyword scoring. Replace with Qdrant/Pinecone/Chroma node when
the credential is wired and the creators collection has real data.
"""

import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'engine'))

import json
import os
import uuid

import requests
from dotenv import load_dotenv

from workflow_linter import lint_workflow, format_findings, ERR

load_dotenv(os.path.expanduser("~/Desktop/Secrets/autoflow/.env"))
N8N_API_KEY = os.getenv("N8N_API_KEY")
N8N_BASE = "https://n8n.linkright.in"
HEADERS = {"X-N8N-API-KEY": N8N_API_KEY, "Content-Type": "application/json"}
SUB_BASE = f"{N8N_BASE}/webhook"

CREATOR_SHEET_ID = os.getenv("MIRAYA_CREATOR_ROSTER_SHEET_ID", "PLACEHOLDER_CREATOR_ROSTER_SHEET_ID")
CREATOR_TAB = os.getenv("MIRAYA_CREATOR_ROSTER_TAB", "Creators")
CAMPAIGN_SHEET_ID = os.getenv("MIRAYA_CAMPAIGN_SHEET_ID", "PLACEHOLDER_CAMPAIGN_SHEET_ID")
CAMPAIGN_TAB = os.getenv("MIRAYA_CAMPAIGN_TAB", "Campaigns")

CRED = {
    "telegram_main": {"id": "T8XHKGUOBWGEgp01", "name": "telegram-sma-v2"},
    "openrouter":    {"id": "OJ0f4gdLuw308Or6", "name": "satvikjainiitd-OpenRouter account"},
    "mongodb":       {"id": "ZId1p3cgYHjx3EM3", "name": "MongoDB account"},
    "gsheets":       {"id": "nooATe2brHQ30q1R", "name": "gsheets-klickbae"},
}


def _id(): return uuid.uuid4().hex[:10]


def _webhook(name, path, x=0, y=300):
    return {"parameters": {"httpMethod": "POST", "path": path,
                            "responseMode": "responseNode", "options": {}},
            "id": _id(), "name": name,
            "type": "n8n-nodes-base.webhook", "typeVersion": 2,
            "webhookId": str(uuid.uuid4()),
            "position": [x, y]}


def _schedule(name, hours=None, cron=None, x=0, y=300):
    if cron:
        rule = {"interval": [{"field": "cronExpression", "expression": cron}]}
    else:
        rule = {"interval": [{"field": "hours", "interval": hours or 168}]}
    return {"parameters": {"rule": rule},
            "id": _id(), "name": name,
            "type": "n8n-nodes-base.scheduleTrigger", "typeVersion": 1.1,
            "position": [x, y]}


def _http_call(name, url, body_expr, x, y):
    return {"parameters": {"method": "POST", "url": url,
                            "sendHeaders": True,
                            "headerParameters": {"parameters": [{"name": "Content-Type", "value": "application/json"}]},
                            "sendBody": True, "specifyBody": "json",
                            "jsonBody": body_expr,
                            "options": {"timeout": 30000}},
            "id": _id(), "name": name,
            "type": "n8n-nodes-base.httpRequest", "typeVersion": 4.2,
            "position": [x, y]}


def _code(name, js, x, y):
    return {"parameters": {"jsCode": js},
            "id": _id(), "name": name,
            "type": "n8n-nodes-base.code", "typeVersion": 2,
            "position": [x, y]}


def _respond(name, x, y, body="={{ $json }}"):
    return {"parameters": {"respondWith": "json", "responseBody": body, "options": {}},
            "id": _id(), "name": name,
            "type": "n8n-nodes-base.respondToWebhook", "typeVersion": 1.1,
            "position": [x, y]}


# ─── TUC 2.1a — WhatsApp manual log -> Creator Roster Sheet ─────────

def build_tuc_2_1a():
    return {
        "name": "MIRAYA-PBO2-TUC2.1a-CreatorRosterPaste",
        "nodes": [
            _webhook("Hook", "miraya-tuc-2-1a-creator-paste"),
            _code("Parse note", """
const body = $json.body || {};
const note = body.whatsapp_note || '';
const id = body.creator_id || ('c-' + Date.now());
return [{json: {
  creator_id: id,
  name: body.name || '',
  handle: body.handle || '',
  platform: body.platform || 'instagram',
  niche: body.niche || '',
  followers: parseInt(body.followers || '0', 10) || 0,
  avg_rate_inr: parseInt(body.avg_rate_inr || '0', 10) || 0,
  contact_whatsapp: body.contact_whatsapp || '',
  notes: note.slice(0, 2000),
  logged_at: new Date().toISOString()
}}];
""", x=250, y=300),
            _http_call("Sheet upsert", f"{SUB_BASE}/miraya-sub-sheet-upsert",
                       "={{ JSON.stringify({ sheet_id: "
                       + json.dumps(CREATOR_SHEET_ID)
                       + ", sheet_tab: "
                       + json.dumps(CREATOR_TAB)
                       + ", key_column: 'creator_id', row: $json }) }}",
                       x=500, y=300),
            _http_call("Store raw", f"{SUB_BASE}/miraya-sub-mongo-raw-insert",
                       "={{ JSON.stringify({ collection: 'creator_raw', source: 'whatsapp_paste', doc: $('Parse note').item.json }) }}",
                       x=750, y=300),
            _respond("Respond", 1000, 300, "={{ { ok: true, creator_id: $('Parse note').item.json.creator_id } }}"),
        ],
        "connections": {
            "Hook":         {"main": [[{"node": "Parse note", "type": "main", "index": 0}]]},
            "Parse note":   {"main": [[{"node": "Sheet upsert", "type": "main", "index": 0}]]},
            "Sheet upsert": {"main": [[{"node": "Store raw", "type": "main", "index": 0}]]},
            "Store raw":    {"main": [[{"node": "Respond", "type": "main", "index": 0}]]},
        },
        "settings": {"executionOrder": "v1"},
    }


# ─── TUC 2.2a — Creator embeddings (OpenRouter → MongoDB) ───────────

def _embed_node(name, text_expr, x, y):
    """HTTP node: POST text to Ollama nomic-embed-text (local VM, free, 768-dim)."""
    return {
        "parameters": {
            "method": "POST",
            "url": "http://127.0.0.1:11434/api/embeddings",
            "sendBody": True,
            "specifyBody": "json",
            "jsonBody": "={{ JSON.stringify({ model: 'nomic-embed-text', prompt: " + text_expr + " }) }}",
            "options": {"timeout": 60000},
        },
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.httpRequest", "typeVersion": 4.2,
        "position": [x, y],
    }


def _mongo_upsert(name, collection, query_expr, doc_expr, x, y):
    """MongoDB insert node — inserts all fields from current item."""
    return {
        "parameters": {
            "operation": "insert",
            "collection": collection,
            "fields": "={{ Object.keys($json).join(',') }}",
            "options": {},
        },
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.mongoDb", "typeVersion": 1,
        "position": [x, y],
        "credentials": {"mongoDb": CRED["mongodb"]},
    }


def _mongo_find(name, collection, query_expr, x, y, limit=500):
    """MongoDB find node."""
    return {
        "parameters": {
            "operation": "find",
            "collection": collection,
            "query": query_expr,
            "options": {"limit": limit},
        },
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.mongoDb", "typeVersion": 1,
        "position": [x, y],
        "credentials": {"mongoDb": CRED["mongodb"]},
    }


def build_tuc_2_2a():
    """Embed creator profile text via Ollama nomic-embed-text (local VM, free, 768-dim) and
    upsert the vector into MongoDB `creators` collection.

    Input payload:
        { "creator": { "creator_id": "c-xxx", "name": "...", "handle": "@...",
                        "niche": "travel", "notes": "...", "audience": "..." } }

    MongoDB write:
        autoflow.creators → { creator_id, name, handle, niche, ...,
                               embedding: [768 floats], embedding_model, embedded_at }
    """
    extract_js = """
const body = $json.body || $json;
const c = body.creator || body;
if (!c.creator_id) throw new Error('creator_id required');
const text = [c.name, c.handle, c.niche, c.notes, c.audience, c.location]
  .filter(Boolean).join(' | ');
return [{ json: { creator: c, embedding_text: text } }];
"""
    attach_js = """
const creator = $('Make embedding text').item.json.creator;
const resp = $json;
const embedding = resp.embedding;
if (!Array.isArray(embedding) || embedding.length === 0)
  throw new Error('Ollama returned no embedding: ' + JSON.stringify(resp));
return [{ json: {
  ...creator,
  embedding,
  embedding_model: 'nomic-embed-text',
  embedding_dims: embedding.length,
  embedded_at: new Date().toISOString()
}}];
"""
    return {
        "name": "MIRAYA-PBO2-TUC2.2a-CreatorEmbeddings",
        "nodes": [
            _webhook("Hook", "miraya-tuc-2-2a-creator-embeddings"),
            _code("Make embedding text", extract_js, x=250, y=300),
            _embed_node("Embed creator", "$json.embedding_text", x=500, y=300),
            _code("Attach embedding", attach_js, x=750, y=300),
            _mongo_upsert(
                "Upsert MongoDB",
                collection="creators",
                query_expr='={{ JSON.stringify({ creator_id: $json.creator_id }) }}',
                doc_expr="={{ JSON.stringify($json) }}",
                x=1000, y=300,
            ),
            _respond("Respond", 1250, 300,
                     "={{ { ok: true, creator_id: $('Attach embedding').item.json.creator_id, "
                     "embedding_dims: $('Attach embedding').item.json.embedding_dims, "
                     "embedded_at: $('Attach embedding').item.json.embedded_at } }}"),
        ],
        "connections": {
            "Hook":               {"main": [[{"node": "Make embedding text", "type": "main", "index": 0}]]},
            "Make embedding text":{"main": [[{"node": "Embed creator", "type": "main", "index": 0}]]},
            "Embed creator":      {"main": [[{"node": "Attach embedding", "type": "main", "index": 0}]]},
            "Attach embedding":   {"main": [[
                {"node": "Upsert MongoDB", "type": "main", "index": 0},
                {"node": "Respond", "type": "main", "index": 0},
            ]]},
        },
        "settings": {"executionOrder": "v1"},
    }


# ─── TUC 2.2b — Semantic brand → creator search (embedding + cosine) ─

def build_tuc_2_2b():
    """Embed brand brief via OpenRouter, fetch all indexed creators from MongoDB,
    compute cosine similarity in-node, return top-K matches.

    Input payload:
        { "brief": "eco-friendly skincare brand targeting Gen Z",
          "niche": "beauty",        // optional filter hint
          "top_k": 5 }              // optional, default 5

    Returns top-K creators sorted by cosine similarity (embedding stripped from output).
    Falls back to empty list if no creators have embeddings yet.
    """
    extract_brief_js = """
const body = $json.body || $json;
const brief = (body.brief || '').trim();
if (!brief) throw new Error('brief is required');
return [{ json: { brief, niche: body.niche || '', top_k: body.top_k || 5 } }];
"""
    attach_brief_js = """
const hook = $('Extract brief').item.json;
const resp = $json;
const embedding = resp.embedding;
if (!Array.isArray(embedding) || embedding.length === 0)
  throw new Error('Ollama returned no brief embedding: ' + JSON.stringify(resp));
return [{ json: { query_embedding: embedding, top_k: hook.top_k } }];
"""
    cosine_js = """
const { query_embedding, top_k } = $('Attach brief embedding').item.json;
const creators = $items('Fetch creators').map(i => i.json);

function cosine(a, b) {
  let dot = 0, na = 0, nb = 0;
  for (let i = 0; i < a.length; i++) {
    dot += a[i] * b[i];
    na += a[i] * a[i];
    nb += b[i] * b[i];
  }
  const denom = Math.sqrt(na) * Math.sqrt(nb);
  return denom > 0 ? dot / denom : 0;
}

const scored = creators
  .filter(c => Array.isArray(c.embedding) && c.embedding.length === query_embedding.length)
  .map(c => {
    const sim = cosine(query_embedding, c.embedding);
    const { embedding, ...rest } = c;  // strip large embedding from output
    return { ...rest, similarity: parseFloat(sim.toFixed(4)) };
  })
  .sort((a, b) => b.similarity - a.similarity)
  .slice(0, top_k);

if (scored.length === 0) return [{ json: { warning: 'No embedded creators found. Run TUC 2.2a first.' } }];
return scored.map(c => ({ json: c }));
"""
    return {
        "name": "MIRAYA-PBO2-TUC2.2b-BrandCreatorMatch",
        "nodes": [
            _webhook("Hook", "miraya-tuc-2-2b-brand-match"),
            _code("Extract brief", extract_brief_js, x=250, y=300),
            _embed_node("Embed brief", "$json.brief", x=500, y=300),
            _code("Attach brief embedding", attach_brief_js, x=750, y=300),
            _mongo_find(
                "Fetch creators",
                collection="creators",
                query_expr='={{ JSON.stringify({ embedding: { $exists: true } }) }}',
                x=1000, y=300,
            ),
            _code("Cosine + top K", cosine_js, x=1250, y=300),
            _respond("Respond", 1500, 300,
                     "={{ { ok: true, matches: $items().map(i => i.json) } }}"),
        ],
        "connections": {
            "Hook":                  {"main": [[{"node": "Extract brief", "type": "main", "index": 0}]]},
            "Extract brief":         {"main": [[{"node": "Embed brief", "type": "main", "index": 0}]]},
            "Embed brief":           {"main": [[{"node": "Attach brief embedding", "type": "main", "index": 0}]]},
            "Attach brief embedding":{"main": [[{"node": "Fetch creators", "type": "main", "index": 0}]]},
            "Fetch creators":        {"main": [[{"node": "Cosine + top K", "type": "main", "index": 0}]]},
            "Cosine + top K":        {"main": [[{"node": "Respond", "type": "main", "index": 0}]]},
        },
        "settings": {"executionOrder": "v1"},
    }


# ─── TUC 3.1a — Content draft -> Telegram approval ───────────────────

def build_tuc_3_1a():
    return {
        "name": "MIRAYA-PBO3-TUC3.1a-ContentApproval",
        "nodes": [
            _webhook("Hook", "miraya-tuc-3-1a-content-approval"),
            _http_call("Send Card", f"{SUB_BASE}/miraya-sub-telegram-approval",
                       "={{ JSON.stringify({ chat_id: $json.body.reviewer_chat_id, "
                         "title: 'Content Draft Review', "
                         "body: ($json.body.title || '') + '\\n\\n' + ($json.body.content || ''), "
                         "callback_payload: 'CONTENT:' + ($json.body.content_id || '') }) }}",
                       x=250, y=300),
            _respond("Respond", 500, 300, "={{ { ok: true, sent: true } }}"),
        ],
        "connections": {
            "Hook":      {"main": [[{"node": "Send Card", "type": "main", "index": 0}]]},
            "Send Card": {"main": [[{"node": "Respond", "type": "main", "index": 0}]]},
        },
        "settings": {"executionOrder": "v1"},
    }


# ─── TUC 3.1b — Approval decision -> 18-col Sheet sync ───────────────

def build_tuc_3_1b():
    return {
        "name": "MIRAYA-PBO3-TUC3.1b-ContentDecisionSync",
        "nodes": [
            _webhook("Hook", "miraya-tuc-3-1b-content-decision"),
            _http_call("Sheet upsert", f"{SUB_BASE}/miraya-sub-sheet-upsert",
                       "={{ JSON.stringify({ sheet_id: "
                       + json.dumps(CAMPAIGN_SHEET_ID)
                       + ", sheet_tab: "
                       + json.dumps(CAMPAIGN_TAB)
                       + ", key_column: 'content_id', row: Object.assign({}, $json.body, "
                         "{ decided_at: new Date().toISOString() }) }) }}",
                       x=250, y=300),
            _respond("Respond", 500, 300, "={{ { ok: true } }}"),
        ],
        "connections": {
            "Hook":         {"main": [[{"node": "Sheet upsert", "type": "main", "index": 0}]]},
            "Sheet upsert": {"main": [[{"node": "Respond", "type": "main", "index": 0}]]},
        },
        "settings": {"executionOrder": "v1"},
    }


# ─── TUC 3.2 — Weekly Friday KPI cron + AI analyst report ────────────

REPORT_PROMPT = (
    "You are an analyst for Miraya, an Indian influencer-marketing agency. "
    "Given a JSON object with weekly metrics (leads_scored, drafts_sent, "
    "replies_positive, replies_oop, response_rate_pct), write a 4-paragraph "
    "analyst report in plain English. Return JSON with keys: headline (1 line) "
    "and body (3-4 paragraphs)."
)


def build_tuc_3_2():
    aggregate_js = """
// In a real impl we'd query Postgres / MongoDB.
// For skeleton we just return mocked metrics that the next nodes can use.
return [{json: {
  week_of: new Date().toISOString().slice(0,10),
  leads_scored: 42,
  drafts_sent: 18,
  replies_positive: 5,
  replies_ooo: 3,
  response_rate_pct: 27.8
}}];
"""
    return {
        "name": "MIRAYA-PBO3-TUC3.2-WeeklyKPIReport",
        "nodes": [
            _schedule("Friday 09:00 IST", cron="30 3 * * 5", x=0, y=300),
            _code("Aggregate metrics", aggregate_js, x=250, y=300),
            _http_call("Draft report", f"{SUB_BASE}/miraya-sub-ai-classify",
                       "={{ JSON.stringify({ system_prompt: "
                       + json.dumps(REPORT_PROMPT)
                       + ", user_input: $json, expected_keys: ['headline','body'] }) }}",
                       x=500, y=300),
            {
                "parameters": {
                    "chatId": "={{ $vars.MIRAYA_FOUNDER_TG_CHAT_ID || 'PLACEHOLDER' }}",
                    "text": ("=📊 *Miraya Weekly KPI* — {{ $('Aggregate metrics').item.json.week_of }}\n\n"
                             "*{{ $json.parsed && $json.parsed.headline }}*\n\n"
                             "{{ $json.parsed && $json.parsed.body }}"),
                    "additionalFields": {"parse_mode": "Markdown"},
                },
                "id": _id(), "name": "Telegram report",
                "type": "n8n-nodes-base.telegram", "typeVersion": 1.2,
                "position": [750, 300],
                "credentials": {"telegramApi": CRED["telegram_main"]},
            },
        ],
        "connections": {
            "Friday 09:00 IST":   {"main": [[{"node": "Aggregate metrics", "type": "main", "index": 0}]]},
            "Aggregate metrics":  {"main": [[{"node": "Draft report", "type": "main", "index": 0}]]},
            "Draft report":       {"main": [[{"node": "Telegram report", "type": "main", "index": 0}]]},
        },
        "settings": {"executionOrder": "v1"},
    }


# ─── Deploy ────────────────────────────────────────────────────────────

def deploy(workflow, pbo_tag):
    findings = lint_workflow(workflow)
    if any(f[0] == ERR for f in findings):
        print(f"❌ LINT — {workflow['name']}")
        print(format_findings(findings))
        return None
    r = requests.post(f"{N8N_BASE}/api/v1/workflows", headers=HEADERS, json=workflow)
    if r.status_code != 200:
        print(f"❌ DEPLOY — {workflow['name']}: {r.status_code} {r.text[:200]}")
        return None
    wid = r.json().get("id")
    print(f"✅ {wid}  {workflow['name']}")
    # tag
    tags_resp = requests.get(f"{N8N_BASE}/api/v1/tags?limit=100", headers=HEADERS).json()
    tag_map = {t["name"]: t["id"] for t in tags_resp.get("data", [])}
    payload = [{"id": tag_map[n]} for n in ["MIRAYA", pbo_tag] if n in tag_map]
    requests.put(f"{N8N_BASE}/api/v1/workflows/{wid}/tags", headers=HEADERS, json=payload)
    return wid


def main():
    pbo2 = [
        (build_tuc_2_1a, "MIRAYA-PBO2"),
        (build_tuc_2_2a, "MIRAYA-PBO2"),
        (build_tuc_2_2b, "MIRAYA-PBO2"),
    ]
    pbo3 = [
        (build_tuc_3_1a, "MIRAYA-PBO3"),
        (build_tuc_3_1b, "MIRAYA-PBO3"),
        (build_tuc_3_2,  "MIRAYA-PBO3"),
    ]
    deployed = []
    for b, tag in pbo2 + pbo3:
        wf = b()
        wid = deploy(wf, tag)
        if wid: deployed.append((wf["name"], wid))
    print(f"\n{len(deployed)} of 6 PBO2+PBO3 workflows deployed")
    for n, w in deployed: print(f"  {w}  {n}")
    return deployed


if __name__ == "__main__":
    main()
