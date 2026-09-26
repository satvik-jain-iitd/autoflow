"""Parse signed BRW xlsx → update master PBO/PBUC/TUC mapping sheet.

Usage:
    python3 brw_to_mapping.py path/to/brw.xlsx
    python3 brw_to_mapping.py path/to/brw.xlsx --output path/to/mapping.xlsx

If --output is omitted, updates autoflow_core/templates/00_engine_standards/pbo_pbuc_tuc_mapping_sheet_v1.xlsx
"""

import csv
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

# Optional xlsx support — falls back to md if openpyxl not available
try:
    from openpyxl import Workbook, load_workbook
    HAS_XLSX = True
except ImportError:
    HAS_XLSX = False


BRW_EXPECTED_TABS = [
    "Cover", "PBO List", "PBUC List", "TUC List",
    "Data Sources", "Success Metrics", "Out-of-Scope",
    "Deployment Model", "Pricing & Timeline", "Risks", "Sign-Off",
]

MAPPING_COLUMNS = [
    "PBO ID", "PBO Name", "PBUC ID", "PBUC Name",
    "TUC ID", "TUC Description", "Trigger", "Action Stack",
    "Data Schema Link", "Success Metric", "Owner",
    "Status", "Dev Hours Est", "Dev Hours Actual",
    "Robustness Level", "Signed-off Date",
]


def parse_brw_xlsx(path: str) -> Dict[str, Any]:
    """Extract data from a signed BRW xlsx."""
    wb = load_workbook(path, read_only=True, data_only=True)
    result: Dict[str, Any] = {
        "client_name": "",
        "date": "",
        "pbos": [],
        "pbucs": [],
        "tucs": [],
    }
    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            continue
        header = [str(c or "").strip() for c in rows[0]]
        if sheet_name == "Cover":
            for row in rows[1:]:
                if row[0] and "client" in str(row[0]).lower():
                    result["client_name"] = str(row[1] or "")
                if row[0] and "date" in str(row[0]).lower():
                    result["date"] = str(row[1] or "")
        elif "PBO List" in sheet_name and "PBO ID" in header:
            for row in rows[1:]:
                if row[0]:
                    result["pbos"].append({
                        "pbo_id": str(row[0] or ""),
                        "pbo_name": str(row[1] or ""),
                        "priority": str(row[2] or ""),
                    })
        elif "PBUC List" in sheet_name and "PBUC ID" in header:
            for row in rows[1:]:
                if row[0]:
                    result["pbucs"].append({
                        "pbo_id": str(row[0] or ""),
                        "pbuc_id": str(row[1] or ""),
                        "pbuc_name": str(row[2] or ""),
                        "priority": str(row[3] or ""),
                    })
        elif "TUC List" in sheet_name and "TUC ID" in header:
            for row in rows[1:]:
                if row[0]:
                    result["tucs"].append({
                        "tuc_id": str(row[0] or ""),
                        "tuc_name": str(row[1] or ""),
                        "pbuc_id": str(row[2] or ""),
                        "trigger": str(row[3] or ""),
                        "est_hours": str(row[4] or ""),
                        "robustness": str(row[5] or ""),
                    })
    wb.close()
    return result


def write_mapping_xlsx(brw_data: Dict[str, Any], output_path: str) -> None:
    """Write master mapping xlsx from parsed BRW data."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Mapping"
    ws.append(MAPPING_COLUMNS)
    for tuc in brw_data.get("tucs", []):
        pbuc = next(
            (p for p in brw_data.get("pbucs", []) if p["pbuc_id"] == tuc["pbuc_id"]),
            None,
        )
        pbo_id = pbuc["pbo_id"] if pbuc else ""
        pbo = next(
            (p for p in brw_data.get("pbos", []) if p["pbo_id"] == pbo_id),
            None,
        )
        ws.append([
            pbo_id,
            pbo["pbo_name"] if pbo else "",
            tuc["pbuc_id"],
            pbuc["pbuc_name"] if pbuc else "",
            tuc["tuc_id"],
            tuc["tuc_name"],
            tuc["trigger"],
            "",
            "",
            "",
            "",
            "Designed",
            tuc["est_hours"],
            "",
            tuc["robustness"],
            brw_data.get("date", ""),
        ])
    # Summary sheet
    ws2 = wb.create_sheet("Summary")
    ws2.append(["Client", brw_data.get("client_name", "")])
    ws2.append(["Date", brw_data.get("date", "")])
    ws2.append(["PBOs", len(brw_data.get("pbos", []))])
    ws2.append(["PBUCs", len(brw_data.get("pbucs", []))])
    ws2.append(["TUCs", len(brw_data.get("tucs", []))])
    wb.save(output_path)


def write_mapping_csv(brw_data: Dict[str, Any], output_path: str) -> None:
    """Fallback: write mapping as CSV if openpyxl not available."""
    with open(output_path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(MAPPING_COLUMNS)
        for tuc in brw_data.get("tucs", []):
            w.writerow([
                tuc.get("tuc_id"), tuc.get("tuc_name"), tuc.get("pbuc_id"),
                "", tuc.get("tuc_id"), tuc.get("tuc_name"),
                tuc.get("trigger"), "", "", "", "",
                "Designed", tuc.get("est_hours"), "", tuc.get("robustness"),
                brw_data.get("date", ""),
            ])


def write_json_report(brw_data: Dict[str, Any], output_path: str) -> None:
    """Write BRW data as JSON for use by other drafters."""
    with open(output_path, "w") as f:
        json.dump(brw_data, f, indent=2, default=str)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 brw_to_mapping.py <brw.xlsx> [--output mapping.xlsx] [--json]")
        sys.exit(2)
    brw_path = sys.argv[1]
    if not Path(brw_path).exists():
        print(f"❌ BRW file not found: {brw_path}")
        sys.exit(1)
    output = None
    emit_json = "--json" in sys.argv
    for i, arg in enumerate(sys.argv):
        if arg == "--output" and i + 1 < len(sys.argv):
            output = sys.argv[i + 1]
    if not output:
        output = str(Path(__file__).parent.parent / "templates" / "00_engine_standards" / "pbo_pbuc_tuc_mapping_sheet_v1.xlsx")
    ext = Path(brw_path).suffix.lower()
    if ext == ".json":
        with open(brw_path) as f:
            data = json.load(f)
    else:
        data = parse_brw_xlsx(brw_path)
    if not data.get("tucs"):
        print("⚠️  No TUCs found in BRW — check sheet names and column headers")
        sys.exit(1)
    out_path = Path(output)
    if out_path.suffix == ".json":
        write_json_report(data, output)
    elif HAS_XLSX or out_path.suffix == ".xlsx":
        write_mapping_xlsx(data, output)
    else:
        csv_out = out_path.with_suffix(".csv")
        write_mapping_csv(data, str(csv_out))
        output = str(csv_out)
    print(f"✅ Mapping written to {output}")
    print(f"   Client: {data['client_name']}")
    print(f"   PBOs: {len(data['pbos'])} | PBUCs: {len(data['pbucs'])} | TUCs: {len(data['tucs'])}")
