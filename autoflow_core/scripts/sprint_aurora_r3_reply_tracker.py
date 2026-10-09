"""Builds + deploys MIRAYA-AURORA-R3-ReplyTracker workflow.

TUC-1.3a: Gmail Trigger polls inbox every 15min for new messages,
           stores raw thread to MongoDB aurora_email_threads.
TUC-1.3b: ai_classify sub-workflow → intent tag stored back to MongoDB.
TUC-1.3c: IF positive intent → Telegram alert to founders group.

Run:
    python3 autoflow_core/scripts/sprint_aurora_r3_reply_tracker.py
    python3 autoflow_core/scripts/sprint_aurora_r3_reply_tracker.py --activate
    python3 autoflow_core/scripts/sprint_aurora_r3_reply_tracker.py --update=<workflow_id>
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
MONGO_INSERT_WEBHOOK = f"{N8N_BASE}/webhook/miraya-sub-mongo-raw-insert"
AI_CLASSIFY_WEBHOOK  = f"{N8N_BASE}/webhook/miraya-sub-ai-classify"

CRED = {
    "gmail":    {"id": "0xw98Me4cxVpnw7X", "name": "Klickbae8 Gmail"},
    "telegram": {"id": "T8XHKGUOBWGEgp01", "name": "telegram-sma-v2"},
    "mongodb":  {"id": "ZId1p3cgYHjx3EM3", "name": "MongoDB account"},
}

CLASSIFY_SYSTEM_PROMPT = (
    "You are a reply intent classifier for an influencer marketing agency (Miraya Media House).\n\n"
    "Classify the email reply into EXACTLY ONE of these intent labels:\n"
    "- interested: positive, wants to learn more, asks for call/demo/deck\n"
    "- not_interested: declines, unsubscribes, or says not relevant\n"
    "- auto_reply: OOO/vacation/automated response\n"
    "- question: asks a clarifying question without clear buy signal\n"
    "- neutral: no clear intent, vague acknowledgment\n\n"
    "Return strict JSON only:\n"
    '{"label": "<intent>", "confidence": <0-1>, "reason": "<one line>"}'
)

POSITIVE_INTENTS = ["interested", "question"]


def _id():
    return uuid.uuid4().hex[:10]


def _gmail_trigger(name, x, y):
    return {
        "parameters": {
            "pollTimes": {
                "item": [{"mode": "everyX", "value": 15, "unit": "minutes"}]
            },
            "filters": {},
            "options": {
                "dataPropertyAttachmentsBinaryProperties": "attachment_",
                "downloadAttachments": False,
            },
            "simple": True,
        },
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.gmailTrigger", "typeVersion": 1.2,
        "position": [x, y],
        "credentials": {"gmailOAuth2": CRED["gmail"]},
        "continueOnFail": True,
    }


def _split_batches(name, x, y):
    return {
        "parameters": {"batchSize": 1, "options": {}},
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.splitInBatches", "typeVersion": 3,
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


def _if(name, left_expr, operator, right_value, x, y):
    return {
        "parameters": {
            "conditions": {
                "options": {"caseSensitive": False, "typeValidation": "loose"},
                "conditions": [{
                    "id": _id(),
                    "leftValue": left_expr,
                    "rightValue": right_value,
                    "operator": {"type": "string", "operation": operator},
                }],
                "combinator": "and",
            },
            "options": {},
        },
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.if", "typeVersion": 2.2,
        "position": [x, y],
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


def _telegram_send(name, chat_id_expr, text_expr, x, y):
    return {
        "parameters": {
            "chatId": chat_id_expr,
            "text": text_expr,
            "additionalFields": {"parse_mode": "Markdown"},
        },
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.telegram", "typeVersion": 1.2,
        "position": [x, y],
        "credentials": {"telegramApi": CRED["telegram"]},
        "continueOnFail": True,
    }


# ── JavaScript ──────────────────────────────────────────────────────────────

NORMALIZE_EMAIL_JS = r"""
const msg = $json;

// Extract core fields from Gmail trigger output
const messageId  = msg.id || msg.threadId || '';
const threadId   = msg.threadId || messageId;
const subject    = msg.subject || '';
const fromRaw    = msg.from || '';
const toRaw      = msg.to || '';
const snippet    = msg.snippet || '';
const bodyText   = msg.text || msg.bodyText || msg.body || snippet || '';
const dateStr    = msg.date || msg.internalDate || new Date().toISOString();
const labelIds   = msg.labelIds || [];
const inReplyTo  = msg.inReplyTo || msg.headers?.['in-reply-to'] || '';

// Parse sender
const fromMatch = fromRaw.match(/^(?:"?([^"<]*)"?\s*)?<?([^>]+)>?$/);
const fromName  = fromMatch?.[1]?.trim() || '';
const fromEmail = fromMatch?.[2]?.trim() || fromRaw.trim();

// Is this a reply to an outreach email?
const isReply = subject.toLowerCase().startsWith('re:') || !!inReplyTo;

return [{ json: {
  message_id:  messageId,
  thread_id:   threadId,
  subject,
  from_email:  fromEmail,
  from_name:   fromName,
  to:          toRaw,
  snippet,
  body_text:   bodyText.slice(0, 2000),   // cap at 2k chars for classify
  date_str:    dateStr,
  label_ids:   labelIds,
  is_reply:    isReply,
  in_reply_to: inReplyTo,
  received_at: new Date().toISOString(),
  intent:      null,
  intent_confidence: null,
  intent_reason: null,
}}];
"""

FILTER_REPLIES_JS = r"""
// Only process actual replies, skip newsletters/cold inbound/own sent
const items = $input.all().filter(i => {
  const d = i.json;
  if (!d || !d.message_id) return false;
  if (!d.is_reply) return false;
  // Skip if from our own account (sent mail leaking into trigger)
  const ourDomain = 'klickbae8yt@gmail.com';
  if ((d.from_email || '').toLowerCase().includes('klickbae8yt')) return false;
  return true;
});
return items;
"""

BUILD_CLASSIFY_BODY_JS = r"""
const d = $json;
return [{ json: {
  system_prompt: """ + json.dumps(CLASSIFY_SYSTEM_PROMPT) + r""",
  user_input: {
    subject:    d.subject,
    from_email: d.from_email,
    body:       d.body_text,
  },
  expected_keys: ['label', 'confidence', 'reason'],
  vendor_override: 'cerebras',
  model_override:  'llama3.1-8b',
}}];
"""

PARSE_INTENT_JS = r"""
const classifyResult = $json;
const email = $('Split_Emails').item.json;

let parsed = {};
try {
  const txt = typeof classifyResult.response === 'string'
    ? classifyResult.response
    : JSON.stringify(classifyResult);
  const match = txt.match(/\{[\s\S]*?\}/);
  if (match) parsed = JSON.parse(match[0]);
} catch(e) {}

const label      = parsed.label || 'neutral';
const confidence = parsed.confidence ?? 0;
const reason     = parsed.reason || '';

const positiveIntents = """ + json.dumps(POSITIVE_INTENTS) + r""";
const isPositive = positiveIntents.includes(label);

return [{ json: {
  ...email,
  intent:             label,
  intent_confidence:  confidence,
  intent_reason:      reason,
  is_positive_intent: isPositive,
}}];
"""

BUILD_ALERT_JS = r"""
const d = $json;
const stars = d.intent_confidence >= 0.8 ? '🔥' : d.intent_confidence >= 0.5 ? '⚡' : '💬';
const msg =
  `${stars} *Positive Reply — ${d.from_name || d.from_email}*\n` +
  `From: \`${d.from_email}\`\n` +
  `Subject: ${d.subject}\n` +
  `Intent: *${d.intent}* (${Math.round((d.intent_confidence || 0) * 100)}% confident)\n` +
  `Reason: _${d.intent_reason}_\n\n` +
  `*Preview:*\n${d.snippet || d.body_text?.slice(0, 200) || '(no preview)'}`;

return [{ json: { ...d, alert_text: msg } }];
"""


def build_reply_tracker():
    nodes = []
    conns = {}

    def link(src, dst, src_output=0, dst_input=0):
        conns.setdefault(src, {"main": []})
        while len(conns[src]["main"]) <= src_output:
            conns[src]["main"].append([])
        conns[src]["main"][src_output].append({"node": dst, "type": "main", "index": dst_input})

    # 1. Gmail Trigger — polls every 15min
    nodes.append(_gmail_trigger("Trigger_GmailPoll", 0, 300))

    # 2. Filter to only actual reply emails
    filter_node = _code("Filter_RepliesOnly", FILTER_REPLIES_JS, 250, 300, mode="runOnceForAllItems")
    nodes.append(filter_node)
    link("Trigger_GmailPoll", "Filter_RepliesOnly")

    # 3. Split one email at a time
    nodes.append(_split_batches("Split_Emails", 500, 300))
    link("Filter_RepliesOnly", "Split_Emails")

    # 4. Normalize email fields
    nodes.append(_code("Normalize_Email", NORMALIZE_EMAIL_JS, 750, 300))
    link("Split_Emails", "Normalize_Email")

    # 5. Store raw email to MongoDB (TUC-1.3a complete)
    mongo_raw_body = (
        '={{ JSON.stringify({'
        ' collection: "aurora_email_threads",'
        ' source: "MIRAYA-AURORA-R3-ReplyTracker",'
        ' doc: {'
        '   message_id: $json.message_id,'
        '   thread_id: $json.thread_id,'
        '   subject: $json.subject,'
        '   from_email: $json.from_email,'
        '   from_name: $json.from_name,'
        '   to: $json.to,'
        '   snippet: $json.snippet,'
        '   body_text: $json.body_text,'
        '   date_str: $json.date_str,'
        '   is_reply: $json.is_reply,'
        '   in_reply_to: $json.in_reply_to,'
        '   received_at: $json.received_at,'
        '   intent: null,'
        '   intent_confidence: null'
        ' }'
        ' }) }}'
    )
    nodes.append(_http_call("Store_RawEmail", MONGO_INSERT_WEBHOOK, mongo_raw_body,
                            1000, 300, continue_on_fail=True))
    link("Normalize_Email", "Store_RawEmail")

    # 6. Build classify request body
    nodes.append(_code("Build_ClassifyBody", BUILD_CLASSIFY_BODY_JS, 1250, 300))
    link("Store_RawEmail", "Build_ClassifyBody")

    # 7. Call ai_classify sub-workflow (TUC-1.3b)
    classify_body = "={{ JSON.stringify($json) }}"
    nodes.append(_http_call("Call_AiClassify", AI_CLASSIFY_WEBHOOK, classify_body,
                            1500, 300, continue_on_fail=True, timeout_ms=20000))
    link("Build_ClassifyBody", "Call_AiClassify")

    # 8. Parse intent result + merge back
    nodes.append(_code("Parse_IntentResult", PARSE_INTENT_JS, 1750, 300))
    link("Call_AiClassify", "Parse_IntentResult")

    # 9. Update MongoDB record with intent tag
    nodes.append(_mongo_update("Update_IntentTag", "aurora_email_threads", "message_id",
                               2000, 300))
    link("Parse_IntentResult", "Update_IntentTag")

    # 10. Check if positive intent (TUC-1.3c gate)
    nodes.append(_if("Check_PositiveIntent",
                     "={{ $json.is_positive_intent }}",
                     "equals", "true", 2250, 300))
    link("Update_IntentTag", "Check_PositiveIntent")

    # 11. Build alert message
    nodes.append(_code("Build_AlertMsg", BUILD_ALERT_JS, 2500, 200))
    link("Check_PositiveIntent", "Build_AlertMsg", src_output=0)  # true branch

    # 12. Send Telegram alert to founders (TUC-1.3c complete)
    nodes.append(_telegram_send(
        "Send_FounderAlert",
        GROUP_TG_ID,
        "={{ $json.alert_text }}",
        2750, 200,
    ))
    link("Build_AlertMsg", "Send_FounderAlert")

    # Loop back for next email
    link("Send_FounderAlert", "Split_Emails")
    link("Check_PositiveIntent", "Split_Emails", src_output=1)  # false branch → next

    return {
        "name": "MIRAYA-AURORA-R3-ReplyTracker",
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
    payload = [{"id": tag_map[n]} for n in ["MIRAYA", "MIRAYA-AURORA", "R3"] if n in tag_map]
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


def update_existing(workflow_id, workflow):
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


def main():
    activate  = "--activate" in sys.argv
    update_id = None
    for arg in sys.argv[1:]:
        if arg.startswith("--update="):
            update_id = arg.split("=", 1)[1]

    wf = build_reply_tracker()
    if update_id:
        wid = update_existing(update_id, wf)
        if wid and activate:
            a = requests.post(f"{N8N_BASE}/api/v1/workflows/{wid}/activate", headers=HEADERS).json()
            print(f"  activate active={a.get('active')}")
    else:
        wid = deploy(wf, activate=activate)
    if not wid:
        sys.exit(1)
    print(f"\nReplyTracker R3 workflow ID: {wid}")


if __name__ == "__main__":
    main()
