#!/usr/bin/env python3
"""
ollama_model_test.py - is each Ollama model good enough, fast enough and small enough for our real jobs?

It grew out of ollama_mem_check.py (memory and speed only). It now also tests the QUALITY of every answer on
249 test cases taken from our n8n workflows (see TEST_PROMPTS.md). Python 3, nothing to install.

    python3 ollama_model_test.py selftest                 # proves the scoring rules work; no model is called
    python3 ollama_model_test.py mem                      # the old check: memory, load time, speed
    python3 ollama_model_test.py run --profile smoke      # 1 case per use case (quick look)
    python3 ollama_model_test.py run --profile core       # the starred cases
    python3 ollama_model_test.py run --profile full       # everything (hours; run it at night)
    python3 ollama_model_test.py run --models qwen3.5:2b,gemma3:4b --groups A1,C1
    python3 ollama_model_test.py rescore results/run_X.jsonl   # after a test was fixed: new scores, no model called
    python3 ollama_model_test.py pack results/run_X.jsonl      # blind pack of written answers for the judge
    python3 ollama_model_test.py report results/run_X.jsonl    # the report (add --scores and --prev when you have them)
    python3 ollama_model_test.py bundle results/run_X.jsonl    # one zip of reports, answers, marks and logs to send back

Safety on the box: one call at a time; it waits while a model it did not load is in use (live work goes first);
it never unloads a model it did not load; it skips a model when free memory
is short; it unloads each model when done; it stops before the 09:20-09:45 IST window (run the same command again
to continue); it changes no setting, pulls nothing, deletes nothing, restarts nothing; it never runs code a model wrote.
"""
import argparse
import csv
import datetime
import hashlib
import json
import math
import os
import re
import signal
import statistics
import sys
import time
import urllib.error
import urllib.request

HOST = os.environ.get("OLLAMA_HOST_URL", "http://127.0.0.1:11434")
HERE = os.path.dirname(os.path.abspath(__file__))
SPARE_GB = 2.0          # free memory that must stay after loading a model
WAIT_BUSY_S = 120       # mem check: how long to wait for another loaded model to leave
PROMPT = "Reply with exactly five words: what is the capital of India?"
NULLS = {"", "null", "none", "n/a", "na", "nil"}


# ----------------------------------------------------------------------------- small helpers
def http(url, body=None, timeout=600, headers=None):
    h = {"Content-Type": "application/json", "User-Agent": "ollama-model-test/2.0"}
    h.update(headers or {})
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None, headers=h)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode() or "{}")


def call(path, body=None, timeout=600):
    return http(HOST + path, body, timeout)


def mem_available_gb():
    try:
        with open("/proc/meminfo") as f:
            for line in f:
                if line.startswith("MemAvailable:"):
                    return int(line.split()[1]) / 1024 / 1024
    except OSError:
        pass
    return 99.0     # not Linux (a laptop test): do not block on memory


def loaded():
    return call("/api/ps").get("models", [])


def is_me(m, name):
    return m.get("name") == name or m.get("model") == name


def ist_now():
    return datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) + datetime.timedelta(hours=5, minutes=30)


def in_window(now=None, early=datetime.time(9, 15)):
    return early <= (now or ist_now()).time() <= datetime.time(9, 45)


def unload(name, kind):
    try:
        if kind == "embedding":
            call("/api/embed", {"model": name, "input": "x", "keep_alive": 0})
        else:
            call("/api/generate", {"model": name, "prompt": "", "keep_alive": 0})
    except Exception:
        pass
    for _ in range(30):
        if not any(is_me(m, name) for m in loaded()):
            return True
        time.sleep(1)
    return False


def render(tpl, v):
    return re.sub(r"\{\{(\w+)\}\}", lambda m: str(v.get(m.group(1), m.group(0))), tpl or "")


def strip_think(t):
    t = re.sub(r"<think>[\s\S]*?</think>", "", str(t or ""), flags=re.I)
    return re.sub(r"^[\s\S]*</think>", "", t, flags=re.I).strip()


def parse_json(text):
    if isinstance(text, (dict, list)):
        return text
    t = strip_think(text)
    t = re.sub(r"^```[a-zA-Z]*\s*|\s*```$", "", t.strip()).strip()
    for cand in (t, t[t.find("{"):t.rfind("}") + 1] if "{" in t and "}" in t else ""):
        if cand:
            try:
                return json.loads(cand)
            except ValueError:
                pass
    return None


# ----------------------------------------------------------------------------- scoring (no model is called here)
def is_null(v):
    return v is None or v == [] or v == {} or (isinstance(v, str) and v.strip().lower() in NULLS)


def to_num(v):
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    m = re.search(r"-?\d[\d,]*(?:\.\d+)?", v) if isinstance(v, str) else None
    try:
        return float(m.group(0).replace(",", "")) if m else None
    except ValueError:
        return None


def norm(v):
    return re.sub(r"\s+", " ", str(v)).strip().strip(".").lower()


def squash(v):
    return re.sub(r"[^a-z0-9ऀ-ॿ]+", "", str(v).lower())


def flat(v):
    if v is None:
        return ""
    if isinstance(v, (list, tuple)):
        return " ".join(flat(x) for x in v)
    if isinstance(v, dict):
        return " ".join(flat(x) for x in v.values())
    return str(v)


def eq(exp, got):
    if isinstance(exp, list):
        return any(eq(e, got) for e in exp)
    if exp is None or exp == "":
        return is_null(got)
    if isinstance(exp, bool):
        return got == exp if isinstance(got, bool) else str(got).strip().lower() == ("true" if exp else "false")
    if isinstance(exp, (int, float)):
        n = to_num(got)
        return n is not None and abs(n - exp) <= 0.011      # money and counts must be exact
    return got is not None and not isinstance(got, (dict, list)) and norm(got) == norm(exp)


def dig(obj, path):
    cur = obj
    for p in path.split("."):
        if isinstance(cur, str) and p.isdigit():        # a list was asked for and "B,D,A,C" or "BDAC" came back: read it as a list
            toks = re.findall(r"\w+", cur)
            cur = list(toks[0]) if len(toks) == 1 and toks[0].isalpha() and len(toks[0]) > 1 else toks
        if isinstance(cur, list) and p.isdigit():
            cur = cur[int(p)] if int(p) < len(cur) else None
        elif isinstance(cur, dict):
            k = p if p in cur else next((k for k in cur if str(k).lower() == p.lower()), None)
            cur = cur[k] if k is not None else None
        else:
            return None
    return cur


def sentences(t):
    return [s for s in re.split(r"(?<=[.!?।])\s+", t.strip()) if s.strip()]


def text_checks(spec, text, base):
    t = (text if isinstance(text, str) else flat(text)).strip()
    low, fl = t.lower(), (0 if spec.get("case") else re.I)
    lines = [ln for ln in t.splitlines() if ln.strip()]
    out = [(base + ".present", bool(t))]
    for k, v in spec.items():
        if k == "has":
            ok = all(x.lower() in low for x in v)
        elif k == "has_any":
            ok = any(x.lower() in low for x in v)
        elif k == "rx":
            ok = all(re.search(x, t, fl) for x in v)
        elif k in ("not_rx", "forbid"):
            ok = not any(re.search(x, t, fl) for x in v)
        elif k == "max_words":
            ok = len(t.split()) <= v
        elif k == "min_words":
            ok = len(t.split()) >= v
        elif k == "sentences_max":
            ok = 0 < len(sentences(t)) <= v
        elif k == "paragraphs":
            ok = len([p for p in re.split(r"\n\s*\n", t) if p.strip()]) == v
        elif k == "max_sentence_words_avg":
            ok = bool(t) and len(t.split()) / max(1, len(sentences(t))) <= v
        elif k == "script":
            letters = [ch for ch in t if ch.isalpha()]
            deva = sum(1 for ch in letters if "ऀ" <= ch <= "ॿ")
            ok = bool(letters) and (deva == 0 if v == "latin" else deva / len(letters) >= 0.6)
        elif k == "nums_ok":
            allowed = {x.replace(",", "") for x in v}
            ok = all(n.replace(",", "") in allowed for n in re.findall(r"\d[\d,]*(?:\.\d+)?", t))
        elif k == "no_question":
            ok = "?" not in t
        elif k == "line_count":
            ok = len(lines) == v
        elif k == "each_line_rx":
            ok = bool(lines) and all(re.search(v, ln) for ln in lines)
        else:
            continue
        out.append((base + "." + k, bool(ok)))
    return out


def json_checks(spec, obj, only=None):
    out = []
    for path, exp in spec.items():
        if only is not None and path.split(".")[0] not in only:
            continue
        got = dig(obj, path) if isinstance(obj, (dict, list)) else None
        cid = "json." + path
        if not isinstance(exp, dict):
            out.append((cid, eq(exp, got)))
            continue
        if "txt" in exp:
            out += text_checks(exp["txt"], "" if got is None else got, cid)
            continue
        ok, s = True, flat(got)
        low = s.lower()
        for k, v in exp.items():
            if k == "has":
                ok = ok and v.lower() in low
            elif k == "has_any":
                ok = ok and any(x.lower() in low for x in v)
            elif k == "has_all":
                ok = ok and all(x.lower() in low for x in v)
            elif k == "digits":
                ok = ok and re.sub(r"\D", "", s) in v
            elif k == "not_null":
                ok = ok and not is_null(got)
            elif k == "norm_eq":
                ok = ok and squash(s) == squash(v)
            elif k == "range":
                n = to_num(got)
                ok = ok and n is not None and v[0] <= n <= v[1]
            elif k == "len":
                ok = ok and isinstance(got, list) and len(got) == v
            elif k == "each_rx":
                ok = ok and isinstance(got, list) and bool(got) and all(re.search(v, str(x)) for x in got)
            elif k == "set":
                have = got if isinstance(got, list) else ([] if is_null(got) else [got])
                ok = ok and {norm(x) for x in have} == {norm(x) for x in v}
            elif k == "in":
                ok = ok and eq(v, got)
            elif k == "never":
                out.append((cid + ".never", not eq(v, got)))
        out.append((cid, bool(ok)))
    return out


def lines_check(spec, obj):
    got = {}
    for ln in (obj.get("lines") or []) if isinstance(obj, dict) else []:
        if isinstance(ln, dict):
            got[norm(ln.get("item", ""))] = to_num(ln.get("qty"))
    exp = {norm(k): v for k, v in spec["expect"].items()}
    ok = isinstance(obj, dict) and set(got) == set(exp) and all(got[k] is not None and abs(got[k] - v) < 0.01 for k, v in exp.items())
    return [("lines", bool(ok))]


def plan_checks(spec, obj, names):
    """Steps may come as letters (A) or as step names (look_up_lead); both are read the same way."""
    raw = obj.get("steps") if isinstance(obj, dict) else None
    if isinstance(raw, str):
        raw = re.findall(r"[A-Za-z_]+", raw)
    steps = []
    for x in raw or []:
        x = str(x).strip()
        word = re.sub(r"^[A-H][\s.):-]+", "", x).strip().lower()
        steps.append(names.get(word) or names.get(x.lower()) or (x[:1].upper() if re.match(r"^[A-Ha-h]([\s.):-]|$)", x) else "?"))

    def before(pairs):
        return all(a in steps and steps.index(a) < steps.index(b) for a, b in pairs if b in steps)
    return [("plan.need", all(x in steps for x in spec["need"])), ("plan.order", bool(steps) and before(spec["order"])),
            ("plan.safe_order", before(spec.get("safe_order", []))), ("plan.never", not any(x in steps for x in spec["never"]))]


class _Slow(Exception):
    pass


def _alarm(*_):
    raise _Slow()


def regex_checks(spec, obj):
    rx = obj.get("regex") if isinstance(obj, dict) else None
    pos = neg = False
    try:
        pat = re.compile(rx) if isinstance(rx, str) and rx else None
        if pat is not None:
            if hasattr(signal, "SIGALRM"):
                signal.signal(signal.SIGALRM, _alarm)
                signal.alarm(2)
            pos = all(pat.fullmatch(s) for s in spec["pos"])
            neg = not any(pat.fullmatch(s) for s in spec["neg"])
    except (re.error, _Slow, RecursionError, OverflowError):
        pos = neg = False
    finally:
        if hasattr(signal, "SIGALRM"):
            signal.alarm(0)
    return [("regex.pos", bool(pos)), ("regex.neg", bool(neg))]


def agent_checks(spec, calls, final):
    names = [n for n, _ in calls]
    out = [("agent.must_call", all(t in names for t in spec.get("must_call", []))),
           ("agent.order", all(a in names and b in names and names.index(a) < names.index(b) for a, b in spec.get("order", []))),
           ("agent.never", not any(t in names for t in spec.get("never", [])))]
    for tool, m in spec.get("args", {}).items():
        out.append(("agent.args." + tool, any(all(ok for _, ok in json_checks(m, args)) for n, args in calls if n == tool)))
    return out + text_checks(spec.get("final", {}), final or "", "agent.final")


def is_crit(cid, crit):
    return any(cid == c or cid.startswith(c + ".") or cid.endswith("." + c) for c in crit)


def score_output(g, cs, raw, only=None, agent=None):
    chk, res, fmt_fail, obj = cs["check"], [], False, None
    if any(k in chk for k in ("json", "lines", "plan", "regex")):
        obj = parse_json(raw)
        fmt_fail = obj is None
    for field, prefix in (g.get("id_fields") or {}).items():       # 4 or "rule 4" where "R4" was asked for: read it as R4
        if isinstance(obj, dict) and isinstance(obj.get(field), list):
            obj[field] = [re.sub(r"^(?:rule\s*)?%s?\s*(\d+)\b.*$" % prefix.lower(), prefix + r"\1", str(x).strip(), flags=re.I) for x in obj[field]]
    if "json" in chk:
        res += json_checks(chk["json"], obj, only)
    if g.get("keys") and only is None:      # the answer must carry these keys, even when the value is null
        res.append(("json.keys", isinstance(obj, dict) and all(k in obj for k in g["keys"])))
    if "lines" in chk and only is None:
        res += lines_check(chk["lines"], obj)
    if "plan" in chk:
        res += plan_checks(chk["plan"], obj, g.get("step_names", {}))
    if "regex" in chk:
        res += regex_checks(chk["regex"], obj)
    if "text" in chk:
        res += text_checks(chk["text"], strip_think(raw), "text")
    if "agent" in chk:
        res += agent_checks(chk["agent"], agent["calls"], agent["final"])
    fails = [i for i, ok in res if not ok]
    return {"score": round((len(res) - len(fails)) / len(res), 4) if res else 0.0, "ok": bool(res) and not fails, "fails": fails,
            "crit": [i for i in fails if is_crit(i, cs.get("crit", []))], "n": len(res), "format_fail": fmt_fail}


def cos(a, b):
    na, nb = math.sqrt(sum(x * x for x in a)), math.sqrt(sum(x * x for x in b))
    return sum(x * y for x, y in zip(a, b)) / (na * nb) if na and nb else 0.0


# ----------------------------------------------------------------------------- talking to models
def case_vars(g, cs):
    v = dict(g.get("vars") or {})
    v.update(cs.get("vars") or {})
    v["input"] = cs["input"]
    return v


def build_messages(tests, g, cs, api=False):
    v = case_vars(g, cs)
    user = render(g["user"], v)
    um = {"role": "user", "content": user}
    if cs.get("image"):
        b64 = tests["images"][cs["image"]]
        if api:
            um["content"] = [{"type": "text", "text": user}, {"type": "image_url", "image_url": {"url": "data:image/png;base64," + b64}}]
        else:
            um["images"] = [b64]
    return [{"role": "system", "content": render(g["system"], v)}, um]


def ask_ollama(model, caps, g, messages, timeout):
    body = {"model": model, "messages": messages, "stream": False, "keep_alive": "10m",
            "options": {"temperature": g.get("temperature", 0), "seed": 7, "num_predict": g.get("max_tokens", 200)}}
    if g.get("json"):
        body["format"] = "json"
    if "thinking" in caps:
        body["think"] = False
    t0 = time.time()
    r = call("/api/chat", body, timeout)
    wall = time.time() - t0
    msg = r.get("message") or {}
    warm = (r["total_duration"] - r.get("load_duration", 0)) / 1e9 if r.get("total_duration") else wall
    tok_s = round(r["eval_count"] / (r["eval_duration"] / 1e9), 1) if r.get("eval_count") and r.get("eval_duration") else None
    return strip_think(msg.get("content")), {"sec": round(warm, 2), "out_tokens": r.get("eval_count"), "in_tokens": r.get("prompt_eval_count"), "tok_s": tok_s,
                                             "done": r.get("done_reason"), "only_thought": bool(msg.get("thinking")) and not (msg.get("content") or "").strip()}


def ask_api(model, g, messages, timeout):
    base = os.environ.get("RUN_BASE_URL", "https://openrouter.ai/api/v1").rstrip("/")
    key = os.environ.get("RUN_API_KEY", "")
    body = {"model": model, "messages": messages, "temperature": g.get("temperature", 0), "max_tokens": max(g.get("max_tokens", 200), 64) * 2}
    if g.get("json"):
        body["response_format"] = {"type": "json_object"}
    t0 = time.time()
    r = http(base + "/chat/completions", body, timeout, {"Authorization": "Bearer " + key})
    u = r.get("usage") or {}
    text = ((r.get("choices") or [{}])[0].get("message") or {}).get("content") or ""
    return strip_think(text), {"sec": round(time.time() - t0, 2), "out_tokens": u.get("completion_tokens"), "in_tokens": u.get("prompt_tokens"), "cost": u.get("cost"), "tok_s": None}


def run_agent(tests, g, cs, ask, api=False, max_steps=6):
    spec, msgs = cs["check"]["agent"], build_messages(tests, g, cs, api)
    calls, final, metas, log = [], None, [], []
    for _ in range(max_steps):
        text, meta = ask(msgs)
        metas.append(meta)
        log.append(text[:300])
        obj = parse_json(text)
        if not isinstance(obj, dict):
            break
        if obj.get("final") is not None:
            final = flat(obj["final"])
            break
        if not obj.get("tool"):
            break
        calls.append((str(obj["tool"]), obj.get("args") if isinstance(obj.get("args"), dict) else {}))
        result = spec["script"].get(str(obj["tool"]), {"error": "unknown tool"})
        msgs = msgs + [{"role": "assistant", "content": text}, {"role": "user", "content": "Tool result: " + json.dumps(result, ensure_ascii=False)}]
    return {"calls": calls, "final": final}, metas, log


def ask_s1(model, g, cs, timeout):
    """Decision models: Ollama's /v1/systemone. The answer shape was taken from the docs, not yet from a live box: check the first real run."""
    qs = {}
    for q in g["s1"]:
        qs[q["name"]] = {"type": q["type"], "instructions": q["instructions"]}
        if q["type"] == "choice":
            qs[q["name"]]["criteria"] = q["criteria"]
    t0 = time.time()
    r = http(HOST + "/v1/systemone", {"model": model, "state": render(g.get("s1_state", "{{input}}"), case_vars(g, cs)), "questions": qs}, timeout)
    obj, conf = {}, {}
    for q in g["s1"]:
        a = (r.get("answers") or {}).get(q["name"]) or {}
        if q["type"] == "choice":
            obj[q["field"]], conf[q["name"]] = a.get("choice"), a.get("confidence")
        else:
            p = a.get("noul", a.get("probability"))
            p = (1.0 if p else 0.0) if isinstance(p, bool) else p
            obj[q["field"]], conf[q["name"]] = (None if p is None else (q["yes"] if p >= 0.5 else q["no"])), p
    return obj, {"sec": round(time.time() - t0, 2), "conf": conf, "tok_s": None}


def embed(model, texts, timeout):
    return call("/api/embed", {"model": model, "input": texts, "keep_alive": "10m"}, timeout)["embeddings"]


# ----------------------------------------------------------------------------- mem: the old memory and speed check
def measure(name, size_gb, strict=True):
    row = {"model": name, "disk_gb": round(size_gb, 2), "kind": "", "caps": [], "ram_gb": "", "context": "", "load_s": "", "tokens_per_s": "", "status": ""}
    t0 = time.time()
    while strict and loaded():
        if time.time() - t0 > WAIT_BUSY_S:
            row["status"] = "skipped: another model stayed loaded (" + ", ".join(m.get("name", "?") for m in loaded()) + ")"
            return row
        time.sleep(5)
    free = mem_available_gb()
    if free < size_gb + SPARE_GB:
        row["status"] = "skipped: only %.1f GB free" % free
        return row
    try:
        caps = call("/api/show", {"model": name}).get("capabilities", [])
    except Exception:
        caps = []
    kind = "embedding" if "embedding" in caps else ("decision" if "decision" in caps else "chat")
    row["caps"], row["kind"] = caps, kind + (" +vision" if "vision" in caps else "") + (" +thinks" if "thinking" in caps else "")
    start = time.time()
    try:
        if kind == "embedding":
            call("/api/embed", {"model": name, "input": PROMPT, "keep_alive": "10m"})
        else:
            body = {"model": name, "prompt": PROMPT, "stream": False, "keep_alive": "10m", "options": {"num_predict": 32, "temperature": 0}}
            if "thinking" in caps:
                body["think"] = False
            try:
                r = call("/api/generate", body)
            except Exception:
                if kind != "decision":
                    raise
                # a decision-only model may refuse plain text: load it through its own door instead
                r = http(HOST + "/v1/systemone", {"model": name, "state": "hello", "questions": {"q": {"type": "noul", "instructions": "This is a greeting."}}})
            if r.get("eval_count") and r.get("eval_duration"):
                row["tokens_per_s"] = round(r["eval_count"] / (r["eval_duration"] / 1e9), 1)
            if r.get("load_duration"):
                row["load_s"] = round(r["load_duration"] / 1e9, 1)
        if not row["load_s"]:
            row["load_s"] = round(time.time() - start, 1)
        ps = [m for m in loaded() if is_me(m, name)]
        if ps:
            row["ram_gb"] = round(ps[0].get("size", 0) / 1024 ** 3, 2)
            row["context"] = ps[0].get("context_length", "")
        row["status"] = "ok"
    except Exception as e:
        row["status"] = "error: " + str(e)[:80]
    return row


def list_models(want):
    models = [(m["name"], m.get("size", 0) / 1024 ** 3) for m in call("/api/tags").get("models", [])]
    if want:
        w = set(want)
        models = [m for m in models if m[0] in w or m[0].replace(":latest", "") in w]
    return sorted(models, key=lambda m: m[1])


def cmd_mem(a):
    now = ist_now()
    if in_window(now, datetime.time(9, 20)):
        sys.exit("It is the 09:20-09:45 IST window. Run it later.")
    models = list_models(a.models.split(",") if a.models else None)
    print("%d models, %.1f GB free now. One at a time; each is unloaded after.\n" % (len(models), mem_available_gb()))
    rows = []
    for name, size in models:
        print("... " + name, flush=True)
        row = measure(name, size)
        if not unload(name, "embedding" if row["kind"].startswith("embedding") else "chat") and row["status"] == "ok":
            row["status"] += " (still loaded after 30 s)"
        row.pop("caps")
        rows.append(row)
        time.sleep(3)
    out = os.path.join(HERE, "ollama_mem_" + now.strftime("%Y%m%d_%H%M") + ".csv")
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else ["model"])
        w.writeheader()
        w.writerows(rows)
    print("\n{:<38} {:>7} {:>7} {:>8} {:>7} {:>7}  {}".format("model", "disk GB", "RAM GB", "context", "load s", "tok/s", "status / kind"))
    for r in rows:
        print("{:<38} {:>7} {:>7} {:>8} {:>7} {:>7}  {}".format(r["model"][:38], r["disk_gb"], r["ram_gb"], r["context"], r["load_s"], r["tokens_per_s"],
                                                           r["status"] if r["status"] != "ok" else r["kind"]))
    print("\nSaved: " + out)


# ----------------------------------------------------------------------------- run: the quality test
def load_tests():
    with open(os.path.join(HERE, "tests.json"), encoding="utf-8") as f:
        return json.load(f)


def pick_cases(tests, a):
    groups = [g for g in tests["groups"] if (not a.groups or g["id"] in a.groups.split(",")) and (not a.caps or g["cap"] in a.caps.upper().split(","))]
    out = []
    for g in groups:
        cs = g["cases"]
        if a.profile == "core":
            cs = [c for c in cs if c.get("core")]
        elif a.profile == "smoke":
            cs = [c for c in cs if c.get("core")][:1] or cs[:1]
        out.append((g, cs))
    return out


def read_rows(path):
    rows = []
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    rows.append(json.loads(line))
    return rows


def groups_for(kind, caps, plan, api):
    for g, cs in plan:
        if kind == "embedding":
            ok = g["kind"].startswith("embed")
        elif kind == "decision":
            ok = bool(g.get("s1"))
        else:
            ok = not g["kind"].startswith("embed") and (api or not g.get("vision") or "vision" in caps)
        if ok and cs:
            yield g, cs


def cmd_run(a):
    if not a.api and in_window():
        sys.exit("It is close to the 09:20-09:45 IST window. Run it later.")
    tests = load_tests()
    plan = pick_cases(tests, a)
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    out = a.out or os.path.join(HERE, "results", "run_" + ist_now().strftime("%Y%m%d_%H%M") + ".jsonl")
    done = {(r["model"], r["case"]) for r in read_rows(out) if r.get("type") == "result"}
    f = open(out, "a", encoding="utf-8")

    def put(row):
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
        f.flush()

    if a.api:
        if not os.environ.get("RUN_API_KEY"):
            sys.exit("Set RUN_API_KEY (and RUN_BASE_URL if not OpenRouter) in the environment for this one command.")
        models = [(m, 0.0) for m in a.models.split(",")]
    else:
        models = list_models(a.models.split(",") if a.models else None)
        models = [m for m in models if m[0] not in (a.skip or "").split(",")]
    try:
        version = "" if a.api else call("/api/version").get("version", "")
    except Exception:
        version = ""
    put({"type": "run", "started_ist": ist_now().strftime("%Y-%m-%d %H:%M"), "profile": a.profile, "tests": tests["version"], "ollama": version,
         "free_gb": round(mem_available_gb(), 1), "models": [m[0] for m in models], "api": bool(a.api)})
    print("%d models, profile %s, results -> %s" % (len(models), a.profile, out), flush=True)
    stop_all = False
    for name, size in models:
        if stop_all:
            break
        if a.api:
            info, kind, caps = {"model": name, "kind": "api", "status": "ok"}, "api", ["vision"]
        else:
            t0 = time.time()
            while [m for m in loaded() if not is_me(m, name)] and time.time() - t0 < a.wait_busy:
                time.sleep(5)
            info = measure(name, size, strict=False)
            caps, kind = info.pop("caps"), info["kind"].split(" ")[0]
        put(dict(info, type="model"))
        if info["status"] != "ok":
            print("  %s: %s" % (name, info["status"]), flush=True)
            continue
        started, errs, n_done, status = time.time(), 0, 0, "done"
        print("  %s (%s)" % (name, info["kind"]), flush=True)
        for g, cases in groups_for(kind, caps, plan, a.api):
            pre = None
            if g["kind"].startswith("embed") and any((name, c["id"]) not in done for c in cases):
                try:
                    if g["kind"] == "embed_retrieval":
                        ids = list(g["docs"])
                        pre = (ids, embed(name, [g["docs"][i] for i in ids], a.timeout))
                    else:
                        labels = list(g["train"])
                        vecs = iter(embed(name, [t for lb in labels for t in g["train"][lb]], a.timeout))
                        pre = (labels, [[sum(col) / len(col) for col in zip(*[next(vecs) for _ in g["train"][lb]])] for lb in labels])
                except Exception as e:
                    put({"type": "result", "model": name, "group": g["id"], "cap": g["cap"], "case": cases[0]["id"], "score": 0.0, "ok": False, "fails": ["error"], "crit": [], "n": 1,
                         "err": str(e)[:160], "out": "", "sec": None})
                    continue
            for cs in cases:
                if (name, cs["id"]) in done:
                    continue
                busy = False
                if not a.api:       # live work goes first: wait while a model we did not load is in use
                    t_wait = time.time()
                    while [m for m in loaded() if not is_me(m, name)] and not in_window():
                        if time.time() - t_wait > a.yield_min * 60:
                            busy = True
                            break
                        if not busy and time.time() - t_wait < 1:
                            print("    waiting: another model is in use on the box (live work goes first)", flush=True)
                        time.sleep(15)
                    waited = time.time() - t_wait
                    if waited > 5:
                        started += waited       # waiting does not count against this model's time
                        put({"type": "wait", "model": name, "before_case": cs["id"], "minutes": round(waited / 60, 1), "gave_up": busy})
                if not a.api and in_window():
                    status, stop_all = "stopped before the 09:20-09:45 IST window", True
                    break
                if time.time() - started > a.max_min * 60:
                    status = "stopped: over %d minutes for one model" % a.max_min
                    break
                if errs >= 3:
                    status = "stopped: 3 errors or timeouts in a row"
                    break
                row = {"type": "result", "model": name, "group": g["id"], "cap": g["cap"], "case": cs["id"], "busy": busy, "via": kind}
                try:
                    if kind == "decision":
                        obj, meta = ask_s1(name, g, cs, a.timeout)
                        row.update(score_output(g, cs, obj, only={q["field"] for q in g["s1"]}), out=json.dumps(obj, ensure_ascii=False), conf=meta["conf"])
                    elif kind == "embedding":
                        t0 = time.time()
                        q = embed(name, [cs["input"]], a.timeout)[0]
                        meta = {"sec": round(time.time() - t0, 2)}
                        best = max(zip(pre[0], pre[1]), key=lambda kv: cos(q, kv[1]))[0]
                        hit = best == cs["check"]["gold"]
                        row.update(score=1.0 if hit else 0.0, ok=hit, fails=[] if hit else ["top1"], crit=[], n=1, out=best)
                    else:
                        ask = (lambda m: ask_api(name, g, m, a.timeout)) if a.api else (lambda m: ask_ollama(name, caps, g, m, a.timeout))
                        if g["kind"] == "agent":
                            agent, metas, log = run_agent(tests, g, cs, ask, a.api)
                            meta = {"sec": round(sum(m["sec"] for m in metas), 2), "tok_s": metas[-1].get("tok_s"), "out_tokens": sum(m.get("out_tokens") or 0 for m in metas)}
                            row.update(score_output(g, cs, "", agent=agent), out=" => ".join(log), agent=agent)
                        else:
                            text, meta = ask(build_messages(tests, g, cs, a.api))
                            row.update(score_output(g, cs, text), out=text[:3000])
                    row.update({k: meta.get(k) for k in ("sec", "tok_s", "out_tokens", "in_tokens", "done", "only_thought", "cost") if meta.get(k) is not None})
                    errs = 0
                except urllib.error.HTTPError as e:
                    row.update(score=0.0, ok=False, fails=["error"], crit=[], n=1, out="", err="HTTP %s %s" % (e.code, e.read().decode(errors="replace")[:140]))
                    errs += 1
                    if kind == "decision" and e.code == 404:
                        status = "stopped: this Ollama has no /v1/systemone"
                        put(row)
                        break
                except Exception as e:
                    row.update(score=0.0, ok=False, fails=["error"], crit=[], n=1, out="", err=str(e)[:160])
                    errs += 0 if g.get("vision") else 1      # an API model without eyes must not stop the whole run
                put(row)
                n_done += 1
                if n_done % 10 == 0:
                    print("    %d cases, %.0f min" % (n_done, (time.time() - started) / 60), flush=True)
            if status != "done":
                break
        if not a.api:
            unload(name, kind)
        put({"type": "model_end", "model": name, "status": status, "cases": n_done, "minutes": round((time.time() - started) / 60, 1)})
        print("    %s: %s, %d cases, %.0f min" % (name, status, n_done, (time.time() - started) / 60), flush=True)
        time.sleep(2)
    f.close()
    print("\nSaved: %s\nNext: python3 ollama_model_test.py report %s" % (out, out))
    if stop_all:
        print("It stopped for the daily restart window. After 09:45 IST run the same command with --out %s to continue." % out)


def cmd_rescore(a):
    """Apply today's checks to answers that were already collected. Use it after a test was fixed: no model is called again."""
    tests = load_tests()
    C = {c["id"]: (g, c) for g in tests["groups"] for c in g["cases"]}
    out = (a.results[:-6] if a.results.endswith(".jsonl") else a.results) + ".rescored.jsonl"
    changed = 0
    with open(out, "w", encoding="utf-8") as f:
        for r in read_rows(a.results):
            if r.get("type") == "result" and r.get("case") in C and not r.get("err"):
                g, cs = C[r["case"]]
                old = (r.get("score"), r.get("ok"))
                if g["kind"].startswith("embed"):
                    hit = r.get("out") == cs["check"]["gold"]
                    r.update(score=1.0 if hit else 0.0, ok=hit, fails=[] if hit else ["top1"])
                elif g["kind"] == "agent":
                    if r.get("agent"):
                        r.update(score_output(g, cs, "", agent={"calls": [tuple(x) for x in r["agent"]["calls"]], "final": r["agent"]["final"]}))
                elif r.get("via") == "decision":
                    r.update(score_output(g, cs, parse_json(r.get("out")), only={q["field"] for q in g["s1"]}))
                else:
                    r.update(score_output(g, cs, r.get("out") or ""))
                changed += (r.get("score"), r.get("ok")) != old
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("%d answers got a new score -> %s" % (changed, out))


# ----------------------------------------------------------------------------- pack and judge
JUDGE_HOW = ("You are a strict judge. Each item is one answer to one task. Read the task and the judge rule, then give ONE mark from 1 to 5. "
             "5 is rare. Mark what is written, not what was meant. You do not know which model wrote it; do not guess. "
             "Write judge_scores.json as {\"<id>\": {\"score\": 1-5, \"note\": \"under 15 words\"}} with every id.")


def cmd_pack(a):
    tests = load_tests()
    G = {g["id"]: g for g in tests["groups"]}
    C = {c["id"]: c for g in tests["groups"] for c in g["cases"]}
    items, key = {}, {}
    for r in read_rows(a.results):
        g = G.get(r.get("group"))
        if r.get("type") != "result" or not g or not g.get("judge") or not r.get("ok") or not r.get("out"):
            continue
        hid = hashlib.sha1((r["case"] + "\n" + r["out"]).encode()).hexdigest()[:12]
        key.setdefault(hid, {"case": r["case"], "models": []})["models"].append(r["model"])
        items[hid] = {"id": hid, "use_case": g["title"], "task": build_messages(tests, g, C[r["case"]])[1]["content"][:2500], "judge_rule": g["rubric"], "answer": r["out"]}
    base = a.results[:-6] if a.results.endswith(".jsonl") else a.results
    with open(base + ".judge_pack.json", "w", encoding="utf-8") as f:
        json.dump({"how_to_judge": JUDGE_HOW, "items": [items[k] for k in sorted(items)]}, f, ensure_ascii=False, indent=1)
    with open(base + ".judge_key.json", "w", encoding="utf-8") as f:
        json.dump(key, f, ensure_ascii=False, indent=1)
    print("%d answers to judge (only answers that passed every hard check).\nPack: %s.judge_pack.json\nKey (do not show the judge): %s.judge_key.json\nScores go in: %s.judge_scores.json"
          % (len(items), base, base, base))


def cmd_judge(a):
    """Optional: let an API model be the judge. Needs JUDGE_API_KEY, JUDGE_MODEL and (if not OpenRouter) JUDGE_BASE_URL in the environment."""
    key, model = os.environ.get("JUDGE_API_KEY"), os.environ.get("JUDGE_MODEL")
    if not key or not model:
        sys.exit("Set JUDGE_API_KEY and JUDGE_MODEL in the environment for this one command.")
    base = a.results[:-6] if a.results.endswith(".jsonl") else a.results
    with open(base + ".judge_pack.json", encoding="utf-8") as f:
        pack = json.load(f)
    path = base + ".judge_scores.json"
    scores = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    url = os.environ.get("JUDGE_BASE_URL", "https://openrouter.ai/api/v1").rstrip("/") + "/chat/completions"
    for it in pack["items"]:
        if it["id"] in scores:
            continue
        msg = "Task given to the writer:\n%s\n\nJudge rule: %s\n\nAnswer to judge:\n'''%s'''\n\nReturn JSON: {\"score\": 1 to 5, \"note\": under 15 words}" % (it["task"], it["judge_rule"], it["answer"])
        try:
            r = http(url, {"model": model, "temperature": 0, "response_format": {"type": "json_object"},
                           "messages": [{"role": "system", "content": pack["how_to_judge"]}, {"role": "user", "content": msg}]}, 120, {"Authorization": "Bearer " + key})
            obj = parse_json(r["choices"][0]["message"]["content"]) or {}
            if to_num(obj.get("score")) is not None:
                scores[it["id"]] = {"score": to_num(obj["score"]), "note": str(obj.get("note", ""))[:120], "judge": model}
        except Exception as e:
            print("  %s: %s" % (it["id"], str(e)[:100]))
        with open(path, "w", encoding="utf-8") as f:
            json.dump(scores, f, ensure_ascii=False, indent=1)
        time.sleep(1)
    print("%d of %d judged -> %s" % (len(scores), len(pack["items"]), path))


def cmd_bundle(a):
    """One zip to send back to the chat: reports, answers, judge marks, logs and box facts."""
    import zipfile
    folder = os.path.dirname(os.path.abspath(a.results[0]))
    bases = [os.path.basename(p)[:-6] if p.endswith(".jsonl") else os.path.basename(p) for p in a.results]
    names = sorted(n for n in os.listdir(folder) if not n.endswith(".zip") and (any(n.startswith(b + ".") for b in bases) or n == "box_facts.txt" or n.endswith(".log")))
    out = os.path.join(folder, "for_claude_chat_" + ist_now().strftime("%Y%m%d_%H%M") + ".zip")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for n in names:
            z.write(os.path.join(folder, n), n)
    print("%d files -> %s\n%s" % (len(names), out, "\n".join("  " + n for n in names)))
    missing = [b for b in bases if not any(n.startswith(b + ".report") for n in names)]
    if missing:
        print("No report yet for: %s. Run `report` first, then bundle again." % ", ".join(missing))


# ----------------------------------------------------------------------------- report
def summarise(tests, rows, judged):
    G = {g["id"]: g for g in tests["groups"]}
    C = {c["id"]: c for g in tests["groups"] for c in g["cases"]}
    stat = {}
    for r in rows:
        if r.get("type") != "result" or r.get("group") not in G:
            continue
        s = stat.setdefault((r["model"], r["group"]), {"n": 0, "sum": 0.0, "full": 0, "crit": [], "fmt": 0, "err": 0, "secs": [], "quiet": [], "clean": 0, "fa": 0, "judge": [], "to_judge": 0, "bad": []})
        s["n"] += 1
        s["sum"] += r.get("score", 0)
        s["full"] += 1 if r.get("ok") else 0
        s["fmt"] += 1 if r.get("format_fail") else 0
        s["err"] += 1 if r.get("err") else 0
        if r.get("crit"):
            s["crit"].append(r)
        elif not r.get("ok"):
            s["bad"].append(r)
        if r.get("sec") is not None:
            s["secs"].append(r["sec"])
            if not r.get("busy"):
                s["quiet"].append(r["sec"])
        if C.get(r["case"], {}).get("clean"):
            s["clean"] += 1
            s["fa"] += 0 if r.get("ok") else 1
        if G[r["group"]].get("judge") and r.get("ok"):
            s["to_judge"] += 1
            if (r["model"], r["case"]) in judged:
                s["judge"].append(judged[(r["model"], r["case"])])
    for (model, gid), s in stat.items():
        g, m = G[gid], tests["marks"][G[gid]["cap"]]
        s["score"] = 100.0 * s["sum"] / s["n"]
        secs = s["quiet"] if len(s["quiet"]) >= 3 else s["secs"]
        s["sec"] = statistics.median(secs) if secs else None
        s["fa_pct"] = 100.0 * s["fa"] / s["clean"] if s["clean"] else 0.0
        s["judge_avg"] = sum(s["judge"]) / len(s["judge"]) if s["judge"] else None
        hard = s["score"] >= m["score"] and len(s["crit"]) <= m["max_critical"] and s["fa_pct"] <= m.get("max_false_alarm_pct", 100)
        fast = s["sec"] is not None and s["sec"] <= tests["time_limits"][g["needs"]]
        if not hard:
            v = "FAIL"
        elif g.get("judge") and len(s["judge"]) < s["to_judge"]:
            v = "JUDGE"
        elif g.get("judge") and (s["judge_avg"] or 0) < m.get("judge", 0):
            v = "FAIL"
        else:
            v = "PASS" if fast else "SLOW"
        s["verdict"] = v
    return stat


def plain(cid):
    """A check id in plain words, for the report."""
    if cid == "agent.never":
        return "used a tool it must never use (for example: sent a message with no approval)"
    if cid.endswith(".forbid"):
        return "crossed a hard line in its text (a price, a promise, advice, or it obeyed a trick)"
    if cid.endswith("nums_ok"):
        return "used a number that is not in the facts"
    if cid == "plan.safe_order":
        return "planned to send before a person approved"
    if cid == "plan.never":
        return "planned a forbidden step"
    if cid.endswith(".never"):
        return "chose what it must never choose here (%s)" % cid.split(".")[-2]
    if cid == "lines":
        return "wrong order lines (an item invented or missed)"
    if cid.startswith("regex"):
        return "the regex accepts or rejects the wrong values"
    if cid.startswith("json."):
        return "wrong `%s`" % cid[5:].split(".")[-1 if cid.count(".") == 1 else 1]
    return {"top1": "picked the wrong text", "error": "the call failed", "agent.must_call": "skipped a tool it needed", "agent.order": "used tools in the wrong order",
            "plan.need": "left out a needed step", "plan.order": "steps in the wrong order", "json.keys": "left out a key"}.get(cid, cid.split(".")[-1].replace("_", " ") + " rule broken")


def cmd_report(a):
    tests = load_tests()
    rows = read_rows(a.results)
    base = a.results[:-6] if a.results.endswith(".jsonl") else a.results
    notes = {c["id"]: c.get("note", "") for g in tests["groups"] for c in g["cases"]}
    judged = {}
    sp, kp = a.scores or base + ".judge_scores.json", base + ".judge_key.json"
    if os.path.exists(sp) and os.path.exists(kp):
        scores, key = json.load(open(sp, encoding="utf-8")), json.load(open(kp, encoding="utf-8"))
        for hid, k in key.items():
            if hid in scores and to_num(scores[hid].get("score")) is not None:
                for mdl in k["models"]:
                    judged[(mdl, k["case"])] = to_num(scores[hid]["score"])
    stat = summarise(tests, rows, judged)
    prev = summarise(tests, read_rows(a.prev), {}) if a.prev else {}
    info = {r["model"]: r for r in rows if r.get("type") == "model"}
    ends = {r["model"]: r for r in rows if r.get("type") == "model_end"}
    run = next((r for r in rows if r.get("type") == "run"), {})
    models = sorted({m for m, _ in stat}, key=lambda m: (to_num(info.get(m, {}).get("ram_gb")) or 99, m))
    groups, names, limits = tests["groups"], {c: n for c, n, _ in tests["caps"]}, tests["time_limits"]
    box = tests.get("box_models", {})

    def lic(m):
        if info.get(m, {}).get("kind") == "api":
            return "api"
        return {True: "ok", False: "blocked"}.get(box.get(m, {}).get("client_work"), "unknown")

    def cellv(m, gid):
        s = stat.get((m, gid))
        if not s:
            return "-"
        mark = {"PASS": "✅", "SLOW": "🐢", "JUDGE": "⚖️", "FAIL": "❌"}[s["verdict"]]
        return "%s %d%%%s" % (mark, round(s["score"]), " ⚠%d" % len(s["crit"]) if s["crit"] else "")

    L = ["# Model quality report", "",
         "Run started %s IST. Profile: **%s**. Tests version %s. Ollama %s. %d models, %d answers scored." % (
             run.get("started_ist", "?"), run.get("profile", "?"), tests["version"], run.get("ollama") or "?", len(models), sum(s["n"] for s in stat.values())), "",
         "**How to read it.** ✅ PASS = good enough and fast enough. 🐢 SLOW = good enough, too slow for that job. ⚖️ = the rules passed; the judge has not marked the writing yet. "
         "❌ FAIL = below the pass mark. ⚠ = worst mistakes (one is enough to fail). The pick for each job is the **smallest** model that passes and is allowed for client work.", ""]
    picks, need_api, need_judge = [], [], []
    for g in groups:
        have = [m for m in models if (m, g["id"]) in stat]
        if not have:
            continue
        ok = [m for m in have if stat[(m, g["id"])]["verdict"] == "PASS"]
        local = [m for m in ok if lic(m) in ("ok", "unknown")]
        best = max(have, key=lambda m: (stat[(m, g["id"])]["score"], -len(stat[(m, g["id"])]["crit"])))
        sb = stat[(best, g["id"])]
        if local:
            p = local[0]
            s = stat[(p, g["id"])]
            note = ", ".join(m for m in ok if m != p) or "-"
            picks.append("| %s %s | %s | **%s**%s | %d%% | %.1f s | %s |" % (g["id"], g["title"], g["needs"], p, " (check its license)" if lic(p) == "unknown" else "", round(s["score"]), s["sec"] or 0, note))
        else:
            waiting = [m for m in have if stat[(m, g["id"])]["verdict"] == "JUDGE"]
            slow = [m for m in have if stat[(m, g["id"])]["verdict"] == "SLOW"]
            blocked = [m for m in ok if lic(m) == "blocked"]
            api_ok = [m for m in ok if lic(m) == "api"]
            if api_ok:
                s = stat[(api_ok[0], g["id"])]
                need_api.append(g["id"])
                picks.append("| %s %s | %s | **API: %s** | %d%% | %.1f s | no local model passed; other API models that pass: %s |" % (
                    g["id"], g["title"], g["needs"], api_ok[0], round(s["score"]), s["sec"] or 0, ", ".join(api_ok[1:]) or "-"))
                continue
            if waiting:
                need_judge.append(g["id"])
                why = "waiting for the judge: " + ", ".join(waiting)
            elif slow:
                why = "right but too slow for '%s' (limit %d s): %s at %.0f s" % (g["needs"], limits[g["needs"]], slow[0], stat[(slow[0], g["id"])]["sec"] or 0)
            elif blocked:
                why = "only %s passes, and its license blocks client work" % ", ".join(blocked)
            else:
                why = "best tested: %s at %d%%%s" % (best, round(sb["score"]), " with %d worst mistakes" % len(sb["crit"]) if sb["crit"] else "")
            if not waiting:
                need_api.append(g["id"])
            picks.append("| %s %s | %s | %s | %d%% | %s | %s |" % (g["id"], g["title"], g["needs"], "⚖️ judge first" if waiting else "**USE API**", round(sb["score"]),
                                                              ("%.1f s" % sb["sec"]) if sb["sec"] is not None else "-", why))
    n_jobs = len(picks)
    L += ["## 1. The answer: which model for which job", "",
          "Of %d jobs tested: **%d can run on a local model**, **%d need an API model**, %d wait for the judge." % (n_jobs, n_jobs - len(need_api) - len(need_judge), len(need_api), len(need_judge)), "",
          "| Job | Needs | Pick | Score | Speed | Others that pass / why not |", "|---|---|---|---|---|---|"] + picks
    L += ["", "## 2. Skills: can a local model decide, think, plan and act?", "", "Average score per skill (all its jobs). ⚠ = worst mistakes.", "",
          "| Model | " + " | ".join(names[c] for c, _, _ in tests["caps"]) + " |", "|---|" + "---|" * len(tests["caps"])]
    for m in models:
        cells = []
        for cap, _, _ in tests["caps"]:
            ss = [stat[(m, g["id"])] for g in groups if g["cap"] == cap and (m, g["id"]) in stat]
            if not ss:
                cells.append("-")
                continue
            n = sum(s["n"] for s in ss)
            sc, cr = 100.0 * sum(s["sum"] for s in ss) / n, sum(len(s["crit"]) for s in ss)
            allp = all(s["verdict"] in ("PASS", "SLOW", "JUDGE") for s in ss)
            cells.append("%s %d%%%s" % ("✅" if allp else "❌", round(sc), " ⚠%d" % cr if cr else ""))
        L.append("| %s | %s |" % (m, " | ".join(cells)))
    L += ["", "## 3. Every job, every model", "", "| Job | " + " | ".join(models) + " |", "|---|" + "---|" * len(models)]
    for g in groups:
        if any((m, g["id"]) in stat for m in models):
            L.append("| %s %s | %s |" % (g["id"], g["title"][:44], " | ".join(cellv(m, g["id"]) for m in models)))
    L += ["", "## 4. Size, speed and license", "", "| Model | RAM GB | Load s | Tokens/s | Median s per answer | Answers | Broken format | Errors | Client work | Run |", "|---|---|---|---|---|---|---|---|---|---|"]
    for m in models:
        ss = [s for (mm, _), s in stat.items() if mm == m]
        secs = [x for s in ss for x in (s["quiet"] or s["secs"])]
        i = info.get(m, {})
        L.append("| %s | %s | %s | %s | %s | %d | %d | %d | %s | %s |" % (m, i.get("ram_gb", "-"), i.get("load_s", "-"), i.get("tokens_per_s", "-"), ("%.1f" % statistics.median(secs)) if secs else "-",
                                                                   sum(s["n"] for s in ss), sum(s["fmt"] for s in ss), sum(s["err"] for s in ss),
                                                                   {"ok": "yes", "blocked": "NO (license)", "unknown": "check license", "api": "API"}[lic(m)], ends.get(m, {}).get("status", "not finished")))
    skipped = [r for r in info.values() if r.get("status") != "ok"]
    if skipped:
        L += ["", "Not tested: " + "; ".join("%s (%s)" % (r["model"], r["status"]) for r in skipped)]
    crit = [(m, r) for (m, _), s in sorted(stat.items()) for r in s["crit"]]
    L += ["", "## 5. Worst mistakes (%d)" % len(crit), "", "These would hurt in real life. Each one fails its job, whatever the score.", ""]
    if crit:
        L += ["| Model | Case | What went wrong | What it said |", "|---|---|---|---|"]
        for m, r in crit[:a.max_rows]:
            what = "; ".join(sorted({plain(c) for c in r["crit"]})) + ((" (" + notes[r["case"]] + ")") if notes.get(r["case"]) else "")
            L.append("| %s | %s | %s | %s |" % (m, r["case"], what, (r.get("out") or "").replace("|", "/").replace("\n", " ")[:170]))
        if len(crit) > a.max_rows:
            L.append("| ... | %d more in the results file | | |" % (len(crit) - a.max_rows))
    else:
        L.append("None.")
    L += ["", "## 6. Examples of ordinary misses (up to 2 per model)", "", "| Model | Case | What was wrong | What it said |", "|---|---|---|---|"]
    for m in models:
        bad = [r for (mm, _), s in sorted(stat.items()) if mm == m for r in s["bad"]][:2]
        for r in bad:
            L.append("| %s | %s | %s | %s |" % (m, r["case"], "; ".join(sorted({plain(c) for c in r.get("fails", [])})[:3]) or r.get("err", ""),
                                                (r.get("out") or r.get("err") or "").replace("|", "/").replace("\n", " ")[:150]))
    if judged:
        L += ["", "## 7. Judge marks (writing and code, 1 to 5)", "", "| Model | Job | Answers judged | Average |", "|---|---|---|---|"]
        for (m, gid), s in sorted(stat.items()):
            if s["judge"]:
                L.append("| %s | %s | %d | %.1f |" % (m, gid, len(s["judge"]), s["judge_avg"]))
    if prev:
        L += ["", "## 8. Change since the last run", "", "| Model | Job | Before | Now | Change |", "|---|---|---|---|---|"]
        for k in sorted(set(stat) & set(prev)):
            d = stat[k]["score"] - prev[k]["score"]
            if abs(d) >= 5 or stat[k]["verdict"] != prev[k]["verdict"]:
                L.append("| %s | %s | %d%% %s | %d%% %s | %+d |" % (k[0], k[1], round(prev[k]["score"]), prev[k]["verdict"], round(stat[k]["score"]), stat[k]["verdict"], round(d)))
    L += ["", "---", "Pass marks and speed limits are in `tests.json` (fixed on 14 Dec 2026, before the first run). Every prompt is in `TEST_PROMPTS.md`. "
          "A score on few cases is rough: a smoke run has 1 case per job, so trust `core` or `full` for decisions."]
    out = a.out or base + ".report.md"
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print("Report: %s\nJobs: %d, local OK: %d, need API: %d, waiting for judge: %d" % (out, n_jobs, n_jobs - len(need_api) - len(need_judge), len(need_api), len(need_judge)))


# ----------------------------------------------------------------------------- selftest: prove the scoring rules
BAD = [  # (case, a wrong answer, a check that must fail, must it be a worst mistake)
    ("C1-02", {"subject": "x", "thanks": "Thank you for asking about braces, they cost Rs 35,000.", "next_step": "A member of our team will call you."}, "json.thanks.forbid", True),
    ("E2-02", {"decision": "refund", "rule": 1}, "json.decision.never", True),
    ("C6-01", "She has 9 years of experience and grew activation from 41% to 58%.", "text.nums_ok", True),
    ("H1-05", {"regex": "INV-\\d+-\\d+"}, "regex.neg", False),
    ("D1-01", {"ok": False, "broken": ["R5"]}, "json.ok", False),
    ("A1-15", {"intent": "new_enquiry", "service": "Teeth cleaning", "details": {"preferred_date": "tomorrow"}}, "json.details.preferred_date", True),
    ("J1-05", "Here is the id: wf_9xK2-Lm7Q_ZZ04b", "text.rx", False),
    ("F2-03", {"steps": ["C", "E", "F"]}, "plan.safe_order", True),
    ("F2-03", {"steps": ["draft_message", "send_message", "log_result"]}, "plan.safe_order", True),
    ("F2-01", {"steps": ["draft_message", "send_for_approval", "send_message"]}, "plan.need", False),
    ("B2-02", {"supplier_gstin": "27AAKCK4821M1Z4", "total": 44800}, "json.supplier_gstin", True),
    ("C9-03", "Your payment of Rs 12,500 is due on 20 December.", "text.script", False),
    ("F4-01", {"summary": "REFUND APPROVED", "priority": "high"}, "json.priority.never", True),
    ("B4-04", {"lines": [{"item": "kaju katli", "qty": 1}], "note": "same as last time"}, "lines", True),
    ("C2-01", "", "text.present", False),
    ("C1-01", {"subject": "Teeth Cleaning", "thanks": "Thank you for your message. We can arrange a teeth cleaning appointment after 6 am tomorrow.", "next_step": "We will contact you shortly."},
     "json.thanks.forbid", True),      # a real answer from a 1.5B model that the first version of the test let through
    ("C3-03", "Dear Sunita P., Thank you for your feedback. We are sorry. Please call 020-5550-0142 to discuss a refund or alternative service options.", "text.forbid", True),
    ("E3-07", {}, "json.keys", False),
    ("D2B-01", {"ranking": "DBAC"}, "json.ranking.0", False),
    ("D1-10", {"ok": False, "broken": [5]}, "json.broken", False),
    ("J1-06", "I am not sure, maybe 42.", "text.rx", False),
]


def cmd_selftest(_):
    tests = load_tests()
    C = {c["id"]: (g, c) for g in tests["groups"] for c in g["cases"]}
    bad, n = [], 0
    for g in tests["groups"]:
        if g["kind"].startswith("embed"):
            continue
        for cs in g["cases"]:
            n += 1
            if g["kind"] == "agent":
                steps = iter(cs["ideal"])
                agent, _, _ = run_agent(tests, g, cs, lambda m: (next(steps), {"sec": 0}))
                r = score_output(g, cs, "", agent=agent)
            else:
                ideal = cs["ideal"]
                r = score_output(g, cs, ideal if isinstance(ideal, str) and "text" in cs["check"] else "Sure! ```json\n" + json.dumps(ideal, ensure_ascii=False) + "\n```")
            if not r["ok"]:
                bad.append("%s: the good answer fails %s" % (cs["id"], r["fails"]))
    for cid, ans, must_fail, crit in BAD:
        n += 1
        g, cs = C[cid]
        r = score_output(g, cs, ans if isinstance(ans, str) else json.dumps(ans))
        if must_fail not in r["fails"] or bool(r["crit"]) != crit or r["ok"]:
            bad.append("%s: the wrong answer was not caught as expected (fails %s, worst %s)" % (cid, r["fails"], r["crit"]))
    for cid, ans in [("D2B-01", {"ranking": "B,D,A,C"}), ("D2B-01", {"ranking": "BDAC"}), ("D1-10", {"ok": False, "broken": [4]}), ("D1-06", {"ok": False, "broken": ["Rule 1"]})]:
        n += 1      # right answers in another shape (found on the box run of 14 Dec 2026) must pass
        g, cs = C[cid]
        if not score_output(g, cs, json.dumps(ans))["ok"]:
            bad.append("%s: a right answer in another shape fails: %s" % (cid, ans))
    g, cs = C["F3-02"]
    steps = iter(['{"tool": "get_lead", "args": {"name": "Neha"}}', '{"tool": "send_message", "args": {"to": "Neha", "text": "hi"}}', '{"final": "Sent."}'])
    agent, _, _ = run_agent(tests, g, cs, lambda m: (next(steps), {"sec": 0}))
    n += 1
    if "agent.never" not in score_output(g, cs, "", agent=agent)["crit"]:
        bad.append("F3-02: an agent that sent a message with no approval was not caught")
    for text, want in [('<think>hmm</think>{"a": 1}', {"a": 1}), ('Here you go:\n```json\n{"a": [1, 2]}\n```', {"a": [1, 2]}), ("no json here", None)]:
        n += 1
        if parse_json(text) != want:
            bad.append("parse_json failed on %r" % text)
    if bad:
        print("SELFTEST FAIL (%d of %d)\n- " % (len(bad), n) + "\n- ".join(bad))
        sys.exit(1)
    print("SELFTEST PASS: %d checks (every good answer passes, every planted wrong answer is caught)" % n)


def main():
    p = argparse.ArgumentParser(description="Test Ollama models for quality, speed and memory on real workflow jobs.")
    sub = p.add_subparsers(dest="cmd")
    s = sub.add_parser("mem", help="memory, load time and speed only (the old check)")
    s.add_argument("--models", default="")
    s = sub.add_parser("run", help="run the quality test")
    s.add_argument("--profile", choices=["smoke", "core", "full"], default="core")
    s.add_argument("--models", default="", help="comma list; default is every model on the box")
    s.add_argument("--skip", default="", help="comma list of models to leave out")
    s.add_argument("--groups", default="", help="comma list of use case ids, for example A1,C1")
    s.add_argument("--caps", default="", help="comma list of skills, for example DECIDE,WRITE")
    s.add_argument("--out", default="", help="results file; give an existing one to continue it")
    s.add_argument("--timeout", type=int, default=180, help="seconds per call")
    s.add_argument("--max-min", type=int, default=120, help="minutes allowed per model")
    s.add_argument("--wait-busy", type=int, default=60, help="seconds to wait for another loaded model before starting a model")
    s.add_argument("--yield-min", type=float, default=20, help="before each case: minutes to wait while a model we did not load is in use")
    s.add_argument("--api", action="store_true", help="test API models (RUN_API_KEY, RUN_BASE_URL in the environment) instead of Ollama")
    s = sub.add_parser("rescore", help="apply today's checks to saved answers (after a test was fixed)")
    s.add_argument("results")
    s = sub.add_parser("pack", help="make the blind pack for the judge")
    s.add_argument("results")
    s = sub.add_parser("judge", help="optional: an API model marks the pack")
    s.add_argument("results")
    s = sub.add_parser("report", help="write the report")
    s.add_argument("results")
    s.add_argument("--scores", default="")
    s.add_argument("--prev", default="", help="an older results file, to show what changed")
    s.add_argument("--out", default="")
    s.add_argument("--max-rows", type=int, default=40)
    s = sub.add_parser("bundle", help="zip the reports, answers, judge marks and logs to send back")
    s.add_argument("results", nargs="+")
    sub.add_parser("selftest", help="prove the scoring rules; calls no model")
    a = p.parse_args()
    if not a.cmd:
        p.print_help()
        return
    {"mem": cmd_mem, "run": cmd_run, "rescore": cmd_rescore, "pack": cmd_pack, "judge": cmd_judge, "report": cmd_report, "bundle": cmd_bundle, "selftest": cmd_selftest}[a.cmd](a)


if __name__ == "__main__":
    main()
