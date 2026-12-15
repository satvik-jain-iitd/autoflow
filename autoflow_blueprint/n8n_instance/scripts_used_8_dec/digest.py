import json, re, sys
sys.path.insert(0, '/home/claude/autoflow-blueprint/n8n_instance')
import build_audit as B
ws = json.load(open('workflows_full.json'))
mine = set(json.load(open('/home/claude/autoflow-blueprint/install/server/ids.json')).values())
where = {i: B.FOLDERS[f] for f, ids in B.IN_FOLDER.items() for i in ids.split(',')}
BASIC = {'stickyNote','set','code','if','switch','noOp','merge','executeWorkflow','executeWorkflowTrigger','splitInBatches','wait','filter','aggregate','splitOut','manualTrigger','respondToWebhook','limit','sort','removeDuplicates','stopAndError'}
def clean(s): return re.sub(r'\s+', ' ', re.sub(r'[*#`]', '', s or '')).strip()
def digest(w, maxnotes=4, notelen=110):
    st = [n for n in w['nodes'] if n['type'].endswith('stickyNote')]
    st.sort(key=lambda n: (n['position'][0], n['position'][1]))
    nodes = [n for n in w['nodes'] if not n['type'].endswith('stickyNote')]
    trig = sorted({n['type'].split('.')[-1] for n in nodes if 'rigger' in n['type'] or n['type'].endswith('.webhook')})
    svc = sorted({n['type'].split('.')[-1] for n in nodes} - BASIC - set(trig))
    notes = []
    for n in st:
        c = n['parameters'].get('content') or ''
        m = re.search(r'\*\*(Does|What)[:：]?\*\*[:：]?\s*(.+)', c)
        title = clean(c.split('\n')[0])[:28]
        body = clean(m.group(2)) if m else clean(' '.join(c.split('\n')[1:]))
        if body: notes.append(f"[{title}] {body[:notelen]}")
    out = f"## {w['name']} | {'ACTIVE' if w['active'] else 'inactive'} | trig={','.join(trig) or 'none'} | uses={','.join(svc)[:90]}\n"
    if notes: out += '  ' + ' '.join(notes[:maxnotes]) + '\n'
    else: out += '  nodes: ' + '; '.join(n['name'] for n in nodes[:14])[:330] + '\n'
    return out
if __name__ == '__main__':
    mode = sys.argv[1]
    sel = [w for w in ws if w['id'] not in mine and w['id'] in where]
    if mode == 'inactive': sel = [w for w in sel if not w['active']]
    elif mode == 'mcp': sel = [w for w in sel if w['active'] and (w.get('settings') or {}).get('availableInMCP')]
    elif mode.startswith('active:'):
        pref = mode.split(':', 1)[1]; sel = [w for w in sel if w['active'] and not (w.get('settings') or {}).get('availableInMCP') and where[w['id']].startswith(pref)]
    sel.sort(key=lambda w: (where[w['id']], w['name']))
    seen = set()
    for w in sel:
        key = re.sub(r' PROD$', '', w['name'])
        if key in seen and where[w['id']].startswith('GoServe'): print(f"## {w['name']} | twin of {key}"); continue
        seen.add(key); sys.stdout.write(digest(w))
    print('count', len(sel))
