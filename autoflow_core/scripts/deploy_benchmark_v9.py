
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'engine'))
import os
import json
import sys
import requests
from dotenv import load_dotenv

from workflow_linter import lint_workflow, format_findings, ERR
from workflow_validator import validate_deployed, format_report

load_dotenv(os.path.expanduser("~/Desktop/Secrets/autoflow/.env"))
N8N_API_KEY = os.getenv("N8N_API_KEY")
N8N_BASE_URL = "https://n8n.linkright.in"

def deploy_benchmark_v9():
    headers = {
        "X-N8N-API-KEY": N8N_API_KEY,
        "Content-Type": "application/json"
    }
    
    # v9: High-Fidelity Parameters + Local Model Option
    workflow = {
        "name": "AutoFlow-Benchmark-LinkedIn-Stealth-v9",
        "nodes": [
            {
                "parameters": {
                    "rule": {
                        "interval": [{"field": "hours", "interval": 1}]
                    }
                },
                "id": "trigger",
                "name": "Hourly Schedule",
                "type": "n8n-nodes-base.scheduleTrigger",
                "typeVersion": 1.1,
                "position": [0, 250]
            },
            {
                "parameters": {
                    "values": {
                        "number": [
                            { "name": "daily_limit", "value": 40 },
                            { "name": "hourly_limit", "value": 10 },
                            { "name": "min_delay_sec", "value": 180 },
                            { "name": "max_delay_sec", "value": 420 }
                        ]
                    }
                },
                "id": "config",
                "name": "Safety Control Panel",
                "type": "n8n-nodes-base.set",
                "typeVersion": 3.2,
                "position": [200, 250]
            },
            {
                "parameters": {
                    "resource": "sheet",
                    "operation": "read",
                    "documentId": "1hEwqM48Atj0hyon_GkMMj_wfOYJI7eWZxhPfmt2abks",
                    "sheetName": "Sheet1",
                    "filters": {
                        "mappingMode": "defineBelow",
                        "value": {
                            "Lead Name": "" 
                        }
                    }
                },
                "id": "reader",
                "name": "Fetch Pending Leads",
                "type": "n8n-nodes-base.googleSheets",
                "typeVersion": 4.5,
                "position": [400, 250],
                "credentials": {
                    "googleSheetsOAuth2Api": { "id": "nooATe2brHQ30q1R", "name": "gsheets-klickbae" }
                }
            },
            {
                "parameters": {
                    "jsCode": "return $input.all().slice(0, $('Safety Control Panel').item.json.hourly_limit);"
                },
                "id": "batcher",
                "name": "Enforce Hourly Batch",
                "type": "n8n-nodes-base.code",
                "typeVersion": 2,
                "position": [600, 250]
            },
            {
                "parameters": {
                    "model": "meta-llama/llama-3.3-70b-instruct:free",
                    "options": {
                        "frequencyPenalty": 0,
                        "maxTokens": -1,
                        "presencePenalty": 0,
                        "temperature": 0.7,
                        "timeout": 360000,
                        "topP": 1
                    }
                },
                "id": "model",
                "name": "OpenRouter (Free Llama 3.3 - Optimized)",
                "type": "@n8n/n8n-nodes-langchain.lmChatOpenRouter",
                "typeVersion": 1,
                "position": [600, 450],
                "credentials": {
                    "openRouterApi": { "id": "OJ0f4gdLuw308Or6", "name": "satvikjainiitd-OpenRouter account" }
                }
            },
            {
                "parameters": {
                    "prompt": "Define below",
                    "text": "=Scrape profile and personalize: {{ $json['LinkedIn URL'] }}",
                    "hasFullSystemPrompt": True,
                    "systemMessage": "Use native stealth extraction. Limits: {{ $('Safety Control Panel').item.json.daily_limit }}/day."
                },
                "id": "agent",
                "name": "AI Agent (Stealth Scraper)",
                "type": "@n8n/n8n-nodes-langchain.agent",
                "typeVersion": 1.1,
                "position": [850, 250]
            },
            {
                "parameters": {},
                "id": "memory",
                "name": "Window Buffer Memory",
                "type": "@n8n/n8n-nodes-langchain.memoryBufferWindow",
                "typeVersion": 1.2,
                "position": [850, 450]
            },
            {
                "parameters": {
                    "resource": "sheet",
                    "operation": "update",
                    "documentId": "1hEwqM48Atj0hyon_GkMMj_wfOYJI7eWZxhPfmt2abks",
                    "sheetName": "Sheet1",
                    "columns": {
                        "mappingMode": "defineBelow",
                        "value": {
                            "Lead Name": "={{ $json.output.name }}",
                            "AI Draft": "={{ $json.output.draft }}"
                        }
                    }
                },
                "id": "writer",
                "name": "Update Lead",
                "type": "n8n-nodes-base.googleSheets",
                "typeVersion": 4.5,
                "position": [1100, 250],
                "credentials": {
                    "googleSheetsOAuth2Api": { "id": "nooATe2brHQ30q1R", "name": "gsheets-klickbae" }
                }
            }
        ],
        "connections": {
            "Hourly Schedule": { "main": [[{ "node": "Safety Control Panel", "type": "main", "index": 0 }]] },
            "Safety Control Panel": { "main": [[{ "node": "Fetch Pending Leads", "type": "main", "index": 0 }]] },
            "Fetch Pending Leads": { "main": [[{ "node": "Enforce Hourly Batch", "type": "main", "index": 0 }]] },
            "Enforce Hourly Batch": { "main": [[{ "node": "AI Agent (Stealth Scraper)", "type": "main", "index": 0 }]] },
            "OpenRouter (Free Llama 3.3 - Optimized)": { "ai_languageModel": [[{ "node": "AI Agent (Stealth Scraper)", "type": "ai_languageModel", "index": 0 }]] },
            "Window Buffer Memory": { "ai_memory": [[{ "node": "AI Agent (Stealth Scraper)", "type": "ai_memory", "index": 0 }]] },
            "AI Agent (Stealth Scraper)": { "main": [[{ "node": "Update Lead", "type": "main", "index": 0 }]] }
        },
        "settings": { "executionOrder": "v1" }
    }

    findings = lint_workflow(workflow)
    if any(f[0] == ERR for f in findings):
        print("❌ Pre-deploy lint FAILED — aborting:\n")
        print(format_findings(findings))
        sys.exit(1)
    if findings:
        print("⚠️  Pre-deploy lint warnings:\n" + format_findings(findings) + "\n")

    url = f"{N8N_BASE_URL}/api/v1/workflows"
    res = requests.post(url, headers=headers, json=workflow)
    if res.status_code != 200:
        print(f"❌ Deploy failed [{res.status_code}]: {res.text}")
        sys.exit(1)

    wf_id = res.json().get("id")
    print(f"✅ Deployed: {wf_id}")

    print("\n--- Post-deploy validation (Layer 2) ---")
    report = validate_deployed(wf_id)
    print(format_report(report))
    if not report.get("ok"):
        sys.exit(1)

if __name__ == "__main__":
    deploy_benchmark_v9()
