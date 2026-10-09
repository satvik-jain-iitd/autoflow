import os
import json
import requests
import time
from dotenv import load_dotenv

load_dotenv(os.path.expanduser("~/Desktop/Secrets/autoflow/.env"))
N8N_API_KEY = os.getenv("N8N_API_KEY")
N8N_BASE_URL = "https://n8n.linkright.in"

def create_resource_via_n8n(resource_name: str, headers: list):
    """
    Deploys and executes a temporary n8n workflow to create a Google Sheet.
    """
    print(f"🚀 Auto-Provisioning Resource: {resource_name}...")
    
    # Define a one-time setup workflow
    setup_workflow = {
        "name": f"AF-Setup-{resource_name}",
        "nodes": [
            {
                "parameters": {},
                "id": "trigger",
                "name": "When clicking 'Execute workflow'",
                "type": "n8n-nodes-base.manualTrigger",
                "typeVersion": 1,
                "position": [250, 250]
            },
            {
                "parameters": {
                    "resource": "spreadsheet",
                    "operation": "create",
                    "title": resource_name,
                    "sheetsUi": {
                        "sheetValues": [
                            {
                                "title": "Sheet1",
                                "columnNames": {"value": headers}
                            }
                        ]
                    }
                },
                "id": "creator",
                "name": "Create Sheet",
                "type": "n8n-nodes-base.googleSheets",
                "typeVersion": 4.5,
                "position": [450, 250],
                "credentials": {
                    "googleSheetsOAuth2Api": {
                        "id": "nooATe2brHQ30q1R", # gsheets-klickbae verified earlier
                        "name": "gsheets-klickbae"
                    }
                }
            }
        ],
        "connections": {
            "When clicking 'Execute workflow'": {
                "main": [[{"node": "Create Sheet", "type": "main", "index": 0}]]
            }
        },
        "settings": {"executionOrder": "v1"}
    }

    # 1. Deploy
    headers_api = {"X-N8N-API-KEY": N8N_API_KEY, "Content-Type": "application/json"}
    deploy_res = requests.post(f"{N8N_BASE_URL}/api/v1/workflows", headers=headers_api, json=setup_workflow)
    workflow_id = deploy_res.json().get("id")
    
    # 2. Execute
    print(f"   - Executing provisioning workflow ({workflow_id})...")
    exec_res = requests.post(f"{N8N_BASE_URL}/api/v1/workflows/{workflow_id}/run", headers=headers_api)
    execution_id = exec_res.json().get("executionId")
    
    # 3. Poll for result
    time.sleep(10)
    status_res = requests.get(f"{N8N_BASE_URL}/api/v1/executions/{execution_id}", headers=headers_api)
    result_data = status_res.json()
    
    # 4. Extract ID
    # In n8n v1 API, result data is in 'data' or similar fields
    spreadsheet_id = None
    try:
        # Navigate the execution data to find the spreadsheetId
        spreadsheet_id = result_data['data']['resultData']['runData']['Create Sheet'][0]['data']['main'][0][0]['json']['spreadsheetId']
    except:
        print("   ⚠️ Could not auto-extract ID. Please check n8n executions.")

    # 5. Cleanup
    requests.delete(f"{N8N_BASE_URL}/api/v1/workflows/{workflow_id}", headers=headers_api)
    
    return spreadsheet_id

if __name__ == "__main__":
    headers = ["LinkedIn URL", "Lead Name", "Company", "AI Draft"]
    sheet_id = create_resource_via_n8n("AutoFlow-LinkedIn-Leads", headers)
    if sheet_id:
        print(f"✅ SUCCESS! Created Sheet ID: {sheet_id}")
    else:
        print("❌ Auto-provisioning failed.")
