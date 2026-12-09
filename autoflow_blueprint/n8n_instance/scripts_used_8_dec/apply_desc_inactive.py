import sys, json, time, hashlib
sys.path.insert(0, '/home/claude'); sys.path.insert(0, '/home/claude/autoflow-blueprint/n8n_instance')
import n8n_api, build_audit as B
ws = {w['name']: w for w in json.load(open('workflows_full.json'))}
where = {i: f for f, ids in B.IN_FOLDER.items() for i in ids.split(',')}
desc = json.load(open('desc_inactive.json'))
DEV = 'kpPseoFCnP932IoT'
h = lambda o: hashlib.sha256(json.dumps(o, sort_keys=True).encode()).hexdigest()[:16]
done, moved, problems, log = 0, [], [], []
for name, text in desc.items():
    wid = ws[name]['id']
    c, a = n8n_api.call('GET', '/workflows/' + wid)
    if c != 200: problems.append((name, 'GET', c)); break
    if a['active'] or a.get('activeVersionId'):
        problems.append((name, 'is active now, skipped')); continue
    body = {'name': a['name'], 'nodes': a['nodes'], 'connections': a['connections'], 'settings': a.get('settings') or {}, 'description': text}
    move = where[wid] == 'aWBtqmRROCk7nQbV' and not name.endswith('PROD')   # a DEV copy sitting directly in GoServe
    if move: body['parentFolderId'] = DEV
    c, r = n8n_api.call('PUT', '/workflows/' + wid, body)
    if c != 200: problems.append((name, 'PUT', c, str(r)[:200])); break
    c, d = n8n_api.call('GET', '/workflows/' + wid)
    same = {k: h(d.get(k)) == h(a.get(k)) for k in ('nodes', 'connections', 'settings', 'staticData', 'pinData')}
    ok = d['versionId'] == a['versionId'] and not d['active'] and not d.get('activeVersionId') and all(same.values()) and d.get('description') == text
    log.append({'name': name, 'id': wid, 'ok': ok, 'moved_to_dev': move})
    if not ok: problems.append((name, 'check failed', d['versionId'] == a['versionId'], same)); break
    done += 1; moved += [name] if move else []
    time.sleep(0.1)
json.dump(log, open('desc_inactive_log.json', 'w'), indent=1)
print('descriptions written', done, 'of', len(desc), '| moved to GoServe/Dev:', moved, '| problems:', problems)
