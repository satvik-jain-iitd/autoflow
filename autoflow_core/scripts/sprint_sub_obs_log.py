"""Builds + deploys MIRAYA-SUB-obs-log sub-workflow.

Receives observability events from any TUC and writes to
obs.{client_code}.{tuc_id} MongoDB collection.

Input (POST):
    {
      "tuc_id": "TUC-1.1a",
      "client_code": "MIRAYA",
      "event": "triggered|completed|failed",
      "status": "success|error",
      "duration_ms": 1234,
      "error_msg": "",
      "metadata": {}
    }

Output: { "ok": true, "collection": "obs.MIRAYA.TUC-1.1a" }

Run:
    python3 autoflow_core/scripts/sprint_sub_obs_log.py
    python3 autoflow_core/scripts/sprint_sub_obs_log.py --activate
"""

import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "engine"))

import os, uuid
import requests
from dotenv import load_dotenv
from workflow_linter import lint_workflow, format_findings, ERR

load_dotenv(os.path.expanduser("~/Desktop/Secrets/autoflow/.env"))
N8N_API_KEY = os.getenv("N8N_API_KEY")
N8N_BASE    = "https://n8n.linkright.in"
HEADERS     = {"X-N8N-API-KEY": N8N_API_KEY, "Content-Type": "application/json"}

CRED = {
    "mongodb": {"id": "ZId1p3cgYHjx3EM3", "name": "MongoDB account"},
}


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


def _code(name, js, x, y):
    return {
        "parameters": {"jsCode": js},
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.code", "typeVersion": 2,
        "position": [x, y],
    }


def _mongo_insert(name, x, y):
    return {
        "parameters": {
            "operation": "insert",
            "collection": "={{ 'obs.' + $json.client_code + '.' + $json.tuc_id }}",
            "fields": "={{ JSON.stringify($json) }}",
            "options": {},
        },
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.mongoDb", "typeVersion": 1,
        "position": [x, y],
        "credentials": {"mongoDb": CRED["mongodb"]},
        "continueOnFail": True,
    }


def _respond(name, x, y):
    return {
        "parameters": {
            "respondWith": "json",
            "responseBody": "={{ JSON.stringify({ ok: true, collection: 'obs.' + $('Normalize_Event').item.json.client_code + '.' + $('Normalize_Event').item.json.tuc_id }) }}",
            "options": {},
        },
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.respondToWebhook", "typeVersion": 1.1,
        "position": [x, y],
    }


NORMALIZE_JS = r"""
const body = $json.body || $json;

const tuc_id      = body.tuc_id      || 'UNKNOWN';
const client_code = body.client_code || 'MIRAYA';
const event       = body.event       || 'triggered';
const status      = body.status      || 'success';
const duration_ms = Number(body.duration_ms) || 0;
const error_msg   = body.error_msg   || '';
const metadata    = body.metadata    || {};

return [{ json: {
  tuc_id,
  client_code,
  event,
  status,
  duration_ms,
  error_msg,
  metadata,
  ts: new Date().toISOString(),
}}];
"""


def build_obs_log():
    nodes = [
        _webhook("Hook", "miraya-sub-obs-log", 0, 300),
        _code("Normalize_Event", NORMALIZE_JS, 250, 300),
        _mongo_insert("Insert_ObsEvent", 500, 300),
        _respond("Respond_OK", 750, 300),
    ]
    conns = {
        "Hook":            {"main": [[{"node": "Normalize_Event",  "type": "main", "index": 0}]]},
        "Normalize_Event": {"main": [[{"node": "Insert_ObsEvent",  "type": "main", "index": 0}]]},
        "Insert_ObsEvent": {"main": [[{"node": "Respond_OK",       "type": "main", "index": 0}]]},
    }
    return {
        "name": "MIRAYA-SUB-obs-log",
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
    if activate:
        a = requests.post(f"{N8N_BASE}/api/v1/workflows/{wid}/activate", headers=HEADERS).json()
        print(f"  activate active={a.get('active')}")
    return wid


def main():
    activate = "--activate" in sys.argv
    wf = build_obs_log()
    wid = deploy(wf, activate=activate)
    if not wid:
        sys.exit(1)
    print(f"\nobs-log sub-workflow ID: {wid}")
    print(f"Webhook: POST {N8N_BASE}/webhook/miraya-sub-obs-log")


if __name__ == "__main__":
    main()
