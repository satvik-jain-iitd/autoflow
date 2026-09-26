"""Claude/Gemini call that takes BRW row + blueprint TUC row → WDD draft.

Generates a Workflow Design Document markdown file per TUC
using the WDD template and structured data from BRW + vertical blueprint.

Usage:
    python3 wdd_drafter.py <client_code> <tuc_id> [--brw brw.json] [--blueprint blueprint.md]

Without --brw/--blueprint, reads from canonical paths in clients/<client_code>/.
"""

import json
import re
import sys
from datetime import datetime
from glob import glob
from pathlib import Path
from typing import Any, Dict, List, Optional

# Template path
WDD_TEMPLATE_PATH = (
    Path(__file__).resolve().parent.parent
    / "templates" / "10_plan_phase" / "wdd_workflow_design_document_v1.md"
)


def load_template() -> str:
    template = WDD_TEMPLATE_PATH.read_text()
    return template


def load_brw_json(path: str) -> Dict[str, Any]:
    with open(path) as f:
        return json.load(f)


def load_blueprint(path: str) -> List[Dict[str, str]]:
    """Parse a blueprint_template_v2.md TUC table into structured rows."""
    text = Path(path).read_text()
    rows: List[Dict[str, str]] = []
    # Find TUC table under §2
    in_table = False
    for line in text.splitlines():
        if line.strip().startswith("| TUC ID"):
            in_table = True
            continue
        if in_table:
            if not line.strip().startswith("|"):
                in_table = False
                continue
            cols = [c.strip() for c in line.split("|")[1:-1]]
            if len(cols) >= 7:
                rows.append({
                    "tuc_id": cols[0],
                    "tuc_name": cols[1],
                    "pbuc_id": cols[2],
                    "trigger": cols[3],
                    "data_schema_link": cols[4],
                    "success_metric": cols[5],
                    "owner": cols[6],
                })
    return rows


def fill_wdd_template(
    template: str,
    client_data: Dict[str, str],
    tuc_row: Dict[str, str],
    pbuc_row: Optional[Dict[str, str]],
    pbo_row: Optional[Dict[str, str]],
) -> str:
    """Replace {{placeholders}} in WDD template with data."""
    replacements = {
        "{{TUC_ID}}": tuc_row.get("tuc_id", "TUC-?"),
        "{{TUC_Name}}": tuc_row.get("tuc_name", ""),
        "{{Client_Name}}": client_data.get("client_name", ""),
        "{{PBO_ID}}": pbo_row.get("pbo_id", "") if pbo_row else "",
        "{{PBO_Name}}": pbo_row.get("pbo_name", "") if pbo_row else "",
        "{{PBUC_ID}}": pbuc_row.get("pbuc_id", "") if pbuc_row else "",
        "{{PBUC_Name}}": pbuc_row.get("pbuc_name", "") if pbuc_row else "",
        "{{YYYY-MM-DD}}": datetime.now().strftime("%Y-%m-%d"),
        "{{X}}": "1",
        "{{N}}": "1",
        "{{n8n_node_type}}": tuc_row.get("trigger", ""),
        "{{trigger_type}}": tuc_row.get("trigger", ""),
    }
    for key, val in replacements.items():
        template = template.replace(key, val)
    return template


def ensure_output_dir(client_code: str) -> Path:
    base = (
        Path(__file__).resolve().parent.parent.parent
        / "clients" / client_code / "plan_artifacts"
    )
    base.mkdir(parents=True, exist_ok=True)
    return base


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python3 wdd_drafter.py <client_code> <tuc_id> [--brw brw.json] [--blueprint blueprint.md]")
        sys.exit(2)
    client_code = sys.argv[1]
    tuc_id = sys.argv[2]
    brw_path = None
    blueprint_path = None
    for i, arg in enumerate(sys.argv):
        if arg == "--brw" and i + 1 < len(sys.argv):
            brw_path = sys.argv[i + 1]
        if arg == "--blueprint" and i + 1 < len(sys.argv):
            blueprint_path = sys.argv[i + 1]
    if not brw_path:
        guess = Path(f"clients/{client_code}/plan_artifacts/brw_{client_code}.json")
        if guess.exists():
            brw_path = str(guess)
    if not blueprint_path:
        guess = Path(f"industry_verticals/*/blueprint_template.md")
        matches = list(glob(str(guess)))
        if matches:
            blueprint_path = matches[0]
    template = load_template()
    brw_data = {}
    if brw_path and Path(brw_path).exists():
        brw_data = load_brw_json(brw_path)
    blueprint_rows = []
    if blueprint_path and Path(blueprint_path).exists():
        blueprint_rows = load_blueprint(blueprint_path)
    # Match the TUC row
    tuc_row = next((r for r in blueprint_rows if r["tuc_id"] == tuc_id), {})
    pbuc_row = None
    pbo_row = None
    if tuc_row:
        pbuc_id = tuc_row.get("pbuc_id", "")
        if pbuc_id:
            pbuc_rows = [
                r for r in brw_data.get("pbucs", [])
                if r.get("pbuc_id") == pbuc_id
            ]
            pbuc_row = pbuc_rows[0] if pbuc_rows else None
            if pbuc_row and pbuc_row.get("pbo_id"):
                pbo_rows = [
                    r for r in brw_data.get("pbos", [])
                    if r.get("pbo_id") == pbuc_row["pbo_id"]
                ]
                pbo_row = pbo_rows[0] if pbo_rows else None
    client_info = {
        "client_name": brw_data.get("client_name", client_code),
        "date": brw_data.get("date", ""),
    }
    wdd_content = fill_wdd_template(template, client_info, tuc_row, pbuc_row, pbo_row)
    out_dir = ensure_output_dir(client_code)
    out_path = out_dir / f"03_wdd_{tuc_id}_{client_code}_v1.md"
    out_path.write_text(wdd_content)
    print(f"✅ WDD generated: {out_path}")
