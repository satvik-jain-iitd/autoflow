"""Organises all MIRAYA workflows into a clean folder hierarchy in n8n.

Hierarchy:
  Miraya/
    ├── PBO1-LeadGen          ← MIRAYA-PBO1-* workflows
    ├── PBO2-CreatorMatch     ← MIRAYA-PBO2-* workflows
    ├── PBO3-CampaignOps      ← MIRAYA-PBO3-* workflows
    ├── Sub-workflows         ← MIRAYA-SUB-* workflows
    └── Config                ← MIRAYA-CONFIG-* workflows

Uses n8n internal /rest API (session auth via N8N_USER/N8N_PASSWORD), since the
public /api/v1 doesn't expose folder operations.
"""

import os
import sys

import requests
from dotenv import load_dotenv

load_dotenv(os.path.expanduser("~/Desktop/Secrets/autoflow/.env"))
EMAIL = os.getenv("N8N_USER")
PASSWORD = os.getenv("N8N_PASSWORD")
PID = "IW9uQ1V084WZWfb2"
B = "https://n8n.linkright.in"
HEAD = {"browser-id": "miraya-orga-001"}


def login() -> requests.Session:
    s = requests.Session()
    r = s.post(f"{B}/rest/login",
               json={"emailOrLdapLoginId": EMAIL, "password": PASSWORD},
               headers={**HEAD, "Content-Type": "application/json"})
    if r.status_code != 200:
        sys.exit(f"login failed: {r.status_code} {r.text[:200]}")
    return s


def ensure_folder(s: requests.Session, name: str, parent_id: str | None) -> str:
    """Return folder id; create if not exists."""
    r = s.get(f"{B}/rest/projects/{PID}/folders", headers=HEAD)
    existing = r.json().get("data", [])
    for f in existing:
        if f.get("name") == name:
            f_parent = (f.get("parentFolder") or {}).get("id")
            if f_parent == parent_id:
                return f["id"]
    payload = {"name": name}
    if parent_id:
        payload["parentFolderId"] = parent_id
    r = s.post(f"{B}/rest/projects/{PID}/folders",
               headers={**HEAD, "Content-Type": "application/json"},
               json=payload)
    if r.status_code not in (200, 201):
        raise RuntimeError(f"create folder {name}: {r.status_code} {r.text[:200]}")
    return r.json()["data"]["id"]


def move_workflow(s: requests.Session, workflow_id: str, folder_id: str | None) -> bool:
    r = s.patch(f"{B}/rest/workflows/{workflow_id}",
                headers={**HEAD, "Content-Type": "application/json"},
                json={"parentFolderId": folder_id})
    return r.status_code == 200


def list_workflows(s: requests.Session) -> list[dict]:
    r = s.get(f"{B}/rest/workflows?limit=200", headers=HEAD)
    return r.json().get("data", [])


def main():
    s = login()
    print("logged in")

    miraya = ensure_folder(s, "Miraya", None)
    print(f"Miraya root folder: {miraya}")

    folders = {
        "MIRAYA-PBO1":   ensure_folder(s, "PBO1-LeadGen", miraya),
        "MIRAYA-PBO2":   ensure_folder(s, "PBO2-CreatorMatch", miraya),
        "MIRAYA-PBO3":   ensure_folder(s, "PBO3-CampaignOps", miraya),
        "MIRAYA-AURORA": ensure_folder(s, "Aurora", miraya),
        "MIRAYA-SUB":    ensure_folder(s, "Sub-workflows", miraya),
        "MIRAYA-CONFIG": ensure_folder(s, "Config", miraya),
    }
    for prefix, fid in folders.items():
        print(f"  {prefix:14s} → {fid}")

    wfs = list_workflows(s)
    print(f"\n{len(wfs)} total workflows on instance")

    moved = 0
    skipped = 0
    legacy_moved = 0
    for w in wfs:
        name = w.get("name", "")
        wid = w["id"]
        # Find matching prefix
        target = None
        for prefix, fid in folders.items():
            if name.startswith(prefix):
                target = fid
                break
        if not target:
            # Legacy `[MIRAYA] ...` workflow → PBO1-LeadGen
            if name.startswith("[MIRAYA]"):
                target = folders["MIRAYA-PBO1"]
                legacy_moved += 1
        if not target:
            skipped += 1
            continue
        if move_workflow(s, wid, target):
            print(f"  ✅ {name}")
            moved += 1
        else:
            print(f"  ❌ {name}")

    print(f"\nMoved {moved} workflows (incl. {legacy_moved} legacy). Skipped {skipped} non-MIRAYA.")


if __name__ == "__main__":
    main()
