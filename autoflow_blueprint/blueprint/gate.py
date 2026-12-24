"""
gate.py - what the gate of the n8n-operator plugin (folder gate/, version 0.18.0) must know about AutoFlow.

The plugin's gate checks every MAIN's table BEFORE YOU START against the steps of the workflow and of all its helpers. A script
cannot see which tool stands behind a step whose address comes from the settings, so that is said here, once for all workflows.
build.py writes it to gate/autoflow.json and runs gate/gate_all.js. Links and lines come from tools.py and tools_here.py.
"""
import json
import os

import tools

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gate")

# A step (by name, by type or by the site it calls) -> the tool on the canvas that stands behind it.
BY_STEP = {
    "emailSend": "Gmail", "emailReadImap": "Gmail", "readWriteFile": "Folder for files", "mybusiness.googleapis.com": "Google Business Profile",
    # settings.ai picks one of these. The address of the first two steps is made from it.
    "MAIN: Ask our own AI": "Groq AI", "ALT: Ask AI with key": ["Groq AI", "OpenAI", "OpenRouter"], "ALT: Call Anthropic": "Claude",
    "ALT: Call Supabase": "Supabase", "Make a PDF": "Gotenberg", "MAIN: Use our own tool": "Whisper", "ALT: Use tool with key": "Groq",
    "MAIN: Use the bookings list": "Bookings list", "Make the pay link": "UPI",
    # The posting steps themselves are switched off, so the step that picks the place stands for them.
    "Where does it go?": ["LinkedIn page", "Facebook page", "Google Business Profile"],
    # The WhatsApp step in CORE SUB 56 is switched off until its credential is there. The step before it knows the channel.
    "Check switches": "WhatsApp",
}
# In one workflow only. The mailbox step of this one arrives switched off, until its credential is there, so its first box stands for it.
HERE_ONLY = {"FIN2_MAIN_02": {"Config": "Gmail"}}
# Steps that call an address, but no tool that a client must get ready.
SET_ASIDE = {
    "ALT: Ask with key": "our own decision model, by its address in settings.decision",
    "ALT: Ask other tool": "any tool of the client, by its address in settings.store",
    "ALT: Send by web link": "any tool of the client, by its address in the settings",
    "ALT: Send by text": "any text message service, by its address in the settings",
    "Open each link": "the links in the draft itself", "Read the website": "the website of the company we write about",
}
# A helper has a step for the tool, but not every workflow that runs the helper gets there. The build itself stops when a workflow
# does get there and its table does not say so (tools.uses).
SOMETIMES = {
    "WhatsApp": "the helper that sends knows WhatsApp too, but this workflow writes no WhatsApp message",
    "Gmail": "the helper that sends knows email too, but this workflow writes no email",
    "Groq AI": "the helper that writes can ask the AI, but here the words are fixed",
    **{ai: "another AI that settings.ai can pick, but here the words are fixed" for ai in ("OpenAI", "Claude", "OpenRouter")},
    "Gotenberg": "the helper can make a PDF, but here the paper stays inside the email",
    "Folder for files": "the helper can save a file, but this workflow saves none",
    "Google Business Profile": "the helper can post there, but this workflow does not",
    "UPI": "the helper makes no link to pay here",
}


def write(wfs):
    base = json.load(open(os.path.join(HERE, "tools.json"), encoding="utf-8"))["tools"]
    own, mains = {}, {}

    def links(v):
        return [[a, u] for a, u, *_ in v if u] if isinstance(v, list) else []

    def tool(name, d):
        e = own.setdefault(name, dict(base.get(name) or {"kind": "other", "nodes": [], "hosts": [], "account": [], "n8n": [], "logo": "unread"}, must=d["must"]))
        known = {u for k in ("account", "n8n", "other") for _, u, *_ in e.get(k) or []}
        e["other"] = (e.get("other") or []) + [x for k in ("account", "n8n", "other") for x in links(d.get(k)) if x[1] not in known and not known.add(x[1])]

    for w in wfs:
        if w.kind != "MAIN":
            continue
        rows = tools.rows_of(w)
        ways = {}
        for name, _, d, kind in rows:
            tool(name, d)
            for o in d["other"]:
                if o[0] in base or o[0] in ("Groq",):
                    ways.setdefault(name, []).append(o[0])
        doors = [n["name"] for n in w.nodes if n["type"].endswith(".webhook") and n["name"] != "Test link" and n["parameters"].get("authentication") == "headerAuth"]
        files = [n["name"] for n in w.nodes if n["type"].endswith("formTrigger") and ".csv" in json.dumps(n["parameters"])]
        by_door = {step: name for name, _, _, kind in rows for step in (doors if kind == "own tool" else files if kind == "own file" else [])}
        mains[w.key] = {"does": {name: "It " + does for name, does, _, _ in rows}, "or": ways, "as": {**by_door, **HERE_ONLY.get(w.key, {})}}
    for name in ("Groq",):
        own.setdefault(name, dict(base.get(name) or {"kind": "ai", "nodes": [], "hosts": [], "account": [], "n8n": [], "logo": "unread"}, must="Pick one"))
    with open(os.path.join(HERE, "autoflow.json"), "w", encoding="utf-8") as f:
        json.dump({"_about": "Made by build.py from gate.py, tools.py and tools_here.py. Do not change it by hand.", "tools": own, "as": BY_STEP, "ignore": SET_ASIDE,
                   "sometimes": SOMETIMES, "mains": mains}, f, indent=1, ensure_ascii=False)
        f.write("\n")
