"""
HTTP+BeautifulSoup doc crawler — replaces agent-browser-based v3.
Scrapes docs.n8n.io for each node, upserts compact docs to MongoDB.

Usage:
    python3 autoflow_core/crawler/mass_crawler_v4.py --missing
    python3 autoflow_core/crawler/mass_crawler_v4.py HttpRequest
    python3 autoflow_core/crawler/mass_crawler_v4.py 1 50
    python3 autoflow_core/crawler/mass_crawler_v4.py           # all nodes
"""
import os, re, json, time, subprocess, pathlib, sys
from typing import Optional

import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv

load_dotenv(os.path.expanduser("~/Desktop/Secrets/autoflow/.env"))
MONGO_PASSWORD = os.getenv("MONGODB_ADMIN_PASSWORD", "")
_ssh_key_env = os.getenv("ORACLE_SSH_KEY", "~/.ssh/oracle_new")
SSH_KEY = os.path.expanduser(_ssh_key_env)
if not os.path.exists(SSH_KEY):
    SSH_KEY = os.path.expanduser("~/.ssh/oracle_new")
SSH_HOST = os.getenv("ORACLE_HOST", "opc@80.225.198.184")

DOCS_BASE = "https://docs.n8n.io"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; MirayaCrawler/4.0)"}
CRAWL_DELAY = 0.4  # seconds between requests

VALID_NODE = re.compile(r"^[A-Z][A-Za-z0-9]+$")

AI_PORTS = [
    "Chat Model", "Memory", "Tool", "Output Parser",
    "Embeddings", "Vector Store", "Document Loader", "Text Splitter",
]

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
TEMP_JSON = SCRIPT_DIR / "temp_node_v4.json"


def is_valid(name: str) -> bool:
    return bool(VALID_NODE.match(name))


def candidate_urls(node_name: str) -> list:
    slug = node_name.lower()
    base_patterns = [
        f"{DOCS_BASE}/integrations/builtin/core-nodes/n8n-nodes-base.{slug}/",
        f"{DOCS_BASE}/integrations/builtin/app-nodes/n8n-nodes-base.{slug}/",
        f"{DOCS_BASE}/integrations/builtin/trigger-nodes/n8n-nodes-base.{slug}trigger/",
        f"{DOCS_BASE}/integrations/builtin/trigger-nodes/n8n-nodes-base.{slug}/",
        f"{DOCS_BASE}/integrations/builtin/cluster-nodes/sub-nodes/n8n-nodes-langchain.{slug}/",
        f"{DOCS_BASE}/integrations/builtin/cluster-nodes/root-nodes/n8n-nodes-langchain.{slug}/",
    ]
    # LangChain/AI nodes — bump langchain patterns to front
    if node_name.upper().startswith("LM") or "Langchain" in node_name or "Agent" in node_name:
        lc = [u for u in base_patterns if "langchain" in u]
        rest = [u for u in base_patterns if "langchain" not in u]
        return lc + rest
    return base_patterns


def fetch_html(node_name: str) -> tuple:
    for url in candidate_urls(node_name):
        try:
            r = requests.get(url, headers=HEADERS, timeout=15, allow_redirects=True)
            if r.status_code == 200 and len(r.text) > 800:
                return r.text, url
        except Exception:
            continue
    return None, None


def parse_doc(html: str, node_name: str, url: str) -> dict:
    soup = BeautifulSoup(html, "html.parser")

    # Remove nav/header/footer noise
    for tag in soup.find_all(["nav", "header", "footer", "aside"]):
        tag.decompose()

    content = (
        soup.find("main")
        or soup.find("article")
        or soup.find("div", class_=re.compile(r"content|vp-doc|markdown"))
        or soup
    )

    # Description: first substantive paragraph
    description = ""
    for p in content.find_all("p"):
        text = p.get_text(" ", strip=True)
        if len(text) > 40:
            description = text[:350]
            break

    # Operations: h2/h3 headings (skip boilerplate sections)
    SKIP_HEADINGS = {
        "prerequisites", "related resources", "templates", "credentials",
        "what's new", "on this page", "contents",
    }
    operations = []
    for tag in content.find_all(["h2", "h3"]):
        text = tag.get_text(strip=True)
        if text and text.lower() not in SKIP_HEADINGS and len(text) < 120:
            operations.append(text)

    # Fields: from tables (Parameter / Description columns)
    fields = []
    seen_labels = set()
    for table in content.find_all("table"):
        for row in table.find_all("tr"):
            cells = row.find_all("td")
            if len(cells) >= 2:
                label = cells[0].get_text(strip=True)
                desc = cells[1].get_text(" ", strip=True)[:200]
                if label and label not in seen_labels and len(label) < 80:
                    fields.append({"label": label, "desc": desc})
                    seen_labels.add(label)

    # Fields: definition lists
    for dl in content.find_all("dl"):
        dts = dl.find_all("dt")
        dds = dl.find_all("dd")
        for dt, dd in zip(dts, dds):
            label = dt.get_text(strip=True)
            desc = dd.get_text(" ", strip=True)[:200]
            if label and label not in seen_labels:
                fields.append({"label": label, "desc": desc})
                seen_labels.add(label)

    # Detect required AI sub-node ports
    full_text = content.get_text(" ")
    required_child_ports = [p for p in AI_PORTS if p.lower() in full_text.lower()]

    return {
        "node": node_name,
        "source_url": url,
        "description": description,
        "operations": operations[:25],
        "fields": fields[:35],
        "required_child_ports": required_child_ports,
        "crawled_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }


def crawl_node(node_name: str) -> Optional[dict]:
    if not is_valid(node_name):
        print(f"  ⚠️  Skip invalid: {node_name}")
        return None

    html, url = fetch_html(node_name)
    if not html:
        print(f"  ❌ No doc: {node_name}")
        return {
            "node": node_name, "source_url": None,
            "description": "", "operations": [], "fields": [],
            "required_child_ports": [],
            "crawled_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }

    data = parse_doc(html, node_name, url)
    print(f"  ✅ {node_name} — {len(data['operations'])} ops, {len(data['fields'])} fields")
    return data


def index_to_mongo(data: dict):
    TEMP_JSON.write_text(json.dumps([data]))
    scp = (
        f"scp -i {SSH_KEY} -o StrictHostKeyChecking=no "
        f"{TEMP_JSON} {SSH_HOST}:/tmp/temp_node_v4.json"
    )
    subprocess.run(scp, shell=True, capture_output=True)

    # mongoimport handles upsert natively — no JS quoting hell
    ssh = (
        f"ssh -i {SSH_KEY} -o StrictHostKeyChecking=no {SSH_HOST} "
        f"\"mongoimport --host 127.0.0.1 --db autoflow "
        f"-u miraya_app -p '{MONGO_PASSWORD}' "
        f"--authenticationDatabase autoflow "
        f"--collection node_library --mode upsert --upsertFields node "
        f"--file /tmp/temp_node_v4.json --jsonArray --quiet\""
    )
    res = subprocess.run(ssh, shell=True, capture_output=True, text=True)
    if res.returncode != 0:
        print(f"  ⚠️  Mongo write failed: {res.stderr[:120]}")


def load_missing() -> list:
    f = SCRIPT_DIR / "missing_nodes.txt"
    if not f.exists():
        print("❌ missing_nodes.txt not found. Run find_missing_nodes.py first.")
        sys.exit(1)
    return [n for n in f.read_text().splitlines() if n.strip() and is_valid(n.strip())]


def load_all() -> list:
    f = SCRIPT_DIR / "full_node_list_raw.txt"
    return [n for n in f.read_text().splitlines() if n.strip() and is_valid(n.strip())]


def run_batch(nodes: list):
    total = len(nodes)
    ok = fail = 0
    for i, node in enumerate(nodes, 1):
        print(f"\n[{i}/{total}] {node}")
        data = crawl_node(node)
        if data:
            index_to_mongo(data)
            if data["source_url"]:
                ok += 1
            else:
                fail += 1
        time.sleep(CRAWL_DELAY)
    print(f"\n{'─'*50}")
    print(f"Done: {ok} found, {fail} no-doc, {total - ok - fail} skipped")


def main():
    args = sys.argv[1:]

    if "--missing" in args:
        nodes = load_missing()
        print(f"📋 Crawling {len(nodes)} missing nodes\n")
        run_batch(nodes)
        return

    if len(args) == 1 and not args[0].startswith("-") and not args[0].isdigit():
        data = crawl_node(args[0])
        if data:
            index_to_mongo(data)
        return

    all_nodes = load_all()

    if len(args) == 2 and args[0].isdigit() and args[1].isdigit():
        nodes = all_nodes[int(args[0]) - 1 : int(args[1])]
    elif len(args) == 1 and args[0].isdigit():
        nodes = all_nodes[: int(args[0])]
    else:
        nodes = all_nodes

    print(f"📋 Crawling {len(nodes)} nodes\n")
    run_batch(nodes)


if __name__ == "__main__":
    main()
