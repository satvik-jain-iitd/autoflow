"""Builds + deploys MIRAYA-AURORA-R1b-ScoutUS workflow.

R1b = Scout-US: every 6h harvest US startup/product news from TechCrunch + Product Hunt,
LLM-classify each article for India-market influencer fit, upsert to MongoDB scout_leads,
notify founders group on Telegram when fit_score >= 7.

Same scout_leads collection as Scout-IN; source field distinguishes origin.

Run:
    python3 autoflow_core/scripts/sprint_aurora_r1b_scout_us.py
    python3 autoflow_core/scripts/sprint_aurora_r1b_scout_us.py --activate
"""

import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "engine"))

import json, os, uuid
import requests
from dotenv import load_dotenv
from workflow_linter import lint_workflow, format_findings, ERR

load_dotenv(os.path.expanduser("~/Desktop/Secrets/autoflow/.env"))
N8N_API_KEY = os.getenv("N8N_API_KEY")
N8N_BASE = "https://n8n.linkright.in"
HEADERS = {"X-N8N-API-KEY": N8N_API_KEY, "Content-Type": "application/json"}

GROUP_TG_ID = os.getenv("AURORA_GROUP_TG_ID", "-1003399716516")
LLM_POOL_WEBHOOK = f"{N8N_BASE}/webhook/miraya-sub-llm-call-pool"

CRED = {
    "telegram": {"id": "T8XHKGUOBWGEgp01", "name": "telegram-sma-v2"},
    "mongodb":  {"id": "ZId1p3cgYHjx3EM3", "name": "MongoDB account"},
}

RSS_FEEDS = [
    ("TechCrunch",   "https://techcrunch.com/feed/"),
    ("ProductHunt",  "https://www.producthunt.com/feed"),
]

SCOUT_US_SYSTEM_PROMPT = (
    "You are Scout-US, a lead-intelligence agent for Miraya Media House — an influencer marketing agency based in India.\n\n"
    "Given a US startup/product news article, determine:\n"
    "1. Is this about a specific consumer brand, D2C product, or app with India relevance?\n"
    "2. Could Miraya help this brand enter or grow in the Indian market via influencer campaigns?\n\n"
    "India-relevance signals (score higher if any apply):\n"
    "- Brand already operating in India or announced India expansion\n"
    "- Product category that resonates with Indian consumers (beauty, fashion, food, fintech, edtech, fitness)\n"
    "- Funded brand likely looking for new markets (Series A/B)\n"
    "- App/platform with Indian user base or localization\n\n"
    "Scoring guide (fit_score 0-10):\n"
    "- 8-10: Global D2C brand expanding to India, or product with strong India demand signal\n"
    "- 6-7: Consumer-facing app/platform that could work in India with influencer push\n"
    "- 3-5: B2B or niche product, indirect India relevance\n"
    "- 0-2: Pure US enterprise, infra, policy, no India angle\n\n"
    "Return strict JSON only:\n"
    '{"company_name": "...", "category": "D2C|SaaS|Fintech|Edtech|Other", '
    '"signal": "india_expansion|funding|launch|product|other", '
    '"fit_score": 0-10, "reason": "one line"}'
)


def _id():
    return uuid.uuid4().hex[:10]


def _schedule(name, x, y):
    return {
        "parameters": {
            "rule": {"interval": [{"field": "hours", "hoursInterval": 6}]},
        },
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.scheduleTrigger", "typeVersion": 1.2,
        "position": [x, y],
    }


def _http_get(name, url, x, y):
    return {
        "parameters": {
            "method": "GET",
            "url": url,
            "options": {"timeout": 15000, "response": {"response": {"responseFormat": "text"}}},
        },
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.httpRequest", "typeVersion": 4.2,
        "position": [x, y],
        "continueOnFail": True,
    }


def _code(name, js, x, y):
    return {
        "parameters": {"jsCode": js},
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.code", "typeVersion": 2,
        "position": [x, y],
    }


def _split_batches(name, x, y):
    return {
        "parameters": {"batchSize": 1, "options": {}},
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.splitInBatches", "typeVersion": 3,
        "position": [x, y],
    }


def _mongo_find(name, collection, query_expr, x, y):
    return {
        "parameters": {
            "operation": "find",
            "collection": collection,
            "query": query_expr,
            "limit": 1,
            "options": {},
        },
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.mongoDb", "typeVersion": 1,
        "position": [x, y],
        "credentials": {"mongoDb": CRED["mongodb"]},
        "continueOnFail": True,
    }


def _mongo_insert(name, collection, fields_expr, x, y):
    return {
        "parameters": {
            "operation": "insert",
            "collection": collection,
            "fields": fields_expr,
            "options": {},
        },
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.mongoDb", "typeVersion": 1,
        "position": [x, y],
        "credentials": {"mongoDb": CRED["mongodb"]},
        "continueOnFail": True,
    }


def _if(name, left_expr, right_val, x, y):
    return {
        "parameters": {
            "conditions": {
                "options": {"caseSensitive": True, "leftValue": "", "typeValidation": "loose"},
                "conditions": [{
                    "id": _id(),
                    "leftValue": left_expr,
                    "rightValue": right_val,
                    "operator": {"type": "number", "operation": "gte"},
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
    fields = [{"name": k, "value": v, "type": "string"} for k, v in assignments]
    return {
        "parameters": {"fields": {"values": fields}, "options": {}},
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.set", "typeVersion": 3.4,
        "position": [x, y],
    }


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


def _http_llm(name, x, y):
    llm_body = (
        '={{ JSON.stringify({'
        f' system_prompt: {json.dumps(SCOUT_US_SYSTEM_PROMPT)},'
        ' user_input: { title: $json.title, description: $json.description, source: $json.source },'
        ' expected_keys: ["company_name","category","signal","fit_score","reason"],'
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
            "options": {"timeout": 20000},
        },
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.httpRequest", "typeVersion": 4.2,
        "position": [x, y],
        "continueOnFail": True,
    }


# ── JavaScript constants ───────────────────────────────────────────────────────

PARSE_RSS_JS = r"""
const items = [];
for (const inp of $input.all()) {
  const raw = inp.json.data || inp.json.body || '';
  const source = inp.json.__source || 'unknown';
  const getTag = (xml, tag) => {
    const m = xml.match(new RegExp(`<${tag}[^>]*>([\\s\\S]*?)<\\/${tag}>`, 'i'));
    return m ? m[1].replace(/<!\[CDATA\[([\s\S]*?)\]\]>/g, '$1').trim() : '';
  };
  const itemMatches = raw.match(/<item[\s\S]*?<\/item>/gi) || [];
  for (const item of itemMatches.slice(0, 15)) {
    const title = getTag(item, 'title');
    const link  = getTag(item, 'link') || getTag(item, 'guid');
    const desc  = getTag(item, 'description').replace(/<[^>]+>/g, '').slice(0, 300);
    const pubDate = getTag(item, 'pubDate');
    const urlKey = link.split('?')[0].replace(/\/$/, '');
    if (!title || !urlKey) continue;
    items.push({ json: { title, description: desc, url: urlKey, source, pub_date: pubDate } });
  }
}
return items.length ? items : [{ json: { title: '', description: '', url: '__empty__', source: 'none', pub_date: '' } }];
"""

DEDUP_CHECK_JS = r"""
const article = $('Split_Articles').item.json;
return [{ json: { ...article } }];
"""

MERGE_LLM_JS = r"""
const article = $('Split_Articles').item.json;
const llmRaw = $json;
let parsed = {};
try {
  const txt = typeof llmRaw.response === 'string' ? llmRaw.response : JSON.stringify(llmRaw);
  const match = txt.match(/\{[\s\S]*\}/);
  if (match) parsed = JSON.parse(match[0]);
} catch(e) {}

const score = Number(parsed.fit_score || 0);
const now = new Date().toISOString();
return [{json: {
  url: article.url,
  title: article.title,
  description: article.description,
  source: article.source,
  pub_date: article.pub_date,
  company_name: parsed.company_name || '',
  category: parsed.category || '',
  signal: parsed.signal || '',
  fit_score: score,
  reason: parsed.reason || '',
  scouted_at: now,
  notified: false,
  status: 'new',
  scout_type: 'US',
}}];
"""

TG_MESSAGE_JS = r"""
const d = $json;
const stars = '⭐'.repeat(Math.min(Math.round(d.fit_score / 2), 5));
const msg = `🌍 *Scout-US — Hot Lead*\n\n` +
  `*${d.company_name}* (${d.category})\n` +
  `Signal: ${d.signal} | Score: ${d.fit_score}/10 ${stars}\n\n` +
  `${d.reason}\n\n` +
  `📰 [${d.source}](${d.url})`;
return [{ json: { ...d, tg_message: msg } }];
"""


def build_scout_us():
    nodes = []
    conns = {}

    def link(src, dst, si=0):
        conns.setdefault(src, {"main": []})
        while len(conns[src]["main"]) <= si:
            conns[src]["main"].append([])
        conns[src]["main"][si].append({"node": dst, "type": "main", "index": 0})

    # 1. Schedule (every 6h)
    nodes.append(_schedule("Trigger_Schedule", 0, 300))

    # 2. Fetch RSS feeds in parallel
    for i, (src_name, url) in enumerate(RSS_FEEDS):
        node_name = f"Fetch_{src_name}RSS"
        nodes.append(_http_get(node_name, url, 250, 100 + i * 200))
        link("Trigger_Schedule", node_name)

    # 3. Tag source + parse all into items
    for i, (src_name, _) in enumerate(RSS_FEEDS):
        tag_name = f"Tag_{src_name}"
        tag_node = _set(tag_name, [("__source", src_name)], 370, 100 + i * 200)
        nodes.append(tag_node)
        link(f"Fetch_{src_name}RSS", tag_name)
        link(tag_name, "Parse_RSS_Items")

    parse_node = _code("Parse_RSS_Items", PARSE_RSS_JS, 500, 300)
    parse_node["parameters"]["mode"] = "runOnceForAllItems"
    nodes.append(parse_node)

    # 4. Split one article at a time
    nodes.append(_split_batches("Split_Articles", 750, 300))
    link("Parse_RSS_Items", "Split_Articles")

    # 5. Dedup check
    dedup_node = _mongo_find(
        "Check_Dedup", "scout_leads",
        '={{ JSON.stringify({"url": $json.url}) }}',
        1000, 300,
    )
    nodes.append(dedup_node)
    link("Split_Articles", "Check_Dedup")

    # 6. Filter already-seen
    skip_if = {
        "parameters": {
            "conditions": {
                "options": {"caseSensitive": True, "leftValue": "", "typeValidation": "loose"},
                "conditions": [{
                    "id": _id(),
                    "leftValue": "={{ $json._id ? 'seen' : 'new' }}",
                    "rightValue": "new",
                    "operator": {"type": "string", "operation": "equals"},
                }],
                "combinator": "and",
            },
            "options": {},
        },
        "id": _id(), "name": "Filter_AlreadySeen",
        "type": "n8n-nodes-base.if", "typeVersion": 2.2,
        "position": [1250, 300],
    }
    nodes.append(skip_if)
    link("Check_Dedup", "Filter_AlreadySeen")

    # 7. LLM classify (true branch = new)
    nodes.append(_http_llm("LLM_ClassifyLead", 1500, 200))
    link("Filter_AlreadySeen", "LLM_ClassifyLead", si=0)

    # 8. Merge LLM result
    nodes.append(_code("Merge_LLMResult", MERGE_LLM_JS, 1750, 200))
    link("LLM_ClassifyLead", "Merge_LLMResult")

    # 9. Save to MongoDB
    insert_node = _mongo_insert(
        "Save_Lead", "scout_leads",
        "={{ Object.keys($json).join(',') }}",
        2000, 200,
    )
    nodes.append(insert_node)
    link("Merge_LLMResult", "Save_Lead")

    # 10. Filter hot leads
    nodes.append(_if("Filter_HotLead", "={{ $json.fit_score }}", 7, 2250, 200))
    link("Save_Lead", "Filter_HotLead")

    # 11. Build TG message
    nodes.append(_code("Build_TGMessage", TG_MESSAGE_JS, 2500, 100))
    link("Filter_HotLead", "Build_TGMessage", si=0)

    # 12. Send to founders group
    nodes.append(_telegram_send("Send_TelegramAlert", 2750, 100))
    link("Build_TGMessage", "Send_TelegramAlert")

    # 13. Loop back
    link("Send_TelegramAlert", "Split_Articles")
    link("Filter_HotLead", "Split_Articles", si=1)
    link("Filter_AlreadySeen", "Split_Articles", si=1)

    return {
        "name": "MIRAYA-AURORA-R1b-ScoutUS",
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
    payload = [{"id": tag_map[n]} for n in ["MIRAYA", "MIRAYA-AURORA", "R1"] if n in tag_map]
    requests.put(f"{N8N_BASE}/api/v1/workflows/{wid}/tags", headers=HEADERS, json=payload)

    if activate:
        a = requests.post(f"{N8N_BASE}/api/v1/workflows/{wid}/activate", headers=HEADERS).json()
        print(f"  activate active={a.get('active')}")

    return wid


def main():
    activate = "--activate" in sys.argv
    wf = build_scout_us()
    wid = deploy(wf, activate=activate)
    if not wid:
        sys.exit(1)
    print(f"\nScout-US workflow ID: {wid}")


if __name__ == "__main__":
    main()
