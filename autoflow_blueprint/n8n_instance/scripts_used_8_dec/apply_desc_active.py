"""Description only, on live workflows, through the public API.
The owner accepted on 8 Dec that n8n re-publishes the same version when a live workflow is updated,
and said: change nothing else. So: no folder move, no tag, no setting, no node. A workflow whose draft
differs from its published version is skipped, because publishing that draft would change behaviour."""
import sys, json, time, hashlib
sys.path.insert(0, '/home/claude'); sys.path.insert(0, '/home/claude/autoflow-blueprint/n8n_instance')
import n8n_api, build_audit as B
limit = int(sys.argv[1]) if len(sys.argv) > 1 else 999
ws = {w['name']: w for w in json.load(open('workflows_full.json'))}
desc = json.load(open('desc_active.json'))
where = {i: B.FOLDERS[f] for f, ids in B.IN_FOLDER.items() for i in ids.split(',')}
ORDER = ['Productivity', 'job-search', 'Miraya', 'Instagram', '(no folder)', 'Kuiklo', 'Referrals', 'LinkedIn', 'GoServe / Dev', 'GoServe', 'GoServe / Prod']
rank = lambda n: next((k for k, p in enumerate(ORDER) if where[ws[n]['id']] == p or (p not in ('GoServe',) and where[ws[n]['id']].startswith(p))), 99)
names = sorted(desc, key=lambda n: (rank(n), n))
h = lambda o: hashlib.sha256(json.dumps(o, sort_keys=True).encode()).hexdigest()[:16]
LOG = 'desc_active_log.json'
try: log = json.load(open(LOG))
except Exception: log = {}
done = errors = 0
for name in names:
    if done >= limit: break
    if log.get(name, {}).get('result') in ('ok', 'skipped: draft differs from published'): continue
    wid = ws[name]['id']
    c, a = n8n_api.call('GET', '/workflows/' + wid)
    if c != 200: log[name] = {'result': f'GET {c}'}; errors += 1; break
    if a.get('description') == desc[name]: log[name] = {'result': 'ok', 'note': 'already set'}; continue
    if not a['active']: log[name] = {'result': 'skipped: not active any more'}; continue
    if a['versionId'] != a.get('activeVersionId'): log[name] = {'result': 'skipped: draft differs from published'}; continue
    body = {'name': a['name'], 'nodes': a['nodes'], 'connections': a['connections'], 'settings': a.get('settings') or {}, 'description': desc[name]}
    c, r = n8n_api.call('PUT', '/workflows/' + wid, body, timeout=90)
    time.sleep(0.6)
    c2, d = n8n_api.call('GET', '/workflows/' + wid)
    same = {k: h(d.get(k)) == h(a.get(k)) for k in ('nodes', 'connections', 'settings', 'name')}
    state_ok = c2 == 200 and d['active'] and d['versionId'] == a['versionId'] and d.get('activeVersionId') == a.get('activeVersionId') and all(same.values())
    entry = {'put': c, 'active': d.get('active'), 'same_version': d.get('versionId') == a['versionId'], 'same_published_version': d.get('activeVersionId') == a.get('activeVersionId'),
             'unchanged': same, 'triggers_before_after': [a.get('triggerCount'), d.get('triggerCount')], 'description_set': d.get('description') == desc[name],
             'stored_state_same': h(d.get('staticData')) == h(a.get('staticData'))}
    if c == 200 and state_ok and entry['description_set']: entry['result'] = 'ok'; done += 1
    else:
        entry['result'] = 'PROBLEM'; entry['error'] = (str(r)[:300] if c != 200 else ''); errors += 1
    log[name] = entry; json.dump(log, open(LOG, 'w'), indent=1, ensure_ascii=False)
    if entry['result'] == 'PROBLEM':
        print('STOP at', name, json.dumps(entry)[:600]); break
    time.sleep(0.9)
json.dump(log, open(LOG, 'w'), indent=1, ensure_ascii=False)
import collections
print('this run: written', done, '| errors', errors, '| totals:', dict(collections.Counter(v['result'] for v in log.values())), '| left:', len([n for n in names if n not in log]))
if done == 1: print(json.dumps({k: v for k, v in log.items() if v.get('put')}, ensure_ascii=False)[:500])
