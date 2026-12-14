#!/usr/bin/env python3
"""
ollama_mem_check.py - how much memory each Ollama model takes when loaded, and how fast it answers.

Run on the Oracle box (Python 3, nothing to install):
    python3 ollama_mem_check.py              # every model in `ollama list`
    python3 ollama_mem_check.py gemma3:1b    # only the models you name

What it does, one model at a time:
  1. waits until no other model is loaded (a live workflow may be using Ollama; it never pushes one out),
  2. checks there is enough free memory (model file + 2 GB), else skips the model,
  3. loads the model with one short request (thinking off), reads its memory from Ollama (`/api/ps`),
  4. unloads it at once, and waits until it is gone.
It changes no setting, pulls nothing, deletes nothing and restarts nothing.
It refuses to run between 09:20 and 09:45 IST (the box's daily restart window).
Output: a table on screen and ollama_mem_<date>.csv next to the script.
"""
import csv
import datetime
import json
import os
import sys
import time
import urllib.request

HOST = os.environ.get("OLLAMA_HOST_URL", "http://127.0.0.1:11434")
SPARE_GB = 2.0          # free memory that must stay after loading a model
WAIT_BUSY_S = 120       # how long to wait for another loaded model to leave
PROMPT = "Reply with exactly five words: what is the capital of India?"


def call(path, body=None, timeout=600):
    req = urllib.request.Request(HOST + path, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json", "User-Agent": "ollama-mem-check/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode() or "{}")


def mem_available_gb():
    with open("/proc/meminfo") as f:
        for line in f:
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) / 1024 / 1024
    return 0.0


def loaded():
    return call("/api/ps").get("models", [])


def ist_now():
    return datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) + datetime.timedelta(hours=5, minutes=30)


def unload(name, kind):
    try:
        if kind == "embedding":
            call("/api/embed", {"model": name, "input": "x", "keep_alive": 0})
        else:
            call("/api/generate", {"model": name, "prompt": "", "keep_alive": 0})
    except Exception:
        pass
    for _ in range(30):
        if not any(m.get("name") == name or m.get("model") == name for m in loaded()):
            return True
        time.sleep(1)
    return False


def check(name, size_gb):
    row = {"model": name, "disk_gb": round(size_gb, 2), "kind": "", "ram_gb": "", "ram_from_free_gb": "",
           "context": "", "load_s": "", "tokens_per_s": "", "status": ""}
    t0 = time.time()
    while loaded():
        if time.time() - t0 > WAIT_BUSY_S:
            row["status"] = "skipped: another model stayed loaded (" + ", ".join(m.get("name", "?") for m in loaded()) + ")"
            return row
        time.sleep(5)
    free = mem_available_gb()
    if free < size_gb + SPARE_GB:
        row["status"] = f"skipped: only {free:.1f} GB free"
        return row
    try:
        caps = call("/api/show", {"model": name}).get("capabilities", [])
    except Exception:
        caps = []
    kind = "embedding" if "embedding" in caps else "chat"
    row["kind"] = kind + (" +vision" if "vision" in caps else "") + (" +thinks" if "thinking" in caps else "")
    start = time.time()
    try:
        if kind == "embedding":
            call("/api/embed", {"model": name, "input": PROMPT, "keep_alive": "2m"})
        else:
            body = {"model": name, "prompt": PROMPT, "stream": False, "keep_alive": "2m",
                    "options": {"num_predict": 32, "temperature": 0}}
            if "thinking" in caps:
                body["think"] = False
            r = call("/api/generate", body)
            if r.get("eval_count") and r.get("eval_duration"):
                row["tokens_per_s"] = round(r["eval_count"] / (r["eval_duration"] / 1e9), 1)
            if r.get("load_duration"):
                row["load_s"] = round(r["load_duration"] / 1e9, 1)
        if not row["load_s"]:
            row["load_s"] = round(time.time() - start, 1)
        ps = [m for m in loaded() if m.get("name") == name or m.get("model") == name]
        if ps:
            row["ram_gb"] = round(ps[0].get("size", 0) / 1024 ** 3, 2)
            row["context"] = ps[0].get("context_length", "")
        row["ram_from_free_gb"] = round(free - mem_available_gb(), 2)
        row["status"] = "ok"
    except Exception as e:
        row["status"] = "error: " + str(e)[:80]
    finally:
        if not unload(name, kind):
            row["status"] += " (still loaded after 30 s)"
    return row


def main():
    now = ist_now()
    if datetime.time(9, 20) <= now.time() <= datetime.time(9, 45):
        sys.exit("It is the 09:20-09:45 IST window. Run it later.")
    models = [(m["name"], m.get("size", 0) / 1024 ** 3) for m in call("/api/tags").get("models", [])]
    if len(sys.argv) > 1:
        want = set(sys.argv[1:])
        models = [m for m in models if m[0] in want or m[0].replace(":latest", "") in want]
    models.sort(key=lambda m: m[1])
    print(f"{len(models)} models, {mem_available_gb():.1f} GB free now. One at a time; each is unloaded after.\n")
    rows = []
    for name, size in models:
        print(f"... {name}", flush=True)
        rows.append(check(name, size))
        time.sleep(3)
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ollama_mem_" + now.strftime("%Y%m%d_%H%M") + ".csv")
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else ["model"])
        w.writeheader()
        w.writerows(rows)
    print("\n{:<38} {:>7} {:>7} {:>8} {:>7} {:>7}  {}".format("model", "disk GB", "RAM GB", "context", "load s", "tok/s", "status / kind"))
    for r in rows:
        print("{:<38} {:>7} {:>7} {:>8} {:>7} {:>7}  {}".format(r["model"][:38], r["disk_gb"], r["ram_gb"], r["context"],
              r["load_s"], r["tokens_per_s"], r["status"] if r["status"] != "ok" else r["kind"]))
    print(f"\nSaved: {out}\nPaste the table back in the chat.")


if __name__ == "__main__":
    main()
