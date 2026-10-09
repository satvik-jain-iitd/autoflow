import requests, os, socket, json
from dotenv import load_dotenv

orig = socket.getaddrinfo
def patch(*a, **k): return [r for r in orig(*a, **k) if r[0] == socket.AF_INET]
socket.getaddrinfo = patch

load_dotenv(os.path.expanduser('~/Desktop/Secrets/autoflow/.env'))
h = {'X-N8N-API-KEY': os.getenv('N8N_API_KEY')}
N8N = 'https://n8n.linkright.in'

# new_name -> category
CAT = {
 '🧠 Aurora — Telegram Command Router': 'Control',
 '🎯 Scout Leads — India (SerpAPI)': 'Lead-Gen',
 '🎯 Scout Leads — US (SerpAPI)': 'Lead-Gen',
 '✉️ Outreach Draft Generator': 'Outreach',
 '📨 Reply Tracker & Intent': 'Outreach',
 '🔧 Config — LLM Pool (keys/priority)': 'Config',
 '📊 Daily Pipeline Health Dashboard': 'Observability',
 '🧪 [Eval] Intent Classify (inactive)': 'Eval',
 '🧪 [Eval] Lead Scoring (inactive)': 'Eval',
 '🎯 News Lead Ingest — Inc42': 'Lead-Gen',
 '🎯 News Lead Ingest — HN + ProductHunt': 'Lead-Gen',
 '🎯 Lead Scoring (fit grade)': 'Lead-Gen',
 '📄 Lead → Google Sheet Sync': 'Lead-Gen',
 '🎯 LinkedIn People Discovery — SerpAPI (v1)': 'Lead-Gen',
 '🎯 LinkedIn People Discovery — SerpAPI (v2)': 'Lead-Gen',
 '📥 LinkedIn CSV Ingest': 'Outreach',
 '✉️ Outreach Draft Generation': 'Outreach',
 '✅ Draft Approval (Sanika)': 'Outreach',
 '📧 Send Outreach Email (Gmail)': 'Outreach',
 '📥 Inbound Email Poll (Gmail)': 'Outreach',
 '🧠 Reply Intent Classifier': 'Outreach',
 '🔥 Hot Reply Alert → Telegram': 'Outreach',
 '🤝 Creator Roster Import': 'Creator',
 '🤝 Creator Embeddings (vectors)': 'Creator',
 '🤝 Brand ↔ Creator Match': 'Creator',
 '📝 Pitch Outline Generator': 'Creator',
 '✅ Content Approval': 'Content',
 '🔄 Content Decision Sync': 'Content',
 '📊 Weekly KPI Report': 'Content',
 '⚙️ [Sub] Manual Lead Capture': 'Infra',
 '⚙️ [Sub] AI Classify': 'Infra',
 '⚙️ [Sub] LLM Call Pool': 'Infra',
 '⚙️ [Sub] Mongo Raw Insert': 'Infra',
 '⚙️ [Sub] Observability Logger': 'Infra',
 '⚙️ [Sub] Scout → Captures': 'Infra',
 '⚙️ [Sub] Google Sheet Upsert': 'Infra',
 '⚙️ [Sub] Telegram Approval': 'Infra',
}

# get existing tags
tags = requests.get(f'{N8N}/api/v1/tags?limit=200', headers=h).json()['data']
tagid = {t['name']: t['id'] for t in tags}

def ensure_tag(name):
    if name in tagid:
        return tagid[name]
    r = requests.post(f'{N8N}/api/v1/tags', headers=h, json={'name': name})
    if r.status_code in (200, 201):
        tid = r.json()['id']; tagid[name] = tid; return tid
    # already exists race -> refetch
    tt = requests.get(f'{N8N}/api/v1/tags?limit=200', headers=h).json()['data']
    for t in tt:
        if t['name'] == name: tagid[name] = t['id']; return t['id']
    return None

# ensure all category tags + Miraya
for c in set(CAT.values()) | {'Miraya'}:
    ensure_tag(c)

wfs = requests.get(f'{N8N}/api/v1/workflows?limit=200', headers=h).json()['data']
by_name = {w['name']: w['id'] for w in wfs}

done = 0
for name, cat in CAT.items():
    wid = by_name.get(name)
    if not wid:
        print(f'[!] not found: {name}'); continue
    ids = [{'id': tagid['Miraya']}, {'id': tagid[cat]}]
    r = requests.put(f'{N8N}/api/v1/workflows/{wid}/tags', headers=h, json=ids)
    ok = r.status_code == 200
    print(f'[{"OK" if ok else "FAIL "+str(r.status_code)}] {name}  ::  Miraya, {cat}' + ('' if ok else ' '+r.text[:100]))
    done += 1 if ok else 0
print(f'\n=== {done}/{len(CAT)} tagged ===')
