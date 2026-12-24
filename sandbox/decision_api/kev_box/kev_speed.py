#!/usr/bin/env python3
"""kev_speed.py - speed and memory of Kev decision models in Ollama on the Oracle box, before any training.

Runs ON the box (python3 standard library only). Talks to Ollama at 127.0.0.1:11434. Changes nothing: it never pulls,
removes or updates a model and never restarts Ollama. It only unloads a model that it loaded itself (`ollama stop`).

  python3 kev_speed.py --models turintech/kev-0.8b-artemis:q6_k[,<kev-4b name>] --requests sal1_requests.jsonl --n 20 --out kev_speed

For each model: memory free before, the first call (includes loading), N more calls one at a time (one SAL-1 message
each, the same questions the decision API test asks, without copy-words), the size `ollama ps` reports, memory free
after, then unload. Writes kev_speed/<date>.json and prints one summary line per model.

Guards: refuses to start between 09:25 and 09:40 IST; skips a model that is not installed; stops if free memory is
below 6 GB before loading; one call at a time with a 120 s limit; a STOP file in --out stops it.
"""
import argparse, datetime, json, os, statistics, subprocess, sys, time, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import dm_check  # noqa: E402  (same question builder as the API test)

OLLAMA = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")


def mem_available_gb():
    for line in open("/proc/meminfo"):
        if line.startswith("MemAvailable:"):
            return round(int(line.split()[1]) / 1024 / 1024, 2)
    return None


def ollama(*args):
    p = subprocess.run(["ollama"] + list(args), capture_output=True, text=True, timeout=60)
    return p.stdout


def loaded():
    """Model name -> SIZE text from `ollama ps`."""
    out = {}
    for line in ollama("ps").splitlines()[1:]:
        parts = line.split()
        if len(parts) >= 4:
            out[parts[0]] = " ".join(parts[2:4])
    return out


def call(model, state, questions):
    body = json.dumps({"model": model, "state": state, "questions": questions}).encode()
    req = urllib.request.Request(OLLAMA + "/v1/systemone", data=body, headers={"Content-Type": "application/json"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            resp = json.load(r)
        err = None
    except Exception as e:
        resp, err = {}, str(e)[:200]
    return time.time() - t0, resp, err


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--models", required=True)
    p.add_argument("--requests", required=True)
    p.add_argument("--n", type=int, default=20)
    p.add_argument("--out", default="kev_speed")
    a = p.parse_args()
    ist = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None) + datetime.timedelta(hours=5, minutes=30)
    if datetime.time(9, 25) <= ist.time() <= datetime.time(9, 40):
        sys.exit("REFUSED: 09:25 to 09:40 IST is the box's restart window")
    os.makedirs(a.out, exist_ok=True)
    rows = [json.loads(l) for l in open(a.requests) if l.strip()][: a.n + 1]
    installed = ollama("list")
    report = {"at": datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None).isoformat() + "Z", "ollama_version": ollama("--version").strip(), "models": []}
    for model in a.models.split(","):
        r = {"model": model}
        report["models"].append(r)
        if model.split(":")[0] not in installed:
            r["skipped"] = "not installed (pulling a model needs Satvik's yes)"
            print(json.dumps(r))
            continue
        r["mem_free_gb_before"] = mem_available_gb()
        if r["mem_free_gb_before"] is not None and r["mem_free_gb_before"] < 6:
            r["skipped"] = "less than 6 GB free before loading"
            print(json.dumps(r))
            continue
        was_loaded = model in loaded()
        times, errors, answered = [], [], 0
        for i, row in enumerate(rows):
            if os.path.exists(os.path.join(a.out, "STOP")):
                r["stopped"] = "STOP file"
                break
            state, q = dm_check.sal1_questions(row["state"])
            q = {k: v for k, v in q.items() if not v["type"].startswith("extract_")}
            secs, resp, err = call(model, state, q)
            if i == 0:
                r["first_call_s_with_load"] = round(secs, 2)
                r["size_in_ollama_ps"] = loaded().get(model, "")
                r["mem_free_gb_after_load"] = mem_available_gb()
                r["raw_first_answer"] = resp if not err else {"error": err}
            else:
                times.append(secs)
            if err:
                errors.append(err)
            elif (resp.get("answers") or {}).get("intent", {}).get("choice"):
                answered += 1
        if times:
            r["warm_calls"] = len(times)
            r["warm_median_s"] = round(statistics.median(times), 2)
            r["warm_p90_s"] = round(sorted(times)[int(len(times) * 0.9) - 1 if len(times) > 1 else 0], 2)
        r["answers_with_a_label"] = answered
        r["errors"] = errors[:5]
        if not was_loaded:
            ollama("stop", model)
            r["unloaded_after"] = True
        print(json.dumps({k: r.get(k) for k in ["model", "first_call_s_with_load", "warm_median_s", "warm_p90_s",
                                                  "size_in_ollama_ps", "mem_free_gb_before", "mem_free_gb_after_load",
                                                  "answers_with_a_label", "skipped"]}))
    path = os.path.join(a.out, datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None).strftime("%Y-%m-%d_%H%M") + ".json")
    json.dump(report, open(path, "w"), indent=1)
    print("saved " + path)


if __name__ == "__main__":
    main()
