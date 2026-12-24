#!/usr/bin/env python3
"""Checks kev_speed.py against a pretend Ollama (HTTP + a fake `ollama` command). No real model, nothing on the box."""
import http.server, json, os, subprocess, sys, tempfile, threading

HERE = os.path.dirname(os.path.abspath(__file__))


class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        assert not any(q["type"].startswith("extract_") for q in body["questions"].values()), "copy-words question sent to Kev"
        ans = {k: ({"type": "choice", "choice": list(q["criteria"])[0], "confidence": 0.6} if q["type"] == "choice" else {"type": "noul", "noul": 0.2})
               for k, q in body["questions"].items()}
        open(os.environ["FAKE_DIR"] + "/loaded", "w").close()
        b = json.dumps({"answers": ans}).encode()
        self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)


def main():
    srv = http.server.HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    d = tempfile.mkdtemp()
    os.environ["FAKE_DIR"] = d
    fake = os.path.join(d, "ollama")
    open(fake, "w").write('#!/bin/sh\ncase "$1" in\n list) echo "NAME ID SIZE MODIFIED"; echo "kev-small:q6 abc 619MB now";;\n'
                          ' ps) echo "NAME ID SIZE PROCESSOR UNTIL"; [ -f ' + os.path.join(d, "loaded") + ' ] && echo "kev-small:q6 abc 1.1 GB 100% CPU 4m";;\n --version) echo "ollama version 0.41.0";;\n'
                          ' stop) echo "$2" >> ' + os.path.join(d, "stopped") + ';;\nesac\n')
    os.chmod(fake, 0o755)
    req = os.path.join(d, "req.jsonl")
    ctx = {"settings": {"business": {"name": "Smile"}, "services": [{"name": "Cleaning", "required_fields": ["preferred_date"]}]},
           "message": {"text": "Can I come Tuesday?"}}
    open(req, "w").write("".join(json.dumps({"id": "M%d" % i, "state": ctx}) + "\n" for i in range(6)))
    env = dict(os.environ, PATH=d + ":" + os.environ["PATH"], OLLAMA_URL="http://127.0.0.1:%d" % srv.server_address[1])
    p = subprocess.run([sys.executable, "-I", os.path.join(HERE, "kev_speed.py"), "--models", "kev-small:q6,kev-big:q4",
                        "--requests", req, "--n", "5", "--out", os.path.join(d, "out")], capture_output=True, text=True, env=env)
    lines = [json.loads(l) for l in p.stdout.splitlines() if l.startswith("{")]
    ok = [
        ("runs the installed model on 1 + 5 messages", len(lines) == 2 and lines[0].get("warm_median_s") is not None and lines[0]["answers_with_a_label"] == 6),
        ("skips a model that is not installed", len(lines) == 2 and "not installed" in str(lines[1].get("skipped"))),
        ("unloads only what it loaded", open(os.path.join(d, "stopped")).read().strip() == "kev-small:q6" if os.path.exists(os.path.join(d, "stopped")) else False),
        ("sends no copy-words question", p.returncode == 0),
    ]
    for n, g in ok:
        print(("PASS " if g else "FAIL ") + n)
    if not all(g for _, g in ok):
        print(p.stdout[-500:], p.stderr[-800:])
        sys.exit(1)


if __name__ == "__main__":
    main()
