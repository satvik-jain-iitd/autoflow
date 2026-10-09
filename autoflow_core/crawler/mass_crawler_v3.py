import os
import pathlib
import json
import subprocess
import time
import re
from typing import List, Dict, Any, Optional

# Load Credentials
from dotenv import load_dotenv
load_dotenv(os.path.expanduser("~/Desktop/Secrets/autoflow/.env"))
MONGO_PASSWORD = os.getenv("MONGODB_ADMIN_PASSWORD", "")
N8N_USER = os.getenv("N8N_USER")
N8N_PASSWORD = os.getenv("N8N_PASSWORD")
SSH_KEY = os.getenv("ORACLE_SSH_KEY")
SSH_HOST = os.getenv("ORACLE_HOST")

def run_agent_cmd(cmd: str):
    full_cmd = f"agent-browser --session-name 'crawler_session' {cmd}"
    result = subprocess.run(full_cmd, shell=True, capture_output=True, text=True)
    return result.stdout

def get_ref(snapshot: str, text: str, role: str = None, exact: bool = False) -> str:
    lines = snapshot.split("\n")
    for line in lines:
        if role and role.lower() not in line.lower(): continue
        label_match = re.search(r'"(.*?)"', line)
        if label_match:
            label = label_match.group(1)
            if (exact and label.lower() == text.lower()) or (not exact and text.lower() in label.lower()):
                ref_match = re.search(r"\[ref=(e\d+)\]", line)
                if ref_match: return ref_match.group(1)
    return None

def login():
    run_agent_cmd("open 'https://n8n.linkright.in/workflow/new'")
    time.sleep(12)
    snap = run_agent_cmd("snapshot -i")
    if "Sign in" in snap:
        e, p, b = get_ref(snap, "Email", "textbox"), get_ref(snap, "Password", "textbox"), get_ref(snap, "Sign in", "button")
        if e and p and b:
            run_agent_cmd(f"fill @{e} '{N8N_USER}'")
            run_agent_cmd(f"fill @{p} '{N8N_PASSWORD}'")
            run_agent_cmd(f"click @{b}")
            time.sleep(10)

VALID_NODE_NAME = re.compile(r"^[A-Z][A-Za-z0-9]+$")


def is_valid_node_name(name: str) -> bool:
    """Reject source-file artifacts like '.d.ts', '.js.map', or blank/junk entries."""
    return bool(VALID_NODE_NAME.match(name))


def extract_node_exhaustive(node_name: str):
    if not is_valid_node_name(node_name):
        print(f"⚠️ Skipping non-node name: {node_name}")
        return None

    search_terms = [node_name]
    if "LmChat" in node_name: search_terms.append(node_name.replace("LmChat", "Chat"))
    if "OpenRouter" in node_name: search_terms.append("OpenRouter")

    print(f"\n[CRAWL] Node: {node_name}")
    run_agent_cmd("open 'https://n8n.linkright.in/workflow/new'")
    time.sleep(10)
    
    snap = run_agent_cmd("snapshot -i")
    panel_ref = get_ref(snap, "Open nodes panel")
    if not panel_ref: panel_ref = get_ref(snap, "Add first step")
    if panel_ref: run_agent_cmd(f"click @{panel_ref}")
    time.sleep(3)
    
    node_ref = None
    for term in search_terms:
        snap = run_agent_cmd("snapshot -i")
        search_ref = get_ref(snap, "Search nodes...")
        if search_ref:
            run_agent_cmd(f"fill @{search_ref} '{term}'")
            time.sleep(4)
            snap = run_agent_cmd("snapshot -i")
            node_ref = get_ref(snap, term, "generic")
            if node_ref: break

    if node_ref:
        run_agent_cmd(f"click @{node_ref}")
        run_agent_cmd("press Enter")
        time.sleep(6)
        
        # Action Scrape
        snap = run_agent_cmd("snapshot -i")
        
        ports = []
        if any(kw in snap for kw in ["Chat Model", "Memory", "Tool", "Output Parser"]):
            for p_type in ["Chat Model", "Memory", "Tool", "Output Parser"]:
                if p_type in snap: ports.append(p_type)

        actions = []
        lines = snap.split("\n")
        sidebar_started = False
        current_cat = "General"
        for line in lines:
            if f"Search {node_name} Actions" in line or "Actions" in line: sidebar_started = True; continue
            if sidebar_started:
                h_match = re.search(r'generic "(.*?)"$', line)
                if h_match and not "clickable" in line:
                    text = h_match.group(1).strip()
                    if len(text) > 3 and any(c.isupper() for c in text): current_cat = text
                
                if "clickable" in line and "generic" in line:
                    m = re.search(r'generic "(.*?)" \[ref=(e\d+)\]', line)
                    if m:
                        lbl = m.group(1)
                        if lbl not in ["Actions", "Triggers", "Docs"]:
                            actions.append({"label": lbl, "ref": m.group(2), "cat": current_cat})

        node_results = {"node": node_name, "actions": [], "required_child_ports": ports}
        # Deep crawl first 5 actions
        for act in actions[:5]:
            run_agent_cmd(f"click @{act['ref']}")
            time.sleep(8)
            p_snap = run_agent_cmd("snapshot --depth 20")
            
            fields = []
            p_lines = p_snap.split("\n")
            for i, p_line in enumerate(p_lines):
                if any(ft in p_line for ft in ["textbox", "combobox", "switch", "spinbutton"]):
                    fm = re.search(r'- (.*?) "(.*?)"', p_line)
                    if fm:
                        label = fm.group(2)
                        f_type = fm.group(1)
                        ref_match = re.search(r'ref=(e\d+)', p_line)
                        if not ref_match: continue
                        ref = ref_match.group(1)
                        
                        # Deep Dive for options
                        options = []
                        if f_type == "combobox":
                            run_agent_cmd(f"click @{ref}")
                            time.sleep(3)
                            o_snap = run_agent_cmd("snapshot -i")
                            o_lines = o_snap.split("\n")
                            for ol in o_lines:
                                if "clickable" in ol and "generic" in ol:
                                    om = re.search(r'generic "(.*?)"', ol)
                                    if om: options.append(om.group(1))
                            run_agent_cmd("press Escape")
                            time.sleep(1)

                        desc = ""
                        for j in range(i+1, min(i+6, len(p_lines))):
                            if "StaticText" in p_lines[j]:
                                dm = re.search(r'StaticText "(.*?)"', p_lines[j])
                                if dm: desc += dm.group(1) + " "
                        
                        fields.append({"label": label, "type": f_type, "desc": desc.strip(), "options": options})
            
            node_results["actions"].append({"label": act['label'], "category": act['cat'], "fields": fields})
            # Back button usually e11 or similar, but let's be safe
            back_ref = get_ref(p_snap, "Back", "button") or "e11"
            run_agent_cmd(f"click @{back_ref}")
            time.sleep(4)
        return node_results
    return None

def index_to_mongo(data: Dict[Any, Any]):
    with open(str(pathlib.Path(__file__).resolve().parent / "temp_node.json"), "w") as f: json.dump([data], f)
    subprocess.run(f"scp -i {SSH_KEY} -o StrictHostKeyChecking=no temp_node.json {SSH_HOST}:/tmp/temp_node.json", shell=True)
    js = "db = db.getSiblingDB('autoflow'); var data = JSON.parse(fs.readFileSync('/tmp/temp_node.json', 'utf8')); db.node_library.insertMany(data);"
    subprocess.run(f"ssh -i {SSH_KEY} -o StrictHostKeyChecking=no {SSH_HOST} \"mongosh autoflow -u miraya_app -p {MONGO_PASSWORD} --authenticationDatabase autoflow --quiet --eval \\\"{js}\\\"\"", shell=True)

def main():
    import sys
    login()
    if len(sys.argv) > 1 and sys.argv[1] == "--missing":
        with open(str(pathlib.Path(__file__).resolve().parent / "missing_nodes.txt"), "r") as f:
            raw_nodes = [l.strip() for l in f.readlines() if l.strip()]
        nodes = [n for n in raw_nodes if is_valid_node_name(n)]
        skipped = len(raw_nodes) - len(nodes)
        if skipped:
            print(f"⚠️ Filtered {skipped} non-node entries from missing_nodes.txt")
        print(f"📋 Resuming crawl for {len(nodes)} missing nodes")
        for i, node in enumerate(nodes, 1):
            print(f"\n[{i}/{len(nodes)}] {node}")
            try:
                data = extract_node_exhaustive(node)
                if data: index_to_mongo(data)
            except Exception as e:
                print(f"Error crawling {node}: {e}")
        return
    if len(sys.argv) > 1 and not sys.argv[1].isdigit():
        node_name = sys.argv[1]
        try:
            data = extract_node_exhaustive(node_name)
            if data:
                index_to_mongo(data)
                print(f"✅ Surgically indexed: {node_name}")
            else:
                print(f"❌ Extraction failed for {node_name}")
        except Exception as e:
            print(f"Error crawling {node_name}: {e}")
    else:
        start_idx = int(sys.argv[1]) if len(sys.argv) > 1 else 0
        end_idx = int(sys.argv[2]) if len(sys.argv) > 2 else 10
        with open(str(pathlib.Path(__file__).resolve().parent / "full_node_list_raw.txt"), "r") as f:
            raw_nodes = [l.strip() for l in f.readlines() if l.strip()]
        nodes = [n for n in raw_nodes if is_valid_node_name(n)]
        skipped = len(raw_nodes) - len(nodes)
        if skipped:
            print(f"⚠️ Filtered {skipped} non-node entries from list (e.g. .d.ts, .js.map)")
        for i in range(start_idx, min(end_idx, len(nodes))):
            node = nodes[i]
            try:
                data = extract_node_exhaustive(node)
                if data: index_to_mongo(data)
            except Exception as e:
                print(f"Error crawling {node}: {e}")

if __name__ == "__main__":
    main()
