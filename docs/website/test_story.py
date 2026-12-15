#!/usr/bin/env python3
"""
test_story.py - checks website/assets/data/story.json, the data file behind /how-it-works/.

Run:  python3 docs/website/test_story.py website/assets/data/story.json

The pass marks below were fixed on 14 Dec 2026, before the file was first built.
They come from the build branch feat/autoflow-pillar-systems, commit ef21d59:
149 workflows = 62 MAIN + 87 SUB, 419 step boxes, 1,667 nodes.
Change a mark only when the build itself changes, and say so in the commit.
"""
import json
import re
import sys

EXPECT = {"flows": 149, "mains": 62, "helpers": 87, "steps": 419, "parts": 1667}
GROUP_ORDER = ["marketing", "sales", "support", "finance", "operations", "core"]

# Words that must not reach the public page in the plain text.
BANNED_PLAIN = [
    r"test webhook", r"\bctx\.\w", r"\bsettings\.\w", r"[{}]", r"@@", r"https?://",
    r"\b(?:CORE|[A-Z]{3}\d) (?:SUB|MAIN) \d", r"\bMAIN\b", r"\bALT\b", r"dataset",
    r"laptop", r"sandbox", r"credential", r"for scoring", r"\b[a-z]+_[a-z]+",
]
# Things that must not be anywhere in the file.
BANNED_ANYWHERE = [
    r"[\w.+-]+@[\w-]+\.[a-z]{2,}",        # an email address
    r"\b\d{1,3}(?:\.\d{1,3}){3}\b",       # an IP address
    r"linkright", r"-100\d{6,}",          # our server name, a Telegram chat id
    r"[A-Za-z0-9_\-]{40,}",               # a long opaque string, such as a key
]

fails = []


def check(ok, text):
    print(("PASS  " if ok else "FAIL  ") + text)
    if not ok:
        fails.append(text)


def main(path):
    try:
        raw = open(path, encoding="utf-8").read()
        data = json.loads(raw)
    except FileNotFoundError:
        check(False, "the file exists: " + path)
        return
    except ValueError as err:
        check(False, "the file is valid JSON (%s)" % err)
        return
    check(True, "the file exists and is valid JSON")

    flows = data.get("flows", {})
    systems = data.get("systems", {})
    groups = data.get("groups", [])
    meta = data.get("meta", {})

    mains = [f for f in flows.values() if f.get("kind") == "main"]
    helpers = [f for f in flows.values() if f.get("kind") == "helper"]
    steps = [s for f in flows.values() for s in f.get("steps", [])]
    parts = [p for s in steps for p in s.get("p", [])]

    check(len(flows) == EXPECT["flows"], "149 workflows (found %d)" % len(flows))
    check(len(mains) == EXPECT["mains"], "62 main workflows (found %d)" % len(mains))
    check(len(helpers) == EXPECT["helpers"], "87 helper workflows (found %d)" % len(helpers))
    check(len(steps) == EXPECT["steps"], "419 steps (found %d)" % len(steps))
    check(len(parts) == EXPECT["parts"], "1,667 parts (found %d)" % len(parts))
    check(all(s.get("p") for s in steps), "every step has at least one part")
    check(all(s.get("t") and s.get("w") for s in steps), "every step has a title and a plain line")

    check([g.get("id") for g in groups] == GROUP_ORDER,
          "groups in the site's order: marketing, sales, support, finance, operations, then core")
    pillar_sizes = [len(g.get("systems", [])) for g in groups[:5]]
    check(pillar_sizes == [5, 5, 5, 5, 5], "each of the five pillars has five systems (found %s)" % pillar_sizes)
    check(len(systems) == 26, "25 systems and the shared blocks (found %d)" % len(systems))
    listed = [fid for s in systems.values() for fid in s.get("mains", []) + s.get("helpers", [])]
    check(sorted(listed) == sorted(flows), "every workflow is listed under exactly one system")
    check(all(s.get("name") and s.get("code") for s in systems.values()), "every system has a code and a name")

    check(all(f.get("name") and f.get("does") for f in flows.values()),
          "every workflow has a name and a line that says what it does")
    check(all(f.get("starts") for f in mains), "every main workflow says how it starts")

    # Paths: the order of steps a visitor walks through.
    bad_ref, short = [], []
    for fid, f in flows.items():
        path_steps = 0
        for seg in f.get("path", []):
            target = flows.get(seg[0])
            if target is None or any(i >= len(target["steps"]) or i < 0 for i in seg[1]):
                bad_ref.append(fid)
            path_steps += len(seg[1])
        if path_steps < 1 or (f.get("kind") == "main" and path_steps < 2):
            short.append(fid)
    check(not bad_ref, "every path points at steps that exist (bad: %s)" % bad_ref[:5])
    check(not short, "every main workflow has a path of two or more steps (short: %s)" % short[:5])

    # Links between workflows.
    bad_uses = [u for s in steps for u in s.get("u", []) if u not in flows]
    marks = re.findall(r"\[\[([^|\]]+)\|[^\]]+\]\]", raw)
    bad_marks = [m for m in marks if m not in flows]
    check(not bad_uses, "every 'uses' link points at a workflow in the file (bad: %s)" % bad_uses[:5])
    check(not bad_marks, "every link inside a sentence points at a workflow in the file (bad: %s)" % bad_marks[:5])

    # Wording.
    texts = []
    for fid, f in flows.items():
        texts += [(fid, "name", f.get("name", "")), (fid, "does", f.get("does", ""))]
        for i, s in enumerate(f.get("steps", [])):
            texts += [(fid, "step %d title" % i, s.get("t", "")), (fid, "step %d line" % i, s.get("w", ""))]
    for sid, s in systems.items():
        texts.append((sid, "system name", s.get("name", "")))
    for pat in BANNED_PLAIN:
        hits = [(a, b) for a, b, t in texts if re.search(pat, re.sub(r"\[\[[^|\]]+\|([^\]]+)\]\]", r"\1", t))]
        check(not hits, "no plain text matches %r (found %d: %s)" % (pat, len(hits), hits[:3]))
    titles = [t for _, kind, t in texts if kind.endswith("title") or kind in ("name", "system name")]
    shouting = [t for t in titles if len(t) > 3 and t.upper() == t and re.search(r"[A-Z]{4}", t)]
    check(not shouting, "no title is written in capitals (found %s)" % shouting[:5])
    check(all(len(t) <= 48 for t in titles), "no title is longer than 48 characters")
    check(all(t[:1].upper() == t[:1] for _, _, t in texts if t), "every text starts with a capital or a digit")

    for pat in BANNED_ANYWHERE:
        hit = re.search(pat, raw)
        check(hit is None, "nothing in the file matches %r%s" % (pat, "" if hit is None else " (found %r)" % hit.group(0)[:40]))

    check(bool(re.fullmatch(r"[0-9a-f]{7,40}", str(meta.get("commit", "")))), "the source commit is recorded")
    check(meta.get("counts") == EXPECT, "the counts in the file equal the pass marks")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: test_story.py <path to story.json>")
    main(sys.argv[1])
    print("\n%d check(s) failed" % len(fails) if fails else "\nall checks passed")
    sys.exit(1 if fails else 0)
