import sys, json, time, re
sys.path.insert(0, '/home/claude'); sys.path.insert(0, '/home/claude/autoflow-blueprint/n8n_instance')
import n8n_api, build_audit as B
ws = {w['id']: w for w in json.load(open('workflows_full.json'))}
where = {i: B.FOLDERS[f] for f, ids in B.IN_FOLDER.items() for i in ids.split(',')}
ROLE_FIX = {'Inbox Triage': 'MAIN', 'MIR | Leads | 1 Google X-ray AI plan vlatest': 'MAIN', 'MIR | Leads | 2 Qualify row vlatest': 'SUB',
            'Backfill - Job Required Years v4 (rules)': 'TOOL', 'MIR | Creators | LinkedIn pages to JSON': 'MAIN',
            'GoServe — Investor Contact': 'MAIN', 'GoServe — Pre-Registration Capture': 'MAIN', 'TEMP_DRIVE_LIST': 'TOOL',
            'Warning - Reset Pipeline': 'TOOL', 'Warning - Reset Jobs': 'TOOL',
            'Ingest — Candidates from Google Sheets (Realtime)': 'MAIN', 'Ingest — Candidates CSV Upload (Manual)': 'MAIN'}
def plan(w):
    path = where[w['id']]; name = w['name']
    if name == 'My workflow': return None
    ptag = next((t for p, t in B.PROJECT_TAG if path.startswith(p)), None)
    if path == '(no folder)' and name.startswith('INSTA'): ptag = 'Instagram'
    role = ROLE_FIX.get(name) or B.role(name)
    tags = [t for t in (ptag, role if role != '?' else None) if t]
    if path.startswith('GoServe'): tags.append('PROD' if name.endswith('PROD') else 'DEV')
    return tags
plans = {i: plan(ws[i]) for i in where}
need = sorted({t for p in plans.values() if p for t in p})
code, j = n8n_api.call('GET', '/tags?limit=250'); assert code == 200, (code, j)
have = {t['name']: t['id'] for t in j['data']}
made = []
for t in need:
    if t not in have:
        c, r = n8n_api.call('POST', '/tags', {'name': t}); assert c in (200, 201), (t, c, r)
        have[t] = r['id']; made.append(t)
print('tags needed', need, '| created now', made)
done = skipped = 0; problems = []
for i, tags in plans.items():
    w = ws[i]
    if not tags: skipped += 1; continue
    ids = list(dict.fromkeys([t['id'] for t in w.get('tags', [])] + [have[t] for t in tags]))
    c, r = n8n_api.call('PUT', f'/workflows/{i}/tags', [{'id': x} for x in ids])
    if c != 200: problems.append((w['name'], 'tags PUT', c, str(r)[:120])); break
    c2, after = n8n_api.call('GET', f'/workflows/{i}?excludePinnedData=true')
    if c2 != 200: problems.append((w['name'], 'GET', c2)); break
    if (after['versionId'], after.get('activeVersionId'), after['active']) != (w['versionId'], w.get('activeVersionId'), w['active']):
        problems.append((w['name'], 'version or active state differs from the export', after['versionId'][:8], w['versionId'][:8])); break
    if len(after.get('tags', [])) != len(ids): problems.append((w['name'], 'tag count', len(after.get('tags', [])), len(ids))); break
    done += 1; time.sleep(0.08)
json.dump({'tag_ids': have, 'plans': {ws[i]['name']: p for i, p in plans.items()}}, open('tags_applied.json', 'w'), indent=1, ensure_ascii=False)
print('tagged', done, '| skipped', skipped, '| problems', problems)
