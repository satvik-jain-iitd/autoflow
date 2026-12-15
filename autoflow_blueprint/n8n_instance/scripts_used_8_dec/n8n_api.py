"""Tiny helper for the n8n public API. Reads the key from the uploaded env file each time.
The key is never printed, never written to another file and never put in the repo."""
import json, os, re, subprocess, time
# Where the key is read from. Set N8N_ENV_FILE, or keep the key in the usual secrets file.
ENV = os.environ.get('N8N_ENV_FILE', os.path.expanduser('~/Desktop/Secrets/autoflow/.env'))
BASE = 'https://n8n.linkright.in/api/v1'
def _key():
    for line in open(ENV, encoding='utf-8', errors='ignore'):
        m = re.match(r'\s*N8N_API_KEY=(\S+)', line)
        if m: return m.group(1).strip('\'"')
    raise SystemExit('no N8N_API_KEY in the env file')
def call(method, path, body=None, timeout=60):
    k = _key()
    cmd = ['curl', '-sS', '-m', str(timeout), '-X', method, '-w', '\n%{http_code}', '-H', 'X-N8N-API-KEY: ' + k, '-H', 'accept: application/json']
    if body is not None:
        cmd += ['-H', 'content-type: application/json', '--data-binary', '@-']
    cmd.append(BASE + path)
    r = subprocess.run(cmd, input=(json.dumps(body) if body is not None else None), capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError('curl failed: ' + r.stderr.replace(k, '<key>')[:300])
    text, _, code = r.stdout.rpartition('\n')
    code = int(code)
    try: data = json.loads(text) if text.strip() else None
    except ValueError: data = text[:500]
    return code, data
