"""Builds + deploys 10 PBO1 TUC workflows: lead -> outreach -> reply.

Skeleton-grade (demo). Reuses the 4 sub-workflows deployed earlier. Sheets +
MongoDB only (Postgres deferred). HTTP-callable webhooks throughout for
testability.

Sub-workflow webhook paths (deployed already):
  /webhook/miraya-sub-mongo-raw-insert
  /webhook/miraya-sub-ai-classify
  /webhook/miraya-sub-sheet-upsert
  /webhook/miraya-sub-telegram-approval

Sanika's Lead Tracker Google Sheet ID + tab name expected in .env:
  MIRAYA_LEAD_TRACKER_SHEET_ID, MIRAYA_LEAD_TRACKER_TAB  (defaults below)
"""

import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'engine'))

import json
import os
import sys
import uuid

import requests
from dotenv import load_dotenv

from workflow_linter import lint_workflow, format_findings, ERR

load_dotenv(os.path.expanduser("~/Desktop/Secrets/autoflow/.env"))
N8N_API_KEY = os.getenv("N8N_API_KEY")
N8N_BASE = "https://n8n.linkright.in"
HEADERS = {"X-N8N-API-KEY": N8N_API_KEY, "Content-Type": "application/json"}

LEAD_SHEET_ID = os.getenv("MIRAYA_LEAD_TRACKER_SHEET_ID", "PLACEHOLDER_LEAD_TRACKER_SHEET_ID")
LEAD_SHEET_TAB = os.getenv("MIRAYA_LEAD_TRACKER_TAB", "Leads")
SANIKA_TG_CHAT = os.getenv("MIRAYA_SANIKA_TG_CHAT_ID", "PLACEHOLDER_SANIKA_TG_CHAT_ID")
SATVIK_TG_CHAT = os.getenv("MIRAYA_SATVIK_TG_CHAT_ID", "PLACEHOLDER_SATVIK_TG_CHAT_ID")

CRED = {
    "telegram_main": {"id": "T8XHKGUOBWGEgp01", "name": "telegram-sma-v2"},
    "openrouter":    {"id": "OJ0f4gdLuw308Or6", "name": "satvikjainiitd-OpenRouter account"},
    "mongodb":       {"id": "ZId1p3cgYHjx3EM3", "name": "MongoDB account"},
    "gsheets":       {"id": "nooATe2brHQ30q1R", "name": "gsheets-klickbae"},
    "gmail":         {"id": "0xw98Me4cxVpnw7X", "name": "Klickbae8 Gmail"},
}

SUB_BASE = f"{N8N_BASE}/webhook"


def _id():
    return uuid.uuid4().hex[:10]


def _webhook(name, path, x=0, y=300):
    return {
        "parameters": {"httpMethod": "POST", "path": path,
                       "responseMode": "responseNode", "options": {}},
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.webhook", "typeVersion": 2,
        "position": [x, y],
    }


def _schedule(name, hours=1, x=0, y=300):
    return {
        "parameters": {"rule": {"interval": [{"field": "hours", "interval": hours}]}},
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.scheduleTrigger", "typeVersion": 1.1,
        "position": [x, y],
    }


def _http_call(name, url, body_expr, x, y):
    return {
        "parameters": {
            "method": "POST",
            "url": url,
            "sendHeaders": True,
            "headerParameters": {"parameters": [{"name": "Content-Type", "value": "application/json"}]},
            "sendBody": True,
            "specifyBody": "json",
            "jsonBody": body_expr,
            "options": {"timeout": 30000},
        },
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.httpRequest", "typeVersion": 4.2,
        "position": [x, y],
    }


def _set(name, fields, x, y):
    return {
        "parameters": {
            "assignments": {"assignments": [
                {"id": _id(), "name": k, "value": v, "type": "string" if isinstance(v, str) else "object"}
                for k, v in fields.items()
            ]},
            "options": {},
        },
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.set", "typeVersion": 3.4,
        "position": [x, y],
    }


def _respond(name, x, y, body="={{ $json }}"):
    return {
        "parameters": {"respondWith": "json", "responseBody": body, "options": {}},
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.respondToWebhook", "typeVersion": 1.1,
        "position": [x, y],
    }


def _code(name, js, x, y):
    return {
        "parameters": {"jsCode": js},
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.code", "typeVersion": 2,
        "position": [x, y],
    }


# ─── TUC 1.1a — RSS / HN / PH ingest -> mongo ─────────────────────────

def build_tuc_1_1a():
    return {
        "name": "MIRAYA-PBO1-TUC1.1a-LeadIngest",
        "nodes": [
            _schedule("Hourly", hours=1, x=0, y=300),
            {
                "parameters": {"url": "https://hnrss.org/newest?points=50",
                               "options": {}},
                "id": _id(), "name": "RSS HackerNews",
                "type": "n8n-nodes-base.rssFeedRead", "typeVersion": 1.1,
                "position": [250, 200],
            },
            {
                "parameters": {"url": "https://www.producthunt.com/feed",
                               "options": {}},
                "id": _id(), "name": "RSS ProductHunt",
                "type": "n8n-nodes-base.rssFeedRead", "typeVersion": 1.1,
                "position": [250, 400],
            },
            _code("Normalize", """
const items = $input.all();
return items.map(it => ({json:{
  source: it.json.guid && it.json.guid.includes('producthunt') ? 'producthunt' : 'hackernews',
  external_id: it.json.guid || it.json.link,
  title: it.json.title,
  url: it.json.link,
  description: (it.json.contentSnippet || it.json.content || '').slice(0, 1500),
  published_at: it.json.isoDate || it.json.pubDate
}}));""", x=500, y=300),
            _http_call("Insert raw", f"{SUB_BASE}/miraya-sub-mongo-raw-insert",
                       "={{ JSON.stringify({ collection: 'lead_raw', source: $json.source, doc: $json }) }}",
                       x=750, y=300),
        ],
        "connections": {
            "Hourly": {"main": [[{"node": "RSS HackerNews", "type": "main", "index": 0},
                                  {"node": "RSS ProductHunt", "type": "main", "index": 0}]]},
            "RSS HackerNews": {"main": [[{"node": "Normalize", "type": "main", "index": 0}]]},
            "RSS ProductHunt": {"main": [[{"node": "Normalize", "type": "main", "index": 0}]]},
            "Normalize": {"main": [[{"node": "Insert raw", "type": "main", "index": 0}]]},
        },
        "settings": {"executionOrder": "v1"},
    }


# ─── TUC 1.1b — AI lead scoring ───────────────────────────────────────

SCORING_PROMPT = (
    "You are a B2B lead-scoring rubric for an Indian influencer-marketing "
    "agency named Miraya. Given a lead doc with title, description and source, "
    "return a JSON with score (0-100 int) and rationale (1 sentence). Higher "
    "scores indicate a brand likely to need influencer marketing in India in "
    "the next 90 days."
)


def build_tuc_1_1b():
    return {
        "name": "MIRAYA-PBO1-TUC1.1b-LeadScoring",
        "nodes": [
            _webhook("Hook", "miraya-tuc-1-1b-lead-scoring"),
            _http_call("Classify", f"{SUB_BASE}/miraya-sub-ai-classify",
                       "={{ JSON.stringify({ system_prompt: "
                       + json.dumps(SCORING_PROMPT)
                       + ", user_input: $json.body, expected_keys: ['score','rationale'] }) }}",
                       x=250, y=300),
            _http_call("Sheet upsert", f"{SUB_BASE}/miraya-sub-sheet-upsert",
                       "={{ JSON.stringify({ sheet_id: "
                       + json.dumps(LEAD_SHEET_ID)
                       + ", sheet_tab: "
                       + json.dumps(LEAD_SHEET_TAB)
                       + ", key_column: 'external_id', row: Object.assign({}, $json.body, "
                         "{ score: ($json.parsed && $json.parsed.score) || 0, "
                         "score_rationale: ($json.parsed && $json.parsed.rationale) || '', "
                         "lead_status: 'SCORED' }) }) }}",
                       x=500, y=300),
            _respond("Respond", 750, 300, "={{ { ok: true, score: $json.parsed && $json.parsed.score } }}"),
        ],
        "connections": {
            "Hook":         {"main": [[{"node": "Classify", "type": "main", "index": 0}]]},
            "Classify":     {"main": [[{"node": "Sheet upsert", "type": "main", "index": 0}]]},
            "Sheet upsert": {"main": [[{"node": "Respond", "type": "main", "index": 0}]]},
        },
        "settings": {"executionOrder": "v1"},
    }


# ─── TUC 1.1d — Dedupe + Sheet sync ───────────────────────────────────

def build_tuc_1_1d():
    return {
        "name": "MIRAYA-PBO1-TUC1.1d-LeadSheetSync",
        "nodes": [
            _webhook("Hook", "miraya-tuc-1-1d-sheet-sync"),
            _http_call("Sheet upsert", f"{SUB_BASE}/miraya-sub-sheet-upsert",
                       "={{ JSON.stringify({ sheet_id: "
                       + json.dumps(LEAD_SHEET_ID)
                       + ", sheet_tab: "
                       + json.dumps(LEAD_SHEET_TAB)
                       + ", key_column: 'external_id', row: $json.body }) }}",
                       x=250, y=300),
            _respond("Respond", 500, 300, "={{ { ok: true } }}"),
        ],
        "connections": {
            "Hook":         {"main": [[{"node": "Sheet upsert", "type": "main", "index": 0}]]},
            "Sheet upsert": {"main": [[{"node": "Respond", "type": "main", "index": 0}]]},
        },
        "settings": {"executionOrder": "v1"},
    }


# ─── TUC 1.2a — LinkedIn CSV ingest ──────────────────────────────────

def build_tuc_1_2a():
    parse_js = """
const csv = $json.body.csv_text || '';
const lines = csv.split('\\n').filter(l => l.trim());
if (lines.length < 2) return [{json:{error:'empty csv', rows:0}}];
const header = lines[0].split(',').map(h => h.replace(/^"|"$/g, '').trim());
const out = lines.slice(1).map(line => {
  const cells = line.match(/("([^"]|"")*"|[^,]*)(,|$)/g) || [];
  const row = {};
  cells.slice(0, header.length).forEach((c, i) => {
    let v = c.replace(/,$/, '').trim();
    if (v.startsWith('"') && v.endsWith('"')) v = v.slice(1, -1).replace(/""/g, '"');
    row[header[i]] = v;
  });
  return {json: row};
});
return out;
"""
    return {
        "name": "MIRAYA-PBO1-TUC1.2a-LinkedInCsvIngest",
        "nodes": [
            _webhook("Hook", "miraya-tuc-1-2a-linkedin-csv"),
            _code("Parse CSV", parse_js, x=250, y=300),
            _http_call("Insert raw", f"{SUB_BASE}/miraya-sub-mongo-raw-insert",
                       "={{ JSON.stringify({ collection: 'linkedin_captures', source: 'linkedin_csv', doc: $json }) }}",
                       x=500, y=300),
            _http_call("Mark enriched", f"{SUB_BASE}/miraya-sub-sheet-upsert",
                       "={{ JSON.stringify({ sheet_id: "
                       + json.dumps(LEAD_SHEET_ID)
                       + ", sheet_tab: "
                       + json.dumps(LEAD_SHEET_TAB)
                       + ", key_column: 'url', row: Object.assign({}, $json, { lead_status: 'ENRICHED' }) }) }}",
                       x=750, y=300),
            _respond("Respond", 1000, 300, "={{ { ok: true, rows_processed: $items().length } }}"),
        ],
        "connections": {
            "Hook":         {"main": [[{"node": "Parse CSV", "type": "main", "index": 0}]]},
            "Parse CSV":    {"main": [[{"node": "Insert raw", "type": "main", "index": 0}]]},
            "Insert raw":   {"main": [[{"node": "Mark enriched", "type": "main", "index": 0}]]},
            "Mark enriched":{"main": [[{"node": "Respond", "type": "main", "index": 0}]]},
        },
        "settings": {"executionOrder": "v1"},
    }


# ─── TUC 1.2b — Draft generation ──────────────────────────────────────

DRAFT_PROMPT = (
    "You are Sanika, founder at Miraya — a boutique Indian influencer-marketing "
    "agency. Voice: warm, specific, founder-to-founder, 80-120 words. Given a "
    "lead's name, headline, company, and recent post topics, draft an outreach "
    "email that (1) references something specific about their work, (2) names "
    "1-2 creator categories Miraya could match for them, (3) ends with a clear "
    "CTA for a 15-min call. Return JSON with keys: subject (8 words max), body "
    "(80-120 words, no salutation, no signoff)."
)


def build_tuc_1_2b():
    return {
        "name": "MIRAYA-PBO1-TUC1.2b-DraftGeneration",
        "nodes": [
            _webhook("Hook", "miraya-tuc-1-2b-draft-gen"),
            _http_call("Classify", f"{SUB_BASE}/miraya-sub-ai-classify",
                       "={{ JSON.stringify({ system_prompt: "
                       + json.dumps(DRAFT_PROMPT)
                       + ", user_input: $json.body, expected_keys: ['subject','body'] }) }}",
                       x=250, y=300),
            _http_call("Store draft", f"{SUB_BASE}/miraya-sub-mongo-raw-insert",
                       "={{ JSON.stringify({ collection: 'drafts', source: 'ai_v1', doc: { "
                         "lead_ref: $('Hook').item.json.body.external_id, "
                         "subject: $json.parsed && $json.parsed.subject, "
                         "body: $json.parsed && $json.parsed.body, "
                         "model: 'llama-3.3-70b-free', status: 'DRAFT' } }) }}",
                       x=500, y=300),
            _http_call("Mark drafted", f"{SUB_BASE}/miraya-sub-sheet-upsert",
                       "={{ JSON.stringify({ sheet_id: "
                       + json.dumps(LEAD_SHEET_ID)
                       + ", sheet_tab: "
                       + json.dumps(LEAD_SHEET_TAB)
                       + ", key_column: 'external_id', row: { "
                         "external_id: $('Hook').item.json.body.external_id, "
                         "lead_status: 'DRAFTED', "
                         "draft_subject: $('Classify').item.json.parsed && $('Classify').item.json.parsed.subject, "
                         "draft_body: $('Classify').item.json.parsed && $('Classify').item.json.parsed.body } }) }}",
                       x=750, y=300),
            _respond("Respond", 1000, 300, "={{ { ok: true, draft: $('Classify').item.json.parsed } }}"),
        ],
        "connections": {
            "Hook":         {"main": [[{"node": "Classify", "type": "main", "index": 0}]]},
            "Classify":     {"main": [[{"node": "Store draft", "type": "main", "index": 0}]]},
            "Store draft":  {"main": [[{"node": "Mark drafted", "type": "main", "index": 0}]]},
            "Mark drafted": {"main": [[{"node": "Respond", "type": "main", "index": 0}]]},
        },
        "settings": {"executionOrder": "v1"},
    }


# ─── TUC 1.2c — Sanika Telegram approval (HARDEST) ───────────────────

def build_tuc_1_2c():
    """Two surfaces in one workflow:
       /miraya-tuc-1-2c-send-approval  -> sends Telegram card to Sanika
       Telegram Trigger node          -> handles callback (Send / Edit / Reject)
    """
    return {
        "name": "MIRAYA-PBO1-TUC1.2c-SanikaApproval",
        "nodes": [
            # --- Surface A: send the card -------------------------------
            _webhook("Send Hook", "miraya-tuc-1-2c-send-approval", x=0, y=200),
            _http_call("Send Card", f"{SUB_BASE}/miraya-sub-telegram-approval",
                       "={{ JSON.stringify({ chat_id: "
                       + json.dumps(SANIKA_TG_CHAT)
                       + ", title: 'New Outreach Draft', "
                         "body: $json.body.subject + '\\n\\n' + $json.body.body, "
                         "callback_payload: $json.body.external_id }) }}",
                       x=250, y=200),
            _respond("Send Respond", 500, 200, "={{ { ok: true, sent_to: 'sanika' } }}"),

            # --- Surface B: handle callback -----------------------------
            {
                "parameters": {
                    "updates": ["callback_query"],
                    "additionalFields": {},
                },
                "id": _id(), "name": "TG Callback",
                "type": "n8n-nodes-base.telegramTrigger", "typeVersion": 1.2,
                "position": [0, 500],
                "credentials": {"telegramApi": CRED["telegram_main"]},
            },
            _code("Parse callback", """
const cb = $json.callback_query || {};
const data = cb.data || '';
const [decision, payload] = data.split(':', 2);
return [{json:{decision, external_id: payload, telegram_user: cb.from && cb.from.username, message_id: cb.message && cb.message.message_id }}];
""", x=250, y=500),
            {
                "parameters": {
                    "rules": {
                        "values": [
                            {"conditions": {"options": {"caseSensitive": True, "leftValue": "", "typeValidation": "strict"},
                                             "conditions": [{"id": _id(), "leftValue": "={{ $json.decision }}",
                                                              "rightValue": "SEND", "operator": {"type": "string", "operation": "equals"}}],
                                             "combinator": "and"}},
                            {"conditions": {"options": {"caseSensitive": True, "leftValue": "", "typeValidation": "strict"},
                                             "conditions": [{"id": _id(), "leftValue": "={{ $json.decision }}",
                                                              "rightValue": "EDIT", "operator": {"type": "string", "operation": "equals"}}],
                                             "combinator": "and"}},
                            {"conditions": {"options": {"caseSensitive": True, "leftValue": "", "typeValidation": "strict"},
                                             "conditions": [{"id": _id(), "leftValue": "={{ $json.decision }}",
                                                              "rightValue": "REJECT", "operator": {"type": "string", "operation": "equals"}}],
                                             "combinator": "and"}},
                        ]
                    },
                    "options": {},
                },
                "id": _id(), "name": "Switch",
                "type": "n8n-nodes-base.switch", "typeVersion": 3.2,
                "position": [500, 500],
            },
            _http_call("Trigger Send", f"{SUB_BASE}/miraya-tuc-1-2d-gmail-send",
                       "={{ JSON.stringify({ external_id: $json.external_id }) }}",
                       x=750, y=350),
            _http_call("Trigger Re-draft", f"{SUB_BASE}/miraya-tuc-1-2b-draft-gen",
                       "={{ JSON.stringify({ external_id: $json.external_id, edit_hint: 'sanika rejected v1, try a sharper hook' }) }}",
                       x=750, y=500),
            _http_call("Mark dead", f"{SUB_BASE}/miraya-sub-sheet-upsert",
                       "={{ JSON.stringify({ sheet_id: "
                       + json.dumps(LEAD_SHEET_ID)
                       + ", sheet_tab: "
                       + json.dumps(LEAD_SHEET_TAB)
                       + ", key_column: 'external_id', row: { external_id: $json.external_id, lead_status: 'DEAD' } }) }}",
                       x=750, y=650),
        ],
        "connections": {
            "Send Hook":     {"main": [[{"node": "Send Card", "type": "main", "index": 0}]]},
            "Send Card":     {"main": [[{"node": "Send Respond", "type": "main", "index": 0}]]},
            "TG Callback":   {"main": [[{"node": "Parse callback", "type": "main", "index": 0}]]},
            "Parse callback":{"main": [[{"node": "Switch", "type": "main", "index": 0}]]},
            "Switch": {"main": [
                [{"node": "Trigger Send", "type": "main", "index": 0}],
                [{"node": "Trigger Re-draft", "type": "main", "index": 0}],
                [{"node": "Mark dead", "type": "main", "index": 0}],
            ]},
        },
        "settings": {"executionOrder": "v1"},
    }


# ─── TUC 1.2d — Gmail send approved ──────────────────────────────────

def build_tuc_1_2d():
    return {
        "name": "MIRAYA-PBO1-TUC1.2d-GmailSend",
        "nodes": [
            _webhook("Hook", "miraya-tuc-1-2d-gmail-send"),
            # NOTE: in production, this would fetch the actual draft body + lead.email
            #       from MongoDB/Sheet first. Skeleton uses placeholders the caller passes.
            {
                "parameters": {
                    "resource": "message",
                    "operation": "send",
                    "subject": "={{ $json.body.subject || 'Following up' }}",
                    "emailType": "text",
                    "message": "={{ $json.body.body || 'Hi! Reaching out from Miraya.' }}",
                    "sendTo": "={{ $json.body.to_email }}",
                    "options": {},
                },
                "id": _id(), "name": "Send Email",
                "type": "n8n-nodes-base.gmail", "typeVersion": 2.1,
                "position": [250, 300],
                "credentials": {"gmailOAuth2": CRED["gmail"]},
            },
            _http_call("Mark sent", f"{SUB_BASE}/miraya-sub-sheet-upsert",
                       "={{ JSON.stringify({ sheet_id: "
                       + json.dumps(LEAD_SHEET_ID)
                       + ", sheet_tab: "
                       + json.dumps(LEAD_SHEET_TAB)
                       + ", key_column: 'external_id', row: { external_id: $('Hook').item.json.body.external_id, "
                         "lead_status: 'CONTACTED', sent_at: $now.toISO(), thread_id: $json.threadId } }) }}",
                       x=500, y=300),
            _respond("Respond", 750, 300, "={{ { ok: true, thread_id: $('Send Email').item.json.threadId } }}"),
        ],
        "connections": {
            "Hook":       {"main": [[{"node": "Send Email", "type": "main", "index": 0}]]},
            "Send Email": {"main": [[{"node": "Mark sent", "type": "main", "index": 0}]]},
            "Mark sent":  {"main": [[{"node": "Respond", "type": "main", "index": 0}]]},
        },
        "settings": {"executionOrder": "v1"},
    }


# ─── TUC 1.3a — IMAP poll replies -> mongo ───────────────────────────

def build_tuc_1_3a():
    return {
        "name": "MIRAYA-PBO1-TUC1.3a-ImapPoll",
        "nodes": [
            {
                "parameters": {
                    "format": "simple",
                    "options": {"customEmailConfig": "[\"UNSEEN\"]"},
                },
                "id": _id(), "name": "IMAP",
                "type": "n8n-nodes-base.emailReadImap", "typeVersion": 2,
                "position": [0, 300],
                "credentials": {"imap": {"id": "PLACEHOLDER_IMAP_CRED_ID", "name": "miraya-imap"}},
            },
            _code("Normalize", """
return $input.all().map(it => ({json:{
  from_email: it.json.from && it.json.from.value && it.json.from.value[0] && it.json.from.value[0].address,
  subject: it.json.subject || '',
  text: (it.json.text || '').slice(0, 4000),
  message_id: it.json.messageId,
  received_at: it.json.date
}}));""", x=250, y=300),
            _http_call("Insert raw", f"{SUB_BASE}/miraya-sub-mongo-raw-insert",
                       "={{ JSON.stringify({ collection: 'email_raw', source: 'imap', doc: $json }) }}",
                       x=500, y=300),
            _http_call("Trigger classify", f"{SUB_BASE}/miraya-tuc-1-3b-intent-classify",
                       "={{ JSON.stringify({ from_email: $('Normalize').item.json.from_email, "
                         "subject: $('Normalize').item.json.subject, "
                         "text: $('Normalize').item.json.text, "
                         "message_id: $('Normalize').item.json.message_id }) }}",
                       x=750, y=300),
        ],
        "connections": {
            "IMAP":            {"main": [[{"node": "Normalize", "type": "main", "index": 0}]]},
            "Normalize":       {"main": [[{"node": "Insert raw", "type": "main", "index": 0}]]},
            "Insert raw":      {"main": [[{"node": "Trigger classify", "type": "main", "index": 0}]]},
        },
        "settings": {"executionOrder": "v1"},
    }


# ─── TUC 1.3b — AI intent classify ───────────────────────────────────

INTENT_PROMPT = (
    "You classify the intent of an inbound email reply to a cold outreach. "
    "Return JSON with keys: intent (one of POSITIVE, OOO, DEAD, QUESTION, "
    "UNSUB) and confidence (0.0-1.0 float). POSITIVE = interested or asking "
    "to schedule. OOO = out-of-office auto-reply. DEAD = explicit not-now or "
    "negative. QUESTION = asking for more info but not yet interested. UNSUB "
    "= unsubscribe / stop request."
)


def build_tuc_1_3b():
    return {
        "name": "MIRAYA-PBO1-TUC1.3b-IntentClassify",
        "nodes": [
            _webhook("Hook", "miraya-tuc-1-3b-intent-classify"),
            _http_call("Classify", f"{SUB_BASE}/miraya-sub-ai-classify",
                       "={{ JSON.stringify({ system_prompt: "
                       + json.dumps(INTENT_PROMPT)
                       + ", user_input: $json.body, expected_keys: ['intent','confidence'] }) }}",
                       x=250, y=300),
            _http_call("Update sheet", f"{SUB_BASE}/miraya-sub-sheet-upsert",
                       "={{ JSON.stringify({ sheet_id: "
                       + json.dumps(LEAD_SHEET_ID)
                       + ", sheet_tab: "
                       + json.dumps(LEAD_SHEET_TAB)
                       + ", key_column: 'email', row: { "
                         "email: $('Hook').item.json.body.from_email, "
                         "reply_intent: $('Classify').item.json.parsed && $('Classify').item.json.parsed.intent, "
                         "lead_status: 'REPLIED' } }) }}",
                       x=500, y=300),
            {
                "parameters": {
                    "conditions": {
                        "options": {"caseSensitive": True, "leftValue": "", "typeValidation": "strict"},
                        "conditions": [{"id": _id(),
                                        "leftValue": "={{ $('Classify').item.json.parsed && $('Classify').item.json.parsed.intent }}",
                                        "rightValue": "POSITIVE",
                                        "operator": {"type": "string", "operation": "equals"}}],
                        "combinator": "and",
                    },
                    "options": {},
                },
                "id": _id(), "name": "Is Positive?",
                "type": "n8n-nodes-base.if", "typeVersion": 2.2,
                "position": [750, 300],
            },
            _http_call("Alert Satvik", f"{SUB_BASE}/miraya-tuc-1-3c-hot-reply-alert",
                       "={{ JSON.stringify({ from_email: $('Hook').item.json.body.from_email, "
                         "subject: $('Hook').item.json.body.subject, "
                         "text: $('Hook').item.json.body.text, "
                         "intent: $('Classify').item.json.parsed && $('Classify').item.json.parsed.intent }) }}",
                       x=1000, y=200),
            _respond("Respond", 1000, 400, "={{ { ok: true, intent: $('Classify').item.json.parsed && $('Classify').item.json.parsed.intent } }}"),
        ],
        "connections": {
            "Hook":         {"main": [[{"node": "Classify", "type": "main", "index": 0}]]},
            "Classify":     {"main": [[{"node": "Update sheet", "type": "main", "index": 0}]]},
            "Update sheet": {"main": [[{"node": "Is Positive?", "type": "main", "index": 0}]]},
            "Is Positive?": {"main": [
                [{"node": "Alert Satvik", "type": "main", "index": 0}],
                [{"node": "Respond", "type": "main", "index": 0}],
            ]},
        },
        "settings": {"executionOrder": "v1"},
    }


# ─── TUC 1.3c — Hot reply Telegram alert ─────────────────────────────

def build_tuc_1_3c():
    return {
        "name": "MIRAYA-PBO1-TUC1.3c-HotReplyAlert",
        "nodes": [
            _webhook("Hook", "miraya-tuc-1-3c-hot-reply-alert"),
            {
                "parameters": {
                    "chatId": "={{ $json.body.chat_id || $json.body.to_chat_id }}",
                    "text": ("=🔥 *Hot reply from* `{{ $json.body.from_email }}`\n\n"
                             "*Subject:* {{ $json.body.subject }}\n"
                             "*Intent:* {{ $json.body.intent }}\n\n"
                             "{{ ($json.body.text || '').slice(0, 500) }}"),
                    "additionalFields": {"parse_mode": "Markdown"},
                },
                "id": _id(), "name": "Send Alert",
                "type": "n8n-nodes-base.telegram", "typeVersion": 1.2,
                "position": [250, 300],
                "credentials": {"telegramApi": CRED["telegram_main"]},
            },
            _respond("Respond", 500, 300, "={{ { ok: true } }}"),
        ],
        "connections": {
            "Hook":       {"main": [[{"node": "Send Alert", "type": "main", "index": 0}]]},
            "Send Alert": {"main": [[{"node": "Respond", "type": "main", "index": 0}]]},
        },
        "settings": {"executionOrder": "v1"},
    }


# ─── Deploy ────────────────────────────────────────────────────────────

def deploy(workflow):
    findings = lint_workflow(workflow)
    if any(f[0] == ERR for f in findings):
        print(f"❌ LINT FAIL — {workflow['name']}")
        print(format_findings(findings))
        return None
    r = requests.post(f"{N8N_BASE}/api/v1/workflows", headers=HEADERS, json=workflow)
    if r.status_code != 200:
        print(f"❌ DEPLOY FAIL — {workflow['name']}: {r.status_code} {r.text[:200]}")
        return None
    wid = r.json().get("id")
    print(f"✅ {wid}  {workflow['name']}")
    return wid


def _ensure_tag(name):
    r = requests.get(f"{N8N_BASE}/api/v1/tags?limit=100", headers=HEADERS)
    for t in r.json().get("data", []):
        if t.get("name") == name:
            return t["id"]
    cr = requests.post(f"{N8N_BASE}/api/v1/tags", headers=HEADERS, json={"name": name})
    return cr.json().get("id")


def tag(workflow_id, tag_names):
    payload = [{"id": _ensure_tag(n)} for n in tag_names]
    requests.put(f"{N8N_BASE}/api/v1/workflows/{workflow_id}/tags", headers=HEADERS, json=payload)


def main():
    builders = [
        build_tuc_1_1a, build_tuc_1_1b, build_tuc_1_1d,
        build_tuc_1_2a, build_tuc_1_2b, build_tuc_1_2c, build_tuc_1_2d,
        build_tuc_1_3a, build_tuc_1_3b, build_tuc_1_3c,
    ]
    deployed = []
    for b in builders:
        wf = b()
        wid = deploy(wf)
        if wid:
            tag(wid, ["MIRAYA", "MIRAYA-PBO1"])
            deployed.append((wf["name"], wid))
    print(f"\n{len(deployed)} / {len(builders)} PBO1 workflows deployed")
    for name, wid in deployed:
        print(f"  {wid}  {name}")
    return deployed


if __name__ == "__main__":
    main()
