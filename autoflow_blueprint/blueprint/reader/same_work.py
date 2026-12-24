#!/usr/bin/env python3
"""same_work.py - proves that a reader round changed only what a person reads.

  python3 blueprint/reader/same_work.py <git ref of the build before the round>

It compares every workflow file with the same file at that git ref. For a workflow in the round it puts the old step
names back (renamed.json), drops the sticky notes, the positions, the builder's step notes and the words on the branches,
and then the two files must be equal: same steps, same code, same settings, same links, same ids. A workflow outside the
round must be equal byte for byte. It also checks that code never names a step that is not there, and that the installer
gives every step the same credential as before. Exit code 1 on any difference.
"""
import glob, importlib.util, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
STICKY = "n8n-nodes-base.stickyNote"
RENAMED = json.load(open(os.path.join(HERE, "renamed.json")))["workflows"]
ROUNDS = json.load(open(os.path.join(HERE, "rounds.json")))


def round_keys(d):
    out = set()
    for v in (d.values() if isinstance(d, dict) else d):
        if isinstance(v, str):
            out.add(v)
        elif isinstance(v, (dict, list)):
            out |= round_keys(v)
    return out


KEYS = {k for k in round_keys(ROUNDS) if re.fullmatch(r"[A-Z0-9]+_(MAIN|SUB)_\d+", k)}


def old_file(ref, path):
    rel = subprocess.run(["git", "-C", ROOT, "ls-files", "--full-name", path], capture_output=True, text=True).stdout.strip()
    r = subprocess.run(["git", "-C", ROOT, "show", f"{ref}:{rel}"], capture_output=True)
    return r.stdout if r.returncode == 0 else None


def core_of(wf, back):
    """The working part of a workflow, with the old step names."""
    text = json.dumps(wf, ensure_ascii=False)
    d = json.loads(text)
    for n in d["nodes"]:
        n["name"] = back.get(n["name"], n["name"])
    d["nodes"] = [n for n in d["nodes"] if n["type"] != STICKY]
    for n in d["nodes"]:
        n.pop("position", None)
        n.pop("notes", None)          # the builder's own note on a step
        if n["type"].endswith(".switch"):
            for v in n["parameters"].get("rules", {}).get("values", []):
                v.pop("outputKey", None)
            n["parameters"].get("options", {}).pop("renameFallbackOutput", None)
    d["connections"] = {back.get(k, k): {t: [[dict(c, node=back.get(c["node"], c["node"])) for c in (o or [])] for o in outs]
                                         for t, outs in v.items()} for k, v in d["connections"].items()}

    def names_in_text(x):
        if isinstance(x, str):
            x = re.sub(r"""\$\((['"])(.+?)\1\)""", lambda m: f"$({m.group(1)}{back.get(m.group(2), m.group(2))}{m.group(1)})", x)
            # a step named in a comment line of the code: // ... 'Name' ...
            x = re.sub(r"(?m)^\s*//.*$", lambda l: re.sub(r"'([^'\n]+)'", lambda m: f"'{back.get(m.group(1), m.group(1))}'", l.group(0)), x)
            # the list of start steps in the MAIN hand-over code: [{"node": "Name", "channel": ...}]
            return re.sub(r'"node": "([^"]+)", "channel"', lambda m: f'"node": "{back.get(m.group(1), m.group(1))}", "channel"', x)
        if isinstance(x, list):
            return [names_in_text(y) for y in x]
        if isinstance(x, dict):
            return {k: names_in_text(v) for k, v in x.items()}
        return x
    d = names_in_text(d)
    return d


def first_difference(a, b, path=""):
    if type(a) is not type(b):
        return f"{path}: {str(a)[:80]!r} -> {str(b)[:80]!r}"
    if isinstance(a, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                return f"{path}.{k}: {'new' if k not in a else 'gone'}"
            x = first_difference(a[k], b[k], f"{path}.{k}")
            if x:
                return x
        return None
    if isinstance(a, list):
        if len(a) != len(b):
            return f"{path}: {len(a)} items -> {len(b)}"
        for i, (x, y) in enumerate(zip(a, b)):
            z = first_difference(x, y, f"{path}[{x.get('name', i) if isinstance(x, dict) else i}]")
            if z:
                return z
        return None
    return None if a == b else f"{path}: {str(a)[:120]!r} -> {str(b)[:120]!r}"


def credentials(source):
    """CRED_BY_NODE and CRED_BY_TYPE of an install.py, read without running it."""
    pick = {}
    for name in ("TEST_KEY", "CRED_BY_TYPE", "CRED_BY_NODE"):
        m = re.search(rf"^{name} = (\(.*?\)|\{{.*?^\}})", source, re.S | re.M)
        exec(f"{name} = {m.group(1)}", pick)
    return pick["CRED_BY_NODE"], pick["CRED_BY_TYPE"]


def main(ref):
    fails, same, checked = [], 0, 0
    old_node, old_type = credentials(old_file(ref, os.path.join(ROOT, "install", "install.py")).decode())
    new_node, new_type = credentials(open(os.path.join(ROOT, "install", "install.py")).read())
    creds = 0
    for path in sorted(glob.glob(os.path.join(ROOT, "workflows", "**", "*.json"), recursive=True)):
        key = os.path.basename(path)[:-5]
        now, before = open(path, "rb").read(), old_file(ref, path)
        if before is None:
            fails.append(f"{key}: not in {ref}")
            continue
        new, old = json.loads(now), json.loads(before)
        names = {n["name"] for n in new["nodes"]}
        for used in set(re.findall(r"""\$\((?:\\?['"])(.+?)(?:\\?['"])\)""", json.dumps([n["parameters"] for n in new["nodes"] if n["type"] != STICKY]))):
            if used not in names and used in set(RENAMED.get(key, {}).values()):
                fails.append(f"{key}: a step still reads the old name {used!r}")
        back = RENAMED.get(key, {})
        by_id = {n["id"]: n for n in old["nodes"] if n["type"] != STICKY}
        for n in new["nodes"]:
            if n["type"] == STICKY:
                continue
            creds += 1
            o = by_id.get(n["id"])
            if o is None:
                fails.append(f"{key}: step {n['name']!r} has a new id")
                continue
            t = n["type"].split(".")[-1]
            if (new_node.get(n["name"]) or new_type.get(t)) != (old_node.get(o["name"]) or old_type.get(t)):
                fails.append(f"{key}: step {n['name']!r} would get another credential than {o['name']!r} did")
        if key not in KEYS:
            if now == before:
                same += 1
            else:
                fails.append(f"{key}: outside the round, but the file changed")
            continue
        checked += 1
        diff = first_difference(core_of(old, {}), core_of(new, back))
        if diff:
            fails.append(f"{key}{diff}")
    print(f"workflows in the round: {checked}, working part equal: {checked - len({f.split('.')[0].split(':')[0].split('[')[0] for f in fails} & KEYS)}")
    print(f"workflows outside the round: {same} equal byte for byte")
    print(f"steps checked for id and credential: {creds}")
    for f in fails:
        print("FAIL ", f)
    print("SAME WORK" if not fails else f"{len(fails)} differences")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "HEAD"))
