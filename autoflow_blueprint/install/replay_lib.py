"""
replay_lib.py - shared helpers for the replay scripts of the pillar systems (replay_sal2.py, replay_sal3.py, ...).

A replay sends a demo dataset to a system's TEST webhook on YOUR n8n (dry run on, test mode on, approvals automatic),
reads the Data Tables afterwards, and scores the result against the pass mark written in the TUC sheet BEFORE the run.
Nothing is sent to a real person: every address in the datasets ends in example.com and dry_run is on.

    export N8N_URL=http://localhost:5678
    export N8N_API_KEY=...            # the same key install.py uses
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import install as I  # noqa: E402

LOCAL = ("localhost", "127.0.0.1", "[::1]", "host.docker.internal")


def base():
    return os.environ.get("N8N_URL", "http://localhost:5678").rstrip("/")


def host():
    return re.sub(r"^https?://", "", base()).split("/")[0]


def test_key():
    header = os.environ.get("AUTOFLOW_TEST_HEADER", "X-AutoFlow-Test")
    value = os.environ.get("AUTOFLOW_TEST_KEY", "")
    if not value and os.path.exists(I.test_key_path()):
        value = open(I.test_key_path(), encoding="utf-8").read().strip()
    if not value:
        sys.exit("No test key. Run: python3 install/install.py --make-test-key")
    return header, value


def tables(names):
    t = {d["name"]: d["id"] for d in I.pages("/data-tables?limit=100")}
    missing = [n for n in names if n not in t]
    if missing:
        sys.exit("These Data Tables are not on this n8n: " + ", ".join(missing) + ". Run install.py first.")
    return t


def clear(names):
    """Empties tables. Refused unless n8n runs on this computer."""
    if host().split(":")[0] not in LOCAL:
        sys.exit(f"Clearing is refused: {host()} is not on this computer.")
    t = tables(names)
    for n in names:
        I.api("DELETE", f"/data-tables/{t[n]}/rows/clear")


def rows(name):
    t = tables([name])
    out, cursor = [], None
    while True:
        q = f"/data-tables/{t[name]}/rows?limit=250" + (f"&cursor={cursor}" if cursor else "")
        res = I.api("GET", q)
        data = res.get("data", res if isinstance(res, list) else [])
        out += data
        cursor = res.get("nextCursor") if isinstance(res, dict) else None
        if not cursor:
            return out


def insert(name, data_rows):
    t = tables([name])
    for i in range(0, len(data_rows), 100):
        I.api("POST", f"/data-tables/{t[name]}/rows", {"data": data_rows[i:i + 100], "returnType": "count"})


def update(name, record_key, data):
    """Changes one row (found by record_key), as another workflow would. Used by replays to play out events."""
    t = tables([name])
    I.api("PATCH", f"/data-tables/{t[name]}/rows/update",
          {"filter": {"type": "and", "filters": [{"columnName": "record_key", "condition": "eq", "value": record_key}]},
           "data": data, "returnData": False})


def post(path, body, timeout=240):
    """POST to a test webhook; returns (http status, json answer)."""
    header, value = test_key()
    req = urllib.request.Request(f"{base()}/webhook/{path}", data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json", header: value, "User-Agent": "autoflow-installer/1.0"})
    t = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            ans = json.loads(resp.read().decode() or "{}")
            ans["_seconds"] = round(time.time() - t, 1)
            return resp.status, ans
    except urllib.error.HTTPError as e:
        return e.code, {"error": e.read().decode()[:500]}


def last_execution_ids(n=5):
    try:
        return [e["id"] for e in I.api("GET", f"/executions?limit={n}").get("data", [])]
    except I.ApiError:
        return []


def report(title, metrics, marks):
    """metrics: {name: value}; marks: {name: (op, target)}. Prints a table and returns True when every mark is met."""
    ok_all = True
    print(f"\n{title}\n" + "-" * len(title))
    print(f"{'measure':<44} {'result':>10}  {'pass mark':>12}  ok")
    for k, v in metrics.items():
        op, target = marks.get(k, (None, None))
        ok = True if op is None else (v >= target if op == ">=" else v <= target if op == "<=" else v == target)
        ok_all &= ok
        unit = "" if "seconds" in k else "%"
        shown = f"{v:.1f}{unit}" if isinstance(v, float) else str(v)
        tshown = "" if op is None else f"{op} {target}{unit if isinstance(target, float) else ''}"
        print(f"{k:<44} {shown:>10}  {tshown:>12}  {'yes' if ok else 'NO'}")
    print("RESULT: " + ("PASS" if ok_all else "FAIL"))
    return ok_all
