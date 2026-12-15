#!/usr/bin/env python3
"""
demo_run.py - send a demo dataset through SAL-1 on YOUR n8n and score the result.

It needs the demo path to be published (install.py --publish) and the test key (install.py --make-test-key).
Nothing is sent to a real person: dry_run is on, the test webhook runs in test mode, and every address ends in example.com.

    export N8N_URL=http://localhost:5678
    export N8N_API_KEY=...                       # the same key install.py uses
    python3 install/demo_run.py                  # 40 dental-clinic enquiries
    python3 install/demo_run.py --limit 5        # only the first 5
    python3 install/demo_run.py --clear          # empty the five AutoFlow tables first (local n8n only)

What it does, in order:
  1. (--clear) empties the AutoFlow Data Tables, so the run starts from zero. Refused unless n8n is on this computer.
  2. Puts the dataset's "people we already know" into the lead table, once.
  3. Sends every enquiry to the test webhook of SAL1 MAIN 01 and keeps each answer.
  4. Saves the answers to install/results_<host>.json and scores them against expected.json.
"""
import argparse
import csv
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import install as I  # noqa: E402  (same folder: api(), pages(), state_path())

TABLES = ["core_run_log", "core_decision_log", "sal_leads", "sal1_enquiries", "sal_bookings"]
LOCAL = ("localhost", "127.0.0.1", "[::1]", "host.docker.internal")


def host():
    return re.sub(r"^https?://", "", os.environ.get("N8N_URL", "http://localhost:5678")).split("/")[0]


def test_key():
    header = os.environ.get("AUTOFLOW_TEST_HEADER", "X-AutoFlow-Test")
    value = os.environ.get("AUTOFLOW_TEST_KEY", "")
    if not value:
        path = I.test_key_path()
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                value = f.read().strip()
    if not value:
        sys.exit("No test key. Run: python3 install/install.py --make-test-key\n"
                 "(or set AUTOFLOW_TEST_KEY to the value of the 'AutoFlow Test Key' credential in n8n).")
    return header, value


def table_ids():
    try:
        with open(I.state_path(), encoding="utf-8") as f:
            t = json.load(f).get("tables") or {}
    except (OSError, ValueError):
        t = {}
    if not all(n in t for n in TABLES):
        t = {d["name"]: d["id"] for d in I.pages("/data-tables?limit=100")}
    missing = [n for n in TABLES if n not in t]
    if missing:
        sys.exit("These Data Tables are not on this n8n: " + ", ".join(missing) + ". Run install.py first.")
    return t


def main():
    ap = argparse.ArgumentParser(description="Replay a demo dataset through SAL-1 and score it.")
    ap.add_argument("--dir", default=os.path.join(ROOT, "demo_data", "sal1", "dental_clinic"))
    ap.add_argument("--path", default="sal1-main01-test", help="test webhook path of the intake workflow")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--delay", type=float, default=0.5, help="seconds between enquiries")
    ap.add_argument("--timeout", type=int, default=180, help="seconds to wait for one answer (a local model can be slow)")
    ap.add_argument("--no-seed", action="store_true", help="do not load seed_leads.csv")
    ap.add_argument("--clear", action="store_true", help="empty the five AutoFlow tables first (only on a local n8n)")
    a = ap.parse_args()

    base = os.environ.get("N8N_URL", "http://localhost:5678").rstrip("/")
    header, value = test_key()
    tables = table_ids()

    if a.clear:
        if host().split(":")[0] not in LOCAL:
            sys.exit(f"--clear is refused: {host()} is not on this computer. Empty the tables in the n8n UI if you really mean it.")
        for n in TABLES:
            res = I.api("DELETE", f"/data-tables/{tables[n]}/rows/clear")
            print(f"cleared  {n} ({(res or {}).get('deletedCount', '?')} rows)")

    if not a.no_seed and os.path.exists(os.path.join(a.dir, "seed_leads.csv")):
        have = {(r.get("email") or "").lower() for r in I.pages(f"/data-tables/{tables['sal_leads']}/rows?limit=250")}
        with open(os.path.join(a.dir, "seed_leads.csv"), encoding="utf-8") as f:
            seeds = [r for r in csv.DictReader(f) if r["email"].lower() not in have]
        rows = [{"record_key": r["lead_id"], "name": r["name"], "email": r["email"].lower(), "phone": r["phone"],
                 "phone_digits": re.sub(r"\D", "", r["phone"]), "status": r["status"],
                 "service_interest": r["service_interest"], "first_contact_at": r["created_at"],
                 "last_contact_at": r["created_at"], "message_count": "1", "source_channel": "seed"} for r in seeds]
        if rows:
            I.api("POST", f"/data-tables/{tables['sal_leads']}/rows", {"data": rows, "returnType": "count"})
        print(f"seeded   {len(rows)} known people into sal_leads ({len(have)} rows were already there)")

    with open(os.path.join(a.dir, "enquiries.json"), encoding="utf-8") as f:
        enquiries = json.load(f)
    if a.limit:
        enquiries = enquiries[:a.limit]
    url = f"{base}/webhook/{a.path}"
    print(f"Sending {len(enquiries)} enquiries to {url}")
    results, failed = [], 0
    for n, e in enumerate(enquiries, 1):
        req = urllib.request.Request(url, data=json.dumps(e).encode(), method="POST",
                                     headers={"Content-Type": "application/json", header: value, "User-Agent": "autoflow-installer/1.0"})
        t = time.time()
        try:
            with urllib.request.urlopen(req, timeout=a.timeout) as resp:
                r = (json.loads(resp.read().decode() or "{}").get("result")) or {}
            r.setdefault("enquiry_id", e["enquiry_id"])
            results.append(r)
            print("%3d  %s  %-18s %-22s %-10s %s%s" % (n, e["enquiry_id"], r.get("intent", ""), r.get("action", ""), r.get("status", ""),
                                                       "fallback " if r.get("used_fallback") else "", "%.0fs" % (time.time() - t)))
        except urllib.error.HTTPError as err:
            failed += 1
            hint = {404: "not published? run install.py --publish", 403: "wrong test key", 401: "wrong test key"}.get(err.code, "open Executions in n8n and read the failed run")
            print("%3d  %s  -> HTTP %s (%s)" % (n, e["enquiry_id"], err.code, hint))
        except Exception as err:  # connection refused, timeout
            failed += 1
            print("%3d  %s  -> failed: %s" % (n, e["enquiry_id"], err))
        if n < len(enquiries):
            time.sleep(a.delay)

    out = os.path.join(HERE, "results_" + re.sub(r"[^A-Za-z0-9]+", "_", host()).strip("_") + ".json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(f"\n{len(results)} answers saved to {os.path.relpath(out, ROOT)}; {failed} failed.")
    fb = sum(1 for r in results if r.get("used_fallback"))
    if fb:
        print(f"{fb} of {len(results)} replies used the fixed template because the AI model did not answer. "
              "Check settings.ai in the Config node (is Ollama running? is the model pulled?).")
    if results:
        print()
        subprocess.call([sys.executable, os.path.join(ROOT, "demo_data", "generate_demo_dataset.py"), "score",
                         "--dir", a.dir, "--results", out])
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
