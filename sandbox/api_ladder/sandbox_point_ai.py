#!/usr/bin/env python3
"""sandbox_point_ai.py - THROWAWAY SANDBOX n8n ONLY: send every model call of the installed AutoFlow workflows to the
local guard proxy (guard_proxy.py, http://127.0.0.1:5800/v1), so whole-system replays pass the same cost guards.

Refuses to run unless N8N_URL is on this computer. Changes only settings.ai.base_url in each Config node and adds a
sandbox credential "AutoFlow AI Key" with a value that is not a key (the proxy adds the real key itself).
Never run against a real n8n: there the Config keeps the Groq address and the real credential.
"""
import json
import os
import re
import secrets
import sys
import urllib.request

B = os.environ.get("N8N_URL", "").rstrip("/")
K = os.environ.get("N8N_API_KEY", "")
PROXY = os.environ.get("GUARD_PROXY_URL", "http://127.0.0.1:5800/v1")
if not re.match(r"^https?://(127\.0\.0\.1|localhost)(:\d+)?$", B):
    raise SystemExit("Refused: N8N_URL must be an n8n on this computer (a throwaway sandbox).")
op = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def api(method, path, body=None):
    r = urllib.request.Request(B + "/api/v1" + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                               headers={"X-N8N-API-KEY": K, "Content-Type": "application/json"})
    with op.open(r, timeout=60) as x:
        return json.load(x)


def main():
    creds = api("GET", "/credentials?limit=250").get("data", [])
    if not any(c["name"] == "AutoFlow AI Key" for c in creds):
        api("POST", "/credentials", {"name": "AutoFlow AI Key", "type": "httpHeaderAuth",
                                     "data": {"name": "Authorization", "value": "Bearer sandbox-" + secrets.token_hex(6)}})
        print("made the sandbox credential AutoFlow AI Key (not a real key)")
    cursor, changed = None, 0
    while True:
        page = api("GET", "/workflows?limit=100" + ("&cursor=" + cursor if cursor else ""))
        for w in page.get("data", []):
            node = next((n for n in w["nodes"] if n["name"] == "Config" and "jsonOutput" in n.get("parameters", {})), None)
            if not node:
                continue
            raw = node["parameters"]["jsonOutput"]
            eq = raw.startswith("=")
            try:
                cfg = json.loads(raw[1:] if eq else raw)
            except ValueError:
                continue
            ai = (cfg.get("settings") or {}).get("ai")
            if not ai or ai.get("base_url") == PROXY:
                continue
            ai["base_url"] = PROXY
            node["parameters"]["jsonOutput"] = ("=" if eq else "") + json.dumps(cfg, ensure_ascii=False, indent=2)
            api("PUT", "/workflows/" + w["id"], {k: w[k] for k in ("name", "nodes", "connections", "settings") if k in w})
            changed += 1
        cursor = page.get("nextCursor")
        if not cursor:
            break
    print("Configs pointed at the guard proxy:", changed)


if __name__ == "__main__":
    sys.exit(main())
