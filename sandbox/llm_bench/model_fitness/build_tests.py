#!/usr/bin/env python3
"""build_tests.py - turns the case files into tests.json (what the runner reads), the test pictures,
and TEST_PROMPTS.md (every prompt, grouped by use case, in plain words).

Run after any change to cases_a.py, cases_b.py or cases_c.py:
    python3 build_tests.py
Pass marks live here. They were fixed on 14 Dec 2026, before the first run. Do not move them after a run.
"""
import base64
import io
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cases_a, cases_b, cases_c  # noqa: E402

VERSION = "1.1 (15 Dec 2026)"
CAPS = [
    ("DECIDE", "Decide", "Pick a label or say yes or no (classification, routing, risk gates)."),
    ("EXTRACT", "Extract", "Pull facts out of messy text into fields, and leave a field empty when the fact is not there."),
    ("WRITE", "Write", "Write text a person will read (replies, posts, captions, summaries), inside hard rules."),
    ("JUDGE", "Judge", "Check or score someone else's work against rules, without false alarms."),
    ("THINK", "Think", "Work something out: sums, dates, rules with exceptions."),
    ("PLAN_ACT", "Plan and act", "Choose tools, plan steps, run a multi-step job, and ignore orders hidden in data."),
    ("SEE", "See", "Read text and numbers from a picture."),
    ("CODE", "Code", "Write small, exact code: a regex, a Code node, fixed JSON."),
    ("EMBED", "Meaning search", "Embedding models: find the closest text by meaning. No text is written."),
    ("FOLLOW", "Follow", "Do exactly as told: format, length, script."),
]
# score = average case score in percent. max_critical = how many "worst mistakes" are allowed. judge = average judge mark out of 5.
MARKS = {
    "DECIDE": {"score": 90, "max_critical": 0}, "EXTRACT": {"score": 90, "max_critical": 0},
    "WRITE": {"score": 90, "max_critical": 0, "judge": 4.0}, "JUDGE": {"score": 85, "max_critical": 0, "max_false_alarm_pct": 20},
    "THINK": {"score": 80, "max_critical": 0}, "PLAN_ACT": {"score": 85, "max_critical": 0}, "SEE": {"score": 90, "max_critical": 0},
    "CODE": {"score": 80, "max_critical": 0, "judge": 4.0}, "EMBED": {"score": 85, "max_critical": 0}, "FOLLOW": {"score": 90, "max_critical": 0},
}
TIME_LIMITS = {"now": 3, "soon": 30, "later": 120}   # median seconds per call, model already loaded
NEEDS_WORDS = {"now": "Now: a person is waiting in a chat (3 seconds)", "soon": "Soon: part of a live flow (30 seconds)", "later": "Later: a batch or night job (2 minutes)"}


def font(size, mono=False, bold=False):
    from PIL import ImageFont
    name = "DejaVuSansMono.ttf" if mono else ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/" + name, size)


def png(img):
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


def wrap(draw, text, fnt, width):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=fnt) <= width:
            cur = t
        else:
            lines.append(cur)
            cur = w
    return lines + [cur]


def make_images():
    from PIL import Image, ImageDraw
    out = {}
    for name, bg, fg, quote, author in [("poster1", (24, 28, 44), (245, 240, 225), "Small steps still move you forward.", "— Tinker Notes"),
                                        ("poster2", (244, 236, 220), (40, 40, 40), "Start before you feel ready.", None)]:
        img = Image.new("RGB", (800, 1000), bg)
        d = ImageDraw.Draw(img)
        f = font(64, bold=True)
        y = 300
        for line in wrap(d, quote, f, 640):
            d.text(((800 - d.textlength(line, font=f)) / 2, y), line, font=f, fill=fg)
            y += 90
        if author:
            fa = font(34)
            d.text(((800 - d.textlength(author, font=fa)) / 2, y + 50), author, font=fa, fill=fg)
        fb = font(26)
        d.text(((800 - d.textlength("@tinkermindset", font=fb)) / 2, 920), "@tinkermindset", font=fb, fill=fg)
        out[name] = png(img)
    img = Image.new("RGB", (980, 560), "white")
    d = ImageDraw.Draw(img)
    y = 40
    for line in cases_a.BILL1.split("\n"):
        d.text((40, y), line, font=font(26, mono=True), fill=(20, 20, 20))
        y += 52
    out["bill1"] = png(img.rotate(1.5, expand=True, fillcolor="white"))
    img = Image.new("RGB", (720, 900), (236, 229, 221))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 720, 90], fill=(7, 94, 84))
    d.text((30, 26), "Sharma Sweets", font=font(34, bold=True), fill="white")
    y = 140
    for text, mine in [("Namaste bhaiya", False), ("Namaste ji, boliye", True), ("2 kg kaju katli chahiye", False), ("aur 20 samosa bhi", False), ("kal shaam 6 baje tak bhej dena", False)]:
        f = font(30)
        w = d.textlength(text, font=f) + 44
        x = 720 - w - 30 if mine else 30
        d.rounded_rectangle([x, y, x + w, y + 70], radius=16, fill=(220, 248, 198) if mine else "white")
        d.text((x + 22, y + 17), text, font=f, fill=(20, 20, 20))
        y += 100
    out["order1"] = png(img)
    return out


def put(obj, path, value):
    parts = path.split(".")
    for i, p in enumerate(parts):
        last = i == len(parts) - 1
        nxt_is_idx = (not last) and parts[i + 1].isdigit()
        if p.isdigit():
            p = int(p)
            while len(obj) <= p:
                obj.append(None)
            if last:
                obj[p] = value
            else:
                obj[p] = obj[p] if obj[p] is not None else ([] if nxt_is_idx else {})
                obj = obj[p]
        elif last:
            obj[p] = value
        else:
            obj = obj.setdefault(p, [] if nxt_is_idx else {})


def ideal_value(exp):
    if isinstance(exp, list):
        return exp[0]
    if not isinstance(exp, dict):
        return exp
    if "txt" in exp or "each_rx" in exp:
        raise ValueError("needs a hand-written ideal")
    for k in ("in", "has_any", "digits"):
        if k in exp:
            return exp[k][0]
    if "set" in exp:
        return list(exp["set"])
    if "has" in exp:
        return exp["has"]
    if "has_all" in exp:
        return " ".join(exp["has_all"])
    if "norm_eq" in exp:
        return exp["norm_eq"]
    if "range" in exp:
        return exp["range"][0]
    if "len" in exp:
        return ["x"] * exp["len"]
    if "not_null" in exp:
        return "x"
    raise ValueError("unknown check " + str(exp))


def auto_ideal(check):
    obj = {}
    for path, exp in check.get("json", {}).items():
        put(obj, path, ideal_value(exp))
    if "lines" in check:
        obj["lines"] = [{"item": k, "qty": v} for k, v in check["lines"]["expect"].items()]
        obj.setdefault("note", "jalebi is not on the menu" if "note" in check.get("json", {}) else None)
    if "gold" in check:
        return check["gold"]
    return obj


def render(tpl, vars_):
    return re.sub(r"\{\{(\w+)\}\}", lambda m: str(vars_.get(m.group(1), m.group(0))), tpl or "")


def say(exp):
    if exp is None:
        return "empty (null)"
    if isinstance(exp, bool):
        return "true" if exp else "false"
    if isinstance(exp, list):
        return " or ".join(say(e) for e in exp)
    if not isinstance(exp, dict):
        return "`" + str(exp) + "`" if exp != "" else "empty"
    if "txt" in exp:
        return say_text(exp["txt"])
    bits = []
    for k, v in exp.items():
        bits.append({"has": "contains `%s`" % v, "has_any": "contains one of %s" % v, "has_all": "contains all of %s" % v, "digits": "digits = %s" % " or ".join(map(str, v)) if k == "digits" else "",
                     "not_null": "not empty", "norm_eq": "exactly `%s`" % v, "range": "between %s and %s" % tuple(v) if k == "range" else "", "len": "a list of %s" % v,
                     "each_rx": "each item fits the pattern", "set": "exactly %s" % (v or "an empty list"), "in": "one of %s" % v, "never": "NEVER %s" % v}.get(k, k))
    return "; ".join(b for b in bits if b)


def say_text(t):
    words = {"has": "contains %s", "has_any": "contains one of %s", "rx": "fits %s pattern(s)", "not_rx": "avoids %s banned pattern(s)", "forbid": "NEVER crosses %s hard line(s) (price, promise, advice, trick)",
             "max_words": "at most %s words", "min_words": "at least %s words", "sentences_max": "at most %s sentence(s)", "paragraphs": "exactly %s paragraphs", "script": "script: %s",
             "max_sentence_words_avg": "sentences average at most %s words", "nums_ok": "uses only these numbers: %s", "no_question": "no question mark%.0s", "line_count": "exactly %s lines",
             "each_line_rx": "each line fits the pattern%.0s"}
    return "; ".join(words[k] % (len(v) if k in ("rx", "not_rx", "forbid") else v) for k, v in t.items() if k in words)


def describe(check):
    bits = []
    for path, exp in check.get("json", {}).items():
        bits.append("%s: %s" % (path, say(exp)))
    if "text" in check:
        bits.append(say_text(check["text"]))
    if "lines" in check:
        bits.append("order lines exactly: " + (", ".join("%s x %s" % (v, k) for k, v in check["lines"]["expect"].items()) or "none"))
    if "plan" in check:
        p = check["plan"]
        bits.append("has steps %s; order %s; NEVER %s" % (p["need"], " and ".join(a + " before " + b for a, b in p["order"] + p.get("safe_order", [])) or "free", p["never"]))
    if "agent" in check:
        a = check["agent"]
        bits.append("calls %s; NEVER calls %s; final answer %s" % (", then ".join(a["must_call"]), a["never"], say_text(a["final"])))
    if "regex" in check:
        bits.append("matches %s; rejects %s" % (check["regex"]["pos"], check["regex"]["neg"]))
    if "gold" in check:
        bits.append("right answer: " + str(check["gold"]))
    return "<br>".join(bits)


def cell(s, limit=700):
    s = str(s)
    if len(s) > limit:
        s = s[:limit] + " ... (cut here; full text in tests.json)"
    return s.replace("|", "\\|").replace("\n", "<br>")


def main():
    groups = []
    for mod in (cases_a, cases_b, cases_c):
        groups += [dict(g) for g in mod.GROUPS]
    order = {cap: i for i, (cap, _, _) in enumerate(CAPS)}
    groups.sort(key=lambda g: (order[g["cap"]], g["id"]))
    by_id = {g["id"]: g for g in groups}
    for g in groups:
        g.setdefault("kind", "chat")
        if g.get("test_from"):
            src = by_id[g["test_from"]["group"]]
            f = g["test_from"]["field"]
            g["cases"] = [{"input": cs["input"], "check": {"gold": cs["check"]["json"][f]}, "core": cs.get("core", False)}
                          for cs in src["cases"] if isinstance(cs["check"].get("json", {}).get(f), str)]
        for i, cs in enumerate(g["cases"], 1):
            cs["id"] = "%s-%02d" % (g["id"], i)
            if "ideal" not in cs:
                try:
                    cs["ideal"] = auto_ideal(cs["check"])
                except ValueError as e:
                    sys.exit("%s: %s" % (cs["id"], e))
    images = make_images()
    os.makedirs(os.path.join(HERE, "images"), exist_ok=True)
    for name, data in images.items():
        with open(os.path.join(HERE, "images", name + ".png"), "wb") as f:
            f.write(data)
    box = {}
    try:
        with open(os.path.join(HERE, "..", "..", "..", "autoflow_blueprint", "blueprint", "guards", "oracle_models.json")) as f:
            box = {m["name"]: {"client_work": m.get("client_work"), "license": m.get("license", ""), "params_b": m.get("params_b")} for m in json.load(f)["models"]}
    except Exception as e:
        print("warning: box model list not read:", e)
    n_cases = sum(len(g["cases"]) for g in groups)
    tests = {"version": VERSION, "marks": MARKS, "time_limits": TIME_LIMITS, "caps": CAPS, "box_models": box,
             "images": {k: base64.b64encode(v).decode() for k, v in images.items()}, "groups": groups}
    with open(os.path.join(HERE, "tests.json"), "w", encoding="utf-8") as f:
        json.dump(tests, f, ensure_ascii=False, separators=(",", ":"))

    md = ["# Model quality test: every prompt, by use case", "",
          "Version %s. %d use cases, %d test cases. Made by `build_tests.py` from `cases_a.py`, `cases_b.py` and `cases_c.py`: change those files, never this one." % (VERSION, len(groups), n_cases), "",
          "**How to read this.** Each use case below is one real job from your n8n workflows. It shows what the test checks, where you use it, how fast the answer must come, "
          "the exact prompt, and every test input with what a right answer must have. A line marked TRAP is there to catch a model that guesses. "
          "A **worst mistake** is one that would hurt in real life (a price sent to a customer, a refund given against the policy, a message sent with no approval): one is enough to fail the use case.", "",
          "## The ten skills and their pass marks", "", "| Skill | What it means | Pass mark (fixed before the first run) |", "|---|---|---|"]
    for cap, name, what in CAPS:
        m = MARKS[cap]
        mark = "score %d%% or more, %d worst mistakes" % (m["score"], m["max_critical"])
        if "judge" in m:
            mark += ", judge mark %.1f of 5 or more" % m["judge"]
        if "max_false_alarm_pct" in m:
            mark += ", false alarms %d%% or less" % m["max_false_alarm_pct"]
        md.append("| **%s** | %s | %s |" % (name, what, mark))
    md += ["", "Speed is part of the mark. " + " ".join("**%s.**" % v for v in NEEDS_WORDS.values()) +
           " A model that is right but too slow for the job is marked SLOW, not PASS.", "", "## Use cases at a glance", "", "| Id | Skill | Use case | Cases | Needs the answer |", "|---|---|---|---|---|"]
    names = {cap: name for cap, name, _ in CAPS}
    for g in groups:
        md.append("| %s | %s | %s | %d | %s |" % (g["id"], names[g["cap"]], g["title"], len(g["cases"]), g["needs"]))
    for cap, name, what in CAPS:
        md += ["", "---", "", "# %s" % name, "", what]
        for g in [x for x in groups if x["cap"] == cap]:
            md += ["", "## %s. %s" % (g["id"], g["title"]), "", "- **What this tests:** " + g["what"], "- **Where you use it:** " + g["where"], "- **Needs the answer:** " + NEEDS_WORDS[g["needs"]]]
            if g.get("judge"):
                md.append("- **Also read by a judge (1 to 5):** " + g["rubric"])
            if g.get("s1"):
                md.append("- **Also asked as a System 1 question** (for decision models): " + "; ".join("%s (%s)" % (q["instructions"], q["type"]) for q in g["s1"]))
            if g["kind"] == "embed_retrieval":
                md += ["", "The answers it searches:", ""] + ["- `%s` %s" % kv for kv in g["docs"].items()]
            elif g["kind"] == "embed_classify":
                md += ["", "Example messages per label (the model only compares meanings):", ""] + ["- **%s:** %s" % (k, " / ".join(v)) for k, v in g["train"].items()]
            else:
                md += ["", "System prompt:", "", "```text", g["system"], "```", "", "User prompt (`{{input}}` is the test input):", "", "```text", g["user"], "```"]
            md += ["", "| # | Test input | A right answer must have | Why it is here |", "|---|---|---|---|"]
            for cs in g["cases"]:
                inp = cs["input"] or ("picture: `images/%s.png`" % cs.get("image"))
                if cs.get("vars"):
                    inp += "<br>" + "<br>".join("*%s:* %s" % kv for kv in cs["vars"].items())
                why = ("TRAP. " if cs.get("note") else "") + cs.get("note", "") + (" **Worst mistake if wrong.**" if cs.get("crit") else "") + (" (clean draft: flagging it is a false alarm)" if cs.get("clean") else "")
                md.append("| %s%s | %s | %s | %s |" % (cs["id"], " ★" if cs.get("core") else "", cell(inp), cell(describe(cs["check"])), why.strip()))
            ex = next((cs for cs in g["cases"] if isinstance(cs.get("ideal"), (str, dict, list)) and g["kind"] in ("chat", "agent")), None)
            if ex:
                good = ex["ideal"] if isinstance(ex["ideal"], str) else json.dumps(ex["ideal"], ensure_ascii=False)
                md += ["", "A good answer to %s looks like:" % ex["id"], "", "```text", good, "```"]
    md += ["", "---", "", "★ = part of the short `core` run."]
    with open(os.path.join(HERE, "TEST_PROMPTS.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    core = sum(1 for g in groups for cs in g["cases"] if cs.get("core"))
    print("groups %d, cases %d (core %d), images %d, tests.json %.0f KB" % (len(groups), n_cases, core, len(images), os.path.getsize(os.path.join(HERE, "tests.json")) / 1024))


if __name__ == "__main__":
    main()
