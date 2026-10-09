import requests, os, socket, json, sys
from dotenv import load_dotenv

orig = socket.getaddrinfo
def patch(*a, **k): return [r for r in orig(*a, **k) if r[0] == socket.AF_INET]
socket.getaddrinfo = patch

load_dotenv(os.path.expanduser('~/Desktop/Secrets/autoflow/.env'))
h = {'X-N8N-API-KEY': os.getenv('N8N_API_KEY')}
N8N = 'https://n8n.linkright.in'
BDIR = 'clients/Miraya_Media_House/deployed_workflows/_backups_2026-06-06_rename'
WL = ['executionOrder','saveManualExecutions','callerPolicy','errorWorkflow','timezone',
      'saveDataErrorExecution','saveDataSuccessExecution','saveExecutionProgress','maxExecutionTimeout']

# current_name -> new_name
RENAME = {
 'MIRAYA-AURORA-R0-TelegramRouter': '🧠 Aurora — Telegram Command Router',
 'MIRAYA-AURORA-R1-ScoutIN': '🎯 Scout Leads — India (SerpAPI)',
 'MIRAYA-AURORA-R1b-ScoutUS': '🎯 Scout Leads — US (SerpAPI)',
 'MIRAYA-AURORA-R2-Drafter': '✉️ Outreach Draft Generator',
 'MIRAYA-AURORA-R3-ReplyTracker': '📨 Reply Tracker & Intent',
 'MIRAYA-CONFIG-LLM-Pool': '🔧 Config — LLM Pool (keys/priority)',
 'MIRAYA-OBS-DailyHealthDashboard': '📊 Daily Pipeline Health Dashboard',
 'MIRAYA-EVAL-IntentClassify': '🧪 [Eval] Intent Classify (inactive)',
 'MIRAYA-EVAL-LeadScoring': '🧪 [Eval] Lead Scoring (inactive)',
 'MIRAYA-PBO1-TUC1.1-LegacyInc42': '🎯 News Lead Ingest — Inc42',
 'MIRAYA-PBO1-TUC1.1a-LeadIngest': '🎯 News Lead Ingest — HN + ProductHunt',
 'MIRAYA-PBO1-TUC1.1b-LeadScoring': '🎯 Lead Scoring (fit grade)',
 'MIRAYA-PBO1-TUC1.1d-LeadSheetSync': '📄 Lead → Google Sheet Sync',
 'MIRAYA-PBO1-TUC1.1e-SerpApiDiscovery': '🎯 LinkedIn People Discovery — SerpAPI (v1)',
 'MIRAYA-PBO1-TUC1.1f-SerpApiDiscovery-REBORN': '🎯 LinkedIn People Discovery — SerpAPI (v2)',
 'MIRAYA-PBO1-TUC1.2a-LinkedInCsvIngest': '📥 LinkedIn CSV Ingest',
 'MIRAYA-PBO1-TUC1.2b-DraftGeneration': '✉️ Outreach Draft Generation',
 'MIRAYA-PBO1-TUC1.2c-SanikaApproval': '✅ Draft Approval (Sanika)',
 'MIRAYA-PBO1-TUC1.2d-GmailSend': '📧 Send Outreach Email (Gmail)',
 'MIRAYA-PBO1-TUC1.3a-ImapPoll': '📥 Inbound Email Poll (Gmail)',
 'MIRAYA-PBO1-TUC1.3b-IntentClassify': '🧠 Reply Intent Classifier',
 'MIRAYA-PBO1-TUC1.3c-HotReplyAlert': '🔥 Hot Reply Alert → Telegram',
 'MIRAYA-PBO2-TUC2.1a-CreatorRosterPaste': '🤝 Creator Roster Import',
 'MIRAYA-PBO2-TUC2.2a-CreatorEmbeddings': '🤝 Creator Embeddings (vectors)',
 'MIRAYA-PBO2-TUC2.2b-BrandCreatorMatch': '🤝 Brand ↔ Creator Match',
 'MIRAYA-PBO2-TUC2.3-PitchOutline': '📝 Pitch Outline Generator',
 'MIRAYA-PBO3-TUC3.1a-ContentApproval': '✅ Content Approval',
 'MIRAYA-PBO3-TUC3.1b-ContentDecisionSync': '🔄 Content Decision Sync',
 'MIRAYA-PBO3-TUC3.2-WeeklyKPIReport': '📊 Weekly KPI Report',
 'MIRAYA-SUB-ManualCapture': '⚙️ [Sub] Manual Lead Capture',
 'MIRAYA-SUB-ai-classify': '⚙️ [Sub] AI Classify',
 'MIRAYA-SUB-llm-call-pool': '⚙️ [Sub] LLM Call Pool',
 'MIRAYA-SUB-mongo-raw-insert': '⚙️ [Sub] Mongo Raw Insert',
 'MIRAYA-SUB-obs-log': '⚙️ [Sub] Observability Logger',
 'MIRAYA-SUB-scout-to-captures': '⚙️ [Sub] Scout → Captures',
 'MIRAYA-SUB-sheet-upsert': '⚙️ [Sub] Google Sheet Upsert',
 'MIRAYA-SUB-telegram-approval': '⚙️ [Sub] Telegram Approval',
}

ONLY = sys.argv[1] if len(sys.argv) > 1 else None  # test one by current name

os.makedirs(BDIR, exist_ok=True)
wfs = requests.get(f'{N8N}/api/v1/workflows?limit=200', headers=h).json()['data']
by_name = {w['name']: w['id'] for w in wfs}

done, fail = 0, 0
for cur, new in RENAME.items():
    if ONLY and cur != ONLY:
        continue
    wid = by_name.get(cur)
    if not wid:
        print(f'[!] NOT FOUND: {cur}')
        fail += 1
        continue
    wf = requests.get(f'{N8N}/api/v1/workflows/{wid}', headers=h).json()
    was_active = wf.get('active', False)
    # backup
    safe = cur.replace('/', '_')
    json.dump(wf, open(f'{BDIR}/{safe}.json', 'w'), indent=2)
    settings = wf.get('settings', {})
    ns = {k: settings[k] for k in WL if k in settings}
    payload = {'name': new, 'nodes': wf['nodes'], 'connections': wf['connections'], 'settings': ns}
    pr = requests.put(f'{N8N}/api/v1/workflows/{wid}', headers=h, json=payload)
    # verify active unchanged
    v = requests.get(f'{N8N}/api/v1/workflows/{wid}', headers=h).json()
    now_active = v.get('active', False)
    ok = pr.status_code == 200 and v['name'] == new
    if ok and was_active and not now_active:
        # PUT deactivated it — reactivate
        requests.post(f'{N8N}/api/v1/workflows/{wid}/activate', headers=h)
        v = requests.get(f'{N8N}/api/v1/workflows/{wid}', headers=h).json()
        now_active = v.get('active', False)
    flag = 'OK' if ok else f'FAIL({pr.status_code})'
    actflag = '' if was_active == now_active else f' ⚠️active {was_active}->{now_active}'
    print(f'[{flag}] {cur} -> {new}{actflag}')
    done += 1 if ok else 0
    fail += 0 if ok else 1
print(f'\n=== {done} renamed, {fail} failed ===')
