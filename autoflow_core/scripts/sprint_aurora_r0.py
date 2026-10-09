"""Builds + deploys MIRAYA-AURORA-R0-TelegramRouter — the Aurora R0 workflow.

R0 = plumbing prove: Telegram in → router → 12-employee skeleton replies → Mongo log.
Design spec: autoflow_core/playbooks/aurora_r0_design.md (5 decisions LOCKED 2026-05-19).

Group chat ID MUST be set in autoflow_core/secrets/.env:
    AURORA_GROUP_TG_ID=<numeric>   # negative for groups, e.g. -1003399716516

Run:
    python3 autoflow_core/scripts/sprint_aurora_r0.py              # build + lint + deploy (INACTIVE)
    python3 autoflow_core/scripts/sprint_aurora_r0.py --activate   # also activate after deploy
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

GROUP_TG_ID = os.getenv("AURORA_GROUP_TG_ID", "PLACEHOLDER_GROUP_TG_ID")

CRED = {
    "telegram_main": {"id": "T8XHKGUOBWGEgp01", "name": "telegram-sma-v2"},
    "mongodb":       {"id": "ZId1p3cgYHjx3EM3", "name": "MongoDB account"},
}

LLM_POOL_WEBHOOK = f"{N8N_BASE}/webhook/miraya-sub-llm-call-pool"
MONGO_INSERT_WEBHOOK = f"{N8N_BASE}/webhook/miraya-sub-mongo-raw-insert"

EMPLOYEE_TAGS = [
    "aurora_self", "scout_in", "scout_us", "scorer", "intel",
    "drafter_in", "drafter_us", "sequencer", "replier", "signal",
    "creator_matcher", "analyst",
]

EMPLOYEE_REPLIES = {
    "aurora_self":     "👋 Aurora yahaan — routing brain hoon. Tu kis employee se baat karna chahta? `/help` dekh.",
    "scout_in":        "🇮🇳 Scout-IN — abhi soya hoon. R1 (Week 1) mein zinda hounga. Tab tak Inc42/Entrackr manually dekh le.",
    "scout_us":        "🌍 Scout-US — R1 wait. Product Hunt + HN khud check kar.",
    "scorer":          "📊 Scorer — R1 mein leads ko GREEN/YELLOW/RED rate karunga.",
    "intel":           "🔬 Intel — R2 mein LinkedIn deep-dive aayega.",
    "drafter_in":      "✍️ Drafter-IN (Sanika voice) — R2 mein drafts shuru.",
    "drafter_us":      "✍️ Drafter-US (witty/casual) — R2 mein DMs likhna shuru.",
    "sequencer":       "📅 Sequencer — R3 mein follow-ups schedule karunga.",
    "replier":         "💬 Replier — R3 mein incoming replies classify karunga.",
    "signal":          "🚨 Signal agent — R4 mein real-time Twitter watch shuru.",
    "creator_matcher": "🎬 Creator Matcher — R5 (Month 2). 10-creator roster embeddings ready hai already (TUC 2.2).",
    "analyst":         "📈 Analyst — R6 (Month 3). Weekly retro dega.",
}

ROUTER_SYSTEM_PROMPT = (
    "You are Aurora — the routing brain of Miraya AI. Miraya has 12 AI employees:\n"
    "- aurora_self: meta/self queries (\"kaise ho?\", \"kaun ho tum?\")\n"
    "- scout_in: Indian D2C/SaaS leads harvest\n"
    "- scout_us: US/Global AI/SaaS leads harvest\n"
    "- scorer: lead grading (GREEN/YELLOW/RED, hot/warm/skip)\n"
    "- intel: deep research on a hot lead (LinkedIn posts, news)\n"
    "- drafter_in: Sanika-voice Indian brand pitches\n"
    "- drafter_us: casual US AI/SaaS founder DMs\n"
    "- sequencer: follow-up scheduling\n"
    "- replier: reply classification + draft response\n"
    "- signal: real-time Twitter/LinkedIn watch\n"
    "- creator_matcher: match creators to a brand\n"
    "- analyst: weekly metrics + retro\n\n"
    "Classify the user's message to EXACTLY ONE tag. If ambiguous, default to aurora_self.\n"
    "Return strict JSON only with keys employee_tag (string, one of the 12 above), "
    "intent (short string), confidence (number 0-1). Example: "
    '{"employee_tag":"scout_in","intent":"harvest leads","confidence":0.9}'
)


def _id():
    return uuid.uuid4().hex[:10]


def _telegram_trigger(name, x, y):
    return {
        "parameters": {
            "updates": ["message", "callback_query"],
            "additionalFields": {},
        },
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.telegramTrigger", "typeVersion": 1.2,
        "webhookId": str(uuid.uuid4()),
        "position": [x, y],
        "credentials": {"telegramApi": CRED["telegram_main"]},
    }


def _telegram_send(name, x, y):
    return {
        "parameters": {
            "chatId": "={{ $json.chat_id }}",
            "text": "={{ $json.reply_text }}",
            "additionalFields": {
                "parse_mode": "Markdown",
            },
        },
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.telegram", "typeVersion": 1.2,
        "position": [x, y],
        "credentials": {"telegramApi": CRED["telegram_main"]},
        "retryOnFail": True,
        "maxTries": 3,
        "waitBetweenTries": 3000,
    }


def _if_allowlist(name, x, y):
    # NOTE: closing "}}" is a separate regular string — f-string would collapse }} → }
    cond = (
        "={{ String($json.message?.chat?.id ?? $json.callback_query?.message?.chat?.id)"
        f" === '{GROUP_TG_ID}'"
        " }}"
    )
    return {
        "parameters": {
            "conditions": {
                "options": {"caseSensitive": True, "leftValue": "", "typeValidation": "loose"},
                "conditions": [{
                    "id": _id(),
                    "leftValue": cond,
                    "rightValue": True,
                    "operator": {"type": "boolean", "operation": "true", "singleValue": True},
                }],
                "combinator": "and",
            },
            "options": {},
        },
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.if", "typeVersion": 2.2,
        "position": [x, y],
    }


def _set(name, assignments, x, y):
    """Set node typeVersion 3.4 — assignments = list of (name, value_expr)."""
    return {
        "parameters": {
            "assignments": {
                "assignments": [
                    {"id": _id(), "name": n, "value": v, "type": "string"}
                    for n, v in assignments
                ],
            },
            "options": {},
        },
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.set", "typeVersion": 3.4,
        "position": [x, y],
    }


def _switch_kind(name, x, y):
    return {
        "parameters": {
            "rules": {
                "values": [
                    {
                        "conditions": {
                            "options": {"caseSensitive": True, "typeValidation": "loose"},
                            "conditions": [{
                                "id": _id(),
                                "leftValue": "={{ $json.kind }}",
                                "rightValue": "command",
                                "operator": {"type": "string", "operation": "equals"},
                            }],
                            "combinator": "and",
                        },
                        "outputKey": "command",
                    },
                    {
                        "conditions": {
                            "options": {"caseSensitive": True, "typeValidation": "loose"},
                            "conditions": [{
                                "id": _id(),
                                "leftValue": "={{ $json.kind }}",
                                "rightValue": "callback",
                                "operator": {"type": "string", "operation": "equals"},
                            }],
                            "combinator": "and",
                        },
                        "outputKey": "callback",
                    },
                    {
                        "conditions": {
                            "options": {"caseSensitive": True, "typeValidation": "loose"},
                            "conditions": [{
                                "id": _id(),
                                "leftValue": "={{ $json.kind }}",
                                "rightValue": "natural",
                                "operator": {"type": "string", "operation": "equals"},
                            }],
                            "combinator": "and",
                        },
                        "outputKey": "natural",
                    },
                ],
            },
            "options": {},
        },
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.switch", "typeVersion": 3.2,
        "position": [x, y],
    }


def _switch_slash(name, x, y):
    cmds = [("/brief", "brief"), ("/queue", "queue"), ("/draft", "draft"),
            ("/status", "status"), ("/help", "help")]
    rules = []
    for cmd, key in cmds:
        rules.append({
            "conditions": {
                "options": {"caseSensitive": False, "typeValidation": "loose"},
                "conditions": [{
                    "id": _id(),
                    "leftValue": "={{ (($json.text || '').trim().split(/\\s+/)[0] || '').replace(/@.*$/, '').toLowerCase() }}",
                    "rightValue": cmd,
                    "operator": {"type": "string", "operation": "equals"},
                }],
                "combinator": "and",
            },
            "outputKey": key,
        })
    return {
        "parameters": {
            "rules": {"values": rules},
            "fallbackOutput": 5,  # index 5 = LLM_Route for unrecognized commands
            "options": {},
        },
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.switch", "typeVersion": 3.2,
        "position": [x, y],
    }


def _switch_employee(name, x, y):
    rules = []
    for tag in EMPLOYEE_TAGS:
        rules.append({
            "conditions": {
                "options": {"caseSensitive": True, "typeValidation": "loose"},
                "conditions": [{
                    "id": _id(),
                    "leftValue": "={{ $json.employee_tag }}",
                    "rightValue": tag,
                    "operator": {"type": "string", "operation": "equals"},
                }],
                "combinator": "and",
            },
            "outputKey": tag,
        })
    return {
        "parameters": {
            "rules": {"values": rules},
            "fallbackOutput": 0,  # fallback to first output (aurora_self)
            "options": {},
        },
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.switch", "typeVersion": 3.2,
        "position": [x, y],
    }


def _mongo_find(name, collection, query_expr, limit, x, y):
    return {
        "parameters": {
            "operation": "find",
            "collection": collection,
            "query": query_expr,
            "limit": limit,
            "options": {},
        },
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.mongoDb", "typeVersion": 1,
        "position": [x, y],
        "credentials": {"mongoDb": CRED["mongodb"]},
        "continueOnFail": True,
        "alwaysOutputData": True,
    }


def _code(name, js, x, y):
    return {
        "parameters": {"jsCode": js},
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.code", "typeVersion": 2,
        "position": [x, y],
    }


def _http_call(name, url, body_expr, x, y, continue_on_fail=False, timeout_ms=8000):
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


def _reply_set(name, employee_tag, reply_text, x, y):
    return _set(name, [
        ("reply_text", reply_text),
        ("reply_markup", ""),
        ("employee_tag", employee_tag),
        ("chat_id", "={{ $json.chat_id || $('Set_NormalizePayload').item.json.chat_id }}"),
        ("user_id", "={{ $json.user_id || $('Set_NormalizePayload').item.json.user_id }}"),
        ("user_name", "={{ $json.user_name || $('Set_NormalizePayload').item.json.user_name }}"),
        ("raw_update_id", "={{ $json.raw_update_id || $('Set_NormalizePayload').item.json.raw_update_id }}"),
        ("ts_iso", "={{ $json.ts_iso || $('Set_NormalizePayload').item.json.ts_iso }}"),
        ("kind", "={{ $('Set_NormalizePayload').item.json.kind }}"),
        ("intent", "={{ $json.intent || '' }}"),
        ("confidence", "={{ $json.confidence || '' }}"),
        ("router_vendor", "={{ $json.router_vendor || '' }}"),
        ("router_model", "={{ $json.router_model || '' }}"),
    ], x, y)


def build_aurora_r0():
    nodes = []

    # ── Trigger ─
    nodes.append(_telegram_trigger("Trigger_Telegram", 0, 300))

    # ── Allowlist filter ─
    nodes.append(_if_allowlist("Filter_AllowList", 250, 300))

    # ── Normalize ─
    nodes.append(_set("Set_NormalizePayload", [
        ("kind", "={{ $json.callback_query ? 'callback' : ($json.message?.text?.startsWith('/') ? 'command' : 'natural') }}"),
        ("text", "={{ $json.callback_query?.data ?? $json.message?.text ?? '' }}"),
        ("chat_id", "={{ String($json.callback_query?.message?.chat?.id ?? $json.message?.chat?.id) }}"),
        ("user_id", "={{ String($json.callback_query?.from?.id ?? $json.message?.from?.id) }}"),
        ("user_name", "={{ $json.callback_query?.from?.username ?? $json.message?.from?.username ?? '' }}"),
        ("raw_update_id", "={{ $json.update_id }}"),
        ("ts_iso", "={{ $now.toISO() }}"),
    ], 500, 300))

    # ── Kind switch ─
    nodes.append(_switch_kind("Switch_KindRouter", 750, 300))

    # ── Branch I: slash commands ─
    nodes.append(_switch_slash("Switch_SlashCmd", 1000, 100))
    slash_replies = [
        ("Build_QueueReply",  "drafter_in",  "📭 Queue empty.\n\nReview queue Drafter (R2) ke saath aayega.\nTab tak `/draft` se sample test kar."),
        ("Build_DraftReply",  "drafter_in",  "✍️ Drafter R0 stub.\n\nR2 mein real drafts. Abhi sirf ye log ho gaya MongoDB mein."),
        ("Build_StatusReply", "scout_in",    "🔍 Status lookup R0 mein stub hai. R1 (Scout) live hone ke baad real lead lookup chalega."),
        ("Build_HelpReply",   "aurora_self", "🤖 *Aurora — commands:*\n`/brief` daily digest\n`/queue` review queue\n`/draft` test draft\n`/status [lead]` lead status\n`/help` ye message\n\nNatural language bhi bol — example: `Kitne replies aaye is hafte?`"),
    ]
    for i, (n, tag, msg) in enumerate(slash_replies):
        nodes.append(_reply_set(n, tag, msg, 1250, 150 + i * 100))

    # ── /brief: live MongoDB query → Code formatter (replaces R0 stub) ─
    today_query = (
        "={{ JSON.stringify({ scouted_at: { $gte: $now.startOf('day').toISO() } }) }}"
    )
    nodes.append(_mongo_find("Query_BriefLeads", "scout_leads", today_query, 10, 1250, -100))

    brief_js = r"""
const allItems = $input.all();
const today = new Date().toISOString().slice(0, 10);
// filter items that are actual lead docs (have fit_score field)
const leads = allItems.filter(i => i.json && typeof i.json.fit_score === 'number');
leads.sort((a, b) => (b.json.fit_score || 0) - (a.json.fit_score || 0));
const total = leads.length;

let brief = '🟢 *Aurora — Daily Brief*\n\n';
brief += `📊 *Leads scouted today: ${total}*\n`;
if (total > 0) {
  const top = leads[0].json;
  brief += `🏆 Top: *${top.company_name || '?'}* (${top.category || '?'}) — ${top.fit_score}/10\n`;
  if (total > 1) {
    brief += '\n*Top leads:*\n';
    leads.slice(0, 3).forEach((l, idx) => {
      const d = l.json;
      brief += `${idx + 1}. ${d.company_name || '?'} — ${d.fit_score}/10 (${d.category || '?'})\n`;
    });
  }
} else {
  brief += '_Aaj koi naya lead nahi. Scout-IN feeds quiet hain._\n';
}
brief += '\n💼 0 drafts pending (R2) | 0 replies (R3)';

const ctx = $('Set_NormalizePayload').first().json;
return [{ json: {
  reply_text: brief,
  reply_markup: '',
  employee_tag: 'aurora_self',
  chat_id: ctx.chat_id,
  user_id: ctx.user_id,
  user_name: ctx.user_name,
  raw_update_id: ctx.raw_update_id,
  ts_iso: ctx.ts_iso,
  kind: ctx.kind,
  intent: 'brief',
  confidence: '1',
  router_vendor: '',
  router_model: '',
}}];
"""
    nodes.append(_code("Build_BriefReply", brief_js, 1500, -100))

    # ── Branch II: callback handler ─
    callback_js = """
const [action, ...rest] = ($json.text || '').split(':');
const payload = rest.join(':');

const statusMap = { approve_draft: 'approved', skip_draft: 'skipped' };
const newStatus = statusMap[action] || null;
const shortRef = payload.split('/').pop().slice(0, 40) || payload.slice(0, 40);

const replyMap = {
  approve_draft: `✅ Draft approved — *${shortRef}*. Lead marked approved. Sanika can now send.`,
  skip_draft:    `❌ Draft skipped — *${shortRef}*. Lead marked skipped.`,
};
const replyText = replyMap[action] || `🟢 Callback received: ${action}. Logged.`;

return [{ json: {
  reply_text: replyText,
  reply_markup: '',
  employee_tag: 'aurora_self',
  callback_action: action,
  callback_payload: payload,
  new_lead_status: newStatus,
  lead_url: payload,
  chat_id: $json.chat_id,
  user_id: $json.user_id,
  user_name: $json.user_name,
  raw_update_id: $json.raw_update_id,
  ts_iso: $json.ts_iso,
  kind: 'callback',
  intent: action,
  confidence: 1,
  router_vendor: '',
  router_model: '',
}}];
"""
    nodes.append(_code("Callback_Handler", callback_js, 1000, 700))

    # ── Approval status updater (runs in parallel with Send + Log for approve/skip) ─
    # IF new_lead_status is set → update scout_leads in MongoDB
    approval_if = {
        "parameters": {
            "conditions": {
                "options": {"caseSensitive": True, "leftValue": "", "typeValidation": "loose"},
                "conditions": [{
                    "id": _id(),
                    "leftValue": "={{ $json.new_lead_status }}",
                    "rightValue": "",
                    "operator": {"type": "string", "operation": "notEquals"},
                }],
                "combinator": "and",
            },
            "options": {},
        },
        "id": _id(), "name": "Check_IsApprovalCallback",
        "type": "n8n-nodes-base.if", "typeVersion": 2.2,
        "position": [1250, 900],
    }
    nodes.append(approval_if)

    update_lead = {
        "parameters": {
            "operation": "update",
            "collection": "scout_leads",
            "updateKey": "url",
            "options": {},
        },
        "id": _id(), "name": "Update_LeadStatus",
        "type": "n8n-nodes-base.mongoDb", "typeVersion": 1,
        "position": [1500, 800],
        "credentials": {"mongoDb": CRED["mongodb"]},
        "continueOnFail": True,
    }
    # Pass url + status as the item for the update node
    # n8n Set node to reshape item for MongoDB update
    reshape_for_update = _set("Set_LeadUpdatePayload", [
        ("url", "={{ $json.lead_url }}"),
        ("status", "={{ $json.new_lead_status }}"),
        ("approved_by", "={{ $json.user_name }}"),
        ("approved_at", "={{ $json.ts_iso }}"),
    ], 1500, 850)
    nodes.append(reshape_for_update)
    nodes.append(update_lead)

    # ── Branch III: LLM router ─
    llm_body = (
        '={{ JSON.stringify({'
        f' system_prompt: {json.dumps(ROUTER_SYSTEM_PROMPT)},'
        ' user_input: { message: $json.text, sender: $json.user_name },'
        ' expected_keys: ["employee_tag","intent","confidence"],'
        ' vendor_override: "cerebras",'
        ' model_override: "llama3.1-8b"'
        ' }) }}'
    )
    nodes.append(_http_call("LLM_Route", LLM_POOL_WEBHOOK, llm_body, 1000, 1100, timeout_ms=8000))

    nodes.append(_set("Set_RouterResult", [
        ("employee_tag", "={{ $json.parsed?.employee_tag || 'aurora_self' }}"),
        ("intent", "={{ $json.parsed?.intent || 'unknown' }}"),
        ("confidence", "={{ String(Number($json.parsed?.confidence ?? 0)) }}"),
        ("router_vendor", "={{ $json.vendor_used || '' }}"),
        ("router_model", "={{ $json.model_used || '' }}"),
        ("text", "={{ $('Set_NormalizePayload').item.json.text }}"),
        ("chat_id", "={{ $('Set_NormalizePayload').item.json.chat_id }}"),
        ("user_id", "={{ $('Set_NormalizePayload').item.json.user_id }}"),
        ("user_name", "={{ $('Set_NormalizePayload').item.json.user_name }}"),
        ("ts_iso", "={{ $('Set_NormalizePayload').item.json.ts_iso }}"),
        ("raw_update_id", "={{ String($('Set_NormalizePayload').item.json.raw_update_id) }}"),
    ], 1250, 1100))

    nodes.append(_switch_employee("Switch_EmployeeTag", 1500, 1100))

    for i, tag in enumerate(EMPLOYEE_TAGS):
        nodes.append(_reply_set(f"Reply_{tag}", tag, EMPLOYEE_REPLIES[tag], 1750, 800 + i * 100))

    # ── Action layer ─
    nodes.append(_telegram_send("Send_TelegramReply", 2050, 600))

    mongo_body = (
        '={{ JSON.stringify({'
        ' collection: "aurora_conversations",'
        ' source: "MIRAYA-AURORA-R0-TelegramRouter",'
        ' doc: {'
        '   raw_update_id: Number($json.raw_update_id) || $json.raw_update_id,'
        '   chat_id: $json.chat_id,'
        '   user_id: $json.user_id,'
        '   user_name: $json.user_name,'
        '   kind: $json.kind,'
        '   inbound_text: $(\"Set_NormalizePayload\").item.json.text,'
        '   employee_tag: $json.employee_tag,'
        '   intent: $json.intent,'
        '   confidence: $json.confidence,'
        '   router_vendor: $json.router_vendor,'
        '   router_model: $json.router_model,'
        '   reply_text: $json.reply_text,'
        '   ts_iso: $json.ts_iso'
        ' }'
        ' }) }}'
    )
    nodes.append(_http_call("Log_MongoConversation", MONGO_INSERT_WEBHOOK, mongo_body, 2050, 800,
                            continue_on_fail=True, timeout_ms=5000))

    # ── Unauthorized branch ─
    nodes.append(_set("Set_UnauthPayload", [
        ("reply_text", "⛔ Aurora is private to Miraya founders. Aapka chat_id log ho gaya."),
        ("reply_markup", ""),
        ("employee_tag", "unauthorized"),
        ("chat_id", "={{ String($json.message?.chat?.id ?? $json.callback_query?.message?.chat?.id) }}"),
        ("user_id", "={{ String($json.message?.from?.id ?? $json.callback_query?.from?.id) }}"),
        ("user_name", "={{ $json.message?.from?.username ?? $json.callback_query?.from?.username ?? '' }}"),
        ("raw_update_id", "={{ String($json.update_id) }}"),
        ("ts_iso", "={{ $now.toISO() }}"),
        ("kind", "unauthorized"),
        ("intent", ""),
        ("confidence", ""),
        ("router_vendor", ""),
        ("router_model", ""),
    ], 500, 700))

    # ── Connections ─
    # Reply nodes (5a-5e + callback + 12 employee replies + unauth) all fan out → [Send, Log]
    reply_node_names = [n for n, _, _ in slash_replies] + ["Build_BriefReply", "Callback_Handler"] \
        + [f"Reply_{t}" for t in EMPLOYEE_TAGS] + ["Set_UnauthPayload"]

    conns = {
        "Trigger_Telegram": {"main": [[{"node": "Filter_AllowList", "type": "main", "index": 0}]]},
        "Filter_AllowList": {"main": [
            [{"node": "Set_NormalizePayload", "type": "main", "index": 0}],   # true
            [{"node": "Set_UnauthPayload", "type": "main", "index": 0}],      # false
        ]},
        "Set_NormalizePayload": {"main": [[{"node": "Switch_KindRouter", "type": "main", "index": 0}]]},
        "Switch_KindRouter": {"main": [
            [{"node": "Switch_SlashCmd", "type": "main", "index": 0}],     # command
            [{"node": "Callback_Handler", "type": "main", "index": 0}],     # callback
            [{"node": "LLM_Route", "type": "main", "index": 0}],            # natural
        ]},
        # SlashCmd outputs: 5 named + 1 fallback (extra) → LLM_Route
        "Switch_SlashCmd": {"main": [
            [{"node": "Query_BriefLeads", "type": "main", "index": 0}],
            [{"node": "Build_QueueReply", "type": "main", "index": 0}],
            [{"node": "Build_DraftReply", "type": "main", "index": 0}],
            [{"node": "Build_StatusReply", "type": "main", "index": 0}],
            [{"node": "Build_HelpReply", "type": "main", "index": 0}],
            [{"node": "LLM_Route", "type": "main", "index": 0}],   # default
        ]},
        "Query_BriefLeads": {"main": [[{"node": "Build_BriefReply", "type": "main", "index": 0}]]},
        "LLM_Route": {"main": [[{"node": "Set_RouterResult", "type": "main", "index": 0}]]},
        "Set_RouterResult": {"main": [[{"node": "Switch_EmployeeTag", "type": "main", "index": 0}]]},
        "Switch_EmployeeTag": {"main": [
            [{"node": f"Reply_{tag}", "type": "main", "index": 0}] for tag in EMPLOYEE_TAGS
        ]},
    }
    # Every reply node fans out to BOTH Send and Log (parallel pattern from playbook §1)
    for rn in reply_node_names:
        conns[rn] = {"main": [[
            {"node": "Send_TelegramReply", "type": "main", "index": 0},
            {"node": "Log_MongoConversation", "type": "main", "index": 0},
        ]]}

    # Callback_Handler additionally fans to approval check (3-way parallel)
    conns["Callback_Handler"]["main"][0].append(
        {"node": "Check_IsApprovalCallback", "type": "main", "index": 0}
    )
    conns["Check_IsApprovalCallback"] = {"main": [
        [{"node": "Set_LeadUpdatePayload", "type": "main", "index": 0}],  # true
        [],  # false — terminal
    ]}
    conns["Set_LeadUpdatePayload"] = {"main": [[
        {"node": "Update_LeadStatus", "type": "main", "index": 0}
    ]]}

    return {
        "name": "MIRAYA-AURORA-R0-TelegramRouter",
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


def update_existing(workflow_id, workflow):
    """PUT updated nodes/connections into an existing workflow, preserving activation."""
    if not _lint(workflow):
        return None
    existing = requests.get(f"{N8N_BASE}/api/v1/workflows/{workflow_id}", headers=HEADERS).json()
    payload = {
        "name": existing.get("name", workflow.get("name")),
        "nodes": workflow["nodes"],
        "connections": workflow["connections"],
        "settings": workflow.get("settings", {}),
        "staticData": existing.get("staticData"),
    }
    r = requests.put(f"{N8N_BASE}/api/v1/workflows/{workflow_id}", headers=HEADERS, json=payload)
    if r.status_code != 200:
        print(f"❌ UPDATE — {r.status_code} {r.text[:300]}")
        return None
    active = r.json().get("active", False)
    print(f"✅ updated {workflow_id}  active={active}")
    return workflow_id


def _tag(wid):
    tags_resp = requests.get(f"{N8N_BASE}/api/v1/tags?limit=100", headers=HEADERS).json()
    tag_map = {t["name"]: t["id"] for t in tags_resp.get("data", [])}
    payload = [{"id": tag_map[n]} for n in ["MIRAYA", "MIRAYA-AURORA", "R0"] if n in tag_map]
    requests.put(f"{N8N_BASE}/api/v1/workflows/{wid}/tags", headers=HEADERS, json=payload)


def main():
    activate = "--activate" in sys.argv
    update_id = None
    for arg in sys.argv[1:]:
        if arg.startswith("--update="):
            update_id = arg.split("=", 1)[1]

    if GROUP_TG_ID.startswith("PLACEHOLDER_"):
        if activate:
            print("❌ Cannot --activate: AURORA_GROUP_TG_ID not set in .env.")
            sys.exit(1)
        print("⚠️  Deploying with placeholder group chat ID. Allowlist will block ALL users.")
        print("   Set AURORA_GROUP_TG_ID in autoflow_core/secrets/.env, then re-deploy.")

    wf = build_aurora_r0()
    if update_id:
        wid = update_existing(update_id, wf)
    else:
        wid = deploy(wf, activate=activate)
    if not wid:
        sys.exit(1)
    print(f"\nAurora R0 workflow ID: {wid}")
    print(f"Webhook is internal (Telegram Trigger). Activate from n8n UI or rerun with --activate.")


if __name__ == "__main__":
    main()
