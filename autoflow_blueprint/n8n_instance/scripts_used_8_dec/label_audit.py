import json, re, collections, csv, sys
sys.path.insert(0, '/home/claude/autoflow-blueprint/n8n_instance')
import build_audit as B
DEFAULTS = {x.lower() for x in """HTTP Request|Code|Code in JavaScript|Code in Python|Edit Fields|Set|If|Switch|Merge|Wait|Webhook|Schedule Trigger|Telegram|Telegram Trigger|Gmail|Gmail Trigger|
Google Sheets|Google Sheets Trigger|Google Drive|Google Drive Trigger|MongoDB|Execute Workflow|Execute Sub-workflow|Call n8n Workflow Tool|When Executed by Another Workflow|Execute Workflow Trigger|
Loop Over Items|Split In Batches|Filter|Aggregate|Split Out|Function|Function Item|No Operation, do nothing|Respond to Webhook|AI Agent|OpenAI Chat Model|OpenRouter Chat Model|
Google Gemini Chat Model|Groq Chat Model|Ollama Chat Model|Ollama Model|Basic LLM Chain|Limit|Sort|Remove Duplicates|Item Lists|Date & Time|Crypto|HTML|Markdown|XML|Extract from File|Convert to File|
Read/Write Files from Disk|Read Binary File|Write Binary File|Execute Command|SSH|Postgres|Supabase|Data table|Insert row|Get row(s)|Update row(s)|Upsert row(s)|Delete row(s)|If row exists|
Error Trigger|Manual Trigger|When clicking ‘Execute workflow’|When clicking ‘Test workflow’|When clicking "Execute Workflow"|On form submission|n8n Form Trigger|Chat Trigger|When chat message received|
Embeddings OpenAI|Embeddings Ollama|Embeddings Cohere|Embeddings Google Gemini|Pinecone Vector Store|Qdrant Vector Store|Default Data Loader|Recursive Character Text Splitter|Structured Output Parser|
Information Extractor|Text Classifier|Summarization Chain|Simple Memory|Window Buffer Memory|Notion|Slack|LinkedIn|X|Send Email|Email Trigger (IMAP)|Compare Datasets|Rename Keys|Summarize|
Stop and Error|n8n|Postiz|Cohere|Hugging Face Inference Model|Question and Answer Chain|Vector Store Retriever|Calculator|Wikipedia|SerpAPI|Think|GitHub|Cloudflare|Compression|Edit Image|Form|
Append row in sheet|Get row(s) in sheet|Update row in sheet|Append or update row in sheet|Send a text message|Send a message|Get many messages|Search files and folders|Download file|Upload file|Find documents|Insert documents|Update documents|Aggregate documents""".replace('\n', '').split('|')}
ws = json.load(open('workflows_full.json'))
mine = set(json.load(open('/home/claude/autoflow-blueprint/install/server/ids.json')).values())
where = {i: B.FOLDERS[f] for f, ids in B.IN_FOLDER.items() for i in ids.split(',')}
proj = lambda p: p.split(' / ')[0] if not p.startswith('GoServe') and not p.startswith('Referrals') and not p.startswith('Miraya') else ' / '.join(p.split(' / ')[:2]) if p.startswith('Miraya') or p.startswith('GoServe') else 'Referrals'
out, by = [], collections.OrderedDict()
for w in ws:
    if w['id'] in mine: continue
    nodes = [n for n in w['nodes'] if n['type'] != 'n8n-nodes-base.stickyNote']
    stick = [n for n in w['nodes'] if n['type'] == 'n8n-nodes-base.stickyNote']
    gen = [n['name'] for n in nodes if re.sub(r'\s*\d+$', '', n['name']).strip().lower() in DEFAULTS]
    notes_txt = ' '.join((n['parameters'].get('content') or '') for n in stick)
    r = {'id': w['id'], 'name': w['name'], 'folder': where[w['id']], 'active': w['active'], 'nodes': len(nodes), 'stickies': len(stick),
         'default_named': len(gen), 'default_names': '; '.join(sorted(set(gen)))[:200], 'has_what_notes': '**What' in notes_txt or 'What:' in notes_txt,
         'has_start_here': 'START HERE' in notes_txt or 'HOW THIS WORKS' in notes_txt}
    out.append(r)
    b = by.setdefault(proj(where[w['id']]), collections.Counter())
    b['wf'] += 1; b['nodes'] += len(nodes); b['default'] += len(gen); b['no_sticky'] += (len(stick) == 0); b['wf_with_default'] += (len(gen) > 0); b['active_with_default'] += (len(gen) > 0 and w['active'])
json.dump(out, open('label_audit.json', 'w'))
print(f"{'project':30} wf  nodes  default-named  wf-with-any(active)  wf-without-any-note")
for k, b in sorted(by.items()):
    print(f"{k:30} {b['wf']:>3} {b['nodes']:>5} {b['default']:>8} {b['wf_with_default']:>12} ({b['active_with_default']}) {b['no_sticky']:>12}")
T = collections.Counter()
for b in by.values(): T.update(b)
print(f"{'TOTAL':30} {T['wf']:>3} {T['nodes']:>5} {T['default']:>8} {T['wf_with_default']:>12} ({T['active_with_default']}) {T['no_sticky']:>12}")
print('no sticky notes at all:', [r['name'] for r in out if r['stickies'] == 0])
worst = sorted(out, key=lambda r: -r['default_named'])[:12]
for r in worst: print(r['default_named'], '/', r['nodes'], '|', 'A' if r['active'] else '-', '|', r['name'], '|', r['default_names'][:110])
