"""Layer 3 node library crawler — full parameter schema via n8n types API.

Authenticates with n8n, fetches /types/nodes.json (871 nodes, ~15MB),
extracts full parameter schema for each node, bulk-upserts to MongoDB
autoflow.node_library — enriching all existing records with real field
types, defaults, dropdown options, and required flags.

This replaces doc-scraping for parameter-level data. One API call gets
everything: no rate limits, no HTML parsing, no browser needed.

Run:
    python3 autoflow_core/crawler/mass_crawler_layer3.py
    python3 autoflow_core/crawler/mass_crawler_layer3.py --dry-run
    python3 autoflow_core/crawler/mass_crawler_layer3.py --node Slack
"""

import json, os, pathlib, subprocess, sys, time
import requests
from dotenv import load_dotenv

load_dotenv(os.path.expanduser("~/Desktop/Secrets/autoflow/.env"))

N8N_BASE  = "https://n8n.linkright.in"
N8N_USER  = os.getenv("N8N_USER", "")
N8N_PASS  = os.getenv("N8N_PASSWORD", "")
MONGO_PWD = os.getenv("MONGODB_ADMIN_PASSWORD", "")
SSH_KEY   = os.path.expanduser(os.getenv("ORACLE_SSH_KEY", "~/.ssh/oracle_new"))
SSH_HOST  = os.getenv("ORACLE_HOST", "opc@80.225.198.184")

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
TEMP_JSON  = SCRIPT_DIR / "temp_layer3_batch.json"


# ── Auth + fetch ────────────────────────────────────────────────────────────

def n8n_session() -> requests.Session:
    s = requests.Session()
    r = s.post(f"{N8N_BASE}/rest/login",
               json={"emailOrLdapLoginId": N8N_USER, "password": N8N_PASS},
               headers={"Content-Type": "application/json"}, timeout=15)
    if r.status_code != 200:
        raise RuntimeError(f"n8n login failed: {r.status_code} {r.text[:200]}")
    return s


def fetch_node_types(session: requests.Session) -> list:
    print("Fetching /types/nodes.json …")
    r = session.get(f"{N8N_BASE}/types/nodes.json", timeout=60)
    r.raise_for_status()
    data = r.json()
    print(f"  → {len(data)} node types, {len(r.content)//1024} KB")
    return data


# ── Transform ───────────────────────────────────────────────────────────────

def _derive_operations(properties: list) -> list:
    """Extract resource + operation option lists for backward compat."""
    ops = []
    for prop in properties:
        if prop.get("name") in ("resource", "operation") and prop.get("type") == "options":
            for opt in prop.get("options", []):
                label = opt.get("name") or opt.get("value", "")
                if label and label not in ops:
                    ops.append(label)
    return ops[:40]


def _derive_fields(properties: list) -> list:
    """Compact field list for backward compat with generator."""
    fields = []
    skip = {"resource", "operation", "authentication"}
    for prop in properties:
        name = prop.get("name", "")
        if name in skip:
            continue
        entry = {
            "label": prop.get("displayName", name),
            "name": name,
            "type": prop.get("type", "string"),
        }
        if "default" in prop:
            entry["default"] = prop["default"]
        if prop.get("required"):
            entry["required"] = True
        opts = prop.get("options", [])
        if opts and prop.get("type") == "options":
            entry["options"] = [o.get("value", o.get("name", "")) for o in opts[:20]]
        fields.append(entry)
    return fields[:60]


def transform_node(raw: dict) -> dict:
    """Convert n8n node type definition to node_library document."""
    n8n_name    = raw.get("name", "")
    display     = raw.get("displayName", "")
    description = raw.get("description", "")
    properties  = raw.get("properties", [])
    version     = raw.get("defaultVersion") or raw.get("version", 1)
    codex       = raw.get("codex", {})
    credentials = [
        c.get("name", "") for c in raw.get("credentials", [])
    ]

    # Normalise node key: use displayName, strip spaces → "HttpRequest" style
    # Fall back to last segment of n8n internal name
    if display:
        node_key = display.replace(" ", "")
    else:
        node_key = n8n_name.split(".")[-1]
        node_key = node_key[0].upper() + node_key[1:] if node_key else n8n_name

    return {
        "node":         node_key,
        "n8n_name":     n8n_name,
        "display_name": display,
        "description":  description,
        "version":      version,
        "credentials":  credentials,
        "parameters":   properties,           # full schema — the Layer 3 payload
        "operations":   _derive_operations(properties),
        "fields":       _derive_fields(properties),
        "categories":   codex.get("categories", []),
        "aliases":      codex.get("alias", []),
        "inputs":       raw.get("inputs", []),
        "outputs":      raw.get("outputs", []),
        "layer":        3,
        "crawled_at":   time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }


# ── MongoDB upsert via SSH mongoimport ──────────────────────────────────────

def bulk_upsert(docs: list) -> bool:
    print(f"\nWriting {len(docs)} docs to temp file …")
    TEMP_JSON.write_text(json.dumps(docs))
    print(f"  → {TEMP_JSON.stat().st_size // 1024} KB")

    print("SCP to Oracle VM …")
    scp = (
        f"scp -i {SSH_KEY} -o StrictHostKeyChecking=no "
        f"{TEMP_JSON} {SSH_HOST}:/tmp/temp_layer3_batch.json"
    )
    r = subprocess.run(scp, shell=True, capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        print(f"  ❌ SCP failed: {r.stderr[:200]}")
        return False
    print("  → uploaded")

    print("mongoimport upsert …")
    ssh = (
        f"ssh -i {SSH_KEY} -o StrictHostKeyChecking=no {SSH_HOST} "
        f"\"mongoimport --host 127.0.0.1 --db autoflow "
        f"-u miraya_app -p '{MONGO_PWD}' "
        f"--authenticationDatabase autoflow "
        f"--collection node_library --mode upsert --upsertFields node "
        f"--file /tmp/temp_layer3_batch.json --jsonArray\""
    )
    r2 = subprocess.run(ssh, shell=True, capture_output=True, text=True, timeout=180)
    out = r2.stdout + r2.stderr
    print(f"  {out.strip()[:300]}")
    return r2.returncode == 0


# ── Entry point ─────────────────────────────────────────────────────────────

def main():
    dry_run     = "--dry-run" in sys.argv
    single_node = None
    for a in sys.argv[1:]:
        if not a.startswith("--"):
            single_node = a

    session = n8n_session()
    print("  → logged in")

    raw_nodes = fetch_node_types(session)

    if single_node:
        raw_nodes = [
            n for n in raw_nodes
            if single_node.lower() in (n.get("displayName", "") + n.get("name", "")).lower()
        ]
        print(f"  → filtered to {len(raw_nodes)} matching '{single_node}'")

    print(f"\nTransforming {len(raw_nodes)} nodes …")
    docs = [transform_node(n) for n in raw_nodes]

    # Stats
    total_params = sum(len(d["parameters"]) for d in docs)
    avg_params   = total_params // len(docs) if docs else 0
    print(f"  → total parameters: {total_params:,}  avg/node: {avg_params}")

    if dry_run:
        sample = docs[0] if docs else {}
        print(f"\nDRY RUN — sample ({sample.get('node','?')}):")
        print(f"  ops:    {sample.get('operations', [])[:5]}")
        print(f"  fields: {[f['label'] for f in sample.get('fields', [])[:5]]}")
        print(f"  params: {len(sample.get('parameters', []))}")
        print("\nWould upsert to autoflow.node_library. Re-run without --dry-run to apply.")
        return

    ok = bulk_upsert(docs)
    if ok:
        print(f"\n✅ Layer 3 crawl complete — {len(docs)} nodes upserted with full parameter schema.")
    else:
        print("\n❌ mongoimport failed — check SSH + MongoDB credentials.")
        sys.exit(1)

    # Cleanup temp file
    if TEMP_JSON.exists():
        TEMP_JSON.unlink()


if __name__ == "__main__":
    main()
