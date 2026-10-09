import os
import pathlib
import json
import subprocess
from dotenv import load_dotenv

load_dotenv(os.path.expanduser("~/Desktop/Secrets/autoflow/.env"))
MONGO_PASSWORD = os.getenv("MONGODB_ADMIN_PASSWORD", "")

_ssh_key_env = os.getenv("ORACLE_SSH_KEY", "~/.ssh/oracle_new")
SSH_KEY = os.path.expanduser(_ssh_key_env)
if not os.path.exists(SSH_KEY):
    SSH_KEY = os.path.expanduser("~/.ssh/oracle_new")
SSH_HOST = os.getenv("ORACLE_HOST", "opc@80.225.198.184")

BASE = pathlib.Path(__file__).resolve().parent


def get_missing_nodes():
    # 1. Get all nodes from master list
    with open(BASE / "full_node_list_raw.txt", "r") as f:
        master_list = [l.strip() for l in f.readlines() if l.strip()]

    # 2. Get all nodes from MongoDB
    js = "db = db.getSiblingDB('autoflow'); var nodes = db.node_library.distinct('node'); print(JSON.stringify(nodes));"
    res = subprocess.run(f"ssh -i {SSH_KEY} -o StrictHostKeyChecking=no {SSH_HOST} \"mongosh autoflow -u miraya_app -p {MONGO_PASSWORD} --authenticationDatabase autoflow --quiet --eval \\\"{js}\\\"\"", shell=True, capture_output=True, text=True)
    
    # Filter only the line that looks like a JSON array
    json_line = ""
    for line in res.stdout.split('\n'):
        if line.startswith('["') and line.endswith('"]'):
            json_line = line
            break
    
    if not json_line:
        # Try a more loose check
        for line in res.stdout.split('\n'):
             if line.strip().startswith('[') and line.strip().endswith(']'):
                 json_line = line.strip()
                 break

    db_nodes = json.loads(json_line)
    missing = [n for n in master_list if n not in db_nodes]
    return missing, len(db_nodes)

if __name__ == "__main__":
    missing, db_count = get_missing_nodes()
    print(f"🔍 Total Master: 325")
    print(f"✅ In DB: {db_count}")
    print(f"❌ Missing: {len(missing)}")
    
    with open(BASE / "missing_nodes.txt", "w") as f:
        f.write("\n".join(missing))
