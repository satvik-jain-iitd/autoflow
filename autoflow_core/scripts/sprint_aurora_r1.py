"""Builds + deploys MIRAYA-AURORA-R1-ScoutIN workflow.

R1 = Scout-IN: every 4h harvest Indian startup news from Inc42 + Entrackr + YourStory,
LLM-classify each article for influencer-marketing fit, upsert hot leads to MongoDB,
notify founders group on Telegram when fit_score >= 7.

Run:
    python3 autoflow_core/scripts/sprint_aurora_r1.py
    python3 autoflow_core/scripts/sprint_aurora_r1.py --activate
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
    ("Inc42",     "https://inc42.com/feed/"),
    ("Entrackr",  "https://entrackr.com/rss"),
    ("YourStory", "https://yourstory.com/feed"),
]

SCOUT_SYSTEM_PROMPT = (
    "You are Scout-IN, a lead-intelligence agent for Miraya Media House — an influencer marketing agency targeting Indian D2C and SaaS brands.\n\n"
    "Given a news article title + description, determine:\n"
    "1. Is this about a specific Indian company/brand? (not government policy, not global news)\n"
    "2. Could this company benefit from influencer marketing campaigns?\n\n"
    "Scoring guide (fit_score 0-10):\n"
    "- 8-10: D2C brand (food, beauty, fashion, fintech consumer app) that just raised funding or launched — hot lead\n"
    "- 6-7: SaaS with consumer angle, e-commerce, edtech, health/fitness brand\n"
    "- 3-5: B2B SaaS, infrastructure, fintech institutional — unlikely but possible\n"
    "- 0-2: Government, policy, exits, investment fund, not a brand\n\n"
    "Return strict JSON only:\n"
    '{"company_name": "...", "category": "D2C|SaaS|Fintech|Edtech|Other", '
    '"signal": "funding|launch|expansion|product|other", '
    '"fit_score": 0-10, "reason": "one line"}'
)


def _id():
    return uuid.uuid4().hex[:10]


def _schedule(name, x, y):
    return {
        "parameters": {
            "rule": {"interval": [{"field": "hours", "hoursInterval": 4}]},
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
            "options": {"timeout": 15000},
        },
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.httpRequest", "typeVersion": 4.2,
        "position": [x, y],
        "retryOnFail": True, "maxTries": 2, "waitBetweenTries": 3000,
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
    body = (
        '={{ JSON.stringify({'
        f' system_prompt: {json.dumps(SCOUT_SYSTEM_PROMPT)},'
        " user_input: { title: $json.title, description: $json.description, source: $json.source },"
        ' expected_keys: ["company_name","category","signal","fit_score","reason"],'
        ' vendor_override: "cerebras",'
        ' model_override: "llama3.1-8b"'
        " }) }}"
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
            "jsonBody": body,
            "options": {"timeout": 12000},
        },
        "id": _id(), "name": name,
        "type": "n8n-nodes-base.httpRequest", "typeVersion": 4.2,
        "position": [x, y],
        "continueOnFail": True,
    }


# ── RSS parse JS ──────────────────────────────────────────────────────────────
PARSE_RSS_JS = r"""
const items = [];
for (const input of $input.all()) {
  const xml = input.json.data || input.json.body || '';
  const source = input.json.__source || 'unknown';
  if (!xml) continue;
  // Match <item>...</item> blocks
  const itemRe = /<item[^>]*>([\s\S]*?)<\/item>/gi;
  let m;
  while ((m = itemRe.exec(xml)) !== null) {
    const block = m[1];
    const get = (tag) => {
      const r = new RegExp(`<${tag}[^>]*>(?:<!\\[CDATA\\[)?([\\s\\S]*?)(?:\\]\\]>)?<\\/${tag}>`, 'i');
      const x = r.exec(block);
      return x ? x[1].trim() : '';
    };
    const link = get('link') || get('guid');
    const pubDate = get('pubDate');
    const title = get('title');
    const desc = get('description').replace(/<[^>]+>/g, '').substring(0, 400);
    if (!title || !link) continue;
    // deduplicate within this run
    const urlKey = link.replace(/[?#].*/, '');
    items.push({ json: { title, description: desc, url: urlKey, source, pub_date: pubDate } });
  }
}
// deduplicate by url within batch
const seen = new Set();
return items.filter(i => {
  if (seen.has(i.json.url)) return false;
  seen.add(i.json.url);
  return true;
});
"""

# ── dedup check JS ────────────────────────────────────────────────────────────
DEDUP_CHECK_JS = r"""
// If MongoDB find returned a result, article already processed — stop
const results = $input.all();
if (results.length > 0 && results[0].json && results[0].json._id) {
  return [];  // halt this item
}
return $('Split_Articles').all().slice($('Split_Articles').context.currentRunIndex, $('Split_Articles').context.currentRunIndex + 1);
"""

# ── merge LLM result JS ───────────────────────────────────────────────────────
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
}}];
"""

# ── Telegram message builder JS ───────────────────────────────────────────────
TG_MESSAGE_JS = r"""
const d = $json;
const stars = '⭐'.repeat(Math.min(Math.round(d.fit_score / 2), 5));
const msg = `🔍 *Scout-IN — Hot Lead*\n\n` +
  `*${d.company_name}* (${d.category})\n` +
  `Signal: ${d.signal} | Score: ${d.fit_score}/10 ${stars}\n\n` +
  `${d.reason}\n\n` +
  `📰 [${d.source}](${d.url})`;
return [{ json: { ...d, tg_message: msg } }];
"""


def build_scout_in():
    nodes = []
    conns = {}

    def link(src, dst, si=0, di=0):
        conns.setdefault(src, {"main": []})
        while len(conns[src]["main"]) <= si:
            conns[src]["main"].append([])
        conns[src]["main"][si].append({"node": dst, "type": "main", "index": di})

    # ── 1. Schedule trigger ──────────────────────────────────────
    nodes.append(_schedule("Trigger_Schedule", 0, 300))

    # ── 2. Fetch 3 RSS feeds in parallel ────────────────────────
    feed_nodes = []
    for i, (src_name, url) in enumerate(RSS_FEEDS):
        node_name = f"Fetch_{src_name}RSS"
        nodes.append(_http_get(node_name, url, 250, 100 + i * 200))
        feed_nodes.append(node_name)
        link("Trigger_Schedule", node_name)

    # ── 3. Tag each response with source, merge into code node ──
    # Use a Code node that reads all 3 inputs (merge pattern)
    # n8n Code node in "Run Once for All Items" mode sees all inputs
    parse_node = _code("Parse_RSS_Items", PARSE_RSS_JS, 500, 300)
    # Set runOnceForAllItems mode
    parse_node["parameters"]["mode"] = "runOnceForAllItems"
    nodes.append(parse_node)

    # Tag source before feeding into parse
    for i, (src_name, _) in enumerate(RSS_FEEDS):
        tag_name = f"Tag_{src_name}"
        tag_node = _set(tag_name, [("__source", src_name)], 370, 100 + i * 200)
        nodes.append(tag_node)
        link(f"Fetch_{src_name}RSS", tag_name)
        link(tag_name, "Parse_RSS_Items")

    # ── 4. Split articles one by one ────────────────────────────
    nodes.append(_split_batches("Split_Articles", 750, 300))
    link("Parse_RSS_Items", "Split_Articles")

    # ── 5. Dedup: check MongoDB if URL already seen ──────────────
    dedup_node = _mongo_find(
        "Check_Dedup",
        "scout_leads",
        '={{ JSON.stringify({"url": $json.url}) }}',
        1000, 300,
    )
    nodes.append(dedup_node)
    link("Split_Articles", "Check_Dedup")

    # ── 6. Skip if already processed ────────────────────────────
    # IF node: if dedup result count == 0 → proceed, else skip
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

    # ── 7. LLM classify (true branch = new article) ─────────────
    nodes.append(_http_llm("LLM_ClassifyLead", 1500, 200))
    link("Filter_AlreadySeen", "LLM_ClassifyLead", si=0)

    # ── 8. Merge LLM result with article metadata ────────────────
    nodes.append(_code("Merge_LLMResult", MERGE_LLM_JS, 1750, 200))
    link("LLM_ClassifyLead", "Merge_LLMResult")

    # ── 9. Save to MongoDB ───────────────────────────────────────
    insert_node = _mongo_insert(
        "Save_Lead",
        "scout_leads",
        "={{ Object.keys($json).join(',') }}",
        2000, 200,
    )
    nodes.append(insert_node)
    link("Merge_LLMResult", "Save_Lead")

    # ── 10. Filter hot leads (fit_score >= 7) ────────────────────
    nodes.append(_if("Filter_HotLead", "={{ $json.fit_score }}", 7, 2250, 200))
    link("Save_Lead", "Filter_HotLead")

    # ── 11. Build Telegram message ───────────────────────────────
    nodes.append(_code("Build_TGMessage", TG_MESSAGE_JS, 2500, 100))
    link("Filter_HotLead", "Build_TGMessage", si=0)

    # ── 12. Send to founders group ───────────────────────────────
    nodes.append(_telegram_send("Send_TelegramAlert", 2750, 100))
    link("Build_TGMessage", "Send_TelegramAlert")

    # ── 13. Loop back to split for next article ──────────────────
    link("Send_TelegramAlert", "Split_Articles")
    # Also loop from Filter_HotLead false branch (score < 7, just saved, no notify)
    link("Filter_HotLead", "Split_Articles", si=1)
    # Also loop from Filter_AlreadySeen false branch (already seen)
    link("Filter_AlreadySeen", "Split_Articles", si=1)

    return {
        "name": "MIRAYA-AURORA-R1-ScoutIN",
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
    wf = build_scout_in()
    wid = deploy(wf, activate=activate)
    if not wid:
        sys.exit(1)
    print(f"\nScout-IN workflow ID: {wid}")
    if not activate:
        print("Run with --activate to enable the schedule trigger.")


if __name__ == "__main__":
    main()
