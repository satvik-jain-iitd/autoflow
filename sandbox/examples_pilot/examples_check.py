#!/usr/bin/env python3
"""Examples pilot: can example messages plus an embedding model sort enquiries by intent?

The idea: every label has 5 example messages. A new message gets the label of the closest group of examples.
When two groups are almost equally close the step says "not sure" and the message goes on to the chat model.

Commands (Python 3.9+, no extra packages):
  selftest                      checks the logic and the data files; must print SELFTEST PASS
  mock PORT                     a pretend Ollama for a dry run (no real model)
  run --out results/pilot1      on the box: makes the numbers for every message, then asks the chat model the
                                workflow's own question for every exam message. Safe to run again: it goes on
                                where it stopped.
  report results/pilot1         works anywhere, calls no model: writes results/pilot1.report.md
  bundle results/pilot1         one zip with everything for the AutoFlow chat

The pass mark was fixed on 15 Dec 2026, before the first run (see PASS below and README.md). Do not move it.
The script never unloads a model it did not load, never pulls a model, and waits while another model is in use.
"""
import argparse
import datetime
import hashlib
import http.server
import json
import math
import os
import re
import sys
import time
import urllib.request
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
HOST = os.environ.get("OLLAMA_HOST_URL", "http://127.0.0.1:11434").rstrip("/")
VERSION = "1.0 (15 Dec 2026)"

INTENTS = ["new_enquiry", "pricing_question", "advice_question", "existing_customer", "spam", "other"]
PASS = {"right_on_answered": 0.97, "answered": 0.80, "worst": 0}     # fixed before the first run
TUNE_TARGET = 0.985                                                   # the not-sure line is set on the tuning set only
NEEDS_APPROVAL = {"pricing_question", "advice_question"}              # a person must approve the reply
NO_REPLY = {"spam", "other"}                                          # nobody replies
SPARE_GB = 2.0


# ----------------------------------------------------------------------------- small helpers
def fetch(url, body=None, timeout=600):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json", "User-Agent": "examples-check/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode() or "{}")


def call(path, body=None, timeout=600):
    return fetch(HOST + path, body, timeout)


def ist_now():
    return datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) + datetime.timedelta(hours=5, minutes=30)


def in_window(now=None):
    return datetime.time(9, 15) <= (now or ist_now()).time() <= datetime.time(9, 45)


def mem_available_gb():
    try:
        with open("/proc/meminfo") as f:
            for line in f:
                if line.startswith("MemAvailable:"):
                    return int(line.split()[1]) / 1024 / 1024
    except OSError:
        pass
    return 99.0


def say(*a):
    print(ist_now().strftime("%H:%M:%S IST"), *a, flush=True)


def load_json(name):
    return json.load(open(os.path.join(DATA, name), encoding="utf-8"))


def sha_file(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def wilson(k, n, z=1.96):
    if not n:
        return (0.0, 1.0)
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return (max(0.0, c - h), min(1.0, c + h))


def pct(k, n):
    return "-" if not n else "%.0f%%" % (100.0 * k / n) if (100.0 * k / n) in (0.0, 100.0) else "%.1f%%" % (100.0 * k / n)


def median(xs):
    xs = sorted(xs)
    return xs[len(xs) // 2] if xs else None


# ----------------------------------------------------------------------------- the data
def usable(rows):
    return [r for r in rows if r.get("rule") is None and not r.get("skip")]


def pack_for(packs, industry):
    labels = dict(packs["industries"][industry])
    labels.update(packs["shared"])
    return labels


def all_texts(exam, dev, packs):
    """key -> text, for everything that needs numbers."""
    out = {}
    for r in usable(exam["rows"]):
        out["x:" + r["id"]] = r["text"]
    for r in usable(dev["rows"]):
        out["d:" + r["id"]] = r["text"]
    for label, exs in packs["shared"].items():
        for i, t in enumerate(exs):
            out["p:shared:%s:%d" % (label, i)] = t
    for ind, labels in packs["industries"].items():
        for label, exs in labels.items():
            for i, t in enumerate(exs):
                out["p:%s:%s:%d" % (ind, label, i)] = t
    return out


def pack_keys(packs, industry):
    """label -> list of vector keys of its examples for one industry."""
    out = {}
    for label, exs in packs["industries"][industry].items():
        out[label] = ["p:%s:%s:%d" % (industry, label, i) for i in range(len(exs))]
    for label, exs in packs["shared"].items():
        out[label] = ["p:shared:%s:%d" % (label, i) for i in range(len(exs))]
    return out


# ----------------------------------------------------------------------------- the maths
def unit(v):
    n = math.sqrt(sum(x * x for x in v))
    return [x / n for x in v] if n else list(v)


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def mean_unit(vs):
    return unit([sum(col) / len(vs) for col in zip(*vs)])


def closest_centre(v, centres):
    """centres: label -> the middle of that label's examples. Returns (label, margin, best similarity)."""
    sims = sorted(((dot(v, c), label) for label, c in centres.items()), reverse=True)
    best, second = sims[0], (sims[1] if len(sims) > 1 else (-1.0, ""))
    return best[1], best[0] - second[0], best[0]


def closest_group(v, groups):
    """groups: label -> list of unit vectors. Returns (label, margin, best similarity)."""
    return closest_centre(v, {label: mean_unit(vs) for label, vs in groups.items() if vs})


def closest_single(v, groups):
    best = max((dot(v, e), label) for label, vs in groups.items() for e in vs)
    return best[1]


def worst(gold, got):
    """The two mistakes that hurt: a price or advice question that skips the approval step,
    or a real customer message thrown away as spam or 'other'."""
    return (gold in NEEDS_APPROVAL and got not in NEEDS_APPROVAL) or (gold not in NO_REPLY and got in NO_REPLY)


def choose_margin(points, target=TUNE_TARGET):
    """points: (margin, right, worst) from the tuning set. Returns (margin, target met?).
    The smallest margin where the answered points are at least `target` right with no worst mistake."""
    cands = sorted(set([0.0] + [round(p[0], 6) for p in points]))
    best = None
    for m in cands:
        ans = [p for p in points if p[0] >= m]
        if not ans:
            continue
        acc, cov = sum(1 for p in ans if p[1]) / len(ans), len(ans) / len(points)
        if acc >= target and not any(p[2] for p in ans):
            return m, True
        if cov >= 0.5 and (best is None or (acc, cov) > best[0]):
            best = ((acc, cov), m)
    return (best[1] if best else 0.0), False


def parse_intent(text):
    """What the workflow does with the model's answer: an unknown label becomes new_enquiry; no JSON at all is 'unknown'."""
    t = re.sub(r"<think>.*?</think>", "", text or "", flags=re.S).strip()
    m = re.search(r"\{.*\}", t, flags=re.S)
    if not m:
        return "unknown"
    try:
        d = json.loads(m.group(0))
    except ValueError:
        return "unknown"
    if not isinstance(d, dict):
        return "unknown"
    return d.get("intent") if d.get("intent") in INTENTS else "new_enquiry"


def with_cue(intent, cue):
    """The workflow's own answer check: a cue can only raise new_enquiry to a label that needs approval."""
    if intent == "new_enquiry" and cue == "advice":
        return "advice_question"
    if intent == "new_enquiry" and cue == "price":
        return "pricing_question"
    return intent


def verdict(right, answered, total, worst_n):
    ok_right = answered > 0 and right / answered >= PASS["right_on_answered"]
    ok_share = total > 0 and answered / total >= PASS["answered"]
    return ok_right and ok_share and worst_n <= PASS["worst"]


# ----------------------------------------------------------------------------- scoring (no model is called)
def score(exam, dev, packs, vec, chat=None, cues=None):
    V = {k: unit(v) for k, v in vec.items()}
    cues = cues or {}
    groups = {}
    for ind in packs["industries"]:
        groups[ind] = {label: [V[k] for k in keys] for label, keys in pack_keys(packs, ind).items()}

    centres = {ind: {label: mean_unit(vs) for label, vs in g.items()} for ind, g in groups.items()}

    # 1. the not-sure line, from the tuning set only: the tuning messages, and every example with itself left out
    points = []
    for r in usable(dev["rows"]):
        label, margin, _ = closest_centre(V["d:" + r["id"]], centres[r["industry"]])
        points.append((margin, label == r["gold"], worst(r["gold"], label)))
    for ind in packs["industries"]:
        keys = pack_keys(packs, ind)
        for label, ks in keys.items():
            for k in ks:
                g = {lb: [V[x] for x in kk if x != k] for lb, kk in keys.items()}
                got, margin, _ = closest_group(V[k], g)
                points.append((margin, got == label, worst(label, got)))
    line, met = choose_margin(points)

    # 2. the exam, once
    rows = []
    for r in usable(exam["rows"]):
        v = V["x:" + r["id"]]
        label, margin, sim = closest_centre(v, centres[r["industry"]])
        c = (chat or {}).get(r["id"])
        model = c["intent"] if c else None
        rows.append({"id": r["id"], "part": r["part"], "industry": r["industry"], "gold": r["gold"], "text": r["text"],
                     "ex": label, "margin": round(margin, 4), "sim": round(sim, 4), "sure": margin >= line,
                     "single": closest_single(v, groups[r["industry"]]),
                     "model": model, "system": with_cue(model, cues.get(r["id"])) if model else None,
                     "chat_sec": c.get("sec") if c else None})

    def block(rs, key, answered=lambda r: True):
        ans = [r for r in rs if answered(r) and r[key] is not None]
        right = sum(1 for r in ans if r[key] == r["gold"])
        w = sum(1 for r in ans if worst(r["gold"], r[key]))
        return {"total": len(rs), "answered": len(ans), "right": right, "worst": w}

    out = {"version": VERSION, "line": line, "line_target_met": met, "tuning_points": len(points), "rows": rows,
           "examples_sure": block(rows, "ex", lambda r: r["sure"]), "examples_all": block(rows, "ex"),
           "single_all": block(rows, "single"),
           "by_part": {p: block([r for r in rows if r["part"] == p], "ex", lambda r: r["sure"]) for p in sorted({r["part"] for r in rows})},
           "by_industry": {p: block([r for r in rows if r["industry"] == p], "ex", lambda r: r["sure"]) for p in sorted({r["industry"] for r in rows})},
           "by_label": {p: block([r for r in rows if r["gold"] == p], "ex", lambda r: r["sure"]) for p in INTENTS if any(r["gold"] == p for r in rows)}}
    s = out["examples_sure"]
    out["pass"] = verdict(s["right"], s["answered"], s["total"], s["worst"])
    if chat:
        done = [r for r in rows if r["model"] is not None]
        for r in done:
            r["fast"] = r["ex"] if r["sure"] else r["system"]            # wiring 1
        out["model_alone"] = block(done, "model")
        out["system_today"] = block(done, "system")
        out["wiring_fast"] = block(done, "fast")
        agree = [r for r in done if not (r["sure"] and r["ex"] != r["system"])]
        out["wiring_second_opinion"] = block(agree, "system")
        out["wiring_second_opinion"]["to_a_person"] = len(done) - len(agree)
        out["wiring_second_opinion"]["total"] = len(done)
        sure = [r for r in done if r["sure"]]
        out["sure_vs_system"] = {
            "both_right": sum(1 for r in sure if r["ex"] == r["gold"] and r["system"] == r["gold"]),
            "only_examples_right": sum(1 for r in sure if r["ex"] == r["gold"] and r["system"] != r["gold"]),
            "only_system_right": sum(1 for r in sure if r["ex"] != r["gold"] and r["system"] == r["gold"]),
            "both_wrong": sum(1 for r in sure if r["ex"] != r["gold"] and r["system"] != r["gold"])}
        out["chat_sec_median"] = median([r["chat_sec"] for r in done if r["chat_sec"] is not None])
        out["chat_done"] = len(done)
    return out


# ----------------------------------------------------------------------------- the report
def line_for(name, b, sec=None, extra=""):
    lo, hi = wilson(b["right"], b["answered"])
    return "| %s | %s (%d of %d) | %s | %d | %s | %s |" % (
        name, pct(b["right"], b["answered"]), b["right"], b["answered"], pct(b["answered"], b["total"]), b["worst"],
        ("%.2f s" % sec) if sec is not None else "-", extra or ("true value likely %.0f%% to %.0f%%" % (100 * lo, 100 * hi) if b["answered"] else "-"))


def cmd_report(a):
    base = a.base
    exam, dev, packs = load_json("exam.json"), load_json("dev.json"), load_json("packs.json")
    cues = load_json("cues.json")["cues"] if os.path.exists(os.path.join(DATA, "cues.json")) else {}
    store = json.load(open(base + ".vectors.json"))
    chat = {}
    if os.path.exists(base + ".chat.jsonl"):
        for ln in open(base + ".chat.jsonl", encoding="utf-8"):
            if ln.strip():
                r = json.loads(ln)
                chat[r["id"]] = r
    need = all_texts(exam, dev, packs)
    missing = [k for k in need if k not in store["vectors"]]
    if missing:
        sys.exit("The run is not finished: %d messages have no numbers yet. Run the same `run` command again." % len(missing))
    S = score(exam, dev, packs, store["vectors"], chat or None, cues)
    s, meta = S["examples_sure"], store.get("meta", {})
    L = []
    L.append("# Examples pilot: can example messages sort enquiries? (%s)" % ist_now().strftime("%d %b %Y"))
    L.append("")
    L.append("Test %s. Embedding model: `%s`. Chat model: `%s`. Exam: %d messages that the workflow's rules do not decide (%d demo, %d hard). 5 examples per label." % (
        VERSION, meta.get("embed_model", "?"), meta.get("chat_model", "not run"), s["total"],
        sum(1 for r in S["rows"] if r["part"] == "demo"), sum(1 for r in S["rows"] if r["part"] == "hard")))
    L.append("")
    L.append("## In short (for Satvik)")
    L.append("")
    L.append("**%s.** Pass mark, fixed before the run: at least 97%% right on what the examples step answered, at least 80%% answered, 0 worst mistakes." % ("PASS" if S["pass"] else "NOT PASSED"))
    L.append("")
    L.append("- The examples step answered **%s** of the messages and was right on **%s** of those (%d of %d). Worst mistakes: **%d**." % (
        pct(s["answered"], s["total"]), pct(s["right"], s["answered"]), s["right"], s["answered"], s["worst"]))
    L.append("- It said \"not sure\" for %d messages. Those go on to the chat model, as today." % (s["total"] - s["answered"]))
    L.append("- Time per message: %s for the examples step%s." % (
        ("%.2f s" % meta["embed_sec_per_text"]) if meta.get("embed_sec_per_text") is not None else "?",
        (", %.1f s for the chat model" % S["chat_sec_median"]) if S.get("chat_sec_median") is not None else ""))
    if chat:
        t, f2, so = S["system_today"], S["wiring_fast"], S["wiring_second_opinion"]
        L.append("- The workflow as it is today (chat model + its own price and advice word rules): **%s** right (%d of %d), %d worst mistakes." % (pct(t["right"], t["answered"]), t["right"], t["answered"], t["worst"]))
        L.append("- Wiring 1, examples first and the chat model only when unsure: **%s** right (%d of %d), %d worst mistakes." % (pct(f2["right"], f2["answered"]), f2["right"], f2["answered"], f2["worst"]))
        L.append("- Wiring 2, the chat model answers and a person looks when the examples are sure and disagree: **%s** right on the rest (%d of %d), %d worst mistakes, %d of %d go to a person." % (
            pct(so["right"], so["answered"]), so["right"], so["answered"], so["worst"], so["to_a_person"], so["total"]))
    L.append("")
    L.append("## 1. The numbers")
    L.append("")
    L.append("| Way | Right | Answered | Worst mistakes | Time per message | Note |")
    L.append("|---|---|---|---|---|---|")
    L.append(line_for("Examples, sure ones only (the verdict)", s, meta.get("embed_sec_per_text")))
    L.append(line_for("Examples, every message (no not-sure line)", S["examples_all"], meta.get("embed_sec_per_text")))
    L.append(line_for("Closest single example, every message (extra)", S["single_all"], meta.get("embed_sec_per_text"), "not the verdict"))
    if chat:
        L.append(line_for("Chat model alone", S["model_alone"], S.get("chat_sec_median")))
        L.append(line_for("The workflow today: chat model + its word rules", S["system_today"], S.get("chat_sec_median")))
        L.append(line_for("Wiring 1: examples when sure, else the workflow today", S["wiring_fast"]))
        L.append(line_for("Wiring 2: workflow today; a person when sure examples disagree", S["wiring_second_opinion"], None,
                          "%d of %d go to a person" % (S["wiring_second_opinion"]["to_a_person"], S["wiring_second_opinion"]["total"])))
        if S["chat_done"] < s["total"]:
            L.append("")
            L.append("The chat model has answered %d of %d messages so far. Rows with the chat model cover only those." % (S["chat_done"], s["total"]))
    L.append("")
    L.append("A worst mistake is a price or advice question that would skip the approval step, or a real customer message thrown away as spam or \"other\".")
    L.append("")
    L.append("## 2. The \"not sure\" line")
    L.append("")
    L.append("The step is sure when the closest group of examples beats the second closest by **%.4f** or more (similarity, 0 to 1)." % S["line"])
    L.append("This line was set on the tuning set only (%d points: 30 tuning messages, and each example tested with itself left out), %s" % (
        S["tuning_points"], "where it gave at least 98.5% right with no worst mistake." if S["line_target_met"] else
        "**but no line reached 98.5% right there**, so the best line with at least half answered was taken."))
    L.append("")
    for title, key in (("3. Demo messages and hard messages", "by_part"), ("4. By industry", "by_industry"), ("5. By the right label", "by_label")):
        L.append("## " + title)
        L.append("")
        L.append("| | Messages | Answered | Right on answered | Worst mistakes |")
        L.append("|---|---|---|---|---|")
        for k, b in S[key].items():
            L.append("| %s | %d | %s | %s (%d of %d) | %d |" % (k, b["total"], pct(b["answered"], b["total"]), pct(b["right"], b["answered"]), b["right"], b["answered"], b["worst"]))
        L.append("")
    L.append("The demo messages were written earlier by the demo generator. The hard messages were written by the same author as the examples, so read the two rows apart.")
    L.append("")
    if chat:
        v = S["sure_vs_system"]
        L.append("## 6. When the examples step is sure: examples against the workflow today")
        L.append("")
        L.append("| Both right | Only the examples right | Only the workflow right | Both wrong |")
        L.append("|---|---|---|---|")
        L.append("| %d | %d | %d | %d |" % (v["both_right"], v["only_examples_right"], v["only_system_right"], v["both_wrong"]))
        L.append("")
    wrong = [r for r in S["rows"] if r["sure"] and r["ex"] != r["gold"]]
    L.append("## 7. Every wrong answer of the examples step when it was sure (%d)" % len(wrong))
    L.append("")
    if wrong:
        L.append("| Message id | Right label | It said | Margin | Worst? | Message |")
        L.append("|---|---|---|---|---|---|")
        for r in sorted(wrong, key=lambda r: -r["margin"]):
            L.append("| %s | %s | %s | %.3f | %s | %s |" % (r["id"], r["gold"], r["ex"], r["margin"], "yes" if worst(r["gold"], r["ex"]) else "", r["text"].replace("\n", " ").replace("|", "/")[:140]))
    else:
        L.append("None.")
    L.append("")
    if chat:
        sw = [r for r in S["rows"] if r["system"] is not None and r["system"] != r["gold"]]
        L.append("## 8. Every wrong answer of the workflow today (%d)" % len(sw))
        L.append("")
        if sw:
            L.append("| Message id | Right label | Chat model said | After the word rules | Examples said (sure?) | Message |")
            L.append("|---|---|---|---|---|---|")
            for r in sw:
                L.append("| %s | %s | %s | %s | %s (%s) | %s |" % (r["id"], r["gold"], r["model"], r["system"], r["ex"], "sure" if r["sure"] else "not sure", r["text"].replace("\n", " ").replace("|", "/")[:120]))
        else:
            L.append("None.")
        L.append("")
    L.append("## 9. What was run")
    L.append("")
    L.append("- Machine: %s. Started %s, numbers finished %s." % (meta.get("host", "?"), meta.get("started", "?"), meta.get("embed_done", "?")))
    L.append("- Messages turned into numbers: %d (%d exam, %d tuning, %d examples). Size of one message's numbers: %s." % (
        len(need), sum(1 for k in need if k.startswith("x:")), sum(1 for k in need if k.startswith("d:")), sum(1 for k in need if k.startswith("p:")), meta.get("dims", "?")))
    L.append("- The exam file is the locked one: %s." % ("yes" if meta.get("exam_sha256") == load_json("LOCK.json")["exam_sha256"] else "NO, the file differs from the lock"))
    L.append("- Not in this exam: 45 demo messages that the workflow's rules decide before any model (spam, known customer, follow-up). The rules agreed with the answer key on all 45.")
    L.append("- The chat model got the exact question the workflow builds (CORE SUB 53, node \"Build prompt\", now \"Write the AI question\"). \"The workflow today\" adds what its node \"Check answer\" does to the label.")
    open(base + ".report.md", "w", encoding="utf-8").write("\n".join(L) + "\n")
    slim = dict(S)
    json.dump(slim, open(base + ".scores.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\n".join(L[:14]))
    print("\nReport: %s.report.md" % base)


# ----------------------------------------------------------------------------- run (the only part that calls a model)
def resolve(name, tags):
    names = [m.get("name") or m.get("model") for m in tags]
    for cand in (name, name + ":latest"):
        if cand in names:
            return cand, next(m for m in tags if (m.get("name") or m.get("model")) == cand)
    return None, None


def wait_clear(mine, yield_min):
    """Wait while a model this script did not load is in use. Never unload it."""
    t0, told = time.time(), False
    while True:
        other = [m.get("name") or m.get("model") for m in call("/api/ps").get("models", []) if (m.get("name") or m.get("model")) not in mine]
        if not other:
            return True
        if not told:
            say("waiting: another model is in use (%s)" % ", ".join(other))
            told = True
        if time.time() - t0 > yield_min * 60:
            return False
        time.sleep(20)


def unload(name, kind):
    try:
        if kind == "embed":
            call("/api/embed", {"model": name, "input": "x", "keep_alive": 0})
        else:
            call("/api/generate", {"model": name, "prompt": "", "keep_alive": 0})
    except Exception:
        pass


def stop(msg, code=3):
    say("STOPPED: " + msg)
    say("Nothing is lost. Run the same command again later; it goes on where it stopped.")
    sys.exit(code)


def cmd_run(a):
    if in_window():
        sys.exit("It is between 09:15 and 09:45 IST. The box restarts around 09:25, so no run starts now.")
    exam, dev, packs = load_json("exam.json"), load_json("dev.json"), load_json("packs.json")
    lock = load_json("LOCK.json")
    if sha_file(os.path.join(DATA, "exam.json")) != lock["exam_sha256"]:
        sys.exit("data/exam.json is not the locked file. Do not edit it.")
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    tags = call("/api/tags").get("models", [])
    emb, emb_tag = resolve(a.embed_model, tags)
    if not emb:
        sys.exit("The embedding model %s is not on this machine. This script never pulls a model." % a.embed_model)
    chat_name, chat_tag = (None, None) if a.no_chat else resolve(a.chat_model, tags)
    if not a.no_chat and not chat_name:
        sys.exit("The chat model %s is not on this machine. This script never pulls a model. Use --no-chat to skip it." % a.chat_model)
    before = [m.get("name") or m.get("model") for m in call("/api/ps").get("models", [])]
    mine = set()

    # ---- part 1: numbers for every message
    vpath = a.out + ".vectors.json"
    store = json.load(open(vpath)) if os.path.exists(vpath) else {"meta": {}, "vectors": {}}
    need = all_texts(exam, dev, packs)
    todo = [k for k in need if k not in store["vectors"]]
    store["meta"].update({"embed_model": emb, "chat_model": chat_name or "not run", "host": HOST, "exam_sha256": lock["exam_sha256"],
                          "started": store["meta"].get("started") or ist_now().strftime("%d %b %H:%M IST")})
    if todo:
        if emb not in before and mem_available_gb() < emb_tag.get("size", 0) / 1e9 + SPARE_GB:
            stop("only %.1f GB memory is free; the embedding model needs about %.1f GB with a spare." % (mem_available_gb(), emb_tag.get("size", 0) / 1e9 + SPARE_GB))
        say("part 1: numbers for %d messages with %s" % (len(todo), emb))
        times = store["meta"].get("embed_times", [])
        for i in range(0, len(todo), 8):
            if in_window():
                stop("09:15 IST window reached.")
            if not wait_clear(mine | {emb}, a.yield_min):
                stop("another model stayed in use for %d minutes." % a.yield_min)
            batch = todo[i:i + 8]
            t0 = time.time()
            r = call("/api/embed", {"model": emb, "input": [need[k] for k in batch], "keep_alive": "5m"}, a.timeout)
            mine.add(emb)
            vs = r.get("embeddings") or []
            if len(vs) != len(batch):
                stop("the embedding model gave %d answers for %d messages." % (len(vs), len(batch)), 2)
            if i:                                    # the first batch includes loading the model
                times.append((time.time() - t0) / len(batch))
            for k, v in zip(batch, vs):
                store["vectors"][k] = [round(x, 5) for x in v]
            store["meta"].update({"dims": len(vs[0]), "embed_times": times, "embed_sec_per_text": round(median(times), 3) if times else None})
            json.dump(store, open(vpath, "w"))
        store["meta"]["embed_done"] = ist_now().strftime("%d %b %H:%M IST")
        json.dump(store, open(vpath, "w"))
        if emb not in before:
            unload(emb, "embed")
        say("part 1 done: %s s per message" % store["meta"].get("embed_sec_per_text"))
    else:
        say("part 1 was already done")

    # ---- part 2: the chat model answers the workflow's own question
    if not a.no_chat:
        cpath = a.out + ".chat.jsonl"
        have = set()
        if os.path.exists(cpath):
            have = {json.loads(ln)["id"] for ln in open(cpath, encoding="utf-8") if ln.strip()}
        rows = [r for r in usable(exam["rows"]) if r["id"] not in have]
        if rows:
            caps = (call("/api/show", {"model": chat_name}).get("capabilities") or [])
            if chat_name not in before and mem_available_gb() < chat_tag.get("size", 0) / 1e9 + SPARE_GB:
                stop("only %.1f GB memory is free; the chat model needs about %.1f GB with a spare." % (mem_available_gb(), chat_tag.get("size", 0) / 1e9 + SPARE_GB))
            say("part 2: %d messages for %s (about %d minutes)" % (len(rows), chat_name, max(1, len(rows) * 9 // 60)))
            errors = 0
            with open(cpath, "a", encoding="utf-8") as f:
                for n, r in enumerate(rows, 1):
                    if in_window():
                        stop("09:15 IST window reached.")
                    if not wait_clear(mine | {chat_name}, a.yield_min):
                        stop("another model stayed in use for %d minutes." % a.yield_min)
                    q = r["llm"]
                    body = {"model": chat_name, "stream": False, "keep_alive": "10m",
                            "messages": [{"role": "system", "content": q["system"]}, {"role": "user", "content": q["user"]}],
                            "options": {"temperature": q.get("temperature", 0), "seed": 7, "num_predict": q.get("max_tokens", 400)}}
                    if q.get("json"):
                        body["format"] = "json"
                    if "thinking" in caps:
                        body["think"] = False
                    t0 = time.time()
                    try:
                        resp = call("/api/chat", body, a.timeout)
                        mine.add(chat_name)
                    except Exception as e:                       # a timeout or a dropped call: note it and go on
                        errors += 1
                        say("  %s: no answer (%s)" % (r["id"], str(e)[:80]))
                        if errors >= 5:
                            stop("5 calls to the chat model failed.", 2)
                        continue
                    text = (resp.get("message") or {}).get("content") or ""
                    sec = (resp["total_duration"] - resp.get("load_duration", 0)) / 1e9 if resp.get("total_duration") else time.time() - t0
                    f.write(json.dumps({"id": r["id"], "intent": parse_intent(text), "raw": text, "sec": round(sec, 2)}, ensure_ascii=False) + "\n")
                    f.flush()
                    if n % 20 == 0 or n == len(rows):
                        say("  %d of %d" % (n, len(rows)))
            if chat_name not in before:
                unload(chat_name, "chat")
            say("part 2 done")
        else:
            say("part 2 was already done")
    say("RUN DONE. Next: python3 examples_check.py report %s" % a.out)


# ----------------------------------------------------------------------------- bundle
def cmd_bundle(a):
    d = os.path.dirname(os.path.abspath(a.base))
    stem = os.path.basename(a.base)
    name = os.path.join(d, "for_claude_chat_examples_%s.zip" % ist_now().strftime("%Y%m%d_%H%M"))
    n = 0
    with zipfile.ZipFile(name, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(os.listdir(d)):
            if f.startswith(stem + ".") or f == "box_facts.txt" or f.endswith(".log"):
                z.write(os.path.join(d, f), f)
                n += 1
        z.write(os.path.join(DATA, "LOCK.json"), "LOCK.json")
    print("%s (%d files). Upload this one file to the AutoFlow chat." % (name, n))


# ----------------------------------------------------------------------------- a pretend Ollama, for a dry run
def fake_vector(text, dims=256):
    v = [0.0] * dims
    t = " " + re.sub(r"\s+", " ", text.lower()) + " "
    for i in range(len(t) - 2):
        h = int(hashlib.md5(t[i:i + 3].encode()).hexdigest()[:8], 16)
        v[h % dims] += 1.0 if (h >> 9) & 1 else -1.0
    return unit(v)


def fake_intent(prompt):
    m = re.search(r"'''(.*?)'''", prompt, flags=re.S)
    t = (m.group(1) if m else prompt).lower()
    if re.search(r"safe|legal|allowed|should i|normal hai|kya hoga", t):
        return "advice_question"
    if re.search(r"price|cost|fee|charge|rate|kitna|kharcha|paise|discount|how much", t):
        return "pricing_question"
    return "new_enquiry"


def cmd_mock(a):
    state = {"loaded": set(), "busy_until": time.time() + a.busy_seconds}
    models = {"snowflake-arctic-embed2:latest": (1.2e9, ["embedding"]), "qwen3.5:2b": (2.7e9, ["completion", "thinking"])}

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *x):
            pass

        def send(self, obj):
            b = json.dumps(obj).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def do_GET(self):
            if self.path == "/api/tags":
                self.send({"models": [{"name": k, "size": v[0]} for k, v in models.items()]})
            elif self.path == "/api/ps":
                extra = [{"name": "someone-elses-model:1b"}] if time.time() < state["busy_until"] else []
                self.send({"models": [{"name": k} for k in sorted(state["loaded"])] + extra})
            else:
                self.send({})

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            name = body.get("model", "")
            if body.get("keep_alive") == 0:
                state["loaded"].discard(name)
            elif name in models:
                state["loaded"].add(name)
            if self.path == "/api/show":
                self.send({"capabilities": models.get(name, (0, []))[1]})
            elif self.path == "/api/embed":
                inp = body.get("input")
                self.send({"embeddings": [fake_vector(t) for t in ([inp] if isinstance(inp, str) else inp)]})
            elif self.path == "/api/chat":
                user = body["messages"][-1]["content"]
                content = "" if body.get("think") is not False else json.dumps({"intent": fake_intent(user), "urgency": "normal", "service": "", "details": {}, "language": "en", "confidence": 0.8, "reason": "pretend"})
                self.send({"message": {"content": content}, "total_duration": 40000000, "load_duration": 0})
            else:
                self.send({})

    print("pretend Ollama on http://127.0.0.1:%d (no real model). Stop it with kill." % a.port, flush=True)
    http.server.ThreadingHTTPServer(("127.0.0.1", a.port), H).serve_forever()


# ----------------------------------------------------------------------------- selftest
def cmd_selftest(a):
    checks = []

    def check(name, ok):
        checks.append((name, bool(ok)))

    A, Bv = unit([1.0, 0.0]), unit([0.0, 1.0])
    g = {"a": [A, unit([0.9, 0.1])], "b": [Bv, unit([0.1, 0.9])]}
    lab, margin, _ = closest_group(unit([0.95, 0.2]), g)
    check("a message near group a gets label a", lab == "a" and margin > 0.3)
    check("a message in the middle has a small margin", closest_group(unit([1.0, 1.0]), g)[1] < 0.01)
    check("closest single example", closest_single(unit([0.2, 0.9]), g) == "b")
    pts = [(0.02, False, False)] + [(0.05 + i * 0.01, True, False) for i in range(40)]      # 40 of 41 is under the 98.5% target
    m, met = choose_margin(pts)
    check("the not-sure line sits above a wrong tuning point", met and 0.02 < m <= 0.05)
    m2, met2 = choose_margin([(0.5, False, False), (0.4, True, False), (0.3, True, False), (0.2, True, False)])
    check("a line that cannot reach the target is reported as not met", not met2)
    m3, met3 = choose_margin([(0.30, True, True)] + [(0.05 + i * 0.001, True, False) for i in range(100)])
    check("a worst mistake in the tuning set is never inside the sure zone", not met3 or m3 > 0.30)
    check("worst: a price question called a new enquiry", worst("pricing_question", "new_enquiry"))
    check("not worst: a price question called an advice question", not worst("pricing_question", "advice_question"))
    check("worst: a real enquiry called spam", worst("new_enquiry", "spam"))
    check("not worst: spam called other", not worst("spam", "other"))
    lo, hi = wilson(194, 200)
    check("the likely range for 194 of 200", abs(lo - 0.936) < 0.002 and abs(hi - 0.986) < 0.002)
    check("reads the intent from JSON", parse_intent('{"intent": "pricing_question", "urgency": "normal"}') == "pricing_question")
    check("reads JSON inside other text", parse_intent('<think>hm</think>Here: {"intent":"spam"} ok') == "spam")
    check("no JSON is 'unknown'", parse_intent("I think it is about price") == "unknown")
    check("a label that is not allowed becomes new_enquiry, as in the workflow", parse_intent('{"intent":"complaint"}') == "new_enquiry")
    check("a price cue raises new_enquiry", with_cue("new_enquiry", "price") == "pricing_question")
    check("an advice cue raises new_enquiry", with_cue("new_enquiry", "advice") == "advice_question")
    check("a cue never lowers another label", with_cue("spam", "price") == "spam")
    check("verdict: all three marks met", verdict(97, 100, 120, 0))
    check("verdict: 96% right fails", not verdict(96, 100, 120, 0))
    check("verdict: 79% answered fails", not verdict(79, 79, 100, 0))
    check("verdict: one worst mistake fails", not verdict(100, 100, 100, 1))

    # the data files
    exam, dev, packs, lock = load_json("exam.json"), load_json("dev.json"), load_json("packs.json"), load_json("LOCK.json")
    check("the exam is the locked file", sha_file(os.path.join(DATA, "exam.json")) == lock["exam_sha256"])
    check("the tuning set is the locked file", sha_file(os.path.join(DATA, "dev.json")) == lock["dev_sha256"])
    ex_rows, dv_rows = usable(exam["rows"]), usable(dev["rows"])
    ids = [r["id"] for r in exam["rows"] + dev["rows"]]
    check("every message id is used once", len(ids) == len(set(ids)))
    check("the exam has at least 200 messages", len(ex_rows) >= 200)
    check("every exam message has the workflow's question", all(r["llm"] and r["llm"].get("user") and r["llm"].get("system") for r in ex_rows))
    check("every exam answer is an allowed label", all(r["gold"] in INTENTS for r in ex_rows + dv_rows))
    inds = {r["industry"] for r in ex_rows + dv_rows}
    check("every industry has all six labels with 5 examples each",
          all(set(pack_for(packs, i)) == set(INTENTS) and all(len(v) == 5 for v in pack_for(packs, i).values()) for i in inds))
    norm = lambda t: " ".join(re.findall(r"[a-z0-9]+", t.lower()))
    toks = lambda t: set(norm(t).split())
    seen = [r["text"] for r in ex_rows + dv_rows]
    exs = [t for k, t in all_texts(exam, dev, packs).items() if k.startswith("p:")]
    check("no example is an exam or tuning message", not ({norm(t) for t in exs} & {norm(t) for t in seen}))
    near = [(e, s) for e in exs for s in seen if len(toks(e) | toks(s)) and len(toks(e) & toks(s)) / len(toks(e) | toks(s)) >= 0.8]
    check("no example is almost the same as an exam or tuning message", not near)
    if os.path.exists(os.path.join(DATA, "cues.json")):
        cues = load_json("cues.json")["cues"]
        check("every exam and tuning message has a cue entry", all(r["id"] in cues for r in ex_rows + dv_rows))

    # the whole scoring on pretend numbers, with planted answers
    vec = {k: fake_vector(t) for k, t in all_texts(exam, dev, packs).items()}
    chat_good = {r["id"]: {"intent": r["gold"], "sec": 1.0} for r in ex_rows}
    S = score(exam, dev, packs, vec, chat_good, {})
    check("scoring runs on every exam message", len(S["rows"]) == len(ex_rows) and 0.0 <= S["line"] <= 2.0)
    check("a chat model that is always right scores 100%", S["model_alone"]["right"] == len(ex_rows) and S["model_alone"]["worst"] == 0)
    chat_bad = dict(chat_good)
    victim = next(r for r in ex_rows if r["gold"] == "pricing_question")
    chat_bad[victim["id"]] = {"intent": "new_enquiry", "sec": 1.0}
    Sb = score(exam, dev, packs, vec, chat_bad, {})
    check("a planted wrong chat answer is counted wrong and worst", Sb["model_alone"]["right"] == len(ex_rows) - 1 and Sb["model_alone"]["worst"] == 1)
    Sc = score(exam, dev, packs, vec, chat_bad, {victim["id"]: "price"})
    check("the workflow's price cue repairs that answer", Sc["system_today"]["right"] == len(ex_rows) and Sc["system_today"]["worst"] == 0)
    swapped = dict(vec)
    for r in ex_rows:                                   # planted: every exam message gets the numbers of a spam example
        swapped["x:" + r["id"]] = vec["p:shared:spam:0"]
    Sw = score(exam, dev, packs, swapped, None, {})
    check("planted wrong numbers are caught: the examples step fails", not Sw["pass"] and Sw["examples_all"]["worst"] > 100)
    perfect = dict(vec)
    for r in ex_rows:                                   # planted: every exam message gets the numbers of an example of its own label
        key = ("p:shared:%s:0" if r["gold"] in packs["shared"] else "p:" + r["industry"] + ":%s:0") % r["gold"]
        perfect[("x:" + r["id"])] = vec[key]
    Sp = score(exam, dev, packs, perfect, None, {})
    check("planted right numbers pass at every message answered", Sp["examples_all"]["right"] == len(ex_rows) and Sp["examples_all"]["worst"] == 0)

    bad = [n for n, ok in checks if not ok]
    for n in bad:
        print("FAILED:", n)
    if bad:
        sys.exit("SELFTEST FAILED: %d of %d checks" % (len(bad), len(checks)))
    print("SELFTEST PASS: %d checks (logic, data files, and planted wrong answers are caught)" % len(checks))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("selftest")
    m = sub.add_parser("mock")
    m.add_argument("port", type=int)
    m.add_argument("--busy-seconds", type=int, default=0, help="pretend another model is in use for this long")
    r = sub.add_parser("run")
    r.add_argument("--out", required=True)
    r.add_argument("--embed-model", default="snowflake-arctic-embed2")
    r.add_argument("--chat-model", default="qwen3.5:2b")
    r.add_argument("--no-chat", action="store_true")
    r.add_argument("--timeout", type=int, default=180)
    r.add_argument("--yield-min", type=int, default=20)
    for name in ("report", "bundle"):
        s = sub.add_parser(name)
        s.add_argument("base")
    a = p.parse_args()
    {"selftest": cmd_selftest, "mock": cmd_mock, "run": cmd_run, "report": cmd_report, "bundle": cmd_bundle}[a.cmd](a)


if __name__ == "__main__":
    main()
