"""Deploys 2 workflows that give Miraya a rate-limited, multi-vendor LLM pool
with UI-editable keys + control vars.

  MIRAYA-CONFIG-LLM-Pool      — Set node holding all keys + control vars.
                                Edit values directly in n8n UI (Settings → open
                                workflow → click Set node → edit values).
  MIRAYA-SUB-llm-call-pool    — Webhook-triggered. Fetches config, rotates
                                across vendors (priority order), retries with
                                exp backoff, returns parsed JSON.

Pool seed from /Users/satvikjain/Documents/Miraya/autoflow_core/secrets/llm_key_pool.json.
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

# Load full key pool from disk (gitignored)
KEY_POOL = json.loads(open(os.path.expanduser("~/Desktop/Secrets/autoflow/llm_key_pool.json")).read())


def _id():
    return uuid.uuid4().hex[:10]


def _webhook(name, path, x, y):
    return {
        "parameters": {"httpMethod": "POST", "path": path,
                        "responseMode": "responseNode", "options": {}},
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.webhook", "typeVersion": 2,
        "position": [x, y],
        "webhookId": str(uuid.uuid4()),
    }


def _set(name, fields, x, y):
    assigns = []
    for k, v in fields.items():
        t = "number" if isinstance(v, (int, float)) and not isinstance(v, bool) else "string"
        assigns.append({"id": _id(), "name": k, "value": v if isinstance(v, str) else str(v), "type": t})
    return {
        "parameters": {"assignments": {"assignments": assigns}, "options": {}},
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.set", "typeVersion": 3.4,
        "position": [x, y],
    }


def _code(name, js, x, y):
    return {
        "parameters": {"jsCode": js},
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.code", "typeVersion": 2,
        "position": [x, y],
    }


def _respond(name, x, y, body="={{ $json }}"):
    return {
        "parameters": {"respondWith": "json", "responseBody": body, "options": {}},
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.respondToWebhook", "typeVersion": 1.1,
        "position": [x, y],
    }


# ─── Workflow 1: MIRAYA-CONFIG-LLM-Pool ────────────────────────────────

def build_config_workflow():
    # Pre-format key pools as comma-sep strings (UI-editable strings in Set node)
    config_fields = {
        # ============================================================
        # KEY POOLS (edit these in the Set node below)
        # ============================================================
        "cerebras_keys":   ",".join(KEY_POOL.get("cerebras", [])),
        "groq_keys":       ",".join(KEY_POOL.get("groq", [])),
        "sambanova_keys":  ",".join(KEY_POOL.get("sambanova", [])),
        "zhipu_keys":      ",".join(KEY_POOL.get("zhipu", [])),
        "gemini_keys":     ",".join(KEY_POOL.get("gemini", [])),
        "openrouter_keys": ",".join(KEY_POOL.get("openrouter", [])),
        "mistral_keys":    ",".join(KEY_POOL.get("mistral", [])),
        "cohere_keys":     ",".join(KEY_POOL.get("cohere", [])),
        # ============================================================
        # CONTROL VARS — adjust to tune rate-limit behaviour
        # ============================================================
        "vendor_priority":            "cerebras,groq,sambanova,zhipu,openrouter,gemini,mistral,cohere",
        "max_keys_per_vendor_attempt": 3,    # try up to N keys before switching vendor
        "max_total_attempts":          12,   # absolute cap across all vendors
        "wait_ms_between_keys":        1500, # delay between key tries within a vendor
        "wait_ms_between_vendors":     3000, # delay between vendor switches
        "wait_ms_on_429":              5000, # extra delay when 429 hit
        "request_timeout_ms":          25000,
        "default_temperature":         0.2,
        "default_max_tokens":          500,
        # ============================================================
        # DEFAULT MODELS PER VENDOR (override per call via webhook body)
        # ============================================================
        "model_cerebras":   "llama-3.3-70b",
        "model_groq":       "llama-3.3-70b-versatile",
        "model_sambanova":  "Meta-Llama-3.1-70B-Instruct",
        "model_zhipu":      "glm-4-flash",
        "model_gemini":     "gemini-1.5-flash-latest",
        "model_openrouter": "google/gemma-2-9b-it:free",
        "model_mistral":    "mistral-small-latest",
        "model_cohere":     "command-r-plus",
    }

    return {
        "name": "MIRAYA-CONFIG-LLM-Pool",
        "nodes": [
            _webhook("Hook", "miraya-config-llm-pool", 0, 300),
            _set("Pool + control vars", config_fields, 250, 300),
            _respond("Respond", 500, 300, "={{ $json }}"),
        ],
        "connections": {
            "Hook":              {"main": [[{"node": "Pool + control vars", "type": "main", "index": 0}]]},
            "Pool + control vars": {"main": [[{"node": "Respond", "type": "main", "index": 0}]]},
        },
        "settings": {"executionOrder": "v1"},
    }


# ─── Workflow 2: MIRAYA-SUB-llm-call-pool ──────────────────────────────

POOL_CALLER_JS = """
// Rate-limited LLM call with multi-vendor pool rotation.
// Inputs (from webhook body):
//   system_prompt, user_input, expected_keys, vendor_override?, model_override?
// Reads config from preceding node ($('Fetch config').item.json).
const cfg = $('Fetch config').item.json;
const body = $('Hook').item.json.body || {};

const VENDOR_URL = {
  cerebras:   'https://api.cerebras.ai/v1/chat/completions',
  groq:       'https://api.groq.com/openai/v1/chat/completions',
  sambanova:  'https://api.sambanova.ai/v1/chat/completions',
  zhipu:      'https://open.bigmodel.cn/api/paas/v4/chat/completions',
  openrouter: 'https://openrouter.ai/api/v1/chat/completions',
  mistral:    'https://api.mistral.ai/v1/chat/completions',
  cohere:     'https://api.cohere.com/v1/chat',
  // gemini is non-OpenAI-shape — handled specially below
};

const sleep = (ms) => new Promise(r => setTimeout(r, ms));

function pickN(arr, n) {
  const out = arr.slice();
  for (let i = out.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [out[i], out[j]] = [out[j], out[i]]; }
  return out.slice(0, n);
}

async function callOpenAICompat(vendor, key, model, sys, usr, opts) {
  const url = VENDOR_URL[vendor];
  const body = {
    model,
    messages: [
      { role: 'system', content: sys },
      { role: 'user', content: usr },
    ],
    temperature: opts.temperature,
    max_tokens: opts.max_tokens,
  };
  // cohere has a slightly different schema; map it
  let payload = body;
  let headers = { 'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json' };
  if (vendor === 'cohere') {
    payload = { model, message: usr, preamble: sys, temperature: opts.temperature, max_tokens: opts.max_tokens };
  }
  const res = await this.helpers.httpRequest({
    method: 'POST', url, headers, body: payload, json: true,
    timeout: opts.timeout_ms,
  });
  if (vendor === 'cohere') {
    return (res && res.text) || (res && res.message && res.message.content && res.message.content[0] && res.message.content[0].text) || '';
  }
  return (res && res.choices && res.choices[0] && res.choices[0].message && res.choices[0].message.content) || '';
}

async function callGemini(key, model, sys, usr, opts) {
  const url = `https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent?key=${key}`;
  const payload = {
    systemInstruction: { parts: [{ text: sys }] },
    contents: [{ role: 'user', parts: [{ text: usr }] }],
    generationConfig: { temperature: opts.temperature, maxOutputTokens: opts.max_tokens },
  };
  const res = await this.helpers.httpRequest({
    method: 'POST', url, body: payload, json: true, timeout: opts.timeout_ms,
    headers: { 'Content-Type': 'application/json' },
  });
  return (res && res.candidates && res.candidates[0] && res.candidates[0].content && res.candidates[0].content.parts && res.candidates[0].content.parts[0] && res.candidates[0].content.parts[0].text) || '';
}

const vendorPrio = (body.vendor_override ? [body.vendor_override] : cfg.vendor_priority.split(',')).map(s => s.trim()).filter(Boolean);
const maxKeysPerVendor = Number(cfg.max_keys_per_vendor_attempt) || 3;
const maxTotal = Number(cfg.max_total_attempts) || 12;
const waitKeys = Number(cfg.wait_ms_between_keys) || 1500;
const waitVendors = Number(cfg.wait_ms_between_vendors) || 3000;
const wait429 = Number(cfg.wait_ms_on_429) || 5000;
const timeoutMs = Number(cfg.request_timeout_ms) || 25000;
const temperature = Number(cfg.default_temperature) || 0.2;
const maxTokens = Number(cfg.default_max_tokens) || 500;

const sys = body.system_prompt || 'Return ONLY a JSON object.';
const usr = 'Input:\\n' + JSON.stringify(body.user_input || {}) + '\\n\\nReturn ONLY a JSON object with keys: ' + (body.expected_keys || []).join(', ');

const attemptsLog = [];
let attempts = 0;

outer: for (const vendor of vendorPrio) {
  const rawKeys = (cfg[`${vendor}_keys`] || '').split(',').map(s => s.trim()).filter(Boolean);
  if (!rawKeys.length) { attemptsLog.push({ vendor, skipped: 'no keys' }); continue; }
  const tries = pickN(rawKeys, maxKeysPerVendor);
  const model = body.model_override || cfg[`model_${vendor}`];
  if (!model) { attemptsLog.push({ vendor, skipped: 'no model' }); continue; }
  for (const key of tries) {
    if (attempts >= maxTotal) break outer;
    attempts++;
    try {
      const raw = vendor === 'gemini'
        ? await callGemini.call(this, key, model, sys, usr, { temperature, max_tokens: maxTokens, timeout_ms: timeoutMs })
        : await callOpenAICompat.call(this, vendor, key, model, sys, usr, { temperature, max_tokens: maxTokens, timeout_ms: timeoutMs });
      if (!raw) { attemptsLog.push({ vendor, key_preview: key.slice(0,6), attempt: attempts, error: 'empty response' }); await sleep(waitKeys); continue; }
      const m = raw.match(/\\{[\\s\\S]*\\}/);
      let parsed = null;
      try { if (m) parsed = JSON.parse(m[0]); } catch (e) {}
      attemptsLog.push({ vendor, key_preview: key.slice(0,6), attempt: attempts, ok: true });
      return [{ json: { ok: true, parsed, raw_output: raw, vendor_used: vendor, model_used: model, total_attempts: attempts, attempts_log: attemptsLog } }];
    } catch (e) {
      const msg = (e && e.message) || String(e);
      attemptsLog.push({ vendor, key_preview: key.slice(0,6), attempt: attempts, error: msg.slice(0, 200) });
      const is429 = /429|rate.?limit|too many requests/i.test(msg);
      await sleep(is429 ? wait429 : waitKeys);
    }
  }
  await sleep(waitVendors);
}

return [{ json: { ok: false, error: 'all vendors exhausted', total_attempts: attempts, attempts_log: attemptsLog } }];
"""


def build_pool_sub_workflow():
    return {
        "name": "MIRAYA-SUB-llm-call-pool",
        "nodes": [
            _webhook("Hook", "miraya-sub-llm-call-pool", 0, 300),
            {
                "parameters": {
                    "method": "POST",
                    "url": f"{N8N_BASE}/webhook/miraya-config-llm-pool",
                    "sendBody": True, "specifyBody": "json", "jsonBody": "={{ '{}' }}",
                    "options": {"timeout": 10000, "retry": {"retry": True, "maxTries": 3, "waitBetweenTries": 2000}},
                },
                "id": _id(), "name": "Fetch config",
                "type": "n8n-nodes-base.httpRequest", "typeVersion": 4.2,
                "position": [250, 300],
                "retryOnFail": True, "maxTries": 3, "waitBetweenTries": 2000,
            },
            _code("Pool call", POOL_CALLER_JS, 500, 300),
            _respond("Respond", 750, 300, "={{ $json }}"),
        ],
        "connections": {
            "Hook":         {"main": [[{"node": "Fetch config", "type": "main", "index": 0}]]},
            "Fetch config": {"main": [[{"node": "Pool call", "type": "main", "index": 0}]]},
            "Pool call":    {"main": [[{"node": "Respond", "type": "main", "index": 0}]]},
        },
        "settings": {"executionOrder": "v1"},
    }


# ─── Deploy ────────────────────────────────────────────────────────────

def deploy(wf):
    findings = lint_workflow(wf)
    if any(f[0] == ERR for f in findings):
        print(f"❌ LINT — {wf['name']}")
        print(format_findings(findings))
        return None
    r = requests.post(f"{N8N_BASE}/api/v1/workflows", headers=HEADERS, json=wf)
    if r.status_code != 200:
        print(f"❌ DEPLOY — {wf['name']}: {r.status_code} {r.text[:200]}")
        return None
    wid = r.json().get("id")
    print(f"✅ {wid}  {wf['name']}")
    # tag MIRAYA + MIRAYA-SUB
    tags_resp = requests.get(f"{N8N_BASE}/api/v1/tags?limit=100", headers=HEADERS).json()
    tmap = {t["name"]: t["id"] for t in tags_resp.get("data", [])}
    payload = [{"id": tmap[n]} for n in ["MIRAYA", "MIRAYA-SUB"] if n in tmap]
    requests.put(f"{N8N_BASE}/api/v1/workflows/{wid}/tags", headers=HEADERS, json=payload)
    requests.post(f"{N8N_BASE}/api/v1/workflows/{wid}/activate", headers=HEADERS)
    return wid


def main():
    cfg_id = deploy(build_config_workflow())
    pool_id = deploy(build_pool_sub_workflow())
    print(f"\nDeployed:")
    print(f"  config: {cfg_id}")
    print(f"  pool:   {pool_id}")
    return cfg_id, pool_id


if __name__ == "__main__":
    main()
