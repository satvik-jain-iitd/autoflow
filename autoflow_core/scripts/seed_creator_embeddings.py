"""Seed real creator data into MongoDB via TUC 2.2a embedding pipeline.

Reads clients/Miraya_Media_House/client_data/creators_seed.json,
POSTs each creator to TUC 2.2a webhook, then runs one test query
against TUC 2.2b to validate the full pipeline end-to-end.

Usage:
    python3 autoflow_core/scripts/seed_creator_embeddings.py
    python3 autoflow_core/scripts/seed_creator_embeddings.py --query "eco skincare Gen Z India"
    python3 autoflow_core/scripts/seed_creator_embeddings.py --dry-run
"""

import json
import sys
import time
from pathlib import Path

import requests

N8N_BASE = "https://n8n.linkright.in/webhook"
TUC_2_2A = f"{N8N_BASE}/miraya-tuc-2-2a-creator-embeddings"
TUC_2_2B = f"{N8N_BASE}/miraya-tuc-2-2b-brand-match"

SEED_FILE = Path("clients/Miraya_Media_House/client_data/creators_seed.json")

DEFAULT_QUERY = "LinkedIn personal branding influencer India B2B ghostwriter"


def embed_creator(creator: dict, dry_run: bool = False) -> dict:
    name = creator.get("name", creator.get("creator_id"))
    if dry_run:
        print(f"  [DRY] Would POST {name}")
        return {"ok": True, "dry_run": True}

    try:
        r = requests.post(TUC_2_2A, json={"creator": creator}, timeout=45)
        if r.status_code == 200:
            data = r.json()
            dims = data.get("embedding_dims", "?")
            print(f"  ✅ {name} — {dims} dims @ {data.get('embedded_at','')[:19]}")
            return data
        else:
            print(f"  ❌ {name} — HTTP {r.status_code}: {r.text[:120]}")
            return {"ok": False, "error": r.text}
    except Exception as e:
        print(f"  ❌ {name} — Exception: {e}")
        return {"ok": False, "error": str(e)}


def search_creators(brief: str, top_k: int = 5) -> list:
    try:
        r = requests.post(TUC_2_2B, json={"brief": brief, "top_k": top_k}, timeout=45)
        if r.status_code == 200:
            return r.json().get("matches", r.json() if isinstance(r.json(), list) else [])
        else:
            print(f"  ❌ Search failed — HTTP {r.status_code}: {r.text[:120]}")
            return []
    except Exception as e:
        print(f"  ❌ Search exception: {e}")
        return []


def main():
    dry_run = "--dry-run" in sys.argv
    query = DEFAULT_QUERY
    if "--query" in sys.argv:
        idx = sys.argv.index("--query")
        if idx + 1 < len(sys.argv):
            query = sys.argv[idx + 1]

    if not SEED_FILE.exists():
        print(f"❌ Seed file not found: {SEED_FILE}")
        sys.exit(1)

    creators = json.loads(SEED_FILE.read_text())
    print(f"\n{'[DRY RUN] ' if dry_run else ''}Seeding {len(creators)} creators via TUC 2.2a...\n")

    results = {"ok": 0, "fail": 0}
    for creator in creators:
        result = embed_creator(creator, dry_run=dry_run)
        if result.get("ok") is not False:
            results["ok"] += 1
        else:
            results["fail"] += 1
        if not dry_run:
            time.sleep(0.5)  # avoid rate-limiting OpenRouter

    print(f"\n{'─'*50}")
    print(f"Seeded: {results['ok']}/{len(creators)} OK, {results['fail']} failed")

    if dry_run:
        print("\n[DRY RUN] Skipping search test.")
        return

    print(f"\nRunning TUC 2.2b search test...\nQuery: \"{query}\"\n")
    matches = search_creators(query, top_k=5)

    if not matches:
        print("No matches returned. Check that 2.2a succeeded and MongoDB has embeddings.")
        sys.exit(1)

    print(f"Top {len(matches)} matches:")
    print(f"{'─'*50}")
    for i, m in enumerate(matches, 1):
        warning = m.get("warning")
        if warning:
            print(f"  ⚠️  {warning}")
            break
        name = m.get("name", m.get("creator_id", "?"))
        sim = m.get("similarity", 0)
        price = m.get("pricing_static_post_inr")
        price_str = f"₹{price:,}" if price else "price unknown"
        niche = m.get("niche", "")[:50]
        print(f"  {i}. {name} (sim={sim:.4f}) — {price_str}")
        print(f"     {niche}")
    print()


if __name__ == "__main__":
    main()
