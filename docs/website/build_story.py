#!/usr/bin/env python3
"""
build_story.py - makes website/assets/data/story.json, the data behind /how-it-works/.

It reads the AutoFlow build (the workflow files and two lists from the installer) and writes
one small file the page can load. It changes nothing in the build.

Run from the repo root:

  mkdir -p /tmp/af_build
  git archive origin/feat/autoflow-pillar-systems \
      autoflow_blueprint/workflows \
      autoflow_blueprint/install/registry.json \
      autoflow_blueprint/install/folders.json | tar -x -C /tmp/af_build
  python3 docs/website/build_story.py /tmp/af_build/autoflow_blueprint \
      website/assets/data/story.json \
      "$(git rev-parse --short origin/feat/autoflow-pillar-systems)"
  python3 docs/website/test_story.py website/assets/data/story.json

What goes into the file, and what stays out:

  in   the name of every workflow, the line that says what it does, the name and plain line
       of every step, the names of the parts inside a step, and which workflow hands over
       to which
  out  settings, credentials, test notes, addresses, keys and every "Needs" line

Every step box on the canvas has a heading and a "What:" line. Those are the source of the
step text, so the page stays true to the build without anyone retyping it.
"""
import datetime
import glob
import json
import os
import re
import sys

# The site's fixed pillar order, then the shared blocks.
GROUPS = [
    ("marketing", "Marketing", "mkt"),
    ("sales", "Sales", "sal"),
    ("support", "Support", "sup"),
    ("finance", "Finance", "fin"),
    ("operations", "Operations", "ops"),
    ("core", "Shared blocks", "core"),
]
# Names the installer's folder list does not carry.
EXTRA_SYSTEM_NAMES = {"sal1": "Enquiry Desk", "core": "Shared Blocks"}

# Words that keep their capitals when a title is put into sentence case.
PROPER = {"WhatsApp", "Razorpay", "Supabase", "Google", "Telegram", "Slack", "LinkedIn",
          "Facebook", "Instagram", "Whisper", "Finance"}
RESTORE = {"api": "API", "csv": "CSV", "cv": "CV", "n8n": "n8n", "supabase": "Supabase",
           "razorpay": "Razorpay", "whatsapp": "WhatsApp", "pdf": "PDF", "ai": "AI",
           "gst": "GST", "upi": "UPI", "sms": "SMS"}
HEADING_SPECIAL = {
    "TRIGGERS": "It starts",
    "SETTINGS AND SAFETY": "Safety check",
    "MAIN: N8N DATA TABLES": "Default: built-in tables",
    "ALT: SUPABASE, SHEETS, ANY API": "Other options: Supabase, Sheets, any API",
}
# Sentences that are notes for the builder, not for a visitor.
INTERNAL_SENTENCE = re.compile(
    r"test webhook|^test mode|for scoring|\breplay|credential is added|shown in the demo|"
    r"needs a yes before|top row only carries|^returns ctx\.", re.I)
# A step whose whole line is a builder note still needs one plain line.
FALLBACK_LINE = {"TEST OR REAL?": "Checks whether this is a test run or a real one."}
FALLBACK_DEFAULT = "A step used when the system is tested."
# Wording that names our own machines. The page says it in the visitor's words.
REWORD = [
    ("(Ollama on the laptop)", "(a model on our own server)"),
    ("on the n8n machine", "on the server"),
    ("The n8n web form a client can try in the demo.", "A web form for enquiries."),
    (", or rows from the test webhook,", ","),
    ("each system's MAIN", "each system's own workflow"),
    ("MAIN live calls", "Live calls"),
    ("the ALT API", "another service"),
    ("the ALT path", "the other path"),
    ("(ALT)", "(optional)"),
    ("is ALT)", "is optional)"),
    ("are built and switched off until their credentials exist", "stay switched off until the owner connects each account"),
    ("Live calls are switched off until their credentials exist", "Live posting stays off until the owner connects each account"),
    ("turned into a PDF by a Gotenberg service when settings.documents.pdf_url is set", "turned into a PDF when a PDF service is connected"),
    ("PDF through Gotenberg when settings.documents.pdf_url is set, else the HTML file", "A PDF when a PDF service is connected, else the HTML file"),
    ("one common shape, ctx.message.", "one common shape."),
    ("Each makes ctx.message.", "Each makes the same shape."),
    ("Looks at ctx.channel and", "Looks at the channel and"),
    ("Sends ctx.outbound on its channel.", "Sends a message on its channel."),
    ("ctx.sent = sent, dry_run, blocked or cancelled", "The result: sent, dry run, blocked or cancelled"),
    ("Returns ctx.intake.files:", "Returns the list of files:"),
    (", returns ctx.result.", "."),
    ("uses document_request.text", "uses the text sent with the request"),
    ("listed in document_request.fields", "listed in the request"),
    ("n8n calls this when a MAIN fails.", "This runs when a workflow fails."),
]


# Names a visitor would not know, said in plain words.
NAME_PLAIN = {"LLM Call": "AI call"}


def sentence_case_name(name):
    """'Send One Note' -> 'Send one note'. Acronyms and brand names keep their capitals."""
    if name in NAME_PLAIN:
        return NAME_PLAIN[name]
    words = name.split()
    out = []
    for i, w in enumerate(words):
        bare = re.sub(r"[^A-Za-z]", "", w)
        if i == 0 or w in PROPER or (bare.isupper() and len(bare) > 1) or re.search(r"[a-z][A-Z]", w):
            out.append(w)
        else:
            out.append(w.lower())
    return " ".join(out)


def heading_title(heading):
    """'WRITE, APPROVE, SEND' -> 'Write, approve, send'."""
    h = heading.strip()
    if h in HEADING_SPECIAL:
        return HEADING_SPECIAL[h]
    h = re.sub(r"^(MAIN|ALT) INTAKE: ", "", h)
    prefix = ""
    if h.startswith("MAIN: "):
        prefix, h = "Default: ", h[6:]
    elif h.startswith("ALT: "):
        prefix, h = "Other options: ", h[5:]
    h = h.lower()
    h = re.sub(r"[a-z0-9]+", lambda m: RESTORE.get(m.group(0), m.group(0)), h)
    if not prefix:
        h = h[:1].upper() + h[1:]
    return prefix + h


class Story:
    def __init__(self, build_dir):
        self.build_dir = build_dir
        self.flows = {}        # id -> flow
        self.by_key = {}       # 'CORE_SUB_50' -> id
        self.by_full_name = {}  # 'CORE SUB 50 LLM Call' -> id
        registry = json.load(open(os.path.join(build_dir, "install", "registry.json"), encoding="utf-8"))
        self.registry = {w["key"]: w for w in registry["workflows"]}
        folders = json.load(open(os.path.join(build_dir, "install", "folders.json"), encoding="utf-8"))
        self.system_names = dict(EXTRA_SYSTEM_NAMES)
        for key, name, _parent in folders["folders"]:
            self.system_names[key] = name.split(" ", 1)[1]

    # ---------- reading the build ----------
    def load(self):
        pattern = os.path.join(self.build_dir, "workflows", "**", "*.json")
        for path in sorted(glob.glob(pattern, recursive=True)):
            wf = json.load(open(path, encoding="utf-8"))
            tokens = wf["name"].split()
            key = "_".join(tokens[:3])
            fid = key.lower().replace("_", "-")
            self.by_key[key] = fid
            self.by_full_name[wf["name"]] = fid
            self.flows[fid] = {
                "id": fid, "key": key, "raw": wf,
                "sys": tokens[0].lower(),
                "kind": "main" if tokens[1] == "MAIN" else "helper",
                "code": " ".join(tokens[:3]),
                "name": sentence_case_name(" ".join(tokens[3:])),
            }
        for flow in self.flows.values():
            self.read_steps(flow)
        for flow in self.flows.values():
            flow["does"] = self.plain(self.registry[flow["key"]]["description"])
            for step in flow["steps"]:
                step["w"] = self.plain(step["_what"], FALLBACK_LINE.get(step["_head"], FALLBACK_DEFAULT))
        for flow in self.flows.values():
            flow["path"] = self.build_path(flow["id"])

    def read_steps(self, flow):
        wf = flow["raw"]
        notes = [n for n in wf["nodes"] if n["type"].endswith("stickyNote")]
        parts = [n for n in wf["nodes"] if not n["type"].endswith("stickyNote")]
        # Two note formats. Old: "## NAME" with a "What:" line. Reader format (24 Dec 2026): "## STEP 1 OF 3 · NAME" with
        # bullets under "What happens:", an overview box (START HERE, YOU ARE HERE) and a data card under every step.
        boxes = [n for n in notes if not re.match(r"##\s*(START HERE|YOU ARE HERE|DATA AFTER STEP \d+)", n["parameters"].get("content", ""))]
        boxes.sort(key=lambda n: (n["position"][0], n["position"][1]))
        steps = []
        for box in boxes:
            text = box["parameters"].get("content", "")
            bx, by = box["position"]
            bw = box["parameters"].get("width", 240)
            bh = box["parameters"].get("height", 160)
            inside = [n for n in parts
                      if bx <= n["position"][0] <= bx + bw and by <= n["position"][1] <= by + bh]
            inside.sort(key=lambda n: (n["position"][0], n["position"][1]))
            uses = []
            for n in inside:
                if n["type"].endswith("executeWorkflow"):
                    ref = (n.get("parameters") or {}).get("workflowId") or {}
                    value = ref.get("value", "") if isinstance(ref, dict) else str(ref)
                    m = re.search(r"@@WF:([A-Z0-9_]+)@@", value)
                    if m and m.group(1) in self.by_key and self.by_key[m.group(1)] not in uses:
                        uses.append(self.by_key[m.group(1)])
            head = re.search(r"##\s*(?:STEP \d+ OF \d+ · )?(.+)", text)
            what = re.search(r"\*\*What:\*\*\s*(.+)", text)
            bullets = re.search(r"\*\*What happens:\*\*\n((?:- .+\n?)+)", text)
            line = what.group(1).strip() if what else " ".join(x[2:].strip() for x in bullets.group(1).splitlines()) if bullets else ""
            steps.append({
                "_head": head.group(1).strip() if head else "",
                "_what": line,
                "t": heading_title(head.group(1) if head else "Step"),
                "p": [n["name"] for n in inside],
                "u": uses,
            })
        flow["steps"] = steps
        kinds = []
        for n in parts:
            t = n["type"].split(".")[-1]
            path = str((n.get("parameters") or {}).get("path", ""))
            if t == "formTrigger":
                kinds.append("form")
            elif t == "scheduleTrigger":
                kinds.append("clock")
            elif t == "webhook" and "test" not in path.lower():
                kinds.append("message")
            elif t == "emailReadImap":
                kinds.append("mailbox")
            elif t == "errorTrigger":
                kinds.append("error")
        order = ["form", "clock", "message", "mailbox", "error"]
        flow["starts"] = [k for k in order if k in kinds]

    # ---------- wording ----------
    def plain(self, text, fallback=FALLBACK_DEFAULT):
        """The build's own line, minus builder notes, with workflow codes turned into names."""
        s = text.strip()
        for old, new in REWORD:
            s = s.replace(old, new)
        sentences = re.split(r"(?<=[.!?])\s+", s)
        kept = [x for x in sentences if not INTERNAL_SENTENCE.search(x)]
        s = " ".join(kept) if kept else fallback
        s = re.sub(r"^(MAIN|ALT) intake( for the demo)?\.\s*", "", s)
        s = re.sub(r"^(MAIN|ALT)\.\s*", "", s)
        s = re.sub(r"^ALT path:\s*", "", s)
        s = re.sub(r"^ALT:\s*", "", s)
        s = s.replace("MAIN: ", "Default: ").replace("ALT: ", "Other options: ")
        s = re.sub(r"\ban intake MAIN\b", "an intake workflow", s)
        s = re.sub(r"\ba MAIN\b", "a workflow", s)
        s = re.sub(r"\bMAIN\b", "main", s)
        s = re.sub(r"\bALT\b", "optional", s)
        # Data shapes written for builders, such as "as {from, text}".
        s = re.sub(r"(, forwarded)? as \{[^}]*\}", "", s)
        s = re.sub(r": \{[^}]*\}", "", s)
        s = re.sub(r"\s*\{[^}]*\}", "", s)
        # Workflow codes become links the page can draw: [[id|name]].
        for full in sorted(self.by_full_name, key=len, reverse=True):
            if full in s:
                s = s.replace(full, self.mark(self.by_full_name[full]))

        def code_to_marks(m):
            marks = []
            for num in re.split(r",\s*", m.group(3)):
                fid = self.by_key.get("%s_%s_%s" % (m.group(1), m.group(2), num))
                if fid:
                    marks.append(self.mark(fid))
            return ", ".join(marks) if marks else m.group(0)

        s = re.sub(r"\b(CORE|[A-Z]{3}\d) (SUB|MAIN) (\d+(?:, \d+)*)\b", code_to_marks, s)
        s = re.sub(r"\bsettings(?:\.\w+)+", "the settings", s)
        s = re.sub(r"\bctx(?:\.\w+)+", "the run data", s)
        # Table and field names written for builders: mkt_posts -> the posts table, dry_run -> dry run.
        s = re.sub(r"\b(?:mkt|sal|sup|fin|ops|core)\d?_([a-z_]+)\b", lambda m: "the %s table" % m.group(1).replace("_", " "), s)
        s = re.sub(r"\b([a-z]+(?:_[a-z]+)+)\b", lambda m: m.group(1).replace("_", " "), s)
        s = re.sub(r"\s+", " ", s).strip()
        s = re.sub(r"\s+([.,;:])", r"\1", s)
        return s[:1].upper() + s[1:]

    def mark(self, fid):
        return "[[%s|%s]]" % (fid, self.flows[fid]["name"])

    # ---------- the order a visitor walks through ----------
    def build_path(self, start):
        """Steps of this workflow, with the helpers of the same system opened in place."""
        segments = []
        seen = {start}

        def walk(fid, depth):
            flow = self.flows[fid]
            seg = None
            for i, step in enumerate(flow["steps"]):
                hand_over = step["_head"].startswith("HAND OVER")
                skip = hand_over or (depth > 0 and step["_head"] in ("START", "TAKE THE MESSAGE"))
                if not skip:
                    if seg is None:
                        seg = [fid, []]
                        segments.append(seg)
                    seg[1].append(i)
                inner = [u for u in step["u"]
                         if u not in seen and self.flows[u]["sys"] == flow["sys"]
                         and self.flows[u]["kind"] == "helper"]
                if inner and depth < 4:
                    for u in inner:
                        seen.add(u)
                        walk(u, depth + 1)
                    seg = None

        walk(start, 0)
        return segments

    # ---------- writing the file ----------
    def export(self, commit):
        flows_out = {}
        for fid, f in sorted(self.flows.items()):
            item = {"sys": f["sys"], "kind": f["kind"], "code": f["code"], "name": f["name"],
                    "does": f["does"],
                    "steps": [{"t": s["t"], "w": s["w"], "p": s["p"], **({"u": s["u"]} if s["u"] else {})}
                              for s in f["steps"]],
                    "path": f["path"]}
            if f["kind"] == "main":
                item["starts"] = f["starts"]
            flows_out[fid] = item
        systems, groups = {}, []
        for gid, gname, prefix in GROUPS:
            ids = sorted({f["sys"] for f in self.flows.values() if f["sys"].startswith(prefix)})
            groups.append({"id": gid, "name": gname, "systems": ids})
            for sid in ids:
                mine = sorted(fid for fid, f in self.flows.items() if f["sys"] == sid)
                systems[sid] = {
                    "code": "Core" if sid == "core" else "%s-%s" % (sid[:3].upper(), sid[3:]),
                    "name": sentence_case_name(self.system_names[sid]),
                    "group": gid,
                    "mains": [m for m in mine if self.flows[m]["kind"] == "main"],
                    "helpers": [m for m in mine if self.flows[m]["kind"] == "helper"],
                }
        steps = [s for f in flows_out.values() for s in f["steps"]]
        counts = {
            "flows": len(flows_out),
            "mains": sum(1 for f in flows_out.values() if f["kind"] == "main"),
            "helpers": sum(1 for f in flows_out.values() if f["kind"] == "helper"),
            "steps": len(steps),
            "parts": sum(len(s["p"]) for s in steps),
        }
        return {
            "meta": {"source": "feat/autoflow-pillar-systems", "commit": commit,
                     "made": datetime.date.today().isoformat(), "counts": counts},
            "groups": groups, "systems": systems, "flows": flows_out,
        }


def main():
    if len(sys.argv) != 4:
        sys.exit("usage: build_story.py <build folder> <output file> <commit>")
    build_dir, out_path, commit = sys.argv[1:4]
    story = Story(build_dir)
    story.load()
    data = story.export(commit)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, separators=(",", ":"))
        fh.write("\n")
    c = data["meta"]["counts"]
    print("wrote %s: %d workflows (%d main, %d helpers), %d steps, %d parts, %d bytes"
          % (out_path, c["flows"], c["mains"], c["helpers"], c["steps"], c["parts"], os.path.getsize(out_path)))


if __name__ == "__main__":
    main()
