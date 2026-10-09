import os, socket, requests, sys
from dotenv import load_dotenv

orig = socket.getaddrinfo
def patch(*a, **k): return [r for r in orig(*a, **k) if r[0] == socket.AF_INET]
socket.getaddrinfo = patch

load_dotenv(os.path.expanduser('~/Desktop/Secrets/autoflow/.env'))
B = 'https://n8n.linkright.in'
HEAD = {'browser-id': 'miraya-org'}
PID = 'IW9uQ1V084WZWfb2'
API = {'X-N8N-API-KEY': os.getenv('N8N_API_KEY')}

s = requests.Session()
lr = s.post(f'{B}/rest/login', json={'emailOrLdapLoginId': os.getenv('N8N_USER'), 'password': os.getenv('N8N_PASSWORD')},
            headers={**HEAD, 'Content-Type': 'application/json'})
assert lr.status_code == 200, lr.text[:200]
print('logged in')

def folders():
    return s.get(f'{B}/rest/projects/{PID}/folders?limit=200', headers=HEAD).json().get('data', [])

def ensure_folder(name, parent_id):
    for f in folders():
        if f.get('name') == name and (f.get('parentFolder') or {}).get('id') == parent_id:
            return f['id']
    payload = {'name': name}
    if parent_id: payload['parentFolderId'] = parent_id
    r = s.post(f'{B}/rest/projects/{PID}/folders', headers={**HEAD, 'Content-Type': 'application/json'}, json=payload)
    assert r.status_code in (200, 201), f'create {name}: {r.status_code} {r.text[:150]}'
    return r.json()['data']['id']

def move(wid, fid):
    r = s.patch(f'{B}/rest/workflows/{wid}', headers={**HEAD, 'Content-Type': 'application/json'},
                json={'parentFolderId': fid})
    return r.status_code == 200

root = ensure_folder('Miraya', None)
print('Miraya root:', root)

# tag -> folder name
TAG_FOLDER = {
    'Lead-Gen': 'Lead Generation',
    'Outreach': 'Outreach',
    'Creator': 'Creator Matching',
    'Content': 'Content',
    'Control': 'Aurora',
    'Observability': 'Observability',
    'Config': 'Config',
    'Infra': 'Sub-workflows',
    'Eval': 'Evaluations',
}
fid = {tag: ensure_folder(fname, root) for tag, fname in TAG_FOLDER.items()}
for tag, fname in TAG_FOLDER.items():
    print(f'  {fname:18s} -> {fid[tag]}')

# workflows with tags (api/v1)
wfs = requests.get(f'{B}/api/v1/workflows?limit=200', headers=API).json()['data']
mir = [w for w in wfs if any(t.get('name') == 'Miraya' for t in w.get('tags', []))]
print(f'\n{len(mir)} Miraya workflows to place')

moved, miss = 0, 0
for w in mir:
    cats = [t['name'] for t in w.get('tags', []) if t['name'] in TAG_FOLDER]
    if not cats:
        print(f'  [?] no category tag: {w["name"]}'); miss += 1; continue
    target = fid[cats[0]]
    ok = move(w['id'], target)
    print(f'  [{"OK" if ok else "FAIL"}] {w["name"]:42s} -> {TAG_FOLDER[cats[0]]}')
    moved += 1 if ok else 0

print(f'\n=== {moved} moved, {miss} uncategorised ===')

# delete now-empty legacy folders
LEGACY = ['PBO1-LeadGen', 'PBO2-CreatorMatch', 'PBO3-CampaignOps']
for f in folders():
    if f.get('name') in LEGACY:
        cnt = f.get('workflowCount', None)
        dr = s.delete(f'{B}/rest/projects/{PID}/folders/{f["id"]}', headers=HEAD)
        print(f'  delete legacy {f["name"]}: {dr.status_code}')
