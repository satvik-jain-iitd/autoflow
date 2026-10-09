import os
import json
import subprocess
from typing import List, Dict, Any

# Load credentials
from dotenv import load_dotenv
load_dotenv(os.path.expanduser("~/Desktop/Secrets/autoflow/.env"))
MONGO_PASSWORD = os.getenv("MONGODB_ADMIN_PASSWORD", "")

SSH_KEY = os.getenv("ORACLE_SSH_KEY")
SSH_HOST = os.getenv("ORACLE_HOST")

def query_mongodb(db_name: str, collection: str, query: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Queries Oracle VM MongoDB via SSH and mongosh."""
    # Using JSON.stringify in mongosh to ensure valid JSON output
    query_json = json.dumps(query)
    # Escape double quotes for the shell command inside the SSH call
    escaped_query = query_json.replace('"', '\\"')

    mongo_cmd = (
        f"ssh -i {SSH_KEY} -o StrictHostKeyChecking=no {SSH_HOST} "
        f"\"mongosh autoflow -u miraya_app -p {MONGO_PASSWORD} --authenticationDatabase autoflow --quiet --eval 'JSON.stringify(db.getSiblingDB(\\\"{db_name}\\\").{collection}.find({escaped_query}).toArray())'\""
    )
    
    result = subprocess.run(mongo_cmd, shell=True, capture_output=True, text=True)
    if result.returncode == 0:
        try:
            output = result.stdout.strip()
            if not output:
                return []
            return json.loads(output)
        except Exception as e:
            print(f"Error parsing MongoDB output for query {query_json}: {e}")
            print(f"Raw Output: {result.stdout}")
            return []
    else:
        print(f"SSH/Mongo command failed: {result.stderr}")
        return []


def generate_workflow_prompt(tuc_description: str, node_schemas: List[Dict[str, Any]]):
    """Constructs the high-fidelity prompt with strict technical safeguards."""
    schemas_context = json.dumps(node_schemas, indent=2)
    
    prompt = f"""
You are the AutoFlow Agent. Generate a production-ready n8n workflow JSON.

Technical Use Case (TUC): {tuc_description}

Reference Schemas (Bareeki Data):
{schemas_context}

STRICT ENGINEERING RULES:
1. NODE NAMES: Use exact internal names (e.g., 'Brandfetch' NOT 'brandfetch').
2. VERSIONS: Always include 'typeVersion'.
3. FORMATTING: 
   - Static IDs/Names: Write as plain strings ("my-id"). 
   - Dynamic Data: Use "={{ \$json.field }}" syntax.
4. REQUIRED ROOT: Every JSON MUST have a 'settings' object.
5. TECHNICAL KEYS: Only use keys like 'documentId', 'rowId' from the schemas.
6. EXHAUSTIVE OPTIONS: Always include the 'options' object with default fields like 'disableParsing'.
"""
    return prompt

def main():
    # Example TUC
    tuc = "When a user asks a question, use the AI Agent to answer it and then send a notification to Slack."
    
    print(f"Generating workflow for TUC: {tuc}")
    
    # 1. Retrieve knowledge from MongoDB
    # We fetch AI Agent and Slack schemas
    nodes_needed = ["n8n-nodes-base.aiAgent", "n8n-nodes-base.slack"]
    schemas = []
    for node_id in nodes_needed:
        res = query_mongodb("autoflow", "node_library", {"nodeType": node_id})
        if res: schemas.extend(res)
        
    # 2. Build Prompt
    full_prompt = generate_workflow_prompt(tuc, schemas)
    
    # Save prompt for the next step (LLM Call)
    with open("autoflow/generator_prompt.txt", "w") as f:
        f.write(full_prompt)
    
    print("✅ Generator prompt prepared in autoflow/generator_prompt.txt")

if __name__ == "__main__":
    main()
