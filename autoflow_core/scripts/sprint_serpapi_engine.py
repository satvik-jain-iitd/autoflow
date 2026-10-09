import os
import sys
import json
import requests
from dotenv import load_dotenv

# Load engine libs
sys.path.append(os.path.join(os.getcwd(), "autoflow_core/engine"))
from workflow_linter import lint_workflow, ERR, format_findings

load_dotenv(os.path.expanduser("~/Desktop/Secrets/autoflow/.env"))

N8N_BASE = "https://n8n.linkright.in"
API_KEY = os.getenv("N8N_API_KEY")
SERPAPI_KEY = os.getenv("SERPAPI_KEY")

HEADERS = {
    "X-N8N-API-KEY": API_KEY,
    "Content-Type": "application/json"
}

def build_serpapi_workflow():
    nodes = [
        {
            "parameters": {
                "path": "miraya-serpapi-discovery",
                "options": {}
            },
            "id": "trigger-webhook",
            "name": "Webhook_Trigger",
            "type": "n8n-nodes-base.webhook",
            "typeVersion": 1,
            "position": [400, 300]
        },
        {
            "parameters": {
                "jsCode": """
const company = items[0].json.body.company || 'Monk-E';
const size = items[0].json.body.size || 'small'; // 'small' or 'big'

// Smart Persona Mapping
let personas = '("Founder" OR "CEO" OR "Co-Founder")';
if (size === 'big') {
  // For big companies, target specific operational roles
  personas = '("Brand Manager" OR "Social Media Manager" OR "Head of Influencer Marketing" OR "Account Manager")';
}

return {
  q: `site:linkedin.com/in ${personas} "${company}"`,
  company,
  size
};
"""
            },
            "id": "build-query",
            "name": "Code_BuildSmartQuery",
            "type": "n8n-nodes-base.code",
            "typeVersion": 2,
            "position": [600, 300]
        },
        {
            "parameters": {
                "operation": "search",
                "engine": "google",
                "q": "={{$json.q}}",
                "options": {
                    "num": 100
                }
            },
            "id": "serpapi-native",
            "name": "SerpApi_Search",
            "type": "n8n-nodes-base.serpApi",
            "typeVersion": 1,
            "position": [800, 300],
            "credentials": {
                "serpApi": {
                    "id": "Rfh9NxfD35QgSVpw",
                    "name": "Miraya SerpApi Key"
                }
            }
        },
        {
            "parameters": {
                "jsCode": """
return items[0].json.organic_results.map(res => ({
  json: {
    title: res.title,
    link: res.link,
    snippet: res.snippet,
    source: 'serpapi',
    scouted_at: new Date().toISOString()
  }
}));
"""
            },
            "id": "parse-results",
            "name": "Code_ParseOrganic",
            "type": "n8n-nodes-base.code",
            "typeVersion": 2,
            "position": [800, 300]
        },
        {
            "parameters": {
                "conditions": {
                    "string": [
                        {
                            "value1": "={{$json.link}}",
                            "operation": "contains",
                            "value2": "/in/"
                        }
                    ]
                }
            },
            "id": "filter-profiles",
            "name": "Filter_LinkedInProfiles",
            "type": "n8n-nodes-base.if",
            "typeVersion": 1,
            "position": [1000, 300]
        },
        {
            "parameters": {
                "operation": "insert",
                "collection": "scout_leads",
                "options": {}
            },
            "id": "mongo-save",
            "name": "Mongo_SaveLeads",
            "type": "n8n-nodes-base.mongoDb",
            "typeVersion": 1,
            "position": [1200, 200]
        }
    ]

    connections = {
        "Webhook_Trigger": { "main": [[{ "node": "HTTP_SerpApi_Search", "type": "main", "index": 0 }]] },
        "HTTP_SerpApi_Search": { "main": [[{ "node": "Code_ParseOrganic", "type": "main", "index": 0 }]] },
        "Code_ParseOrganic": { "main": [[{ "node": "Filter_LinkedInProfiles", "type": "main", "index": 0 }]] },
        "Filter_LinkedInProfiles": { "main": [[{ "node": "Mongo_SaveLeads", "type": "main", "index": 0 }]] }
    }

    return {
        "name": "MIRAYA-PBO1-TUC1.1e-SerpApiDiscovery",
        "nodes": nodes,
        "connections": connections,
        "settings": { "executionOrder": "v1" }
    }

def deploy(workflow):
    # Lint
    findings = lint_workflow(workflow)
    if any(f[0] == ERR for f in findings):
        print(f"❌ LINT ERROR: {format_findings(findings)}")
        return
    
    # Deploy
    r = requests.post(f"{N8N_BASE}/api/v1/workflows", headers=HEADERS, json=workflow)
    if r.status_code == 200:
        wid = r.json().get("id")
        print(f"✅ Successfully deployed {workflow['name']} (ID: {wid})")
        return wid
    else:
        print(f"❌ Deployment failed: {r.status_code} {r.text}")
        return None

if __name__ == "__main__":
    wf = build_serpapi_workflow()
    deploy(wf)
