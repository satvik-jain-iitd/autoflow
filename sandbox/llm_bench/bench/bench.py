#!/usr/bin/env python3
"""Local-model benchmark runner (v2). Python 3.8+, standard library only.

Subcommands (all read BENCH_DIR, default = this file's folder; OLLAMA_URL default http://localhost:11434):

  bench.py validate                      check tests.json + models.txt, print counts, exit 1 on any schema error
  bench.py models   --run-id ID          print model order for this run (rotated by run id), one per line
  bench.py header   --run-id ID          write results/ID.header.json (hardware, versions, model digests)
  bench.py preflight --model M           ensure box is idle and only M (or nothing) is loaded; exit 1 if not
  bench.py run      --run-id ID --model M [--profile quick|full]   run every applicable test, append results/ID.jsonl
  bench.py report   --run-id ID          build report/ID.md + report/ID.json, print 10-line summary
  bench.py all      --run-id ID [--profile quick|full]  header -> (preflight, run) per model -> report  (no n8n needed)
"""
import argparse, datetime, difflib, json, math, os, platform, random, re, statistics, subprocess, sys, time, urllib.request, urllib.error

BENCH_DIR = os.environ.get("BENCH_DIR", os.path.dirname(os.path.abspath(__file__)))
OLLAMA = os.environ.get("OLLAMA_URL", "http://localhost:11434").rstrip("/")
NUM_CTX = int(os.environ.get("BENCH_NUM_CTX", "8192"))
SEED = 42
QUALIFY = {"accuracy": 85.0, "consistency": 90.0, "format": 95.0, "median_latency_s": 8.0}
CATEGORIES = ["classification", "extraction", "summarisation", "data_transform", "mini_task", "multi_step_reasoning",
              "decision", "instruction_following", "tool_call_shaping", "long_context", "html_parsing", "embedding_similarity"]
DOMAINS = ["career", "linkedin", "influencer", "trading", "automation", "product", "coding", "generic"]
SCORING = ["exact", "enum", "json_fields", "keywords", "regex", "cosine", "rubric"]
JSON_FORCED_CATEGORIES = {"extraction", "data_transform", "tool_call_shaping", "html_parsing", "decision", "multi_step_reasoning"}

# --------------------------------------------------------------------------- io helpers

def p(*parts):
    return os.path.join(BENCH_DIR, *parts)

def load_tests():
    with open(p("tests.json")) as f:
        data = json.load(f)
    return data["tests"] if isinstance(data, dict) else data

def load_models():
    """models.txt: one model per line, optional second word = kind (generative|embed|vision). '#' comments allowed."""
    out = []
    with open(p("models.txt")) as f:
        for line in f:
            line = line.split("#", 1)[0].strip()
            if not line:
                continue
            parts = line.split()
            out.append({"name": parts[0], "kind": parts[1] if len(parts) > 1 else "generative"})
    return out

def http(method, path, body=None, timeout=60):
    req = urllib.request.Request(OLLAMA + path, method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())

def now_iso():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def read_first(path):
    try:
        with open(path) as f:
            return f.read().strip()
    except Exception:
        return None

def cpu_mhz():
    try:
        with open("/proc/cpuinfo") as f:
            vals = [float(l.split(":")[1]) for l in f if l.startswith("cpu MHz")]
        return round(sum(vals) / len(vals)) if vals else None
    except Exception:
        return None

def cpu_temp_c():
    try:
        import glob
        temps = []
        for z in glob.glob("/sys/class/thermal/thermal_zone*/temp"):
            v = read_first(z)
            if v and v.isdigit():
                temps.append(int(v) / 1000.0)
        return round(max(temps), 1) if temps else None
    except Exception:
        return None

def loadavg_1m():
    try:
        return float(read_first("/proc/loadavg").split()[0])
    except Exception:
        return None

def mem_available_gb():
    try:
        with open("/proc/meminfo") as f:
            for l in f:
                if l.startswith("MemAvailable"):
                    return round(int(l.split()[1]) / 1024 / 1024, 2)
    except Exception:
        return None

def swap_used_gb():
    try:
        tot = free = 0
        with open("/proc/meminfo") as f:
            for l in f:
                if l.startswith("SwapTotal"): tot = int(l.split()[1])
                if l.startswith("SwapFree"): free = int(l.split()[1])
        return round((tot - free) / 1024 / 1024, 2)
    except Exception:
        return None

# --------------------------------------------------------------------------- validate

def validate(tests, models, verbose=True):
    errors = []
    ids = set()
    for t in tests:
        tid = t.get("id", "<no id>")
        if tid in ids: errors.append(f"{tid}: duplicate id")
        ids.add(tid)
        for k in ("id", "category", "domain", "scoring", "expected"):
            if k not in t: errors.append(f"{tid}: missing field {k}")
        if t.get("category") not in CATEGORIES: errors.append(f"{tid}: unknown category {t.get('category')}")
        if t.get("domain") not in DOMAINS: errors.append(f"{tid}: unknown domain {t.get('domain')}")
        if t.get("scoring") not in SCORING: errors.append(f"{tid}: unknown scoring {t.get('scoring')}")
        if t.get("scoring") == "cosine":
            inp = t.get("input")
            if not isinstance(inp, dict) or not all(k in inp for k in ("anchor", "positive", "negative")):
                errors.append(f"{tid}: cosine test needs input {{anchor, positive, negative}}")
        elif "prompt" not in t:
            errors.append(f"{tid}: missing prompt")
        if t.get("scoring") == "enum" and not (t.get("scoring_args") or {}).get("allowed"):
            errors.append(f"{tid}: enum scoring needs scoring_args.allowed")
        if t.get("scoring") == "regex" and not (t.get("scoring_args") or {}).get("pattern"):
            errors.append(f"{tid}: regex scoring needs scoring_args.pattern")
        if t.get("scoring") == "keywords" and not (t.get("scoring_args") or {}).get("must_have"):
            errors.append(f"{tid}: keywords scoring needs scoring_args.must_have")
        pv = t.get("prompt_variants")
        if pv is not None and (not isinstance(pv, list) or len(pv) < 2):
            errors.append(f"{tid}: prompt_variants must be a list of >= 2 prompts")
        if "{{input}}" in (t.get("prompt") or "") and "input" not in t:
            errors.append(f"{tid}: prompt uses {{{{input}}}} but no input field")
    if not models: errors.append("models.txt: no models")
    if verbose:
        from collections import Counter
        print(f"tests: {len(tests)}  models: {len(models)}")
        print("by category:", dict(sorted(Counter(t.get('category') for t in tests).items())))
        print("by domain:  ", dict(sorted(Counter(t.get('domain') for t in tests).items())))
        print("consistency tests:", sum(1 for t in tests if t.get("prompt_variants")))
        for e in errors: print("ERROR", e)
        print("OK" if not errors else f"{len(errors)} error(s)")
    return errors

# --------------------------------------------------------------------------- normalisation + scoring

def norm(s):
    if s is None: return ""
    s = str(s).strip().strip('"\'`').strip()
    s = re.sub(r"\s+", " ", s).lower()
    s = s.rstrip(".!")
    return s

def strip_fences(s):
    s = s.strip()
    m = re.match(r"^```[a-zA-Z0-9_-]*\s*\n?(.*?)\n?```\s*$", s, re.S)
    return m.group(1).strip() if m else s

def parse_json(s, strict=False):
    s0 = s.strip()
    try:
        return json.loads(s0), True
    except Exception:
        pass
    if strict:
        return None, False
    s1 = strip_fences(s0)
    try:
        return json.loads(s1), True
    except Exception:
        pass
    a, b = s1.find("{"), s1.rfind("}")
    if a != -1 and b > a:
        try:
            return json.loads(s1[a:b + 1]), True
        except Exception:
            pass
    a, b = s1.find("["), s1.rfind("]")
    if a != -1 and b > a:
        try:
            return json.loads(s1[a:b + 1]), True
        except Exception:
            pass
    return None, False

def to_number(v):
    if isinstance(v, bool): return None
    if isinstance(v, (int, float)): return float(v)
    if isinstance(v, str):
        s = v.strip().replace(",", "").replace("%", "").replace("₹", "").replace("rs", "").replace("inr", "").strip()
        try: return float(s)
        except Exception: return None
    return None

NULLISH = {"", "null", "none", "n/a", "na", "unknown", "not specified", "not mentioned", "not provided", "not available", "nil"}

def values_match(exp, got, args):
    """1.0 / 0.0 (or partial for lists) comparison of one expected value with the model's value."""
    if exp is None:
        return 1.0 if got is None or norm(got) in NULLISH or ("not" in norm(got) and len(norm(got)) < 40) else 0.0
    if isinstance(exp, bool):
        if isinstance(got, bool): return 1.0 if got == exp else 0.0
        return 1.0 if norm(got) in ({"true", "yes"} if exp else {"false", "no"}) else 0.0
    if isinstance(exp, (int, float)):
        g = to_number(got)
        if g is None: return 0.0
        tol = max(0.011, abs(exp) * 0.01)
        return 1.0 if abs(g - exp) <= tol else 0.0
    if isinstance(exp, list):
        if not isinstance(got, list):
            if isinstance(got, str) and exp and all(isinstance(e, str) for e in exp):
                got = [x.strip() for x in re.split(r"[,;|\n]", got) if x.strip()]
            else:
                return 0.0
        if not exp: return 1.0 if not got else 0.0
        if args.get("list_order_free"):
            remaining = list(got)
            hits = 0
            for e in exp:
                for i, g in enumerate(remaining):
                    if values_match(e, g, args) >= 1.0:
                        hits += 1; remaining.pop(i); break
            return hits / len(exp) if len(got) <= len(exp) + 1 else hits / max(len(exp), len(got))
        hits = sum(values_match(e, g, args) for e, g in zip(exp, got))
        return hits / max(len(exp), len(got))
    if isinstance(exp, dict):
        if not isinstance(got, dict): return 0.0
        if not exp: return 1.0
        return sum(values_match(v, got.get(k), args) for k, v in exp.items()) / len(exp)
    # string
    ne, ng = norm(exp), norm(got)
    if ne == ng: return 1.0
    fz = args.get("fuzzy")
    if fz and difflib.SequenceMatcher(None, ne, ng).ratio() >= fz: return 1.0
    if isinstance(got, (int, float)) and to_number(exp) is not None and to_number(exp) == float(got): return 1.0
    return 0.0

def get_path(d, path):
    cur = d
    for part in path.split("."):
        if not isinstance(cur, dict) or part not in cur: return None, False
        cur = cur[part]
    return cur, True

def score_json_fields(expected, raw, args, strict=False):
    obj, ok = parse_json(raw, strict=strict or args.get("strict_json", False))
    if not ok or not isinstance(obj, dict):
        return 0.0, "FORMAT_FAIL", {}
    detail = {}
    def one(exp):
        parts = []
        for k, v in exp.items():
            got = obj.get(k)
            if isinstance(v, dict) and isinstance(got, dict):
                for kk, vv in v.items():
                    fk = args.get("fuzzy_keys") or []
                    a2 = dict(args);
                    if f"{k}.{kk}" in fk: a2["fuzzy"] = 0.6
                    s = values_match(vv, got.get(kk), a2); parts.append(s); detail[f"{k}.{kk}"] = s
            else:
                s = values_match(v, got, args); parts.append(s); detail[k] = s
        for path in args.get("extra_required_keys") or []:
            val, present = get_path(obj, path)
            s = 1.0 if present and val not in (None, "", [], {}) else 0.0
            parts.append(s); detail[path] = s
        if args.get("require_confidence"):
            c = to_number(obj.get("confidence"))
            s = 1.0 if c is not None and 0.0 <= c <= 1.0 else 0.0
            parts.append(s); detail["confidence"] = s
        return sum(parts) / len(parts) if parts else 1.0
    best = one(expected)
    for alt in args.get("alt_expected") or []:
        best = max(best, one(alt) * float(args.get("alt_score", 1.0)))
    return round(best, 4), "OK", detail

def score_keywords(raw, args):
    text = raw.lower()
    syn = {k.lower(): [a.lower() for a in v] for k, v in (args.get("synonyms") or {}).items()}
    must = args.get("must_have") or []
    bad = args.get("must_not_have") or []
    hits = 0
    missing = []
    for k in must:
        alts = [k.lower()] + syn.get(k.lower(), [])
        if any(a in text for a in alts): hits += 1
        else: missing.append(k)
    bad_hits = [b for b in bad if b.lower() in text]
    ratio = hits / len(must) if must else 1.0
    score = max(0.0, ratio - 0.25 * len(bad_hits))
    return round(score, 4), {"missing": missing, "hallucinated": bad_hits, "min_hit": args.get("min_hit")}

def check_format(fmt, raw, args, allowed=None):
    """Returns (ok, reason)."""
    if not fmt: return True, ""
    if fmt == "json":
        _, ok = parse_json(raw, strict=args.get("strict_json", False))
        return ok, "" if ok else "not valid JSON"
    if fmt == "single_line":
        ok = "\n" not in strip_fences(raw).strip()
        return ok, "" if ok else "multi-line"
    if fmt == "enum":
        ok = norm(raw) in {norm(a) for a in (allowed or [])}
        return ok, "" if ok else "not one of allowed labels"
    return True, ""

def score_test(t, raw):
    """Returns (score 0..1, status, detail)."""
    args = t.get("scoring_args") or {}
    method = t["scoring"]
    exp = t.get("expected")
    strict = t.get("category") == "instruction_following" or args.get("strict_json", False)
    ok, why = check_format(t.get("format"), raw, {"strict_json": strict}, allowed=args.get("allowed"))
    if not ok:
        return 0.0, "FORMAT_FAIL", {"why": why}
    if method == "exact":
        if args.get("multiline_strip"):
            a = "\n".join(l.strip() for l in strip_fences(raw).strip().splitlines() if l.strip())
            b = "\n".join(l.strip() for l in str(exp).strip().splitlines() if l.strip())
            s = 1.0 if a.lower() == b.lower() else 0.0
        else:
            s = values_match(exp, strip_fences(raw) if not strict else raw, args)
        return s, "OK", {}
    if method == "enum":
        got = norm(raw)
        allowed = {norm(a): a for a in args.get("allowed", [])}
        if got not in allowed: return 0.0, "FORMAT_FAIL", {"why": "label not allowed"}
        s = 1.0 if got == norm(exp) else 0.0
        if s == 0 and args.get("adjacent") and allowed[got] in args["adjacent"]: s = 0.5
        return s, "OK", {"got": allowed[got]}
    if method == "json_fields":
        return score_json_fields(exp, raw, args, strict=strict)
    if method == "keywords":
        s, d = score_keywords(raw, args)
        return s, "OK", d
    if method == "regex":
        text = raw.strip()
        if args.get("multiline_strip"):
            text = "\n".join(l.rstrip() for l in text.splitlines()).strip()
        flags = re.M if args.get("multiline") else 0
        s = 1.0 if re.fullmatch(args["pattern"], text, flags) else 0.0
        return s, "OK", {}
    if method == "rubric":
        return 0.0, "NO_JUDGE", {"why": "rubric scoring disabled (offline mode)"}
    return 0.0, "ERR", {"why": f"unknown scoring {method}"}

def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)); nb = math.sqrt(sum(x * x for x in b))
    return dot / (na * nb) if na and nb else 0.0

# --------------------------------------------------------------------------- ollama calls

def ollama_chat(model, system, prompt, num_predict, force_json, keep_alive, timeout):
    msgs = []
    if system: msgs.append({"role": "system", "content": system})
    msgs.append({"role": "user", "content": prompt})
    body = {"model": model, "messages": msgs, "stream": False, "keep_alive": keep_alive,
            "options": {"temperature": 0, "seed": SEED, "num_ctx": NUM_CTX, "num_predict": num_predict or 256}}
    if force_json: body["format"] = "json"
    return http("POST", "/api/chat", body, timeout=timeout)

def ollama_embed(model, inputs, keep_alive, timeout):
    return http("POST", "/api/embed", {"model": model, "input": inputs, "keep_alive": keep_alive}, timeout=timeout)

def model_info():
    """name -> {size_bytes, digest} from /api/tags."""
    out = {}
    try:
        for m in http("GET", "/api/tags").get("models", []):
            out[m["name"]] = {"size_bytes": m.get("size"), "digest": m.get("digest")}
            if ":" not in m["name"]:
                out[m["name"] + ":latest"] = out[m["name"]]
            elif m["name"].endswith(":latest"):
                out[m["name"][:-7]] = out[m["name"]]
    except Exception as e:
        print("WARN /api/tags failed:", e, file=sys.stderr)
    return out

# --------------------------------------------------------------------------- preflight / header

def preflight(model, wait=60, tries=5, max_load=1.0, headroom_gb=2.0):
    info = model_info()
    size_gb = (info.get(model, {}).get("size_bytes") or 0) / 1e9
    for attempt in range(1, tries + 1):
        problems = []
        try:
            loaded = [m["name"] for m in http("GET", "/api/ps").get("models", [])]
        except Exception as e:
            print(json.dumps({"ok": False, "fatal": f"ollama unreachable at {OLLAMA}: {e}"})); return 1
        others = [m for m in loaded if m.split(":")[0] != model.split(":")[0]]
        if others: problems.append(f"other model(s) resident: {others}")
        la = loadavg_1m(); mem = mem_available_gb()
        if la is not None and la > max_load: problems.append(f"load average {la} > {max_load}")
        if mem is not None and size_gb and mem < size_gb + headroom_gb and not loaded:
            problems.append(f"free RAM {mem} GB < model {size_gb:.1f} GB + {headroom_gb} GB")
        status = {"ok": not problems, "attempt": attempt, "model": model, "loaded": loaded, "load_1m": la,
                  "mem_available_gb": mem, "model_size_gb": round(size_gb, 2), "problems": problems, "ts": now_iso()}
        print(json.dumps(status))
        if not problems: return 0
        if others and attempt == 1:
            # ask ollama to unload the stray models instead of just waiting
            for o in others:
                try: http("POST", "/api/generate", {"model": o, "keep_alive": 0}, timeout=30)
                except Exception: pass
        if attempt < tries: time.sleep(wait)
    return 1

def write_header(run_id, models):
    info = model_info()
    try: ver = http("GET", "/api/version").get("version")
    except Exception: ver = None
    n8n_ver = os.environ.get("N8N_VERSION")
    if not n8n_ver:
        try: n8n_ver = subprocess.run(["n8n", "--version"], capture_output=True, text=True, timeout=20).stdout.strip() or None
        except Exception: n8n_ver = None
    cpu_model = None
    try:
        with open("/proc/cpuinfo") as f:
            for l in f:
                if l.startswith("model name"): cpu_model = l.split(":", 1)[1].strip(); break
    except Exception: pass
    hdr = {"run_id": run_id, "started": now_iso(), "host": platform.node(), "os": platform.platform(),
           "cpu_model": cpu_model, "cores": os.cpu_count(), "mem_available_gb_at_start": mem_available_gb(),
           "swap_used_gb_at_start": swap_used_gb(), "ollama_version": ver, "ollama_url": OLLAMA, "n8n_version": n8n_ver,
           "num_ctx": NUM_CTX, "seed": SEED, "temperature": 0,
           "ollama_env": {k: v for k, v in os.environ.items() if k.startswith("OLLAMA_")},
           "models": {m["name"]: {"kind": m["kind"], **info.get(m["name"], {})} for m in models}}
    os.makedirs(p("results"), exist_ok=True)
    with open(p("results", f"{run_id}.header.json"), "w") as f: json.dump(hdr, f, indent=2)
    print(json.dumps({"ok": True, "header": f"results/{run_id}.header.json", "models": len(models)}))
    return 0

def model_order(run_id, models):
    rot = random.Random(run_id)
    names = [m["name"] for m in models]
    rot.shuffle(names)
    return names

# --------------------------------------------------------------------------- run

def applicable(t, model):
    kind = model["kind"]
    if t["category"] == "embedding_similarity" or t.get("scoring") == "cosine":
        return kind == "embed"
    if kind == "embed":
        return False
    if t.get("model_filter"):
        return model["name"] in t["model_filter"] or model["name"].split(":")[0] in [x.split(":")[0] for x in t["model_filter"]]
    return True

def fill(prompt, t):
    inp = t.get("input")
    if isinstance(inp, (dict, list)): inp = json.dumps(inp, ensure_ascii=False)
    return prompt.replace("{{input}}", inp if inp is not None else "")

def run_model(run_id, model, tests, profile="full"):
    os.makedirs(p("results"), exist_ok=True)
    out_path = p("results", f"{run_id}.jsonl")
    keep_alive = "2h" if "2.6b" in model["name"] else "30m"
    todo = [t for t in tests if applicable(t, model)]
    if profile == "quick":
        by_cat = {}
        for t in todo: by_cat.setdefault(t["category"], []).append(t)
        todo = [t for cat in by_cat for t in by_cat[cat][:3]]
    calls = []
    for t in todo:
        variants = t.get("prompt_variants") if (profile == "full" and t.get("prompt_variants")) else [t.get("prompt", "")]
        for vi, pv in enumerate(variants): calls.append((t, vi, pv))
    random.Random(f"{run_id}:{model['name']}").shuffle(calls)
    print(f"[{model['name']}] {len(calls)} calls ({len(todo)} tests, profile={profile})", flush=True)

    # warm-up (timed, discarded)
    t0 = time.time()
    try:
        if model["kind"] == "embed": ollama_embed(model["name"], ["warm up"], keep_alive, 300)
        else: ollama_chat(model["name"], None, "Reply with the single word OK.", 8, False, keep_alive, 300)
        print(f"[{model['name']}] warm-up {time.time() - t0:.1f}s", flush=True)
    except Exception as e:
        print(f"[{model['name']}] warm-up failed: {e}", flush=True)

    done = 0
    with open(out_path, "a") as out:
        for t, vi, pv in calls:
            row = {"run_id": run_id, "model": model["name"], "model_kind": model["kind"], "test_id": t["id"],
                   "category": t["category"], "domain": t["domain"], "variant": vi, "weight": t.get("weight", 1.0),
                   "is_consistency": bool(t.get("prompt_variants")), "ts": now_iso(), "cpu_mhz": cpu_mhz(), "temp_c": cpu_temp_c(),
                   "load_1m": loadavg_1m()}
            timeout = int(t.get("timeout_s", 90))
            started = time.time()
            try:
                if t["scoring"] == "cosine":
                    inp = t["input"]
                    r = ollama_embed(model["name"], [inp["anchor"], inp["positive"], inp["negative"]], keep_alive, timeout)
                    embs = r["embeddings"]
                    sp, sn = cosine(embs[0], embs[1]), cosine(embs[0], embs[2])
                    margin = float(t["expected"].get("margin", 0.1))
                    diff = sp - sn
                    score = 1.0 if diff >= margin else max(0.0, round(diff / margin, 4)) if diff > 0 else 0.0
                    row.update({"status": "OK", "score": score, "latency_s": round(time.time() - started, 3),
                                "detail": {"sim_pos": round(sp, 4), "sim_neg": round(sn, 4), "margin": margin},
                                "raw_output": "", "expected": t["expected"]})
                else:
                    prompt = fill(pv, t)
                    est_tokens = (len(prompt) + len(t.get("system") or "")) / 3.2
                    if est_tokens > NUM_CTX * 0.95:
                        row.update({"status": "CTX_LIMIT", "score": None, "latency_s": 0, "raw_output": "", "expected": t["expected"],
                                    "detail": {"est_tokens": int(est_tokens)}})
                        out.write(json.dumps(row, ensure_ascii=False) + "\n"); out.flush(); continue
                    force_json = t.get("format") == "json" and t["category"] in JSON_FORCED_CATEGORIES
                    r = ollama_chat(model["name"], t.get("system"), prompt, t.get("num_predict", 256), force_json, keep_alive, timeout)
                    latency = time.time() - started
                    raw = (r.get("message") or {}).get("content", "") or ""
                    score, status, detail = score_test(t, raw)
                    ev, ed = r.get("eval_count") or 0, r.get("eval_duration") or 0
                    row.update({"status": status, "score": score, "latency_s": round(latency, 3),
                                "eval_count": ev, "eval_duration_ns": ed, "prompt_eval_count": r.get("prompt_eval_count"),
                                "load_duration_ns": r.get("load_duration"), "total_duration_ns": r.get("total_duration"),
                                "tok_s": round(ev / (ed / 1e9), 2) if ev and ed else None, "force_json": force_json,
                                "raw_output": raw[:2000], "expected": t["expected"], "detail": detail,
                                "done_reason": r.get("done_reason")})
                    if r.get("prompt_eval_count") and est_tokens > 0 and r["prompt_eval_count"] < est_tokens * 0.5 and est_tokens > 1500:
                        row["ctx_warning"] = f"prompt_eval_count {r['prompt_eval_count']} far below estimate {int(est_tokens)}; possible truncation"
            except urllib.error.HTTPError as e:
                body = ""
                try: body = e.read().decode()[:300]
                except Exception: pass
                st = "CTX_LIMIT" if "context" in body.lower() else "ERR"
                row.update({"status": st, "score": 0.0 if st == "ERR" else None, "latency_s": round(time.time() - started, 3),
                            "raw_output": "", "expected": t["expected"], "detail": {"http": e.code, "body": body}})
            except Exception as e:
                is_timeout = "timed out" in str(e).lower() or isinstance(e, TimeoutError)
                row.update({"status": "TIMEOUT" if is_timeout else "ERR", "score": 0.0,
                            "latency_s": round(time.time() - started, 3), "raw_output": "", "expected": t["expected"],
                            "detail": {"error": str(e)[:300]}})
            out.write(json.dumps(row, ensure_ascii=False) + "\n"); out.flush()
            done += 1
            if done % 10 == 0 or done == len(calls):
                print(f"[{model['name']}] {done}/{len(calls)}  last={t['id']} {row['status']} score={row.get('score')} {row['latency_s']}s", flush=True)
    return 0

# --------------------------------------------------------------------------- report

def pct(x): return None if x is None else round(100.0 * x, 1)

def wmean(rows):
    num = sum((r["score"] or 0.0) * r.get("weight", 1.0) for r in rows)
    den = sum(r.get("weight", 1.0) for r in rows)
    return num / den if den else None

def median(xs):
    xs = [x for x in xs if x is not None]
    return round(statistics.median(xs), 2) if xs else None

def p90(xs):
    xs = sorted(x for x in xs if x is not None)
    return round(xs[min(len(xs) - 1, int(math.ceil(0.9 * len(xs))) - 1)], 2) if xs else None

def load_rows(run_id):
    rows = []
    with open(p("results", f"{run_id}.jsonl")) as f:
        for line in f:
            line = line.strip()
            if line: rows.append(json.loads(line))
    return rows

def scored(rows):
    """rows that count toward accuracy: OK, FORMAT_FAIL, TIMEOUT. ERR/CTX_LIMIT/NO_JUDGE excluded."""
    return [r for r in rows if r["status"] in ("OK", "FORMAT_FAIL", "TIMEOUT")]

def consistency_pct(rows):
    groups = {}
    for r in rows:
        if r.get("is_consistency"): groups.setdefault(r["test_id"], []).append(r)
    groups = {k: v for k, v in groups.items() if len(v) >= 2}
    if not groups: return None
    ok = sum(1 for g in groups.values() if len({round(r["score"] or 0, 2) for r in g}) == 1
             and all(r["status"] in ("OK", "FORMAT_FAIL") for r in g))
    return pct(ok / len(groups))

def format_pct(rows):
    s = scored(rows)
    s = [r for r in s if r["status"] != "TIMEOUT"]
    return pct(sum(1 for r in s if r["status"] == "OK") / len(s)) if s else None

def qualified(acc, cons, fmt, lat, is_embed=False):
    if acc is None: return False
    if acc < QUALIFY["accuracy"]: return False
    if cons is not None and cons < QUALIFY["consistency"]: return False
    if fmt is not None and fmt < QUALIFY["format"]: return False
    if not is_embed and lat is not None and lat > QUALIFY["median_latency_s"]: return False
    return True

def previous_run(run_id):
    runs = sorted({f[:-6] for f in os.listdir(p("results")) if f.endswith(".jsonl") and f[:-6] != run_id})
    return runs[-1] if runs else None

def load_baseline():
    try:
        with open(p("results", "baseline_20250807.json")) as f: return json.load(f)
    except Exception: return None

def build_report(run_id):
    rows = load_rows(run_id)
    tests = {t["id"]: t for t in load_tests()}
    try:
        with open(p("results", f"{run_id}.header.json")) as f: header = json.load(f)
    except Exception: header = {}
    models = sorted({r["model"] for r in rows})
    kinds = {r["model"]: r.get("model_kind", "generative") for r in rows}
    sizes = {m: (header.get("models", {}).get(m, {}).get("size_bytes") or 0) for m in models}

    lb = {}
    for m in models:
        mr = [r for r in rows if r["model"] == m]
        s = scored(mr)
        lat = [r["latency_s"] for r in s if r["status"] != "TIMEOUT"]
        lb[m] = {"kind": kinds[m], "size_gb": round(sizes[m] / 1e9, 2) if sizes[m] else None,
                 "overall_pct": pct(wmean(s)) if s else None, "median_latency_s": median(lat), "p90_latency_s": p90(lat),
                 "tok_s": median([r.get("tok_s") for r in s]), "consistency_pct": consistency_pct(mr), "format_pct": format_pct(mr),
                 "calls": len(mr), "timeouts": sum(1 for r in mr if r["status"] == "TIMEOUT"),
                 "errors": sum(1 for r in mr if r["status"] == "ERR"), "ctx_limit": sum(1 for r in mr if r["status"] == "CTX_LIMIT")}

    def matrix(key, keys):
        mat = {}
        for m in models:
            mat[m] = {}
            for k in keys:
                mr = [r for r in rows if r["model"] == m and r[key] == k]
                s = scored(mr)
                if not s: continue
                lat = [r["latency_s"] for r in s if r["status"] != "TIMEOUT"]
                acc, cons, fmt, lat_m = pct(wmean(s)), consistency_pct(mr), format_pct(mr), median(lat)
                mat[m][k] = {"accuracy_pct": acc, "consistency_pct": cons, "format_pct": fmt, "median_latency_s": lat_m,
                             "n": len(s), "qualified": qualified(acc, cons, fmt, lat_m, kinds[m] == "embed")}
        return mat
    cat_m = matrix("category", CATEGORIES)
    dom_m = matrix("domain", DOMAINS)

    def routing(mat, keys):
        out = {}
        for k in keys:
            cands = [(m, mat[m][k]) for m in models if k in mat[m] and mat[m][k]["qualified"]]
            if cands:
                cands.sort(key=lambda x: (sizes[x[0]] or 1e12, x[1]["median_latency_s"] or 1e9))
                m, c = cands[0]
                out[k] = {"model": m, "accuracy_pct": c["accuracy_pct"], "median_latency_s": c["median_latency_s"],
                          "alternatives": [x[0] for x in cands[1:]]}
            else:
                best = max(((m, mat[m][k]) for m in models if k in mat[m]), key=lambda x: x[1]["accuracy_pct"] or -1, default=None)
                out[k] = {"model": None, "note": "NONE - escalate to cloud",
                          "best_available": {"model": best[0], **best[1]} if best else None}
        return out
    route_cat = routing(cat_m, CATEGORIES)
    route_dom = routing(dom_m, DOMAINS)

    prev = previous_run(run_id)
    regressions = []
    if prev:
        prow = load_rows(prev)
        for m in models:
            for k in CATEGORIES:
                cur = cat_m.get(m, {}).get(k)
                ps = scored([r for r in prow if r["model"] == m and r["category"] == k])
                if cur and ps:
                    pa = pct(wmean(ps))
                    if pa is not None and abs(cur["accuracy_pct"] - pa) > 5:
                        regressions.append({"model": m, "category": k, "previous_run": prev, "previous_pct": pa,
                                            "current_pct": cur["accuracy_pct"], "delta": round(cur["accuracy_pct"] - pa, 1)})
        for m in models:
            pd = header.get("models", {}).get(m, {}).get("digest")
            try:
                with open(p("results", f"{prev}.header.json")) as f: pdg = json.load(f).get("models", {}).get(m, {}).get("digest")
            except Exception: pdg = None
            if pd and pdg and pd != pdg:
                regressions.append({"model": m, "category": "*", "previous_run": prev, "note": "model digest changed since previous run"})
    baseline = load_baseline()
    baseline_cmp = []
    if baseline:
        for m, b in baseline.get("models", {}).items():
            if m in lb:
                baseline_cmp.append({"model": m, "baseline_overall_pct": b.get("overall"), "current_overall_pct": lb[m]["overall_pct"],
                                     "baseline_median_latency_s": b.get("median_latency_s"), "current_median_latency_s": lb[m]["median_latency_s"],
                                     "note": "baseline, not like-for-like (different test set)"})

    fails = []
    for r in rows:
        if r["status"] in ("OK", "FORMAT_FAIL", "TIMEOUT", "ERR") and (r.get("score") or 0) < 0.5:
            fails.append({"model": r["model"], "test_id": r["test_id"], "variant": r.get("variant", 0), "category": r["category"],
                          "status": r["status"], "score": r.get("score"), "latency_s": r.get("latency_s"),
                          "raw": (r.get("raw_output") or "")[:200], "expected": r.get("expected"), "detail": r.get("detail")})
    fails.sort(key=lambda x: (x["model"], x["category"], x["test_id"]))

    report = {"run_id": run_id, "generated": now_iso(), "header": header, "thresholds": QUALIFY, "leaderboard": lb,
              "category_matrix": cat_m, "domain_matrix": dom_m, "routing_by_category": route_cat, "routing_by_domain": route_dom,
              "regressions": regressions, "baseline_comparison": baseline_cmp, "fail_list": fails,
              "tests_in_suite": len(tests), "rows": len(rows)}
    os.makedirs(p("report"), exist_ok=True)
    with open(p("report", f"{run_id}.json"), "w") as f: json.dump(report, f, indent=2, ensure_ascii=False)
    md = render_md(report)
    with open(p("report", f"{run_id}.md"), "w") as f: f.write(md)
    print(summary(report))
    return 0

def fmtv(v, suffix=""):
    return "-" if v is None else f"{v}{suffix}"

def render_md(rep):
    L = []
    h = rep["header"]
    L.append(f"# Benchmark report {rep['run_id']}\n")
    L.append(f"Generated {rep['generated']}. Host {h.get('host')} · {h.get('cpu_model')} · {h.get('cores')} cores · "
             f"RAM avail at start {h.get('mem_available_gb_at_start')} GB · swap used {h.get('swap_used_gb_at_start')} GB · "
             f"Ollama {h.get('ollama_version')} · n8n {h.get('n8n_version')} · num_ctx {h.get('num_ctx')} · temperature 0 · seed {h.get('seed')}\n")
    env = h.get("ollama_env") or {}
    if env: L.append("OLLAMA env: " + ", ".join(f"{k}={v}" for k, v in sorted(env.items())) + "\n")
    q = rep["thresholds"]
    L.append(f"QUALIFIED = accuracy >= {q['accuracy']}%, consistency >= {q['consistency']}%, format >= {q['format']}%, median latency <= {q['median_latency_s']} s (latency bar waived for embedding models). Rows: {rep['rows']}.\n")

    L.append("## Table 1 - Leaderboard\n")
    L.append("| Model | Kind | Size GB | Overall % | Median s | p90 s | tok/s | Consistency % | Format % | Calls | TIMEOUT | ERR | CTX_LIMIT |")
    L.append("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    for m, r in sorted(rep["leaderboard"].items(), key=lambda x: -(x[1]["overall_pct"] or -1)):
        L.append(f"| {m} | {r['kind']} | {fmtv(r['size_gb'])} | {fmtv(r['overall_pct'])} | {fmtv(r['median_latency_s'])} | {fmtv(r['p90_latency_s'])} | {fmtv(r['tok_s'])} | {fmtv(r['consistency_pct'])} | {fmtv(r['format_pct'])} | {r['calls']} | {r['timeouts']} | {r['errors']} | {r['ctx_limit']} |")
    L.append("")

    def mat_table(title, mat, keys):
        L.append(f"## {title}\n")
        L.append("Cell = accuracy % (median s); bold = QUALIFIED.\n")
        used = [k for k in keys if any(k in mat[m] for m in mat)]
        L.append("| Model | " + " | ".join(used) + " |")
        L.append("| --- | " + " | ".join("---" for _ in used) + " |")
        for m in mat:
            cells = []
            for k in used:
                c = mat[m].get(k)
                if not c: cells.append("-"); continue
                txt = f"{c['accuracy_pct']} ({fmtv(c['median_latency_s'])}s)"
                cells.append(f"**{txt}**" if c["qualified"] else txt)
            L.append(f"| {m} | " + " | ".join(cells) + " |")
        L.append("")
    mat_table("Table 2 - Category matrix", rep["category_matrix"], CATEGORIES)
    mat_table("Table 3 - Domain matrix", rep["domain_matrix"], DOMAINS)

    L.append("## Table 4 - Recommended routing\n")
    L.append("| Task | Model | Accuracy % | Median s | Alternatives |")
    L.append("| --- | --- | --- | --- | --- |")
    for section, route in (("category", rep["routing_by_category"]), ("domain", rep["routing_by_domain"])):
        for k, v in route.items():
            if v.get("model"):
                L.append(f"| {section}: {k} | {v['model']} | {v['accuracy_pct']} | {fmtv(v['median_latency_s'])} | {', '.join(v['alternatives']) or '-'} |")
            else:
                b = v.get("best_available")
                L.append(f"| {section}: {k} | NONE - escalate to cloud | {b['accuracy_pct'] if b else '-'} | {fmtv(b['median_latency_s']) if b else '-'} | best available: {b['model'] if b else '-'} |")
    L.append("")

    L.append("## Table 5 - Regressions vs previous run\n")
    if rep["regressions"]:
        L.append("| Model | Category | Previous run | Previous % | Current % | Delta |")
        L.append("| --- | --- | --- | --- | --- | --- |")
        for r in rep["regressions"]:
            L.append(f"| {r['model']} | {r['category']} | {r['previous_run']} | {r.get('previous_pct', '-')} | {r.get('current_pct', '-')} | {r.get('delta', r.get('note', ''))} |")
    else:
        L.append("No previous v2 run found, or no cell moved more than 5 points.")
    if rep["baseline_comparison"]:
        L.append("\nAug 7-8 2026 baseline (different test set, 4 categories; not like-for-like):\n")
        L.append("| Model | Baseline overall % | Current overall % | Baseline median s | Current median s |")
        L.append("| --- | --- | --- | --- | --- |")
        for b in rep["baseline_comparison"]:
            L.append(f"| {b['model']} | {b['baseline_overall_pct']} | {fmtv(b['current_overall_pct'])} | {b['baseline_median_latency_s']} | {fmtv(b['current_median_latency_s'])} |")
    L.append("")

    L.append(f"## Table 6 - Fail list ({len(rep['fail_list'])} rows scoring below 0.5)\n")
    L.append("| Model | Test | Var | Status | Score | s | Raw output (200 chars) | Expected |")
    L.append("| --- | --- | --- | --- | --- | --- | --- | --- |")
    for f in rep["fail_list"]:
        raw = (f["raw"] or "").replace("|", "\\|").replace("\n", " ")
        exp = json.dumps(f["expected"], ensure_ascii=False)[:120].replace("|", "\\|")
        L.append(f"| {f['model']} | {f['test_id']} | {f['variant']} | {f['status']} | {f['score']} | {f['latency_s']} | {raw} | {exp} |")
    L.append("")
    L.append("## Reading the fail list\n")
    L.append("If 5 or more models fail the same test, suspect the test (gold answer or prompt) before the models. "
             "If one model fails across a category, it is the model. FORMAT_FAIL means the answer may be right but the shape was wrong, which still breaks a workflow.\n")
    return "\n".join(L)

def summary(rep):
    L = [f"Benchmark {rep['run_id']}: {rep['rows']} calls, {len(rep['leaderboard'])} models"]
    for m, r in sorted(rep["leaderboard"].items(), key=lambda x: -(x[1]["overall_pct"] or -1)):
        L.append(f"  {m:28s} {fmtv(r['overall_pct']):>6}%  median {fmtv(r['median_latency_s']):>6}s  cons {fmtv(r['consistency_pct']):>5}%  fmt {fmtv(r['format_pct']):>5}%  T/O {r['timeouts']} ERR {r['errors']}")
    none = [k for k, v in rep["routing_by_category"].items() if not v.get("model")]
    L.append(f"  categories with no qualified model: {', '.join(none) if none else 'none'}")
    if rep["regressions"]: L.append(f"  regressions: {len(rep['regressions'])} (see Table 5)")
    L.append(f"  report: report/{rep['run_id']}.md")
    return "\n".join(L[:12])

# --------------------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["validate", "models", "header", "preflight", "run", "report", "all"])
    ap.add_argument("--run-id"); ap.add_argument("--model"); ap.add_argument("--profile", default="full", choices=["full", "quick"])
    ap.add_argument("--cooldown", type=int, default=90, help="seconds between model passes in 'all'")
    a = ap.parse_args()
    tests = load_tests(); models = load_models()
    if a.cmd == "validate":
        return 1 if validate(tests, models) else 0
    errs = validate(tests, models, verbose=False)
    if errs:
        for e in errs: print("ERROR", e, file=sys.stderr)
        return 1
    if a.cmd == "models":
        if not a.run_id: ap.error("--run-id required")
        print("\n".join(model_order(a.run_id, models))); return 0
    if a.cmd == "header":
        if not a.run_id: ap.error("--run-id required")
        return write_header(a.run_id, models)
    if a.cmd == "preflight":
        if not a.model: ap.error("--model required")
        return preflight(a.model)
    if a.cmd == "run":
        if not (a.run_id and a.model): ap.error("--run-id and --model required")
        m = next((x for x in models if x["name"] == a.model), None)
        if not m: print(f"model {a.model} not in models.txt", file=sys.stderr); return 1
        return run_model(a.run_id, m, tests, a.profile)
    if a.cmd == "report":
        if not a.run_id: ap.error("--run-id required")
        return build_report(a.run_id)
    if a.cmd == "all":
        run_id = a.run_id or datetime.datetime.now().strftime("%Y%m%d-%H%M")
        write_header(run_id, models)
        order = model_order(run_id, models)
        for i, name in enumerate(order):
            m = next(x for x in models if x["name"] == name)
            if preflight(name) != 0:
                print(f"[{name}] preflight failed, skipping model", flush=True); continue
            run_model(run_id, m, tests, a.profile)
            if i < len(order) - 1 and a.cooldown: time.sleep(a.cooldown)
        return build_report(run_id)
    return 0

if __name__ == "__main__":
    sys.exit(main())
