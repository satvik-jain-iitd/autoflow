#!/usr/bin/env python3
"""
install.py - puts the whole blueprint on an n8n instance (laptop Docker, or a server).

What it does, in order:
  1. Checks that n8n answers and the API key works.
  2. Creates the Data Tables in install/datatables.json (skips the ones that exist).
  3. Creates the tags and, if this n8n has folders, the AutoFlow folders (skips the ones that exist).
  4. Creates every workflow in install order, with its description and tags, and swaps
       @@WF:<key>@@     for the real workflow id
       @@TABLE:<name>@@ for the real Data Table id
  5. Attaches credentials BY NAME when they exist on this n8n (see CRED_BY_TYPE and CRED_BY_NODE below).
  6. Writes install/state_<host>.json, so a second run UPDATES instead of making copies.

A second run keeps what is yours: the values in every Config node, credentials you picked, nodes you switched on.
It never runs or deletes anything. It publishes only when you say --publish, and then only the demo path.
Careful: n8n re-publishes a workflow that is already published when it is saved, so a second run puts the
new version live at once.

Usage:
  export N8N_URL=http://localhost:5678          # this is the default
  export N8N_API_KEY=<n8n: Settings > n8n API > Create an API key>
  python3 install/install.py --dry-run          # prints the plan, changes nothing
  python3 install/install.py                    # creates or updates
  python3 install/install.py --make-test-key --publish
                                                # makes the test key, publishes Core + SAL1 SUB 10 + SAL1 MAIN 01
  python3 install/install.py --check            # compares the instance with the plan, changes nothing
  python3 install/install.py --only SAL-1       # one system (Core is always included)
  python3 install/install.py --no-folders       # do not try folders
  python3 install/install.py --reset-config     # put the repo's settings back into every Config node

Tested on n8n 2.34.6 (9 Dec 2026). Needs Python 3.8 or newer. No pip packages.
"""
import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# --build-dir dist/oracle reads the Oracle copy (made by: python3 blueprint/build.py --target oracle).
SRC = ROOT
if "--build-dir" in sys.argv:
    SRC = os.path.join(ROOT, sys.argv[sys.argv.index("--build-dir") + 1])

# key -> (folder name, parent key). A parent always comes before its children.
FOLDERS = [
    ("autoflow", "AutoFlow", None),
    ("core", "Core", "autoflow"),
    ("marketing", "Marketing", "autoflow"),
    ("sales", "Sales", "autoflow"),
    ("support", "Support", "autoflow"),
    ("finance", "Finance", "autoflow"),
    ("operations", "Operations", "autoflow"),
    ("sal1", "SAL1 Enquiry Desk", "sales"),
    ("sal1_alt", "ALT intake", "sal1"),
]
FOLDER_OF = {  # the "folder" label in install/registry.json -> folder key
    "Blueprint / Core": "core",
    "Blueprint / SAL-1 Enquiry Desk": "sal1",
    "Blueprint / SAL-1 Enquiry Desk / MAIN intake": "sal1",
    "Blueprint / SAL-1 Enquiry Desk / ALT intake": "sal1_alt",
}
# The pillar systems (SAL-2 onward) add their folders here; build.py writes install/folders.json.
_extra = os.path.join(SRC, "install", "folders.json")
if os.path.exists(_extra):
    _f = json.load(open(_extra))
    FOLDERS += [tuple(x) for x in _f.get("folders", []) if tuple(x) not in FOLDERS]
    FOLDER_OF.update(_f.get("folder_of", {}))

# Credentials are attached by NAME: create one in n8n with exactly this name and run install.py again.
# These are the same names the notes inside the workflows use.
TEST_KEY = ("httpHeaderAuth", "AutoFlow Test Key")
CRED_BY_TYPE = {            # node type -> (credential type, name)
    "telegram": ("telegramApi", "AutoFlow Telegram"),
    "emailSend": ("smtp", "AutoFlow SMTP"),
    "slack": ("slackApi", "AutoFlow Slack"),
    "googleSheets": ("googleSheetsOAuth2Api", "AutoFlow Google Sheets"),
    "googleCalendar": ("googleCalendarOAuth2Api", "AutoFlow Google Calendar"),
    "gmailTrigger": ("gmailOAuth2", "AutoFlow Gmail"),
    "whatsAppTrigger": ("whatsAppTriggerApi", "AutoFlow WhatsApp App"),   # client id and secret of the Meta app
    "whatsApp": ("whatsAppApi", "AutoFlow WhatsApp"),                     # access token and business account id
}
CRED_BY_NODE = {            # node name -> (credential type, name)
    "Test webhook": TEST_KEY,
    "Test link": TEST_KEY,                                         # the same step, plain name (blueprint/reader/renamed.json)
    "Reply in words": ("httpHeaderAuth", "AutoFlow Intake Key"),   # SUP-3, FIN-1: the same forwarder that posts enquiries
    "Another system": ("httpHeaderAuth", "AutoFlow Intake Key"),   # OPS-2: SAL-4, a won deal or a payment
    "Forwarded message": ("httpHeaderAuth", "AutoFlow Intake Key"),   # SUP-2: a WhatsApp router or chat widget
    "ALT: New email": ("imap", "AutoFlow Enquiry Inbox"),
    "Enquiry from another tool": ("httpHeaderAuth", "AutoFlow Intake Key"),
    "ALT: Ask AI with key": ("httpHeaderAuth", "AutoFlow AI Key"),
    "ALT: Call Anthropic": ("anthropicApi", "AutoFlow Anthropic Key"),
    "ALT: Ask with key": ("httpHeaderAuth", "AutoFlow Decision Key"),   # CORE SUB 71, settings.decision.route "api"
    "ALT: Call Supabase": ("httpHeaderAuth", "AutoFlow Supabase Key"),
    "ALT: Ask other tool": ("httpHeaderAuth", "AutoFlow Store API Key"),
    "ALT: Send by text": ("httpHeaderAuth", "AutoFlow SMS Key"),
}
# Steps that got a plain name: {workflow key: {new name: old name}}. Keep it in step with CRED_BY_NODE.
with open(os.path.join(ROOT, "blueprint", "reader", "renamed.json")) as _f:
    RENAMED = json.load(_f)["workflows"]
# n8n will not publish the demo path until these three exist (the nodes that use them are switched on).
NEEDED_TO_PUBLISH = [CRED_BY_TYPE["telegram"], CRED_BY_TYPE["emailSend"], TEST_KEY]
PROJECT_TAG = ["AutoFlow"]  # if the instance already has the tag "🏭 AutoFlow", that one is used instead


class ApiError(Exception):
    def __init__(self, code, text):
        super().__init__(f"HTTP {code}: {text[:300]}")
        self.code, self.text = code, text


# n8n.linkright.in sits behind Cloudflare, which refuses Python's default user agent (HTTP 403, error 1010).
USER_AGENT = "autoflow-installer/1.0"


def api(method, path, body=None):
    url = os.environ.get("N8N_URL", "http://localhost:5678").rstrip("/") + "/api/v1" + path
    req = urllib.request.Request(url, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"X-N8N-API-KEY": os.environ["N8N_API_KEY"], "Content-Type": "application/json",
                                          "Accept": "application/json", "User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            raw = r.read().decode()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        raise ApiError(e.code, e.read().decode(errors="replace"))
    except urllib.error.URLError as e:
        raise SystemExit(f"Cannot reach n8n at {url.split('/api/')[0]} ({e.reason}). Is n8n running? Is N8N_URL right?")


def pages(path):
    """Reads every page of a list endpoint."""
    out, cursor = [], None
    while True:
        sep = "&" if "?" in path else "?"
        res = api("GET", path + (f"{sep}cursor={urllib.parse.quote(cursor)}" if cursor else ""))
        out += res.get("data", [])
        cursor = res.get("nextCursor")
        if not cursor:
            return out


def load(p):
    with open(os.path.join(SRC, p), encoding="utf-8") as f:
        return json.load(f)


def resolve(text, ids, tables):
    def wf(m):
        k = m.group(1)
        if k not in ids:
            raise SystemExit(f"no id yet for workflow {k}; install order is wrong")
        return ids[k]
    text = re.sub(r"@@WF:([A-Z0-9_]+)@@", wf, text)
    return re.sub(r"@@TABLE:([a-z0-9_]+)@@", lambda m: tables.get(m.group(1), m.group(0)), text)


def tags_for(r):
    alt = FOLDER_OF.get(r["folder"]) == "sal1_alt"
    return [PROJECT_TAG[0], r["system"], r["kind"]] + (["ALT"] if alt else [])


def test_key_path():
    """The test key is a secret, so it lives outside the repo: ~/.autoflow/test_key_<host>.txt (only you can read it)."""
    host = re.sub(r"[^a-z0-9]+", "_", os.environ.get("N8N_URL", "http://localhost:5678").split("//")[-1].lower()).strip("_")
    return os.path.join(os.path.expanduser("~"), ".autoflow", f"test_key_{host}.txt")


def make_test_key():
    """Creates the Header Auth credential 'AutoFlow Test Key' with a random value. It guards the test webhooks."""
    import secrets
    ctype, name = TEST_KEY
    try:
        have = [c for c in pages("/credentials?limit=100") if c["type"] == ctype and c["name"] == name]
    except ApiError as e:
        raise SystemExit(f"Could not read credentials ({e.code}). Make it by hand: TEAM_SETUP_GUIDE.md, step 4.")
    path = test_key_path()
    if have:
        print(f"credential '{name}' is already on this n8n; left as it is."
              + ("" if os.path.exists(path) else f" Its value is not in {path}: set AUTOFLOW_TEST_KEY yourself for demo_run.py."))
        return
    value = secrets.token_hex(24)
    api("POST", "/credentials", {"name": name, "type": ctype, "data": {"name": "X-AutoFlow-Test", "value": value}})
    os.makedirs(os.path.dirname(path), mode=0o700, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(value + "\n")
    print(f"credential '{name}' created (header X-AutoFlow-Test). Its value is saved in {path}, outside the repo.")


def state_path():
    host = re.sub(r"[^a-z0-9]+", "_", os.environ.get("N8N_URL", "http://localhost:5678").split("//")[-1].lower()).strip("_")
    return os.path.join(ROOT, "install", f"state_{host}.json")


def deep_merge(base, over):
    """over wins. A key that only base has (a setting added in a newer version) is kept."""
    if isinstance(base, dict) and isinstance(over, dict):
        out = dict(base)
        for k, v in over.items():
            out[k] = deep_merge(base[k], v) if k in base else v
        return out
    return over


def keep_config(new, old):
    """The Config node on the instance holds this team's own values (chat ids, model, business name).
    Keep them on every re-run; only add settings that are new in the repo. Table ids always come from this instance."""
    try:
        fresh, mine = json.loads(new["jsonOutput"]), json.loads(old["jsonOutput"])
    except (KeyError, TypeError, ValueError):
        return old or new            # someone turned it into an expression: leave it alone
    merged = deep_merge(fresh, mine)
    tables = ((fresh.get("settings") or {}).get("store") or {}).get("tables")
    if tables:
        merged["settings"]["store"]["tables"] = tables
    out = dict(new)
    out["jsonOutput"] = json.dumps(merged, indent=2)
    return out


def main():
    ap = argparse.ArgumentParser(description="Install the AutoFlow blueprint on an n8n instance.")
    ap.add_argument("--dry-run", action="store_true", help="print the plan, change nothing")
    ap.add_argument("--check", action="store_true", help="compare the instance with the plan, change nothing")
    ap.add_argument("--only", help="system id, for example SAL-1 (Core is always included)")
    ap.add_argument("--no-folders", action="store_true", help="do not create folders; workflows stay in the project root")
    ap.add_argument("--make-test-key", action="store_true",
                    help="create the Header Auth credential 'AutoFlow Test Key' with a random value (guards the test webhooks)")
    ap.add_argument("--reset-config", action="store_true", help="put the repo's settings back into every Config node (default: keep what is on the instance)")
    ap.add_argument("--publish", action="store_true",
                    help="after installing, PUBLISH the demo path: Core, SAL1 SUB 10 and SAL1 MAIN 01 Form. Off by default; nothing else is ever switched on")
    ap.add_argument("--publish-system", action="append", default=[],
                    help="with --publish: also publish this system's SUBs and MAIN-path MAINs (ALT intake stays off), for example SAL-2. Repeat for more")
    ap.add_argument("--build-dir", help="read the build from this folder, for example dist/oracle (the Oracle copy)")
    ap.add_argument("--project-id", help="the n8n project to put the folders and workflows in. Folders are then made FIRST, "
                                         "and a workflow whose folder is missing is never created (it would land in the project root)")
    ap.add_argument("--backup-dir", help="before any change, save every workflow that will be updated to this folder (JSON, one file each)")
    a = ap.parse_args()

    reg = load("install/registry.json")["workflows"]
    if a.only:
        reg = [r for r in reg if r["system"] in ("CORE", a.only)]
    reg.sort(key=lambda r: r["install_order"])
    wanted_tables = load("install/datatables.json")

    if a.dry_run:
        print("Plan (nothing is changed):")
        print("  Data Tables:", ", ".join(wanted_tables))
        print("  Folders:", "none" if a.no_folders else " > ".join(f[1] for f in FOLDERS[:1]) + " with " + ", ".join(f[1] for f in FOLDERS[1:]))
        for r in reg:
            path, k = [], FOLDER_OF.get(r["folder"])
            while k:
                name, k = next((n, p) for kk, n, p in FOLDERS if kk == k)
                path.insert(0, name)
            print(f"  {r['install_order']:>3}  {r['name']:<34} -> {'project root' if a.no_folders else ' / '.join(path)}")
        print(f"  {len(reg)} workflows. All arrive inactive.")
        return 0

    if not os.environ.get("N8N_API_KEY"):
        raise SystemExit("N8N_API_KEY is not set. In n8n: Settings > n8n API > Create an API key. Then: export N8N_API_KEY=<the key>")

    # 1. Reachable, key works
    try:
        existing = pages("/workflows?limit=100&excludePinnedData=true")
    except ApiError as e:
        hint = "The API key is wrong or has expired." if e.code in (401, 403) else "Is this n8n version 1.110 or newer?"
        raise SystemExit(f"n8n answered {e.code} on the first call. {hint}\n{e.text[:200]}")
    by_name = {w["name"]: w for w in existing if not w.get("isArchived")}
    sp = state_path()
    state = json.load(open(sp)) if os.path.exists(sp) else {"workflows": {}, "tables": {}, "folders": {}, "tags": {}}
    for k in ("workflows", "tables", "folders", "tags"):
        state.setdefault(k, {})
    live_ids = {w["id"] for w in existing}
    # ids from an earlier run that no longer exist are forgotten, so the workflow is created again
    state["workflows"] = {k: v for k, v in state["workflows"].items() if v in live_ids}
    # a workflow with our exact name that this state file does not know yet is adopted, never copied
    for r in reg:
        if r["key"] not in state["workflows"] and r["name"] in by_name:
            state["workflows"][r["key"]] = by_name[r["name"]]["id"]

    if a.check:
        ok = 0
        for r in reg:
            w = by_name.get(r["name"])
            print(f"  {'ok     ' if w else 'MISSING'} {r['name']:<34} {'ACTIVE' if w and w.get('active') else ''}")
            ok += bool(w)
        try:
            have = {t["name"] for t in pages("/data-tables?limit=100")}
        except ApiError as e:
            have = set(); print(f"  Data Tables could not be read ({e.code}).")
        for t in wanted_tables:
            print(f"  {'ok     ' if t in have else 'MISSING'} table {t}")
        print(f"{ok} of {len(reg)} workflows are on the instance.")
        return 0

    def save():
        json.dump(state, open(sp, "w"), indent=2)

    # 2. Data Tables
    try:
        have = {t["name"]: t["id"] for t in pages("/data-tables?limit=100")}
    except ApiError as e:
        raise SystemExit(f"This n8n has no Data Tables in its API (HTTP {e.code}). Update n8n, then run again.")
    for name, cols in wanted_tables.items():
        if name in have:
            state["tables"][name] = have[name]
            # A newer build may add columns to a table that exists (for example sal_bookings for SAL-2 and SUP-3).
            try:
                got = {c["name"] for c in (api("GET", f"/data-tables/{have[name]}").get("columns") or [])}
            except ApiError:
                got = None
            if got is not None:
                for c in cols:
                    if c != "id" and c not in got:
                        api("POST", f"/data-tables/{have[name]}/columns", {"name": c, "type": "string"})
                        print(f"column   {name}.{c}")
            continue
        res = api("POST", "/data-tables", {"name": name, "columns": [{"name": c, "type": "string"} for c in cols if c != "id"]})
        state["tables"][name] = res["id"]
        print(f"table    {name}")
    save()

    # 3a. Tags
    try:
        have_tags = {t["name"]: t["id"] for t in pages("/tags?limit=100")}
        if "🏭 AutoFlow" in have_tags:
            PROJECT_TAG[0] = "🏭 AutoFlow"
        for name in sorted({t for r in reg for t in tags_for(r)}):
            if name not in have_tags:
                have_tags[name] = api("POST", "/tags", {"name": name})["id"]
                print(f"tag      {name}")
        state["tags"] = have_tags
    except ApiError as e:
        print(f"Tags skipped (HTTP {e.code}). The workflows still install.")
        state["tags"] = {}
    save()

    # 4. Workflows, in order
    ids = state["workflows"]
    if a.project_id:
        state["project_id"] = a.project_id
    project_id = state.get("project_id")
    use_folders = not a.no_folders
    strict_folders = bool(a.project_id) and use_folders
    blocked = []   # published on this n8n, could not be saved yet (see below)
    later = []     # created before a workflow that its settings name (the error workflow, the callers of a SUB): finished in a second pass
    to_place = []  # created before the folders existed

    def ensure_folders():
        """Folders need the project id, and the API only shows it on a workflow. So this runs after the first workflow."""
        nonlocal use_folders
        if not use_folders or all(k in state["folders"] for k, _, _ in FOLDERS):
            return
        try:
            have_f = pages(f"/projects/{project_id}/folders")
        except ApiError as e:
            why = ("folders need n8n's free registered licence (in n8n: Settings > Usage and plan > Unlock)" if e.code == 403
                   else f"this n8n does not offer folders through the API (HTTP {e.code})")
            print(f"Folders skipped: {why}. Workflows stay in the project root, with their tags. Run install.py again later to sort them into folders.")
            use_folders = False
            return
        for key, name, parent in FOLDERS:
            pid = state["folders"].get(parent) if parent else None
            ex = next((f for f in have_f if f["name"] == name and (f.get("parentFolderId") or None) == pid), None)
            if ex:
                state["folders"][key] = ex["id"]
                continue
            body = {"name": name}
            if pid:
                body["parentFolderId"] = pid
            res = api("POST", f"/projects/{project_id}/folders", body)
            state["folders"][key] = res["id"]
            have_f.append({"id": res["id"], "name": name, "parentFolderId": pid})
            print(f"folder   {name}")
        save()

    if a.backup_dir:
        bdir = os.path.join(ROOT, a.backup_dir)
        os.makedirs(bdir, exist_ok=True)
        n_b = 0
        for r in reg:
            if r["key"] in ids:
                wf = api("GET", f"/workflows/{ids[r['key']]}")
                with open(os.path.join(bdir, f"{r['key']}__{ids[r['key']]}.json"), "w") as f:
                    json.dump(wf, f, indent=2)
                n_b += 1
        print(f"backup   {n_b} workflows that will be updated -> {a.backup_dir}")
    if strict_folders:
        ensure_folders()
        missing = sorted({r["folder"] for r in reg if not state["folders"].get(FOLDER_OF.get(r["folder"]))})
        if missing:
            raise SystemExit("Stopped before any workflow: no folder for " + ", ".join(missing))

    if a.make_test_key:
        make_test_key()
    try:
        creds = {(c["type"], c["name"]): c["id"] for c in pages("/credentials?limit=100")}
    except ApiError:
        creds = {}
    attached = set()
    live = {}      # key -> is it published on this n8n

    def named(r):
        """The workflows that this one's settings name: its error workflow, and the workflows that may call it."""
        return set(re.findall(r"@@WF:([A-Z0-9_]+)@@", json.dumps(load(r["file"])["settings"])))

    def body_for(r, with_error_workflow=True, last=False):
        wf = load(r["file"])
        part = {k: wf[k] for k in ("name", "nodes", "connections", "settings")}
        part["settings"] = dict(part["settings"])
        if part["settings"].get("callerIds"):
            # Callers that are not on this n8n yet are added in the second pass (last=True), which leaves out a caller of a system
            # that is not installed (--only). Until then any workflow of the owner may call.
            want = re.findall(r"@@WF:([A-Z0-9_]+)@@", part["settings"]["callerIds"])
            here = [k for k in want if k in ids]
            if here and (last or len(here) == len(want)):
                part["settings"]["callerIds"] = ",".join(f"@@WF:{k}@@" for k in here)
            else:
                part["settings"].pop("callerIds")
                part["settings"]["callerPolicy"] = "workflowsFromSameOwner"
        if not with_error_workflow:
            part["settings"].pop("errorWorkflow", None)
        if "errorWorkflow" not in part["settings"] and r["key"] in ids and with_error_workflow:
            # n8n keeps a setting that is left out. "DEFAULT" is how it is told to clear the error workflow
            # (only a MAIN has one; an older install put it on every SUB).
            part["settings"]["errorWorkflow"] = "DEFAULT"
        body = json.loads(resolve(json.dumps(part), ids, state["tables"]))
        # what is already on the instance wins: credentials someone attached, a node someone enabled, the Config values
        now = {}
        if r["key"] in ids:
            try:
                on_n8n = api("GET", f"/workflows/{ids[r['key']]}")
                live[r["key"]] = bool(on_n8n.get("active"))
                now = {n["name"]: n for n in on_n8n.get("nodes", [])}
            except ApiError:
                now = {}
        for n in body["nodes"]:
            # A step with a new plain name may still have its old name on this n8n.
            old = now.get(n["name"]) or now.get(RENAMED.get(r["key"], {}).get(n["name"]))
            if old and old.get("credentials"):
                n["credentials"] = old["credentials"]
                if "disabled" in old or "disabled" in n:
                    n["disabled"] = bool(old.get("disabled"))
                    if not n["disabled"]:
                        n.pop("disabled")
            elif not n.get("credentials"):
                want = CRED_BY_NODE.get(n["name"]) or CRED_BY_TYPE.get(n["type"].split(".")[-1])
                if not want and n["type"].endswith(".webhook") and (n.get("parameters") or {}).get("authentication") == "headerAuth":
                    # A protected webhook that another tool posts to (a forwarder, another system): the intake key.
                    want = ("httpHeaderAuth", "AutoFlow Intake Key")
                if want and want in creds:
                    n["credentials"] = {want[0]: {"id": creds[want], "name": want[1]}}
                    attached.add(want[1])
            if old and n["name"] == "Config" and not a.reset_config:
                n["parameters"] = keep_config(n["parameters"], old.get("parameters") or {})
            if n["name"] == "Config" and body["settings"].get("timezone"):
                # A workflow with a clock runs in the time zone of the business, as the Config on this n8n says it.
                try:
                    body["settings"]["timezone"] = json.loads(n["parameters"]["jsonOutput"])["settings"]["business"]["timezone"] or body["settings"]["timezone"]
                except (KeyError, TypeError, ValueError):
                    pass
        return body

    for r in reg:
        has_err = "CORE_MAIN_01" in ids or r["key"] == "CORE_MAIN_01"
        body = body_for(r, with_error_workflow=has_err)
        if [k for k in named(r) if k not in ids and k != r["key"]]:
            later.append(r)
        fkey = FOLDER_OF.get(r["folder"])
        if use_folders and project_id and state["folders"].get(fkey):
            body["parentFolderId"] = state["folders"][fkey]
        if strict_folders and "parentFolderId" not in body:
            raise SystemExit(f"Stopped at {r['name']}: its folder is missing, and a workflow never lands in the project root.")
        try:
            if r["key"] in ids:
                api("PUT", f"/workflows/{ids[r['key']]}", {**body, "description": r["description"]})
                print(f"updated  {r['name']}")
            else:
                res = api("POST", "/workflows", body)   # n8n takes no description when it creates a workflow
                ids[r["key"]] = res["id"]
                save()
                api("PUT", f"/workflows/{res['id']}", {**body, "description": r["description"]})
                print(f"created  {r['name']}")
                if not project_id:
                    full = api("GET", f"/workflows/{res['id']}")
                    shared = full.get("shared") or []
                    project_id = (shared[0].get("projectId") or (shared[0].get("project") or {}).get("id")) if shared else None
                    state["project_id"] = project_id
                    if not project_id:
                        use_folders = False
                        print("Folders skipped: the API did not say which project the workflow is in.")
                if use_folders and "parentFolderId" not in body:
                    to_place.append(r)
        except ApiError as e:
            save()
            if r["key"] in ids and e.code == 400 and "Cannot publish" in e.text:
                # n8n re-publishes a published workflow when it is saved, and refuses while something it needs is not published.
                blocked.append(r)
                print(f"waiting  {r['name']} (published, but something it needs is not; tried again at the end)")
                continue
            raise SystemExit(f"Stopped at {r['name']}: {e}\nWhat is already there stays. Fix the cause and run again; nothing is copied twice.")
        save()
        if use_folders and project_id:
            ensure_folders()
        if state["tags"]:
            try:
                api("PUT", f"/workflows/{ids[r['key']]}/tags", [{"id": state["tags"][t]} for t in tags_for(r) if t in state["tags"]])
            except ApiError as e:
                print(f"  tags not set on {r['name']} ({e.code})")

    # 5. Second pass: error workflow, who may call a SUB, and the folder for the workflows created before the folders
    for r in reg:
        if r not in later and r not in to_place:
            continue
        body = {**body_for(r, last=True), "description": r["description"]}
        fkey = FOLDER_OF.get(r["folder"])
        if use_folders and state["folders"].get(fkey):
            body["parentFolderId"] = state["folders"][fkey]
        try:
            api("PUT", f"/workflows/{ids[r['key']]}", body)
        except ApiError as e:
            print(f"  could not finish {r['name']}: {e}")
            continue
        print(f"finished {r['name']}" + (" (error workflow and callers set)" if r in later else "") + (" (moved to its folder)" if r in to_place and "parentFolderId" in body else ""))
    save()
    if attached:
        print("credentials attached by name: " + ", ".join(sorted(attached)))
    missing = sorted(v[1] for v in NEEDED_TO_PUBLISH if v not in creds)
    if missing:
        print("credentials not on this n8n yet (needed before the first run): " + ", ".join(missing))

    # 6. Optional: publish the demo path. Only with --publish.
    published = False
    if a.publish and missing:
        print("\nNOT published: n8n refuses to publish while a switched-on node has no credential.")
        by_hand = [m for m in missing if m != TEST_KEY[1]]
        if by_hand:
            print("Create in n8n (Credentials > Create credential), with exactly these names: " + ", ".join(by_hand) + ".")
        if TEST_KEY[1] in missing:
            print(f"'{TEST_KEY[1]}': add --make-test-key to this command and it is made for you.")
        print("TEAM_SETUP_GUIDE.md, step 4 says how. Then run this command again.")
    elif a.publish:
        published = True
        demo = [r for r in reg if r["system"] == "CORE" or r["key"] in ("SAL1_SUB_10", "SAL1_MAIN_01")
                or (r["system"] in a.publish_system and r.get("demo_role") != "alt")]
        okc, failed = 0, []
        for _ in range(3):            # a parent can only be published after its SUBs, so go round until nothing changes
            failed, progress = [], False
            for r in demo:
                try:
                    api("POST", f"/workflows/{ids[r['key']]}/activate")
                    progress = True
                except ApiError as e:
                    try:
                        msg = json.loads(e.text).get("message", e.text)
                    except ValueError:
                        msg = e.text
                    failed.append((r["name"], " ".join(msg.split())[:260]))
            if not failed or not progress:
                break
        okc = len(demo) - len(failed)
        print(f"published {okc} of {len(demo)} demo-path workflows.")
        for name, why in failed:
            print(f"  NOT published: {name}: {why}")
    for r in blocked:
        body = {**body_for(r, last=True), "description": r["description"]}
        fkey = FOLDER_OF.get(r["folder"])
        if use_folders and state["folders"].get(fkey):
            body["parentFolderId"] = state["folders"][fkey]
        try:
            api("PUT", f"/workflows/{ids[r['key']]}", body)
            print(f"updated  {r['name']}")
        except ApiError as e:
            try:
                msg = json.loads(e.text).get("message", e.text)
            except ValueError:
                msg = e.text
            print(f"  NOT updated: {r['name']}: {' '.join(msg.split())[:300]}")
            print("  In n8n, publish the workflow it names (or unpublish this one), then run install.py again.")
    base = os.environ.get("N8N_URL", "http://localhost:5678").rstrip("/")
    if published:
        for r in demo:
            live[r["key"]] = r["name"] not in {n for n, _ in failed}
    n_live = sum(1 for v in live.values() if v)
    print(f"\nDone: {len(reg)} workflows, {len(wanted_tables)} Data Tables. "
          + (f"{n_live} are published on this n8n" if n_live else "Nothing is published or switched on")
          + "; dry run is on in every Config that was not changed by hand.")
    print(f"Open {base}/home/workflows" + (" and the AutoFlow folder." if use_folders else "."))
    print("Next: TEAM_SETUP_GUIDE.md, step " + ("6 (first test)." if n_live else "4 (credentials), then step 5 (publish)."))
    return 0


if __name__ == "__main__":
    sys.exit(main())
