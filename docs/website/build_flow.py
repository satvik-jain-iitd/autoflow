#!/usr/bin/env python3
"""build_flow.py - adds to the explorer's data what each step reads, and what leaves the business.

build_graph.py calls add() as its last step, so one command still makes the whole data file.
It reads the same build folder. Nothing here is typed by hand except the three short lists below.

What it adds:
  fields["in:<name>"]   one plain name for each box of a form that starts a job (hidden boxes are left out)
  node["adds"]          the form's boxes, on the first node of a job that starts from a form
  node["uses"]          the fields this step reads: by its own code or settings, by the shared step it calls,
                        or by an earlier step that prepared the request this step hands over
  node["say"]           "loads", "settings" or "notes", when the step reads no field that takes a row:
                        which plain sentence the page shows
  node["sends"]         [who, [fields]] when the step hands information to someone outside the workflow.
                        who ends in "?" when a shared step only sometimes calls the AI model

The page keeps a "uses" field only when the record holds it at that moment, so the same data is right
on every way through a job. A saved test run can later fill real values the same way the demo values
are filled today: job["demo"]["fields"][<field id>] = value. The rows of "This step uses" read from there.

usage (on its own, to see the counts): build_flow.py <build folder> <graph.json>
"""
import collections
import json
import os
import re
import sys

# Bookkeeping names: a business owner does not know these words, so they never take a row in
# "This step uses". PROPOSED on 15 Dec 2026. Satvik and Sanika have not confirmed the list yet.
BOOKKEEPING = ("alert", "alerted", "not_now", "path", "record_id", "result", "sent", "stop", "store_result", "summary", "today_local")

# Shared steps that hand information to someone outside the workflow. "?" = the shared step asks the
# AI model only when its own rules could not decide (it has an IF before the call).
SENDS = {"CORE_SUB_50": "ai", "CORE_SUB_53": "ai?", "CORE_SUB_54": "ai?", "CORE_SUB_59": "ai?", "CORE_SUB_55": "approver",
         "CORE_SUB_56": "person", "CORE_SUB_61": "team", "CORE_SUB_65": "pay", "CORE_SUB_68": "speech", "CORE_SUB_69": "public"}

bare = lambda s: re.sub(r"^(MAIN|ALT): ", "", s)
kind_of = lambda n: n["type"].split(".")[-1]
short = lambda item: " ".join(item["name"].split()[3:]).strip().lower()
norm = lambda s: re.sub(r"[^a-z0-9]+", "_", str(s).lower()).strip("_")


def clean(code):
    """Code without comments and without the words inside quotes. x['some key'] becomes x.K_some_key."""
    code = re.sub(r"\b(\w+)\s*\[\s*(['\"])([^'\"\]]{1,60})\2\s*\]", lambda m: "%s.K_%s" % (m.group(1), norm(m.group(3))), code)
    out, i, n = [], 0, len(code)
    while i < n:
        c = code[i]
        if c in "'\"":
            j = i + 1
            while j < n and code[j] != c:
                j += 2 if code[j] == "\\" else 1
            out.append(c + c)
            i = j + 1
        elif c == "`":
            j, depth, keep = i + 1, 0, []
            while j < n and (code[j] != "`" or depth):
                if code[j] == "\\":
                    j += 2
                    continue
                if code.startswith("${", j):
                    depth += 1
                    keep.append(" ")
                    j += 2
                    continue
                if code[j] == "}" and depth:
                    depth -= 1
                    keep.append(" ")
                    j += 1
                    continue
                if depth:
                    keep.append(code[j])
                j += 1
            out.append("``" + "".join(keep))
            i = j + 1
        elif c == "/" and not code.startswith("//", i) and not code.startswith("/*", i) and (re.search(r"(?:[(,=:\[!&|?{};]|=>|\breturn|\btypeof|\bcase)\s*$", "".join(out[-12:])) or not "".join(out).strip()):
            j, in_class = i + 1, False
            while j < n and (code[j] != "/" or in_class) and code[j] != "\n":
                if code[j] == "\\":
                    j += 1
                elif code[j] == "[":
                    in_class = True
                elif code[j] == "]":
                    in_class = False
                j += 1
            out.append("/re/")
            i = j + 1
        elif code.startswith("//", i):
            j = code.find("\n", i)
            i = n if j < 0 else j
        elif code.startswith("/*", i):
            j = code.find("*/", i)
            i = n if j < 0 else j + 2
        else:
            out.append(c)
            i += 1
    return "".join(out)


def assign_keys(code, var_names):
    """Top-level keys of Object.assign(<record>, { ... })."""
    keys = []
    for m in re.finditer(r"Object\.assign\(\s*(?:\{\}\s*,\s*)?(?:%s)\s*,\s*\{" % "|".join(var_names or ["ctx"]), code):
        depth, j, start = 1, m.end(), m.end()
        while j < len(code) and depth:
            depth += code[j] in "{[("
            depth -= code[j] in "}])"
            j += 1
        body, d, token = code[start:j - 1], 0, ""
        for ch in body + ",":
            if ch in "{[(":
                d += 1
            elif ch in "}])":
                d -= 1
            if d == 0 and ch == ",":
                m2 = re.match(r"\s*(?:\.\.\.)?\s*([A-Za-z_]\w*)", token)
                if m2 and not token.strip().startswith("..."):
                    keys.append(m2.group(1))
                token = ""
            elif not (d == 0 and ch == ","):
                token += ch
    return keys


def read_code(raw_code):
    """What one Code node reads and sets. reads: {(source, field)}; subs: {(source, field, key)}; sets: [field]."""
    code = re.sub(r"\bdelete\s+\w+(?:\.\w+|\[[^\]]*\])+\s*;?", " ", clean(raw_code))
    rec, alias = {}, {}          # record variable -> source ("" = the item that came in, else a node name)
    for m in re.finditer(r"\b(?:const|let|var)\s+(\w+)\s*=\s*([^;\n]*?\bjson\b)(?!\s*\.\w)", code):
        if ".map(" in m.group(2):
            continue                      # a list of records, not one record
        ref = re.search(r"\$\(\s*''\s*\)", m.group(2))
        rec[m.group(1)] = "?node" if ref else ""
    if re.search(r"\bctx\b", code):
        rec.setdefault("ctx", "")
    for m in re.finditer(r"\b(?:const|let|var)\s+(\w+)\s*=\s*\$input\.all\(\)\.map\(\s*\(?\w+\)?\s*=>\s*\w+\.json\s*\)", code):
        for m2 in re.finditer(r"\b%s\.(?:map|filter|find|some|every|forEach|reduce)\(\s*\(?\s*(?:\w+\s*,\s*)?(\w+)" % m.group(1), code):
            rec.setdefault(m2.group(1), "")
    # $('Name') loses its name when quotes are emptied, so read those from the raw code
    named = re.findall(r"\$\(\s*['\"]([^'\"]+)['\"]\s*\)", raw_code)
    reads, subs, sets = set(), set(), []
    for m in re.finditer(r"\b(?:const|let|var)\s+(\w+)\s*=\s*\(?\s*(\w+)\.(\w+)\b(?![\w.(\[])", code):
        if m.group(2) in rec:
            alias[m.group(1)] = (rec[m.group(2)], m.group(3))
            reads.add((rec[m.group(2)], m.group(3)))
    names = "|".join(sorted(set(rec) | set(alias), key=len, reverse=True))
    if names:
        for m in re.finditer(r"(?<![\w.$])(%s)\.(\w+)((?:\.\w+|\[[^\]]*\])*)\s*(=(?!=)|\+=|-=|\|\|=|\?\?=)?" % names, code):
            var, field, deeper, op = m.groups()
            if var in alias:
                subs.add((alias[var][0], alias[var][1], field))
            elif op and not deeper:
                sets.append(field)
            else:
                reads.add((rec[var], field))
                if op:
                    sets.append(field)
                if deeper and re.match(r"\.\w+", deeper):
                    subs.add((rec[var], field, re.match(r"\.(\w+)", deeper).group(1)))
    for m in re.finditer(r"(?:\$json|\binput\.json|\bitem\.json|\.first\(\)\.json)\.(\w+)(?:\.(\w+))?\s*(=(?!=))?", code):
        if m.group(3) and not m.group(2):
            sets.append(m.group(1))
        else:
            reads.add(("", m.group(1)))
            if m.group(2):
                subs.add(("", m.group(1), m.group(2)))
    sets += assign_keys(code, [v for v in rec if rec[v] == ""] + ["item\\.json"])
    return {"reads": reads, "subs": subs, "sets": list(dict.fromkeys(sets)), "named": named}


def read_params(node):
    """What a node without code reads: every field of the record that its settings name (an IF, a Switch, a Set, a text)."""
    text = json.dumps(node.get("parameters", {}))
    reads = {("", name) for name in re.findall(r"\bjson\.(\w+)", text)} | {("", name) for name in re.findall(r"\bjson\[\\*['\"](\w+)", text)}
    subs = {("", first, second) for first, second in re.findall(r"\bjson\.(\w+)\.(\w+)", text)}
    return {"reads": reads, "subs": subs, "sets": [], "named": []}


def facts(node):
    code = node.get("parameters", {}).get("jsCode")
    return read_code(code) if code else read_params(node)


def load(build_dir):
    registry = json.load(open(os.path.join(build_dir, "install", "registry.json"), encoding="utf-8"))["workflows"]
    return registry, {w["key"]: json.load(open(os.path.join(build_dir, w["file"]), encoding="utf-8")) for w in registry}


def shared_needs(flows):
    """What each shared block reads from the record it is handed (before it sets that field itself), and which boxes of the arriving message."""
    needs, boxes = {}, {}
    for key, flow in flows.items():
        if not key.startswith("CORE"):
            continue
        seen, need, box = set(), [], []
        for node in sorted([n for n in flow["nodes"] if kind_of(n) != "stickyNote"], key=lambda n: n["position"][0]):
            if not node.get("parameters", {}).get("jsCode"):
                continue
            found = facts(node)
            for source, field in sorted(found["reads"]):
                if source == "" and field not in seen and field not in need:
                    need.append(field)
            box += [k for _s, field, k in sorted(found["subs"]) if field == "raw" and k not in box]
            seen.update(found["sets"])
        needs[key], boxes[key] = need, box
    return needs, boxes


def lanes_to_workflows(job, registry, flows):
    """The workflow of the build behind each step of a job."""
    system = [w for w in registry if w["system"].replace("-", "").lower() == job["sid"]]
    keys = []
    for number, lane in enumerate(job["lanes"]):
        hits = [w["key"] for w in system if short(w) == lane["f"].strip().lower()]
        if len(hits) > 1:
            names = [n["n"] for n in job["nodes"] if n["l"] == number]
            fit = lambda key: sum(1 for name in names if name in {bare(n["name"]) for n in flows[key]["nodes"]})
            best = max(fit(k) for k in hits)
            hits = [k for k in hits if fit(k) == best]
            if len(hits) > 1:
                notes = lambda key: " ".join(n.get("parameters", {}).get("content", "") for n in flows[key]["nodes"] if kind_of(n) == "stickyNote").lower()
                hits = [k for k in hits if lane["t"].lower() in notes(k)] or hits
        if not hits:
            sys.exit("build_flow: no workflow found for step %r of %s" % (lane["f"], job["fid"]))
        keys.append(hits[0])
    return keys


def add(graph, build_dir):
    """Adds the flow facts to the data in place. Returns counts for the default paths."""
    registry, flows = load(build_dir)
    needs, boxes = shared_needs(flows)
    counts = collections.Counter()
    for job in graph["jobs"]:
        lane_key = lanes_to_workflows(job, registry, flows)
        nodes, path = job["nodes"], job["path"]
        build_of = lambda node: [n for n in flows[lane_key[node["l"]]]["nodes"] if bare(n["name"]) == node["n"] and kind_of(n) != "stickyNote"]

        # the boxes of the form that starts the job
        form_ids = collections.OrderedDict()
        first = build_of(nodes[path[0]])
        if first and kind_of(first[0]) == "formTrigger":
            for box in (first[0].get("parameters", {}).get("formFields", {}) or {}).get("values", []):
                label = (box.get("fieldLabel") or "").strip()
                if not label or box.get("fieldType") == "hiddenField" or norm(label) in form_ids:
                    continue
                field = "in:" + norm(label)
                if graph["fields"].setdefault(field, label) != label:
                    sys.exit("build_flow: two forms spell one box in two ways: %r and %r" % (graph["fields"][field], label))
                form_ids[norm(label)] = field
            if form_ids:
                nodes[path[0]]["adds"] = list(form_ids.values()) + [f for f in nodes[path[0]].get("adds", []) if f not in form_ids.values()]
                counts["jobs that show the boxes of their form"] += 1
                counts["boxes of forms shown"] += len(form_ids)
        job_fields = {field for node in nodes for field in node.get("adds", [])}

        # what every node reads, and which hidden names it sets
        info, setters = [], collections.defaultdict(list)
        for number, node in enumerate(nodes):
            reads, keys, target = set(), [], ""
            for built in build_of(node):
                called = re.findall(r"@@WF:([A-Z0-9_]+)@@", json.dumps(built.get("parameters", {})))
                if called and called[0].startswith("CORE"):
                    target = called[0]
                    reads |= set(needs[target])
                    keys += boxes[target]
                elif not called:
                    found = facts(built)
                    reads |= {field for _source, field in found["reads"]}
                    keys += [k for _s, field, k in sorted(found["subs"]) if field == "raw" and k != "length"]
                    for name in found["sets"]:
                        if name not in node.get("adds", []):
                            setters[name].append(number)
            info.append({"reads": reads, "keys": keys, "target": target})

        back = collections.defaultdict(list)
        for wire in job["edges"]:
            back[wire[1]].append(wire[0])

        def makers(number, name):
            """The nearest nodes before this one, along the wires, that prepared the hidden name."""
            found, seen, queue = [], {number}, list(back[number])
            while queue:
                here = queue.pop(0)
                if here in seen:
                    continue
                seen.add(here)
                if here in setters.get(name, []):
                    found.append(here)
                else:
                    queue += back[here]
            return found

        def reach(number, seen=()):
            """Fields and form boxes a node reads, also through a request that an earlier node prepared for it."""
            fields = [f for f in sorted(info[number]["reads"]) if f in job_fields]
            keys = list(info[number]["keys"])
            for name in sorted(info[number]["reads"]):
                if name.endswith(("_request", "_req")):
                    for maker in makers(number, name):
                        if maker not in seen:
                            more_fields, more_keys = reach(maker, seen + (number,))
                            fields += more_fields
                            keys += more_keys
            return fields, keys

        on_path = set(path)
        for number, node in enumerate(nodes):
            for key in ("uses", "say", "sends"):
                node.pop(key, None)
            if node["a"] == "pass":
                continue
            fields, keys = reach(number)
            from_form = [form_ids[norm(k.replace("K_", ""))] for k in keys if norm(k.replace("K_", "")) in form_ids]
            everything = list(dict.fromkeys(from_form + fields))
            uses = [f for f in everything if f not in BOOKKEEPING]
            if uses:
                node["uses"] = uses
            elif everything:
                node["say"] = "notes"          # it reads only bookkeeping names
            elif node["n"] == "Config":
                node["say"] = "loads"
            elif "settings" in info[number]["reads"]:
                node["say"] = "settings"
            who = SENDS.get(info[number]["target"])
            if who:
                node["sends"] = [who, everything]
            if number in on_path:
                counts["moments"] += 1
                counts["moments that name a field they read"] += bool(uses)
                counts["moments that hand information outside: " + (who or "no")] += 1
    graph["fields"] = {field: graph["fields"][field] for field in sorted(graph["fields"])}
    return counts


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("usage: build_flow.py <build folder> <graph.json>")
    data = json.load(open(sys.argv[2], encoding="utf-8"))
    for name, count in sorted(add(data, sys.argv[1]).items()):
        print("  %-52s %d" % (name, count))
