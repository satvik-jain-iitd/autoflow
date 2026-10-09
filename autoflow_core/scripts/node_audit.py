"""
Node Audit Harness — Miraya AutoFlow deep quality audit
Run from project root.

Triage tool: pulls a workflow's latest (or specified) execution runData and prints
a per-node table — items-in, items-out, executionTime(ms), error flag, output sample.
Flags "silent failures": status=success but a node output 0 items or a json.error.

Usage:
  python3 autoflow_core/scripts/node_audit.py --list
  python3 autoflow_core/scripts/node_audit.py <id_or_name_substr>
  python3 autoflow_core/scripts/node_audit.py <id_or_name_substr> --exec <exec_id>
  python3 autoflow_core/scripts/node_audit.py <id_or_name_substr> --full   # full output, not truncated
  python3 autoflow_core/scripts/node_audit.py --scan        # scan ALL workflows' latest exec for silent failures
"""
import requests, json, sys, os, socket
from dotenv import load_dotenv

# This Mac's IPv6 route to Cloudflare (n8n.linkright.in) is broken: Python blocks
# ~10s on the AAAA address before falling back to IPv4 (curl uses happy-eyeballs and
# avoids it). Force IPv4-only DNS so SNI stays intact and requests are fast.
_orig_getaddrinfo = socket.getaddrinfo
socket.getaddrinfo = lambda host, *a, **k: [r for r in _orig_getaddrinfo(host, *a, **k)
                                             if r[0] == socket.AF_INET]

load_dotenv(os.path.expanduser("~/Desktop/Secrets/autoflow/.env"))
N8N_BASE = "https://n8n.linkright.in"
HEADERS  = {"X-N8N-API-KEY": os.getenv("N8N_API_KEY")}

RED, GRN, YEL, GRY, RST = "\033[91m", "\033[92m", "\033[93m", "\033[90m", "\033[0m"

# The /workflows?limit=200 call returns full node JSON for ~78 workflows (~40s).
# Cache the lightweight {id,name,active,nodes} list so repeat audits are instant.
WF_CACHE = "/tmp/miraya_wf_cache.json"


def all_workflows(refresh=False):
    if not refresh and os.path.exists(WF_CACHE):
        with open(WF_CACHE) as f:
            return json.load(f)
    r = requests.get(f"{N8N_BASE}/api/v1/workflows?limit=200", headers=HEADERS, timeout=90)
    ws = [{"id": w["id"], "name": w["name"], "active": w.get("active"),
           "nodes": len(w.get("nodes", []))}
          for w in r.json().get("data", []) if "MIRAYA" in w["name"].upper()]
    with open(WF_CACHE, "w") as f:
        json.dump(ws, f)
    return ws


def resolve_wf(token):
    """token = exact id or case-insensitive name substring."""
    ws = all_workflows()
    for w in ws:
        if w["id"] == token:
            return w
    matches = [w for w in ws if token.lower() in w["name"].lower()]
    if len(matches) == 1:
        return matches[0]
    if not matches:
        print(f"{RED}No workflow matches '{token}'{RST}")
    else:
        print(f"{YEL}Ambiguous '{token}':{RST}")
        for m in matches:
            print(f"   {m['id']}  {m['name']}")
    sys.exit(1)


def latest_exec_id(wf_id):
    r = requests.get(f"{N8N_BASE}/api/v1/executions", headers=HEADERS,
                     params={"workflowId": wf_id, "limit": 1}, timeout=30)
    d = r.json().get("data", [])
    return d[0]["id"] if d else None


def fetch_exec(exec_id):
    r = requests.get(f"{N8N_BASE}/api/v1/executions/{exec_id}?includeData=true",
                     headers=HEADERS, timeout=45)
    return r.json()


def node_rows(exec_json):
    """Return list of dicts: node, time_ms, n_out, error, sample (in execution order)."""
    rd = exec_json.get("data", {}).get("resultData", {}).get("runData", {})
    rows = []
    for node, runs in rd.items():
        for run in runs:
            t = run.get("executionTime", "?")
            err = run.get("error")
            main = run.get("data", {}).get("main", [[]]) or [[]]
            out = main[0] if main and main[0] is not None else []
            n_out = len(out)
            sample = ""
            node_err = None
            if n_out:
                j = out[0].get("json", {})
                if isinstance(j, dict) and "error" in j:
                    node_err = j.get("error")
                sample = json.dumps(j, ensure_ascii=False)
            rows.append({"node": node, "time_ms": t, "n_out": n_out,
                         "error": err, "node_err": node_err, "sample": sample})
    return rows


def is_silent_fail(row):
    """Silent failure: produced 0 items OR emitted a json.error field."""
    return row["n_out"] == 0 or row["node_err"] is not None or row["error"] is not None


def print_audit(wf, exec_id, full=False):
    ex = fetch_exec(exec_id)
    status = ex.get("status")
    started, stopped = ex.get("startedAt", "")[:19], ex.get("stoppedAt", "")[:19]
    rows = node_rows(ex)
    total_t = sum(r["time_ms"] for r in rows if isinstance(r["time_ms"], (int, float)))
    print(f"\n{'='*78}")
    print(f"  {wf['name']}")
    print(f"  exec={exec_id}  status={status}  mode={ex.get('mode')}  total={total_t}ms")
    print(f"  {started} → {stopped}")
    print(f"{'='*78}")
    flags = 0
    for r in rows:
        bad = is_silent_fail(r)
        if bad:
            flags += 1
        clr = RED if bad else GRN
        mark = "✗" if bad else "✓"
        tclr = YEL if isinstance(r["time_ms"], (int, float)) and r["time_ms"] > 1000 else GRY
        line = (f"  {clr}{mark}{RST} {r['node'][:34]:<34} "
                f"{tclr}{str(r['time_ms'])+'ms':>8}{RST}  out={r['n_out']}")
        print(line)
        if r["error"]:
            msg = r["error"].get("message", "") if isinstance(r["error"], dict) else str(r["error"])
            print(f"      {RED}NODE ERROR: {msg[:200]}{RST}")
        if r["node_err"]:
            print(f"      {RED}OUTPUT ERROR: {str(r['node_err'])[:200]}{RST}")
        if r["sample"]:
            lim = 100000 if full else 240
            print(f"      {GRY}{r['sample'][:lim]}{RST}")
    print(f"{'-'*78}")
    verdict = f"{RED}{flags} node(s) silent-fail / errored{RST}" if flags else f"{GRN}all nodes produced output{RST}"
    print(f"  VERDICT: {verdict}  |  total {total_t}ms")
    return flags


def scan_all():
    ws = all_workflows()
    print(f"Scanning {len(ws)} workflows' latest execution for silent failures...\n")
    summary = []
    for w in sorted(ws, key=lambda x: x["name"]):
        eid = latest_exec_id(w["id"])
        if not eid:
            summary.append((w["name"], "no-exec", 0))
            print(f"  {GRY}—{RST} {w['name']:<48} {GRY}(never executed){RST}")
            continue
        ex = fetch_exec(eid)
        rows = node_rows(ex)
        flags = sum(1 for r in rows if is_silent_fail(r))
        status = ex.get("status")
        clr = RED if flags else GRN
        mark = "✗" if flags else "✓"
        print(f"  {clr}{mark}{RST} {w['name']:<48} status={status:<8} "
              f"nodes={len(rows)} {clr}silent_fail={flags}{RST} exec={eid}")
        summary.append((w["name"], status, flags))
    bad = [s for s in summary if s[2]]
    print(f"\n{'='*78}")
    print(f"  {len(bad)}/{len(summary)} workflows have silent-fail nodes in latest exec")
    print(f"{'='*78}")


def main():
    args = sys.argv[1:]
    refresh = "--refresh" in args
    if not args or args[0] == "--list":
        for w in sorted(all_workflows(refresh=refresh), key=lambda x: x["name"]):
            print(f"  {w['id']}  act={str(w.get('active'))[:1]}  nodes={w['nodes']:>2}  {w['name']}")
        return
    if args[0] == "--scan":
        scan_all()
        return
    token = args[0]
    full = "--full" in args
    exec_id = None
    if "--exec" in args:
        exec_id = args[args.index("--exec") + 1]
    wf = resolve_wf(token)
    if not exec_id:
        exec_id = latest_exec_id(wf["id"])
        if not exec_id:
            print(f"{YEL}{wf['name']} has never executed — trigger it first.{RST}")
            return
    print_audit(wf, exec_id, full=full)


if __name__ == "__main__":
    main()
