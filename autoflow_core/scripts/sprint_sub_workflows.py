"""Builds + deploys the 4 reusable sub-workflows for the Miraya 12h sprint.

Tags: MIRAYA, MIRAYA-SUB. All are webhook-triggered so parents can invoke via
HTTP, and they double as standalone test surfaces.

Sheets-only mode: Postgres deferred until n8n + DB are co-located.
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

# Pre-resolved credential IDs (from /credentials list).
CRED = {
    "telegram_main":   {"id": "T8XHKGUOBWGEgp01", "name": "telegram-sma-v2"},
    "openrouter":      {"id": "OJ0f4gdLuw308Or6", "name": "satvikjainiitd-OpenRouter account"},
    "mongodb":         {"id": "ZId1p3cgYHjx3EM3", "name": "MongoDB account"},
    "gsheets":         {"id": "nooATe2brHQ30q1R", "name": "gsheets-klickbae"},
    "gmail":           {"id": "0xw98Me4cxVpnw7X", "name": "Klickbae8 Gmail"},
}


def _id() -> str:
    return uuid.uuid4().hex[:10]


def _webhook(name: str, path: str, x: int = 0, y: int = 0) -> dict:
    return {
        "parameters": {
            "httpMethod": "POST",
            "path": path,
            "responseMode": "responseNode",
            "options": {},
        },
        "id": _id(),
        "name": name,
        "type": "n8n-nodes-base.webhook",
        "typeVersion": 2,
        "position": [x, y],
    }


def _respond(name: str, x: int, y: int, body_expr: str = "={{ $json }}") -> dict:
    return {
        "parameters": {
            "respondWith": "json",
            "responseBody": body_expr,
            "options": {},
        },
        "id": _id(),
        "name": name,
        "type": "n8n-nodes-base.respondToWebhook",
        "typeVersion": 1.1,
        "position": [x, y],
    }


# --- sub-mongo-raw-insert -----------------------------------------------

def build_sub_mongo_raw_insert() -> dict:
    """Body in:  { collection: 'lead_raw', doc: {...} }
       Returns: { ok: true, inserted: <mongo id-ish>, captured_at, source_workflow }"""
    return {
        "name": "MIRAYA-SUB-mongo-raw-insert",
        "nodes": [
            _webhook("Hook", "miraya-sub-mongo-raw-insert", 0, 300),
            {
                "parameters": {
                    "assignments": {
                        "assignments": [
                            {"id": _id(), "name": "collection", "value": "={{ $json.body.collection }}", "type": "string"},
                            {"id": _id(), "name": "doc", "value": "={{ Object.assign({}, $json.body.doc, { captured_at: $now.toISO(), source: $json.body.source || 'unknown', source_workflow: $workflow.name }) }}", "type": "object"},
                        ]
                    },
                    "options": {},
                },
                "id": _id(),
                "name": "Augment doc",
                "type": "n8n-nodes-base.set",
                "typeVersion": 3.4,
                "position": [250, 300],
            },
            {
                "parameters": {
                    "operation": "insert",
                    "collection": "={{ $json.collection }}",
                    "fields": "={{ Object.keys($json.doc).join(',') }}",
                    "options": {},
                },
                "id": _id(),
                "name": "Mongo Insert",
                "type": "n8n-nodes-base.mongoDb",
                "typeVersion": 1.1,
                "position": [500, 300],
                "credentials": {"mongoDb": CRED["mongodb"]},
            },
            _respond("Respond", 750, 300, "={{ { ok: true, inserted: $json } }}"),
        ],
        "connections": {
            "Hook": {"main": [[{"node": "Augment doc", "type": "main", "index": 0}]]},
            "Augment doc": {"main": [[{"node": "Mongo Insert", "type": "main", "index": 0}]]},
            "Mongo Insert": {"main": [[{"node": "Respond", "type": "main", "index": 0}]]},
        },
        "settings": {"executionOrder": "v1"},
    }


# --- sub-ai-classify ----------------------------------------------------

def build_sub_ai_classify() -> dict:
    """Body in:  { system_prompt, user_input, expected_keys: ['score','rationale'] }
       Returns: { ok, parsed: {...}, raw_output }
       LLM = OpenRouter free-tier llama-3.3-70b:free.
    """
    return {
        "name": "MIRAYA-SUB-ai-classify",
        "nodes": [
            _webhook("Hook", "miraya-sub-ai-classify", 0, 300),
            {
                "parameters": {
                    "model": "meta-llama/llama-3.3-70b-instruct:free",
                    "options": {"temperature": 0.2, "maxTokens": 1024},
                },
                "id": _id(),
                "name": "Model",
                "type": "@n8n/n8n-nodes-langchain.lmChatOpenRouter",
                "typeVersion": 1,
                "position": [250, 500],
                "credentials": {"openRouterApi": CRED["openrouter"]},
            },
            {
                "parameters": {
                    "promptType": "define",
                    "text": "=System: {{ $json.body.system_prompt }}\\n\\nUser input:\\n{{ JSON.stringify($json.body.user_input) }}\\n\\nReturn ONLY a JSON object with these keys: {{ ($json.body.expected_keys || []).join(', ') }}.",
                    "hasOutputParser": False,
                },
                "id": _id(),
                "name": "Classify",
                "type": "@n8n/n8n-nodes-langchain.chainLlm",
                "typeVersion": 1.5,
                "position": [500, 300],
            },
            {
                "parameters": {
                    "jsCode": "const raw = items[0].json.text || items[0].json.output || '';\nlet parsed = null;\ntry {\n  const m = raw.match(/\\{[\\s\\S]*\\}/);\n  if (m) parsed = JSON.parse(m[0]);\n} catch (e) {}\nreturn [{ json: { ok: !!parsed, parsed, raw_output: raw } }];",
                },
                "id": _id(),
                "name": "Parse JSON",
                "type": "n8n-nodes-base.code",
                "typeVersion": 2,
                "position": [750, 300],
            },
            _respond("Respond", 1000, 300),
        ],
        "connections": {
            "Hook": {"main": [[{"node": "Classify", "type": "main", "index": 0}]]},
            "Model": {"ai_languageModel": [[{"node": "Classify", "type": "ai_languageModel", "index": 0}]]},
            "Classify": {"main": [[{"node": "Parse JSON", "type": "main", "index": 0}]]},
            "Parse JSON": {"main": [[{"node": "Respond", "type": "main", "index": 0}]]},
        },
        "settings": {"executionOrder": "v1"},
    }


# --- sub-sheet-upsert ---------------------------------------------------

def build_sub_sheet_upsert() -> dict:
    """Body in:  { sheet_id, sheet_tab, key_column, row: {col: val, ...} }
       Returns: { ok, action: 'inserted'|'updated', row }
       Strategy: appendOrUpdate by key_column via Google Sheets node.
    """
    return {
        "name": "MIRAYA-SUB-sheet-upsert",
        "nodes": [
            _webhook("Hook", "miraya-sub-sheet-upsert", 0, 300),
            {
                "parameters": {
                    "operation": "appendOrUpdate",
                    "documentId": "={{ $json.body.sheet_id }}",
                    "sheetName": "={{ $json.body.sheet_tab }}",
                    "columns": {
                        "mappingMode": "autoMapInputData",
                        "matchingColumns": "={{ [$json.body.key_column] }}",
                        "value": "={{ $json.body.row }}",
                    },
                    "options": {},
                },
                "id": _id(),
                "name": "Sheet Upsert",
                "type": "n8n-nodes-base.googleSheets",
                "typeVersion": 4.5,
                "position": [250, 300],
                "credentials": {"googleSheetsOAuth2Api": CRED["gsheets"]},
            },
            _respond("Respond", 500, 300, "={{ { ok: true, action: 'upserted', row: $json } }}"),
        ],
        "connections": {
            "Hook": {"main": [[{"node": "Sheet Upsert", "type": "main", "index": 0}]]},
            "Sheet Upsert": {"main": [[{"node": "Respond", "type": "main", "index": 0}]]},
        },
        "settings": {"executionOrder": "v1"},
    }


# --- sub-telegram-approval ----------------------------------------------

def build_sub_telegram_approval() -> dict:
    """Body in:  { chat_id, title, body, callback_payload }
       Returns: { ok, telegram_message_id }
       NOTE: The CALLBACK handler is a separate workflow (TUC 1.2c body) — this
       sub only SENDS the card. The callback workflow correlates by callback_data.
    """
    keyboard_expr = ("={{ JSON.stringify({ inline_keyboard: [["
                     "{ text: '✅ Send', callback_data: 'SEND:' + $json.body.callback_payload },"
                     "{ text: '✏️ Edit', callback_data: 'EDIT:' + $json.body.callback_payload },"
                     "{ text: '🚫 Reject', callback_data: 'REJECT:' + $json.body.callback_payload }"
                     "]] }) }}")
    return {
        "name": "MIRAYA-SUB-telegram-approval",
        "nodes": [
            _webhook("Hook", "miraya-sub-telegram-approval", 0, 300),
            {
                "parameters": {
                    "chatId": "={{ $json.body.chat_id }}",
                    "text": "=*{{ $json.body.title }}*\n\n{{ $json.body.body }}",
                    "additionalFields": {
                        "parse_mode": "Markdown",
                        "reply_markup": keyboard_expr,
                    },
                },
                "id": _id(),
                "name": "Send Card",
                "type": "n8n-nodes-base.telegram",
                "typeVersion": 1.2,
                "position": [250, 300],
                "credentials": {"telegramApi": CRED["telegram_main"]},
            },
            _respond("Respond", 500, 300,
                     "={{ { ok: true, telegram_message_id: $json.result.message_id } }}"),
        ],
        "connections": {
            "Hook": {"main": [[{"node": "Send Card", "type": "main", "index": 0}]]},
            "Send Card": {"main": [[{"node": "Respond", "type": "main", "index": 0}]]},
        },
        "settings": {"executionOrder": "v1"},
    }


# --- Deploy + tag -------------------------------------------------------

def deploy_one(workflow: dict) -> str:
    findings = lint_workflow(workflow)
    if any(f[0] == ERR for f in findings):
        print(f"❌ {workflow['name']} lint FAILED:")
        print(format_findings(findings))
        return None
    r = requests.post(f"{N8N_BASE}/api/v1/workflows", headers=HEADERS, json=workflow)
    if r.status_code != 200:
        print(f"❌ Deploy {workflow['name']}: {r.status_code} {r.text[:200]}")
        return None
    wid = r.json().get("id")
    # Tag MIRAYA + MIRAYA-SUB.  Get or create tags.
    print(f"✅ {workflow['name']} deployed: {wid}")
    return wid


def _ensure_tag(name: str) -> str:
    r = requests.get(f"{N8N_BASE}/api/v1/tags?limit=100", headers=HEADERS)
    for t in r.json().get("data", []):
        if t.get("name") == name:
            return t["id"]
    cr = requests.post(f"{N8N_BASE}/api/v1/tags", headers=HEADERS, json={"name": name})
    return cr.json().get("id")


def tag_workflow(workflow_id: str, tag_names: list):
    tag_ids = [_ensure_tag(n) for n in tag_names if n]
    payload = [{"id": tid} for tid in tag_ids]
    r = requests.put(f"{N8N_BASE}/api/v1/workflows/{workflow_id}/tags",
                     headers=HEADERS, json=payload)
    if r.status_code != 200:
        print(f"  ⚠ tag failed: {r.status_code} {r.text[:120]}")


def main():
    builders = [
        build_sub_mongo_raw_insert,
        build_sub_ai_classify,
        build_sub_sheet_upsert,
        build_sub_telegram_approval,
    ]
    deployed = []
    for b in builders:
        wf = b()
        wid = deploy_one(wf)
        if wid:
            tag_workflow(wid, ["MIRAYA", "MIRAYA-SUB"])
            deployed.append((wf["name"], wid))
    print("\nSummary:")
    for name, wid in deployed:
        print(f"  {wid}  {name}")
    return deployed


if __name__ == "__main__":
    main()
