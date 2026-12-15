Thought for 31.5s (Live site inspection reveal...)
● Ran (curl.exe -sL --max-time 15 https:/...) failed
● Explored 3 files (settings.py, sysbase.py, cor...)
… 7 more actions (4 reads, 3 commands) …
● Ran 5 commands (+2 · @' import json reg =... ×2)
● Explored 3 files (output...) (ctrl+o to expand)

▸ Thought for 12s
  SECTION 1: Reference website findings           
                                                  
  I fetched and inspected designed-to-            
  scale.vercel.app                                
  https://designed-to-scale.vercel.app/ directly  
  (HTTP 200, Vite SPA bundle /assets/index-       
  CYJ8TvT2.js and /assets/index-0cmmf6ek.css).    
  
  How it is structured and navigated
  
  • Three-pane interactive workspace (desktop at  
  >= 1200px wide and >= 560px tall):
      1. Left .sidebar: A folder-style curriculum 
      tree (.mod accordion buttons with aria-     
      expanded and nested .mod__lessons lists). At
      tablet (960–1199px) and stacked mobile (<   
      960px, data-layout="stack") sizes, .sidebar 
      collapses behind a .menu-btn slide-out      
      drawer with backdrop and close button.      
      2. Center .stage + .timeline: An interactive
      SVG diagram canvas (.stage__canvas, .stage- 
      svg) topped by a .stage__hud / .stage__tools
      bar (zoom, fullscreen, inline-card toggle)  
      and .stage__legend, paired with a .timeline 
      step scrubber below.                        
      3. Right .rail: A contextual .guide card    
      (Step n / total, chapter tag, plain-language
      title and copy, optional .changes "What     
      changed" bullets, optional .callout         
      tip/insight/warning, and prev/next button   
      Next: {short}) plus a .goals checklist card.
  • Responsive rules: Pre-paint detection sets    
  data-layout="desktop" | "tablet" | "stack".     
  Under 639px, secondary topbar controls hide;    
  when hover: none (touch devices), keyboard      
  shortcut hints (<kbd>←</kbd> <kbd>→</kbd>) hide 
  automatically.
  
  How it explains complex systems to non-technical
  visitors
  
  • Problem-first storytelling: Every walkthrough 
  starts with a concrete problem (chapter:        
  "problem", e.g., "Users say the shop feels      
  slow"), then steps through how the system solves
  it one beat at a time rather than dumping an    
  overwhelming static diagram all at once.        
  • Step-by-step state diffs: Moving from step k  
  to k+1 animates only the active request flow    
  (flows), updates only the relevant SVG nodes,   
  and shows a short .changes diff (What changed)  
  plus a .callout explaining why a rule or        
  tradeoff exists.
  • Keyboard & scrubbing UX: Visitors can step    
  with ← / → arrow keys, click any stop on the .  
  timeline scrubber, or play/pause/replay the flow.
  
  What AutoFlow should adapt vs. avoid            
  
  • Adapt:
      • Progressive step-through + live highlight 
      instead of showing 30 raw n8n nodes at once.
      • Three-part spatial pairing: Pillar/System 
      picker + Interactive visual flow canvas +   
      Plain-English step inspector ("What happens 
      here" / "Human check" / "Safety boundary") +
      Optional expandable "Under the hood"        
      technical drawer.
      • Problem-first framing: Start each system  
      with the everyday business pain and show how
      work enters, splits on decisions, pauses for
      human approval, and exits safely.           
      • Keyboard + reduced-motion + stacked mobile
      layout: Arrow-key stepping on desktop,      
      touch-friendly vertical timeline + card     
      inspector on phones.
  • Do not copy:
      • Do not copy designed-to-scale's visual    
      skin (#f4ebe0 parchment, JetBrains Mono,    
      tactile offset drop shadows, multi-hue      
      pastel folders, dark-mode toggle, 22-       
      language switcher, or fullscreen locking app
      shell). AutoFlow must stay inside           
      docs/website/DESIGN.md and                  
      website/assets/site.css (warm paper #f1f0ea,
      Archivo, ink #101b22, accent #176b8a, signal
      #a4491e, hairline rules, sticky site header,
      and footer).
  
  ──────
  SECTION 2: AutoFlow architecture explained      
  simply
  
  Inspecting
  autoflow_blueprint/install/registry.json,       
  autoflow_blueprint/blueprint/settings.py,       
  autoflow_blueprint/blueprint/sysbase.py,        
  autoflow_blueprint/blueprint/core.py, and all   
  149 workflow JSONs in
  autoflow_blueprint/workflows/ shows a clean two-
  layer architecture:
  
  1. Five Business Pillars (25 Systems, 127       
  workflows total):
      • Ordered strictly per
      autoflow_core/templates/00_engine_standards/
      pillar_framework_v1.md and                  
      docs/website/DESIGN.md: Marketing (MKT-1..5)
      -> Sales (SAL-1..5) -> Customer Support     
      (SUP-1..5) -> Finance & Documents (FIN-1..5)
      -> Operations (OPS-1..5).
      • Every system splits into MAIN workflows   
      (triggers/entrypoints that check Config and 
      Kill switch on?, build a standard ctx       
      context, and invoke the system's logic) and 
      SUB workflows (reusable business logic that 
      reads/writes records, evaluates rules or AI,
      pauses for human approval, sends messages,  
      alerts the team, and writes audit logs).    
  2. Shared CORE Layer (22 workflows: CORE MAIN 01 +
  CORE SUB 50..70):
      • Reusable building blocks shared across all
      25 systems—handling message normalization,  
      AI calls, rule-first classification, safe   
      template drafting, human approval (Wait     
      forms), outbound sending with safety        
      switches, calendar slots, document          
      reading/PDF generation, payment links, file 
      uploads, record matching, reporting, audio  
      transcription, social publishing, database  
      abstraction, run logging, and error alerting.
  3. Important Execution Truths:
      • No static same-port parallel fan-outs:    
      Checking all 149 workflow JSON graphs       
      confirms zero nodes split a single output   
      port into multiple simultaneous branches.   
      Concurrency happens through per-item        
      subworkflow execution (e.g., a daily batch  
      SUB reads all due records, splits them into 
      individual items, and runs a single-item SUB
      for each record) and alternate entrypoints  
      (MAIN vs ALT) triggered by different        
      channels.
      • Rules before AI: Almost every system uses 
      deterministic rules first (keywords, regexes,
      math in paise/integers, table lookups) and  
      calls the local/hosted AI model (CORE SUB   
      50) only when rules are ambiguous or free- 
      text extraction is needed—never letting AI
      invent prices, promises, or advice.
      • Safety switches everywhere: kill_switch
      stops every MAIN before work starts; dry_run
      and test_mode block real          
      emails/messages/posts; CORE SUB 55 holds    
      sensitive actions behind a human approval 
      form link; money never moves automatically.
  
  ──────
  SECTION 3: Five pillars — explain all 25 systems
  individually 
  
  Sources inspected:
  autoflow_blueprint/install/registry.json,       
  autoflow_blueprint/blueprint/mkt1.py–autoflow_bl
  ueprint/blueprint/ops5.py, and every JSON under 
  autoflow_blueprint/workflows/.
  
  Pillar 1: Marketing (MKT-1 to MKT-5)            
  
  MKT-1: Recordings into posts
  
  • Purpose: Turns long call recordings, podcasts,
  or talks into ready-to-approve social posts     
  without inventing quotes.
  • Trigger: MKT1 MAIN 01 New Recording via web   
  upload form (formTrigger) or Test webhook.      
  • Input: Recording metadata (title, speaker)    
  plus audio/video file (or pre-segmented         
  transcript in test mode).
  • Processing: Checks mkt_posts to ensure the    
  recording has not already been processed ->     
  transcribes audio with timestamps (CORE SUB 68) 
  -> fetches mkt_brand_rules (CORE SUB 63) ->     
  scores transcript segments by rules and         
  optionally asks AI to pick strong moments ->    
  runs MKT1 SUB 11 Draft One Post once per chosen 
  moment (wraps verbatim quote + timestamp in     
  owner template -> runs brand check MKT3 SUB 10 -
  > asks owner approval CORE SUB 55 -> saves post 
  to mkt_posts) -> logs run (CORE SUB 62).        
  • Decisions: Kill switch on? [If]; Use the      
  model? [If] (CORE SUB 50 vs rules-only); Any    
  moments? [If] (draft each moment vs skip).      
  • Subworkflows: MKT1 SUB 10, MKT1 SUB 11, MKT3  
  SUB 10, CORE SUB 50, CORE SUB 55, CORE SUB 62,  
  CORE SUB 63, CORE SUB 68.
  • Human involvement: Owner uploads the recording
  and must approve/edit/reject every drafted post 
  (CORE SUB 55, carrying any brand-check warnings 
  on the approval card).
  • Output: Rows saved in mkt_posts (approved or  
  rejected) and check history in mkt_checks, plus 
  core_run_log.
  • Exceptions: Repeat uploads add zero duplicate 
  drafts; if no transcription service is          
  configured, CORE SUB 68 returns an error; empty
  moments exit cleanly and log. 
  • Safety boundaries: Never posts to social      
  channels; quotes are locked to whole transcript
  segments so the speaker's words cannot be 
  fabricated. 
  
  MKT-2: Posts scheduled
  
  • Purpose: Publishes already-approved social    
  posts at the right time per channel while 
  respecting gaps, daily caps, and duplicate    
  protection.
  • Trigger: MKT2 MAIN 01 Posting Run on a 15-
  minute scheduleTrigger (plus Test webhook).
  • Input: Approved rows in mkt_posts, channel 
  windows/caps/recent history in Config.
  • Processing: Lists mkt_posts (CORE SUB 63) -> 
  selects at most the next eligible approved post 
  per channel inside its time window, past today's
  scheduled minute, respecting gap and daily cap -
  > holds any post that is a near copy of a recent
  post (held_similar) -> publishes due post via 
  CORE SUB 69 -> updates post status (posted with
  serial/link or failed) -> alerts owner (CORE SUB
  61) on failures or held posts -> logs run (CORE 
  SUB 62).
  • Decisions: Kill switch on? [If]; Anything to
  post? [If] (publish vs skip to held-check/log).
  • Subworkflows: MKT2 SUB 10, CORE SUB 61, CORE 
  SUB 62, CORE SUB 63, CORE SUB 69.
  • Human involvement: Only posts previously
  marked approved (with approved_by) can run; 
  owner must review held_similar or failed alerts.
  • Output: Updated mkt_posts (posted, serial, url,
  posted_at, or failed/held_similar), team alert,
  core_run_log.
  • Exceptions: Platform format violations (e.g., 
  Instagram missing media or containing a link)
  are refused by CORE SUB 69 and alerted; near-
  duplicate posts are held rather than sent.
  • Safety boundaries: Never publishes unapproved
  drafts; in dry_run or test_mode, returns pretend
  IDs; live platform HTTP calls in CORE SUB 69 
  stay switched off until credentials exist.
  
  MKT-3: Brand check on every draft 
  
  • Purpose: Checks any social or newsletter draft
  against the client's brand rules and returns 
  exact word-level fixes. 
  • Trigger: MKT3 MAIN 01 Check via paste-a-draft
  formTrigger or Test webhook; also called      
  directly by MKT-1 and MKT-4. 
  • Input: Draft text, channel, draft_key,        
  has_image, alt_text. 
  • Processing: Loads mkt_brand_rules (CORE SUB   
  63) -> evaluates fixed rules (banned words,
  required lines, risky claims, names/spellings,
  character length, link/hashtag limits, alt text,
  shouting/!) -> optionally asks AI about
  tone/claims (CORE SUB 50, keeping only flags
  that quote words actually in the draft) -> saves
  result to mkt_checks.
  • Decisions: Kill switch on? [If]; Ask the 
  model? [If] (settings.brand.use_model on vs 
  rules-only). 
  • Subworkflows: MKT3 SUB 10, CORE SUB 50, CORE  
  SUB 63.
  • Human involvement: Owner/editor reviews       
  returned issues and exact suggested fixes
  ("change X to Y").
  • Output: Pass/issue report (issues with quoted 
  text and fix) and a saved row in mkt_checks. 
  • Exceptions: Unquoted AI flags are dropped; per
  autoflow_blueprint/STATUS.md, MKT-1 and MKT-4   
  default to rules-only mode until a larger model 
  or client rule list is approved.
  • Safety boundaries: Read/check only—never edits
  posts automatically and never publishes.        
  
  MKT-4: Newsletter drafted
  
  • Purpose: Compiles a monthly newsletter draft  
  strictly from real business material so nothing 
  is invented to fill space.
  • Trigger: MKT4 MAIN 01 Monthly Draft (1st of   
  each month scheduleTrigger) and MKT4 MAIN 02 Add
  an Update (formTrigger to record
  wins/launches/events).
  • Input: Period updates added via MKT4 MAIN 02, 
  plus existing rows in mkt_posts, mkt_updates,   
  and common questions from sup_tickets.          
  • Processing: MKT4 MAIN 02 saves updates to     
  mkt_updates (MKT4 SUB 11 -> CORE SUB 63). MKT4  
  MAIN 01 reads mkt_posts, mkt_updates, and       
  sup_tickets -> builds template draft (no AI     
  invention) -> checks every URL via HTTP (Open   
  the link) and strips/lists broken links -> runs 
  brand check (MKT3 SUB 10) -> emails draft +     
  subject options to the owner only (CORE SUB 56) 
  -> saves draft to mkt_newsletters.
  • Decisions: Kill switch on? [If]; Check on the 
  web? [If] (live HTTP check vs pre-supplied test 
  link statuses).
  • Subworkflows: MKT4 SUB 10, MKT4 SUB 11, MKT3  
  SUB 10, CORE SUB 56, CORE SUB 63.
  • Human involvement: Owner enters milestone     
  updates (MKT4 MAIN 02), reviews the emailed     
  draft, picks a subject line, and sends it from  
  their own email tool.
  • Output: Saved rows in mkt_updates and         
  mkt_newsletters, plus email draft sent to the   
  owner.
  • Exceptions: If the month has no material,     
  skips creating a newsletter; broken links are   
  removed from the body and listed separately. 
  • Safety boundaries: Never sends a newsletter to
  the subscriber list and never uses an LLM to    
  invent news.
  
  MKT-5: One performance report
  
  • Purpose: Sends the owner a consistent monthly 
  marketing report comparing metrics against the 
  prior period with best/worst posts and verified 
  observations. 
  • Trigger: MKT5 MAIN 01 Monthly Report (2nd of
  each month scheduleTrigger, plus Test webhook).
  • Input: Rows in mkt_metrics (MAIN: written from
  MKT-2 or CSV exports; ALT             
  Graph/Analytics/YouTube/LinkedIn API pulls are  
  not built yet) and sal_leads.
  • Processing: Fetches mkt_metrics and sal_leads 
  (CORE SUB 63) -> computes current vs prior
  period totals, best/worst post, and leads by    
  source -> formats text + HTML report via CORE
  SUB 67 -> optionally asks AI (CORE SUB 50) for 3
  observations and verifies each observation cites
  a real number from the report (replacing invalid
  ones with fixed rule-based observations) ->    
  emails report (CORE SUB 56) and alerts owner    
  (CORE SUB 61) -> logs run (CORE SUB 62). 
  • Decisions: Kill switch on? [If]; Use the     
  model? [If] (CORE SUB 50 vs fixed observations
  only).
  • Subworkflows: MKT5 SUB 10, CORE SUB 50, CORE
  SUB 56, CORE SUB 61, CORE SUB 62, CORE SUB 63,
  CORE SUB 67.
  • Human involvement: Owner receives and reads
  the report to decide next month's actions.
  • Output: Emailed HTML/text report, owner alert,
  core_run_log. 
  • Exceptions: Any AI observation that omits a
  real report number or gets direction wrong falls
  back to deterministic observations.
  • Safety boundaries: Cannot invent metrics; ALT
  external social analytics APIs are not wired yet.
  ──────
  Pillar 2: Sales (SAL-1 to SAL-5)
  
  SAL-1: Enquiry desk 
  
  • Purpose: Captures every inbound sales enquiry,
  saves/matches the lead, classifies      
  intent/urgency/missing details, drafts a safe 
  reply, and sends a daily scorecard.
  • Trigger: SAL1 MAIN 01 (web form) + ALT      
  entrypoints SAL1 MAIN 02 (IMAP email), SAL1 MAIN
  04 (WhatsApp Cloud API webhook), SAL1 MAIN 05
  (generic JSON webhook); plus SAL1 MAIN 03 Daily 
  Scorecard (daily 9:00 scheduleTrigger).
  • Input: Sender contact info, channel, message
  text, optional service selection.
  • Processing: Normalizes channel payload (CORE 
  SUB 51) -> matches/creates lead in sal_leads and
  saves message in sal1_enquiries (CORE SUB 52) ->
  classifies intent/urgency/missing details (CORE
  SUB 53) -> routes along one of 4 branches ->   
  drafts reply (CORE SUB 54) -> optional approval
  (CORE SUB 55) -> sends reply (CORE SUB 56) -> 
  updates sal1_enquiries (CORE SUB 63) -> alerts
  team (CORE SUB 61) -> logs run + decision (CORE
  SUB 62). Separately, SAL1 MAIN 03 reads        
  sal1_enquiries daily and posts counts/reply-time
  metrics via CORE SUB 61.
  • Decisions: Kill switch on? [If]; Which path? 
  [Switch] (4 paths: Log only for spam/auto- 
  reply/empty, Prepare support alert for existing 
  customer, Fixed acknowledgement for simple/non- 
  approval path, Draft reply for normal/high- 
  urgency/price/advice); Needs approval? [If]   
  (price/advice questions, unapproved acks, or    
  low-confidence drafts go to CORE SUB 55). 
  • Subworkflows: SAL1 SUB 10, CORE SUB 51, CORE  
  SUB 52, CORE SUB 53, CORE SUB 54, CORE SUB 55, 
  CORE SUB 56, CORE SUB 61, CORE SUB 62, CORE SUB
  63.
  • Human involvement: CORE SUB 55 requires       
  approval for pricing/advice replies (and by 
  default auto_send_simple_ack: false holds all 
  replies until turned on); team handles        
  urgent/existing-customer alerts. 
  • Output: Updated sal_leads & sal1_enquiries,
  customer reply on originating channel, team 
  alert, daily scorecard, core_run_log +    
  core_decision_log. 
  • Exceptions: Auto-replies/spam are logged 
  without replying; LLM failures fall back to
  unknown classification + fixed template reply. 
  • Safety boundaries: Never quotes prices, gives
  professional advice, or promises appointment 
  slots automatically (CORE SUB 54 strips/replaces
  risky LLM output).
  
  SAL-2: First meeting booked
  
  • Purpose: Replaces back-and-forth scheduling 
  with 2–3 real free time slots, handles double- 
  booking races safely, and confirms bookings in
  writing.
  • Trigger: SAL2 MAIN 01 Offer Slots (owner    
  formTrigger or invoked by SUP-3/OPS-2); SAL2 
  MAIN 02 Slot Picked (customer clicks a tokenized
  slot webhook link). 
  • Input: Lead details (name, email, service,   
  owner) for MAIN 01; one-time token for MAIN 02. 
  • Processing:
      • Offer (SAL2 SUB 10): Finds free slots    
      inside working hours (CORE SUB 58) -> 
      generates per-slot crypto tokens and saves
      offered rows in sal_bookings (CORE SUB 63) -
      > drafts offer (CORE SUB 54) -> approval
      (CORE SUB 55) -> sends slot links (CORE SUB 
      56).
      • Book (SAL2 SUB 11): Looks up offer token -
      > re-checks calendar availability (CORE SUB
      58) -> saves booking -> re-reads     
      sal_bookings to check who won any concurrent
      click race -> closes sibling offered tokens 
      -> drafts/approves/sends confirmation (CORE 
      SUB 54/55/56) -> alerts team (CORE SUB 61) -
      > returns HTML confirmation page (Respond to
      Webhook).
  • Decisions: Kill switch on? [If]; Slots and an 
  email? [If] (alert team if none); Offer still   
  open? [If]; Slot free? [If]; Lost the race? [If]
  (if another lead took it first, marks taken and 
  automatically calls SAL2 SUB 10 to offer new    
  times); Answer a link? [If] (HTML page vs JSON).
  • Subworkflows: SAL2 SUB 10, SAL2 SUB 11, CORE  
  SUB 54, CORE SUB 55, CORE SUB 56, CORE SUB 58,  
  CORE SUB 61, CORE SUB 62, CORE SUB 63.          
  • Human involvement: Person approves sending the
  slot offer (CORE SUB 55) and booking            
  confirmation (unless bypassed by config); team  
  is alerted if zero slots exist.
  • Output: Rows in sal_bookings (later read by   
  SUP-3 for reminders), emailed slot
  links/confirmations, HTML confirmation/re-offer 
  page.
  • Exceptions: Expired/invalid tokens are        
  rejected cleanly; race-condition losers         
  automatically get fresh slot options.           
  • Safety boundaries: Never double-books a slot; 
  always enforces working hours, buffer minutes,  
  and daily booking caps.
  
  SAL-3: Follow-up of quiet leads
  
  • Purpose: Follows up with silent leads on days 
  2, 5, 10, and a polite closing note on day      
  21—referencing their own requested service—and  
  stops immediately on reply, booking, or opt-out.
  • Trigger: SAL3 MAIN 01 Follow-up Run (every    
  working morning scheduleTrigger, plus Test      
  webhook).
  • Input: Records from sal_leads, sal_bookings,  
  and sal1_enquiries.
  • Processing: Checks business hours/holidays -> 
  reads leads, bookings, and enquiries (CORE SUB  
  63) -> calls CORE SUB 57 Due Check
  (calendar_days mode [2, 5, 10, 21]) to split 
  leads into due, stopped (replied/booked/opted
  out), waiting, or escalated -> loops per due   
  lead via SAL3 SUB 11 (fills owner's step      
  template via CORE SUB 54 -> CORE SUB 55 approval
  -> CORE SUB 56 send -> updates sal_leads -> if 
  closing day 21, closes lead and alerts owner via
  CORE SUB 61) -> saves stop statuses -> logs run
  (CORE SUB 62).
  • Decisions: Kill switch on? [If]; Working time?
  [If]; Anyone due? [If]; Closed now? [If] (notify
  owner after final touch). 
  • Subworkflows: SAL3 SUB 10, SAL3 SUB 11, CORE  
  SUB 54, CORE SUB 55, CORE SUB 56, CORE SUB 57, 
  CORE SUB 61, CORE SUB 62, CORE SUB 63. 
  • Human involvement: A person approves every 
  individual follow-up message (CORE SUB 55)
  before sending; owner receives one alert line   
  when a lead closes after day 21.
  • Output: Follow-up messages sent, updated      
  followup_step/stop_reason in sal_leads, owner   
  alert, core_run_log.
  • Exceptions: Non-working days/holidays exit   
  early; unknown/new replies (last_inbound_at     
  updated by SAL-1) or bookings stop the sequence
  before sending. 
  • Safety boundaries: Never runs on       
  holidays/outside hours, never exceeds max
  touches, never chases after a reply, booking, or
  opt-out.
  
  SAL-4: Quotes and proposals
  
  • Purpose: Builds exact, versioned quotes      
  strictly from the client's price list (handling
  minimums, bundles, rush, travel, GST, rounding),
  serves an online quote page, and triggers 
  invoicing + onboarding upon acceptance.
  • Trigger: SAL4 MAIN 01 Make Quote (owner      
  formTrigger), SAL4 MAIN 02 Accept (customer
  acceptance formTrigger), SAL4 MAIN 03 View Quote
  (webhook link). 
  • Input: Requested line 
  items/quantities/discount (MAIN 01); one-time
  quote token (MAIN 02/MAIN 03).
  • Processing: 
      • Make Quote (SAL4 SUB 10): Loads     
      sal_price_list, sal_quotes, sal_leads (CORE
      SUB 63) -> calculates exact totals in paise
      (integers) -> if all items exist, generates 
      letterhead HTML/PDF (CORE SUB 64), creates
      accept token + advance pay link (CORE SUB
      65), drafts message (CORE SUB 54), requires
      approval (CORE SUB 55, flagging discounts 
      above limit for owner), sends (CORE SUB 56),
      saves versioned quote in sal_quotes. 
      • View (SAL4 SUB 12): Renders HTML quote 
      page via CORE SUB 64. 
      • Accept (SAL4 SUB 11): Validates token 
      matches latest sent valid version -> marks
      quote accepted, marks lead customer, creates
      a pending invoice row in fin_invoices (for  
      Finance/FIN-1), triggers cross-pillar 
      handoff to OPS2 SUB 10 Start Onboarding, 
      alerts owner (CORE SUB 61).
  • Decisions: Kill switch on? [If]; All items on 
  the list? [If] (if missing item, stops and   
  alerts owner); Accepted? [If]; Answer a link?  
  [If].
  • Subworkflows: SAL4 SUB 10, SAL4 SUB 11, SAL4 
  SUB 12, OPS2 SUB 10, CORE SUB 54, CORE SUB 55,
  CORE SUB 56, CORE SUB 61, CORE SUB 62, CORE SUB 
  63, CORE SUB 64, CORE SUB 65. 
  • Human involvement: Owner enters quote request,
  must approve every quote (especially high 
  discounts), and gets alerted on unpriced items
  or acceptances. 
  • Output: Versioned sal_quotes row, HTML/PDF
  quote, fin_invoices row, ops_onboarding record  
  via OPS-2, owner alert.
  • Exceptions: Unlisted items immediately abort 
  pricing and alert the owner (nothing is guessed);
  accepting an older/superseded quote version is 
  refused. 
  • Safety boundaries: Never invents prices or 
  discounts; AI is never used for math; payments 
  are only linked, never auto-charged. 
  
  SAL-5: Outbound to a clean list
  
  • Purpose: Filters uploaded company CSVs against
  existing leads/opt-outs, sends low-volume daily
  outreach quoting a real sentence from each 
  company's website, and enforces permanent opt- 
  outs.
  • Trigger: SAL5 MAIN 01 Upload List        
  (formTrigger), SAL5 MAIN 02 Daily Outreach 
  (weekdays 10:05 scheduleTrigger), SAL5 MAIN 03 
  Opt Out (formTrigger/webhook). 
  • Input: CSV file or rows (MAIN 01);    
  email/domain stop request (MAIN 03).
  • Processing: 
      • Import (SAL5 SUB 10): Parses CSV -> 
      filters by trade/city/headcount/email ->
      deduplicates against sal_leads,      
      sal_prospects, and sal_optouts -> saves 
      new/skipped rows with reasons (CORE SUB 63).
      • Outreach (SAL5 SUB 11 -> SAL5 SUB 12 per 
      prospect): Picks eligible prospects within  
      daily cap (follow-ups first) -> fetches 
      company website via HTTP (Open the website)
      -> extracts one real sentence -> skips if no
      verifiable fact is found -> asks person 
      approval (CORE SUB 55) -> sends (CORE SUB   
      56) -> updates sal_prospects.
      • Opt Out (SAL5 SUB 13): Records email and
      non-free company domain in sal_optouts and 
      marks matching sal_prospects opted out.
  • Decisions: Kill switch on? [If]; Which file?
  [Switch] (CSV vs request rows); Anyone today?
  [If]; Fetch the site? [If]; Anything to send?
  [If] (no fact on website = skip sending). 
  • Subworkflows: SAL5 SUB 10, SAL5 SUB 11, SAL5  
  SUB 12, SAL5 SUB 13, CORE SUB 55, CORE SUB 56, 
  CORE SUB 62, CORE SUB 63.
  • Human involvement: Every single outbound    
  message must pass CORE SUB 55 human approval    
  before CORE SUB 56 sends it. 
  • Output: Filtered sal_prospects, permanent
  sal_optouts, approved outbound emails,    
  core_run_log. 
  • Exceptions: Unreachable websites or pages with
  no concrete fact automatically skip sending; 
  duplicate/lead/opted-out rows are logged as
  skipped.
  • Safety boundaries: No LinkedIn scraping, no
  bought/unverified sends without a quoted site   
  fact, strict daily cap, permanent domain-wide
  opt-out, max one follow-up.
  ──────
  Pillar 3: Customer Support (SUP-1 to SUP-5)
  
  SUP-1: Status questions answered 
  
  • Purpose: Answers "where is my order / booking
  / project?" strictly from live operational 
  records, asks which item when ambiguous, and
  escalates gaps to the owner.
  • Trigger: SUP1 MAIN 01 Status Question (handoff
  webhook from SUP-2, plus Test webhook).
  • Input: Customer email/ID, message text, ticket
  ID.                                             
  • Processing: Reads ops_orders, sal_bookings,   
  ops_projects, and ops_tasks (CORE SUB 63) ->    
  matches explicit reference number or customer's 
  active items -> routes via 3-way switch: if     
  multiple items and no number, drafts            
  clarification (Ask which one); if 1 clear, non- 
  stale record, formats answer (CORE SUB 54) ->   
  optional approval (CORE SUB 55) -> sends (CORE  
  SUB 56) -> updates sup_tickets; if              
  missing/stale/late with no new date, alerts     
  ticket owner (CORE SUB 61) -> logs run (CORE SUB
  62).                                            
  • Decisions: Kill switch on? [If]; Answer, ask  
  or owner? [Switch] (answer from record | ask    
  which item | escalate to owner).                
  • Subworkflows: SUP1 SUB 10, CORE SUB 54, CORE  
  SUB 55, CORE SUB 56, CORE SUB 61, CORE SUB 62,  
  CORE SUB 63.                                    
  • Human involvement: Owner receives escalation  
  alerts for stale/late/missing records; optional 
  approval gate before sending (CORE SUB 55).     
  • Output: Grounded customer reply or owner alert,
  updated sup_tickets, core_run_log.              
  • Exceptions: Late orders with no               
  new_expected_at or stale records never guess a  
  delivery date—they alert the ticket owner.      
  • Safety boundaries: Facts, dates, and tracking 
  links come exclusively from database rows; never
  fabricates ETAs.                                
                                                  
  SUP-2: Messages sorted and routed               
                                                  
  • Purpose: Triages every incoming support       
  message by topic and urgency, assigns an owner  
  by skill and workload, sets an SLA reply-by     
  clock, sends acknowledgement, and hands off     
  status/return cases.                            
  • Trigger: SUP2 MAIN 01 Support Intake          
  (formTrigger, forwarded webhook, ALT inbox);    
  SUP2 MAIN 02 Reply Clock (every 15m             
  scheduleTrigger); SUP2 MAIN 03 Replied (owner   
  formTrigger).                                   
  • Input: Support message (MAIN 01); ticket ID   
  when owner replies (MAIN 03).                   
  • Processing:                                   
      • Triage (SUP2 SUB 10): Normalizes (CORE SUB
      51) -> matches customer (CORE SUB 52) ->    
      rules check topic/urgency (Clear by rules?) 
      with AI fallback (CORE SUB 50) -> attaches  
      to existing open ticket on same topic or    
      assigns new owner by skill + least open load
      -> sets reply_by SLA -> saves sup_tickets ->
      drafts/approves/sends ack (CORE SUB         
      54/55/56) -> if urgent, alerts owner        
      immediately (CORE SUB 61) -> optional cross-
      system handoff (Which system?) to SUP1 SUB  
      10 (status) or SUP4 SUB 10 (returns) -> logs
      (CORE SUB 62).                              
      • Clock (SUP2 SUB 11): Checks open tickets  
      every 15m; warns owner before SLA deadline  
      and alerts team once missed.                
      • Replied (SUP2 SUB 12): Records            
      first_reply_at to stop SLA alerts.          
  • Decisions: Kill switch on? [If]; Clear by     
  rules? [If]; Ask a person? [If] (ack approval); 
  Which system? [Switch] (No hand-over | SUP-1 |  
  SUP-4, controlled by settings.triage.handoff).  
  • Subworkflows: SUP2 SUB 10, SUP2 SUB 11, SUP2  
  SUB 12, SUP1 SUB 10, SUP4 SUB 10, CORE SUB 50.. 
  56, CORE SUB 61..63.                            
  • Human involvement: Support agents handle      
  tickets and mark first reply (MAIN 03); urgent  
  alerts notify owners immediately;               
  acknowledgements can require CORE SUB 55        
  approval.                                       
  • Output: Ticket rows in sup_tickets, customer  
  acknowledgement, urgent/SLA alerts, optional    
  handoff execution, core_run_log.                
  • Exceptions: Repeated messages on the same     
  topic merge into the open ticket thread instead 
  of creating duplicates; urgent cues bypass low- 
  priority queue.                                 
  • Safety boundaries: Triage never tries to solve
  complex/risky cases itself; SLA alerts fire once
  per stage per ticket.                           
                                                  
  SUP-3: Reminders and rescheduling               
                                                  
  • Purpose: Sends 24-hour and 2-hour booking     
  reminders with prep notes and one-click         
  confirm/change/cancel actions, respects quiet   
  hours, rebooks via SAL-2, and tracks attendance.
  • Trigger: SUP3 MAIN 01 Reminder Run (every 15m 
  scheduleTrigger), SUP3 MAIN 02 Customer Answer  
  (link click webhook or text reply webhook), SUP3
  MAIN 03 Visit Outcome (owner formTrigger).      
  • Input: Active rows in sal_bookings; customer  
  token or reply text (MAIN 02); attended/no-show 
  selection (MAIN 03).                            
  • Processing:                                   
      • Reminder Run (SUP3 SUB 10 -> SUP3 SUB 13  
      per due booking): Checks CORE SUB 57        
      (hours_before mode with quiet hours) -> for 
      each due booking, generates answer token,   
      drafts reminder with prep notes +           
      confirm/change/cancel links (CORE SUB 54),  
      runs CORE SUB 55 (unless auto_send: true),  
      sends (CORE SUB 56), saves sent timestamp.  
      • Handle Answer (SUP3 SUB 11): Matches      
      booking -> parses link or fixed word rules  
      (What do they want?) -> confirms, calls SAL2
      SUB 10 to offer new slots (keeping old      
      booking until new slot is picked), cancels  
      slot & alerts team (CORE SUB 61), or routes 
      unclear text to a person -> replies with    
      HTML page if clicked.                       
      • Outcome (SUP3 SUB 12): Marks attended or  
      no_show.                                    
  • Decisions: Kill switch on? [If]; Anyone due?  
  [If]; Ask a person? [If]; What do they want?    
  [Switch] (5 paths: confirm | change | cancel |  
  unclear -> person | nothing); Answer a link?    
  [If].                                           
  • Subworkflows: SUP3 SUB 10..13, SAL2 SUB 10,   
  CORE SUB 54..57, CORE SUB 61..63.               
  • Human involvement: Owner approves reminders   
  (unless auto_send enabled), handles unclear text
  replies, and logs post-visit attendance (MAIN   
  03).                                            
  • Output: Updated sal_bookings, reminders, re-  
  offered slots via SAL-2, HTML response page,    
  team alerts.                                    
  • Exceptions: Cancelled visits are skipped;     
  quiet hours hold reminders; unclear wording     
  never guesses "cancel" (uses rules, not LLM).   
  • Safety boundaries: Never cancels an existing  
  booking on a reschedule request until a         
  replacement slot is actually booked; never sends
  reminders during quiet hours.                   
                                                  
  SUP-4: Returns and refunds checked              
                                                  
  • Purpose: Evaluates return/refund requests     
  against written policy rules (window, item type,
  reason, photo proof), requests missing photos,  
  and creates Finance refund requests only after  
  human approval.                                 
  • Trigger: SUP4 MAIN 01 Return Request (form or 
  SUP-2 handoff webhook); SUP4 MAIN 02 Photo      
  Upload (customer upload formTrigger).           
  • Input: Order ID, customer email, item, reason 
  text; uploaded proof photos (MAIN 02 via token).
  • Processing:                                   
      • Check Return (SUP4 SUB 10): Loads         
      ops_orders and sup_returns -> applies       
      written policy rules (What next?) -> if     
      missing proof photo, generates token +      
      upload link (CORE SUB 66) and drafts photo  
      request; if clear, prepares recommendation  
      (return_refund, exchange, partial_refund, or
      refuse); if unclear/late-fault, alerts      
      person with exact open question (CORE SUB   
      61) -> drafts reply (CORE SUB 54) ->        
      mandatory human approval (CORE SUB 55) -> if
      approved refund, writes fin_refund_requests 
      row (status: 'requested') -> sends reply    
      (CORE SUB 56) -> updates sup_returns.       
      • Photo Upload (SUP4 SUB 11): Validates     
      token -> saves files (CORE SUB 66) -> re-   
      runs SUP4 SUB 10 with photo attached.       
  • Decisions: Kill switch on? [If]; What next?   
  [Switch] (Recommend | Make a token | Question   
  for a person); Link valid? [If].                
  • Subworkflows: SUP4 SUB 10, SUP4 SUB 11, CORE  
  SUB 54, CORE SUB 55, CORE SUB 56, CORE SUB 61,  
  CORE SUB 62, CORE SUB 63, CORE SUB 66.          
  • Human involvement: A person decides every     
  return/refund case and approves every reply     
  (CORE SUB 55); unclear cases go straight to a   
  team member.                                    
  • Output: sup_returns case record,              
  fin_refund_requests row for Finance, photo      
  upload link/files, customer reply.              
  • Exceptions: Duplicate requests on an open case
  attach as pointers rather than blocking;        
  expired/invalid photo tokens are refused.       
  • Safety boundaries: Zero money moves           
  automatically; never triggers a payout (Finance 
  handles execution from fin_refund_requests).    
                                                  
  SUP-5: Feedback and reviews                     
                                                  
  • Purpose: Collects post-completion customer    
  ratings with a neutral public review link, opens
  support tickets for low scores, and drafts      
  replies to public reviews for approval.         
  • Trigger: SUP5 MAIN 01 Ask Run (working morning
  scheduleTrigger), SUP5 MAIN 02 Rating (customer 
  rating formTrigger), SUP5 MAIN 03 Review Replies
  (new public review webhook).                    
  • Input: Completed sal_bookings, ops_orders,    
  ops_projects (MAIN 01); customer score + comment
  (MAIN 02); public review text/rating (MAIN 03). 
  • Processing:                                   
      • Ask Run (SUP5 SUB 10 -> SUP5 SUB 11 per   
      customer): Checks working day -> finds work 
      completed 1 day ago not asked within        
      cooldown gap -> generates unique rating     
      token + includes same public review link for
      all customers -> drafts/approves/sends ask  
      (CORE SUB 54/55/56) -> writes sup_feedback. 
      • Save Rating (SUP5 SUB 12): Validates token
      -> assigns comment theme by rules -> saves  
      sup_feedback -> if score is low, creates a  
      ticket in sup_tickets (SUP-2) and alerts    
      owner (CORE SUB 61).                        
      • Reply to Review (SUP5 SUB 13): Drafts     
      reply from template (CORE SUB 54) ->        
      mandatory approval (CORE SUB 55) -> posts to
      Google Business Profile (Post for real? ALT 
      HTTP node) or saves draft.                  
  • Decisions: Kill switch on? [If]; Working time?
  [If]; Anyone? [If]; Ask a person? [If]; Valid?  
  [If]; Approved? [If]; Post for real? [If].      
  • Subworkflows: SUP5 SUB 10..13, CORE SUB 54,   
  CORE SUB 55, CORE SUB 56, CORE SUB 61, CORE SUB 
  62, CORE SUB 63.                                
  • Human involvement: Optional approval on asks; 
  owner handles low-score tickets; mandatory human
  approval (CORE SUB 55) before posting any public
  review reply.                                   
  • Output: sup_feedback, sup_reviews, low-score  
  rows in sup_tickets, approved public replies.   
  • Exceptions: Customers already asked inside the
  configured cooldown gap are skipped; invalid    
  rating tokens are rejected.                     
  • Safety boundaries: Never filters out unhappy  
  customers from receiving the public review link 
  (policy compliant); never posts a public review 
  reply without approval.                         
  ──────                                          
  Pillar 4: Finance & Documents (FIN-1 to FIN-5)  
                                                  
  FIN-1: Overdue invoices chased                  
                                                  
  • Purpose: Sends staged invoice reminders (-5, 0,
  +3, +7, +15 days) with exact balances and       
  payment links, pauses on promises/disputes, and 
  escalates to a phone call at +30.               
  • Trigger: FIN1 MAIN 01 Invoice Chase (working  
  morning scheduleTrigger); FIN1 MAIN 02 Customer 
  Reply (reply text webhook).                     
  • Input: Rows in fin_invoices; customer reply   
  {from, text} (MAIN 02).                         
  • Processing:                                   
      • Chase Run (FIN1 SUB 10 -> FIN1 SUB 11 per 
      due invoice): Checks working day -> lists   
      fin_invoices, skipping paid, promised, and  
      disputed -> CORE SUB 57 (calendar_days,     
      catch_up: 'latest') picks today's due stage 
      -> for each due invoice, FIN1 SUB 11 checks 
      A call?: if +30, alerts owner to phone (CORE
      SUB 61) without messaging customer;         
      otherwise gets pay link (CORE SUB 65), fills
      template (CORE SUB 54), asks approval (CORE 
      SUB 55), sends (CORE SUB 56), updates       
      fin_invoices and fin_reminder_log.          
      • Read Reply (FIN1 SUB 12): Fixed rules     
      classify reply into dispute (stop chase +   
      alert owner), "paid" (alert owner to verify),
      promise with date (pause until date), or    
      unclear (hand to person).                   
  • Decisions: Kill switch on? [If]; Working time?
  [If]; Anyone due? [If]; A call? [If] (+30 owner 
  call vs message); What did they say? [Switch] (4
  reply outcomes).                                
  • Subworkflows: FIN1 SUB 10, FIN1 SUB 11, FIN1  
  SUB 12, CORE SUB 54..57, CORE SUB 61..63, CORE  
  SUB 65.                                         
  • Human involvement: A person approves each     
  reminder note (CORE SUB 55), makes the +30 call,
  checks "paid" claims, and handles               
  disputes/unclear replies.                       
  • Output: Updated fin_invoices, fin_reminder_log,
  payment-linked reminder messages, owner alerts. 
  • Exceptions: Invoices discovered late skip     
  earlier stages and get today's appropriate stage
  (catch_up: 'latest'); paid/promised/disputed    
  invoices are never chased.                      
  • Safety boundaries: Never threatens, never     
  moves money, and never calls LLM to parse       
  payment replies (fixed rules prevent misreading 
  a dispute).                                     
                                                  
  FIN-2: Bills and receipts entered               
                                                  
  • Purpose: Extracts and validates supplier bills
  (GSTIN check digit, tax math, duplicates, MSME  
  payment deadlines), codes accounts, gates high- 
  value bills for approval, and exports accounting
  CSVs.                                           
  • Trigger: FIN2 MAIN 01 Bill Upload             
  (formTrigger), ALT FIN2 MAIN 02 Bills Inbox     
  (IMAP mailbox, off until credentialed), FIN2    
  MAIN 03 Export (Monday scheduleTrigger).        
  • Input: Uploaded or emailed PDF bill files.    
  • Processing:                                   
      • Receive & Enter (FIN2 SUB 10 -> FIN2 SUB  
      11 per bill): Saves files (CORE SUB 66) ->  
      extracts PDF text -> FIN2 SUB 11 parses     
      fields with rules first (All found by       
      rules?), calling CORE SUB 59 (AI) only if   
      bill no/date/total missing -> matches       
      fin_suppliers for usual ledger account +    
      MSME 15/45-day due date -> validates GSTIN, 
      totals, and duplicates against fin_bills -> 
      if total exceeds limit, asks approver (CORE 
      SUB 55) -> saves bill as draft/needs_review 
      -> alerts on failed checks (CORE SUB 61).   
      • Export (FIN2 SUB 12): Exports unexported  
      draft/approved bills to client books CSV    
      (Write the file?), marks exported, notifies 
      owner.                                      
  • Decisions: Kill switch on? [If]; All found by 
  rules? [If]; Needs the approver? [If]; Write the
  file? [If] (skip file write in test/dry-run).   
  • Subworkflows: FIN2 SUB 10, FIN2 SUB 11, FIN2  
  SUB 12, CORE SUB 55, CORE SUB 59, CORE SUB 61,  
  CORE SUB 62, CORE SUB 63, CORE SUB 66.          
  • Human involvement: Approver signs off bills   
  above limit (CORE SUB 55); accountant codes new 
  suppliers, inspects image-only scans or failed  
  math/GSTIN/duplicate checks, and manually       
  imports the Monday CSV into accounting software.
  • Output: Rows in fin_bills, saved files, weekly
  export CSV, team alerts.                        
  • Exceptions: Image-only scans with no          
  extractable text, duplicate bills, non-bills    
  (quotes/pro-formas), and math mismatches are    
  flagged needs_review and alerted to a person.   
  • Safety boundaries: Never pays bills and never 
  posts directly into accounting ledgers          
  automatically.                                  
                                                  
  FIN-3: Missing documents chased                 
                                                  
  • Purpose: Sends personalized monthly/period    
  client document checklists, verifies uploaded   
  files (document type, period, readability, no   
  password lock), chases only missing items, and  
  escalates near deadlines.                       
  • Trigger: FIN3 MAIN 01 New Period (1st of month
  scheduleTrigger or owner form), FIN3 MAIN 02    
  Upload (client formTrigger), FIN3 MAIN 03 Chase 
  Run (working morning scheduleTrigger).          
  • Input: fin_clients profiles; client uploaded  
  files via tokenized upload link (MAIN 02).      
  • Processing:                                   
      • New Period (FIN3 SUB 10 -> FIN3 SUB 11 per
      client): Finds active clients lacking a     
      checklist for the period -> creates         
      fin_doc_requests & fin_doc_items, generates 
      upload link (CORE SUB 66),                  
      drafts/approves/sends checklist (CORE SUB   
      54/55/56).                                  
      • Upload (FIN3 SUB 12): Validates token ->  
      saves files (CORE SUB 66) -> reads PDF text 
      & checks period/readability/lock -> updates 
      checklist (CORE SUB 60) -> sends receipt    
      (CORE SUB 54/55/56) -> alerts accountant for
      unsure/locked files (CORE SUB 61).          
      • Chase (FIN3 SUB 13 -> FIN3 SUB 14 per due 
      request): Checks CORE SUB 57 -> sends       
      reminder listing only missing items ->      
      alerts accountant once near filing deadline.
  • Decisions: Kill switch on? [If]; Anyone? [If];
  Link valid? [If]; Working time? [If]; Anyone    
  due? [If]; Ask a person? [If] (in SUB 11, SUB 12,
  SUB 14).                                        
  • Subworkflows: FIN3 SUB 10..14, CORE SUB 54..57,
  CORE SUB 60..63, CORE SUB 66.                   
  • Human involvement: Accountant can             
  review/approve outgoing checklists, receipts,   
  and reminders (auto_send toggle), and inspects  
  unreadable/locked/uncertain files and deadline  
  escalations.                                    
  • Output: fin_doc_requests, fin_doc_items,      
  stored client files, missing-only reminders,    
  accountant escalation alerts.                   
  • Exceptions: Password-locked or unreadable     
  files do not mark items complete and trigger a  
  person alert; existing period requests are      
  skipped so clients are not asked twice.         
  • Safety boundaries: Never files returns; only  
  collects and verifies documents.                
                                                  
  FIN-4: Payments matched                         
                                                  
  • Purpose: Reconciles bank statement lines and  
  gateway captures against open                   
  invoices—accounting for TDS deductions, gateway 
  fees, and multi-invoice transfers—without ever  
  forcing ambiguous matches.                      
  • Trigger: FIN4 MAIN 01 Statement Upload        
  (formTrigger), FIN4 MAIN 02 Person Decides      
  (human confirmation formTrigger), ALT FIN4 MAIN 
  03 Gateway Payment (Razorpay webhook).          
  • Input: Bank CSV/Excel file or gateway payload 
  (MAIN 01/03); human invoice match or "not a     
  customer payment" decision (MAIN 02).           
  • Processing:                                   
      • Match (FIN4 SUB 10): Parses CSV/Excel/JSON
      (Which file?) -> keeps money-in lines &     
      drops already-imported lines -> reads open  
      fin_invoices -> calls CORE SUB 70 Match     
      Records (payments mode) -> marks sure       
      matches paid/part-paid on fin_invoices      
      (stopping FIN-1 chasing) -> saves all lines 
      to fin_payments with score/reason -> alerts 
      a person with one list of maybe and         
      unmatched lines (CORE SUB 61).              
      • Person Decides (FIN4 SUB 11): Applies     
      human confirmation against invoice(s) or    
      marks non-customer payments, recording who  
      decided.                                    
  • Decisions: Kill switch on? [If]; Which file?  
  [Switch] (Read CSV | Read Excel | Lines in the  
  request).                                       
  • Subworkflows: FIN4 SUB 10, FIN4 SUB 11, CORE  
  SUB 61, CORE SUB 62, CORE SUB 63, CORE SUB 70.  
  • Human involvement: A person resolves every    
  maybe or unmatched bank line via MAIN 02.       
  • Output: fin_payments rows                     
  (sure/maybe/unmatched/confirmed/not_customer),  
  updated fin_invoices balances/paid status,      
  reconciliation review list.                     
  • Exceptions: Two payments claiming the same    
  invoice automatically downgrade both to maybe so
  neither is falsely cleared; duplicate statement 
  uploads drop previously imported lines.         
  • Safety boundaries: Never guesses/forces       
  ambiguous matches and never moves money.        
                                                  
  FIN-5: Deadlines tracked                        
                                                  
  • Purpose: Generates multi-month statutory      
  compliance calendars per business entity (GST,  
  TDS, PF/ESI, advance tax, ITR, MCA/LLP), alerts 
  ahead of due dates and daily when overdue, and  
  respects official extension notices.            
  • Trigger: FIN5 MAIN 01 Make Calendar (1st of   
  month scheduleTrigger), FIN5 MAIN 02 Reminder   
  Run (daily morning scheduleTrigger), FIN5 MAIN  
  03 Done or Moved (owner formTrigger).           
  • Input: Entity compliance rules/profiles in    
  Config & fin_deadlines; owner form with         
  acknowledgement number (done) or extension      
  notice date (moved).                            
  • Processing:                                   
      • Calendar (FIN5 SUB 10): Computes next 3   
      months' statutory deadlines per entity ->   
      inserts missing rows without overwriting    
      manual edits or completed rows -> alerts    
      owner with list (CORE SUB 61).              
      • Reminders (FIN5 SUB 11): Checks           
      fin_deadlines via CORE SUB 57 (10, 5, 2, 0  
      days before + daily once overdue) -> updates
      reminder marks -> sends owner alert (CORE   
      SUB 61).                                    
      • Done/Moved (FIN5 SUB 12): Records         
      acknowledgement number (stops alerts) or new
      notice date (overrides calculated rule date).
  • Decisions: Kill switch on? [If]; rule-based   
  due filtering inside CORE SUB 57.               
  • Subworkflows: FIN5 SUB 10, FIN5 SUB 11, FIN5  
  SUB 12, CORE SUB 57, CORE SUB 61, CORE SUB 62,  
  CORE SUB 63.                                    
  • Human involvement: Owner files all statutory  
  returns manually and logs the acknowledgement   
  number or government extension date in MAIN 03. 
  • Output: fin_deadlines rows, monthly calendar  
  digest, countdown/overdue alerts, core_run_log. 
  • Exceptions: Manually overridden dates         
  (overridden) and completed filings (ack_no) are 
  never overwritten by monthly calendar generation.
  • Safety boundaries: Never submits tax/statutory
  filings; never marks a filing complete without  
  an acknowledgement number.                      
  ──────                                          
  Pillar 5: Operations (OPS-1 to OPS-5)           
                                                  
  OPS-1: Tools kept in sync                       
                                                  
  • Purpose: Syncs customer/contact records       
  between two business tools (e.g., CRM and       
  accounting books) using an approved field map   
  without creating duplicates or deleting records.
  • Trigger: OPS1 MAIN 01 Nightly Sync (nightly   
  scheduleTrigger), OPS1 MAIN 02 Record Changed   
  (change-event webhook).                         
  • Input: Configured settings.sync.maps (MAIN 01)
  or changed record keys (MAIN 02); records from  
  source & target tables (ops_contacts_crm,       
  ops_contacts_books in MAIN).                    
  • Processing: OPS1 MAIN 01 calls OPS1 SUB 11 to 
  iterate once per map through OPS1 SUB 10. OPS1  
  SUB 10 loads source and target tables (CORE SUB 
  63) -> pairs records by key via CORE SUB 70     
  (keys mode: email, phone, GSTIN, etc.) -> copies
  changed fields per map rules, inserts missing   
  target records, logs every field change to      
  ops_sync_log, and reports conflicts, duplicates,
  and records missing in source via CORE SUB 61   
  (Tell a person) -> logs run (CORE SUB 62).      
  • Decisions: Kill switch on? [If]; map direction
  & conflict rules evaluated inside Plan the      
  changes (dry_run returns planned changes without
  writing).                                       
  • Subworkflows: OPS1 SUB 10, OPS1 SUB 11, CORE  
  SUB 61, CORE SUB 62, CORE SUB 63, CORE SUB 70.  
  • Human involvement: Person approves the field  
  map in Config, resolves flagged field conflicts,
  and handles duplicates or missing-source records
  manually.                                       
  • Output: Updated target records, ops_sync_log  
  audit entries, conflict/duplicate report alert. 
  • Exceptions: Duplicate keys on either side are 
  flagged maybe by CORE SUB 70 and left untouched 
  for human resolution; re-running unchanged data 
  produces zero edits.                            
  • Safety boundaries: Never deletes records in   
  any tool; never auto-merges duplicate keys.     
                                                  
  OPS-2: Customer onboarding                      
                                                  
  • Purpose: Welcomes newly signed customers,     
  collects service-specific forms/files via one   
  intake link, chases only missing inputs, tracks 
  owner contract/advance checks, and opens the    
  delivery project + kickoff call slots once ready.
  • Trigger: OPS2 MAIN 01 New Customer (owner     
  formTrigger or webhook / SAL-4 quote accept),   
  OPS2 MAIN 02 Intake (3 service formTriggers:    
  Website build, Paid ads, Social media           
  management), OPS2 MAIN 03 Owner Check (owner    
  formTrigger), OPS2 MAIN 04 Reminder Run (working
  morning scheduleTrigger).                       
  • Input: New customer details (MAIN 01); intake 
  form answers + uploaded files (MAIN 02); owner  
  ticks for contract signed & advance paid (MAIN  
  03).                                            
  • Processing:                                   
      • Start (OPS2 SUB 10): Checks if already    
      onboarding -> creates ops_onboarding row +  
      upload link (CORE SUB 66) ->                
      drafts/approves/sends welcome pack (CORE SUB
      54/55/56).                                  
      • Intake (OPS2 SUB 11): Validates token ->  
      saves files (CORE SUB 66) -> computes       
      missing items (CORE SUB 60) -> saves        
      ops_onboarding -> if customer's items are   
      complete, calls OPS2 SUB 15 Open Project    
      (creates ops_projects + ops_tasks with      
      owners/due dates, calls SAL2 SUB 10 to offer
      kickoff slots, alerts owner).               
      • Owner Check (OPS2 SUB 12): Saves owner's  
      contract/advance ticks -> opens project if  
      ready -> alerts owner.                      
      • Reminders (OPS2 SUB 13 -> OPS2 SUB 14 per 
      waiting customer): Morning check via CORE   
      SUB 57 sends missing-only reminders.        
  • Decisions: Kill switch on? [If]; New and      
  valid? [If]; Link valid? [If]; Valid? [If]; Open
  the project now? [If] (in both SUB 11 and SUB   
  12); Working time? [If]; Anyone due? [If]; Ask a
  person? [If].                                   
  • Subworkflows: OPS2 SUB 10..15, SAL2 SUB 10,   
  CORE SUB 54..57, CORE SUB 60..63, CORE SUB 66.  
  • Human involvement: Owner triggers/ticks       
  contract & advance checks (MAIN 03), can gate   
  welcome/reminders (CORE SUB 55), and reviews    
  kickoff/ready alerts.                           
  • Output: ops_onboarding, ops_projects,         
  ops_tasks, saved client files, kickoff meeting  
  offers via SAL-2.                               
  • Exceptions: Duplicate onboarding starts or    
  invalid intake tokens are stopped and           
  logged/alerted; project creation waits until    
  required customer inputs are complete.          
  • Safety boundaries: Financial documents are    
  excluded (belong to FIN-3); work-start readiness
  requires both customer inputs and owner         
  contract/payment ticks.                         
                                                  
  OPS-3: Orders to fulfilment                     
                                                  
  • Purpose: Checks new orders (payment or cash-  
  on-delivery risk), reserves stock atomically    
  without ever going negative, drafts supplier    
  purchase orders at reorder points, and updates  
  shipping tracking for Support.                  
  • Trigger: OPS3 MAIN 01 New Order (store webhook
  / formTrigger), OPS3 MAIN 02 Shipped (warehouse 
  formTrigger), OPS3 MAIN 03 Hold Decision (person
  formTrigger).                                   
  • Input: Order items, address, PIN, phone,      
  payment/COD status (MAIN 01); courier + tracking
  link (MAIN 02); release or cancel decision (MAIN
  03).                                            
  • Processing:                                   
      • New Order (OPS3 SUB 10): Reads ops_orders,
      ops_stock, ops_purchase_orders -> checks    
      payment/COD risk (PIN, phone, past RTO,     
      order value) and stock across all lines ->  
      reserves whole order (placed + packing task 
      in ops_tasks) OR holds whole order (on_hold +
      hold reason) -> if any SKU hits reorder     
      point, drafts PO via CORE SUB 64 and asks   
      owner approval (CORE SUB 55) -> saves       
      records (CORE SUB 63) -> alerts person if   
      order is held (CORE SUB 61).                
      • Shipped (OPS3 SUB 11): Marks order shipped
      with courier/tracking (readable by SUP-1),  
      closes packing task, deducts on_hand &      
      reserved stock.                             
      • Hold Decision (OPS3 SUB 12): Releases held
      order (reserving stock if available) or     
      cancels it.                                 
  • Decisions: Kill switch on? [If]; Any purchase 
  order? [If] (draft PO + owner approval vs no    
  reorder).                                       
  • Subworkflows: OPS3 SUB 10, OPS3 SUB 11, OPS3  
  SUB 12, CORE SUB 55, CORE SUB 61, CORE SUB 62,  
  CORE SUB 63, CORE SUB 64.                       
  • Human involvement: Person decides every held  
  order (MAIN 03) and approves every generated    
  purchase order (CORE SUB 55).                   
  • Output: ops_orders                            
  (placed/on_hold/shipped/cancelled), ops_stock,  
  ops_tasks, ops_purchase_orders + PO document,   
  hold alerts.                                    
  • Exceptions: Partial stock or risky COD orders 
  are held whole rather than partially shipped;   
  STATUS.md notes releasing a held order does not 
  re-check the reorder point, and                 
  Shopify/Shiprocket ALT adapters are not built   
  yet.                                            
  • Safety boundaries: Stock never goes below zero;
  never sends a PO or ships a held order without  
  human approval.                                 
                                                  
  OPS-4: Scheduling and dispatch                  
                                                  
  • Purpose: Builds tomorrow's field/service      
  schedule matching staff skills, shifts, leave,  
  time windows, PIN-code travel, and urgent buffer
  room, then dispatches day sheets and customer   
  windows after dispatcher approval.              
  • Trigger: OPS4 MAIN 01 Evening Plan (daily     
  evening scheduleTrigger), OPS4 MAIN 02 Job Done 
  (staff formTrigger).                            
  • Input: ops_jobs and ops_staff (MAIN 01); job  
  completion or non-completion reason (MAIN 02).  
  • Processing:                                   
      • Plan the Day (OPS4 SUB 10): Loads         
      tomorrow's ops_jobs and ops_staff (CORE SUB 
      63) -> assigns jobs honoring skill, leave,  
      shift, window, short PIN-based travel, and  
      reserved urgent slots -> lists unplaced jobs
      with reasons -> asks dispatcher approval    
      (CORE SUB 55) -> if approved, saves         
      assignments to ops_jobs and iterates notices
      (CORE SUB 54 + CORE SUB 56) for staff day   
      sheets and customer windows -> logs run     
      (CORE SUB 62).                              
      • Job Done (OPS4 SUB 11): Saves done or     
      not_done reason and alerts dispatcher (CORE 
      SUB 61).                                    
  • Decisions: Kill switch on? [If]; Approved?    
  [If] (save & send notices vs stop).             
  • Subworkflows: OPS4 SUB 10, OPS4 SUB 11, CORE  
  SUB 54, CORE SUB 55, CORE SUB 56, CORE SUB 61,  
  CORE SUB 62, CORE SUB 63.                       
  • Human involvement: Dispatcher must approve the
  entire daily plan (CORE SUB 55) before anything 
  is saved or sent, and manually handles unplaced 
  jobs and not_done alerts.                       
  • Output: Scheduled ops_jobs, staff day sheets, 
  customer time-window notifications, dispatcher  
  alerts.                                         
  • Exceptions: Jobs that violate                 
  skill/window/leave constraints are never force- 
  assigned—they are listed as unplaced with the   
  exact reason; Google Maps travel distance ALT is
  not built yet.                                  
  • Safety boundaries: Never books staff on leave,
  without matching skills, or outside customer    
  time windows; dispatches nothing without        
  dispatcher approval.                            
                                                  
  OPS-5: Hiring shortlist                         
                                                  
  • Purpose: Strips personal identity lines from  
  job applications, screens must-haves by rules,  
  scores nice-to-haves with verified CV quotes,   
  manages shortlist invites/regrets, and enforces 
  retention-period data erasure.                  
  • Trigger: OPS5 MAIN 01 Application             
  (formTrigger), OPS5 MAIN 02 Shortlist           
  (formTrigger), OPS5 MAIN 03 Decision            
  (formTrigger), OPS5 MAIN 04 Retention (nightly  
  scheduleTrigger).                               
  • Input: Application + CV file + consent (MAIN  
  01); role request (MAIN 02); manager's          
  shortlisted IDs (MAIN 03).                      
  • Processing:                                   
      • Screen (OPS5 SUB 10): Extracts CV PDF text
      if needed -> strips                         
      name/contact/gender/age/college lines ->    
      checks must-haves by rules (unknowns flagged
      for a person, not auto-rejected) -> matches 
      rubric keywords, calls CORE SUB 50 only for 
      remaining criteria, and drops any AI point  
      lacking a verbatim quote in the CV ->       
      drafts/approves/sends "we received it" (CORE
      SUB 54/55/56) -> saves ops_candidates with  
      delete_after date.                          
      • Shortlist (OPS5 SUB 11): Sends hiring     
      manager ranked qualified candidates + quotes,
      plus manual-check candidates and non-fit    
      count (CORE SUB 61).                        
      • Decision (OPS5 SUB 12): Sends approved    
      invites to shortlist and approved regrets to
      others (CORE SUB 54/55/56).                 
      • Retention (OPS5 SUB 13): Nightly check for
      expired delete_after dates -> asks person to
      approve erasing (CORE SUB 55) -> blanks     
      PII/CV text while keeping                   
      role/decision/dates.                        
  • Decisions: Kill switch on? [If]; CV file? [If];
  Application usable? [If]; Ask the model? [If];  
  Anyone due? [If].                               
  • Subworkflows: OPS5 SUB 10..13, CORE SUB 50,   
  CORE SUB 54, CORE SUB 55, CORE SUB 56, CORE SUB 
  61, CORE SUB 62, CORE SUB 63.                   
  • Human involvement: Humans decide unknown must-
  haves, pick the actual shortlist, approve every 
  ack/invite/regret message (CORE SUB 55), and    
  approve PII erasure (SUB 13).                   
  • Output: De-biased ops_candidates rows, ranked 
  manager report, candidate messages, anonymized  
  retention records.                              
  • Exceptions: Unusable/unreadable applications  
  exit safely; unquoted AI claims are             
  automatically discarded (model_dropped).        
  • Safety boundaries: Never auto-rejects         
  ambiguous must-haves, never scores on protected 
  identity attributes, never emails candidates or 
  erases personal data without human approval.    
  ──────                                          
  SECTION 4: Shared CORE layer — explain all 22   
  workflows                                       
                                                  
  All 22 workflows in                             
  autoflow_blueprint/blueprint/core.py are shared 
  reusable components installed once in Blueprint 
  / Core:                                         
                                                  
  Group 1: Channel Intake & Outbound Safety       
                                                  
  1. CORE SUB 51 Normalize Message — Turns        
  payloads from form (MAIN) or email, whatsapp,   
  telegram, or generic webhook (ALT) into one ctx.
  message object, validates                       
  email/text/replyability, and stamps record_id.  
  Called by SAL1_SUB_10, SUP2_SUB_10.             
  2. CORE SUB 56 Send Message — Sends ctx.outbound
  over Email/SMTP (MAIN) or                       
  WhatsApp/SMS/Telegram/Webhook (ALT). Safety     
  gate: checks kill_switch, missing recipient,    
  dry_run/test_mode, and                          
  blocked_domains/allowed_domains internally so no
  caller can accidentally send during tests or dry
  runs. Called by 15+ systems (SAL-1..5, SUP-1..5,
  FIN-1, FIN-3, MKT-4, MKT-5, OPS-2, OPS-4, OPS-5).
  3. CORE SUB 61 Alert Team — Sends concise       
  internal notifications to Telegram (MAIN) or    
  Slack/Email/Webhook (ALT), tagging [DRY RUN] or 
  URGENT (throws on live runs if no destination is
  configured so errors never go silent). Called by
  20+ workflows including CORE_MAIN_01 and        
  CORE_SUB_55.                                    
                                                  
  Group 2: Human Approval & Error Catching        
                                                  
  4. CORE SUB 55 Approve — Pauses execution using 
  n8n Wait form nodes (Wait for decision, Wait    
  again) and sends a one-click approve/edit/reject
  form link to the named approver via CORE SUB 61,
  sending one reminder if unanswered before timing
  out; in test_mode auto-resolves using settings. 
  approval.test_decision. Called by 16+ systems   
  whenever prices, advice, quotes, POs, schedules,
  outreach, or sensitive actions occur.           
  5. CORE MAIN 01 Error Alert — Global            
  errorTrigger attached to every MAIN workflow;   
  formats failed workflow name, node, error, and  
  run URL and calls CORE SUB 61, explicitly       
  ignoring failures inside CORE MAIN 01 / CORE SUB
  61 to prevent alert loops.                      
                                                  
  Group 3: AI Inference, Classification & Drafting
                                                  
  6. CORE SUB 50 LLM Call — Single AI adapter     
  supporting keyless local models like Ollama     
  (MAIN: Call local model, passing                
  reasoning_effort: "none" for qwen3.5:2b and     
  stripping <think> blocks) or keyed APIs (ALT:   
  Call model with key for OpenRouter/OpenAI/Groq, 
  ALT: Call Anthropic), returning normalized ctx. 
  llm with parsed JSON/errors. Called by          
  CORE_SUB_53, CORE_SUB_54, CORE_SUB_59,          
  MKT1_SUB_10, MKT3_SUB_10, MKT5_SUB_10,          
  SUP2_SUB_10, OPS5_SUB_10.                       
  7. CORE SUB 53 Classify Message — Rules-first   
  classifier (Rule checks catches spam, auto-reply,
  empty, non-sales pitches, known customers, and  
  follow-ups without AI); ambiguous items call    
  CORE SUB 50, then Check answer enforces allowed 
  intents, verifies verbatim quotes, runs regex   
  detectors for dates/times/years, and escalates  
  any price/advice cues. Called by SAL1_SUB_10.   
  8. CORE SUB 54 Draft Message — Supports two     
  modes: system templates (template_key injects   
  exact record fields with zero LLM involvement)  
  and enquiry replies (CORE SUB 50 writes 2 short 
  sentences while code adds greeting, missing-    
  field questions, and sign-off). Safety gate:    
  regex checks catch prices, advice, promises,    
  slot confirmations, or wrong voice and          
  automatically fall back to safe templates while 
  flagging needs_approval. Called by SAL-1..4,    
  SUP-1..5, FIN-1, FIN-3, OPS-2, OPS-4, OPS-5.    
  9. CORE SUB 59 Read Document — Extracts PDF     
  binary text (or uses provided text), calls CORE 
  SUB 50 for requested fields/line items, and     
  flags missing required fields, math totals      
  mismatch (>2%), or <0.7 confidence as           
  needs_review. Called by FIN2_SUB_11.            
                                                  
  Group 4: Storage, Matching & Audit Logging      
                                                  
  10. CORE SUB 63 Record Store — Unified CRUD     
  (find, insert, update, list by record_key) over 
  n8n Data Tables (MAIN) or Supabase / Google     
  Sheets / HTTP API (ALT), ensuring workflows stay
  storage-agnostic. Called by almost every system 
  and 4 other CORE SUBs.                          
  11. CORE SUB 52 Match and Save Record — Looks up
  sender in people_table by email -> phone ->     
  handle (CORE SUB 63), inserts or updates contact
  counters, flags is_new / is_follow_up /         
  is_customer, and inserts the message row. Called
  by SAL1_SUB_10, SUP2_SUB_10.                    
  12. CORE SUB 70 Match Records — Deterministic   
  matching engine (no AI, never forces ambiguous  
  pairs): payments mode matches bank/gateway      
  credits to open invoices (invoice ref, exact,   
  TDS-short, gateway fee, multi-invoice sum;      
  downgrades conflicts to maybe); keys mode pairs 
  records across two tools by normalized keys and 
  flags duplicates. Called by FIN4_SUB_10,        
  OPS1_SUB_10.                                    
  13. CORE SUB 62 Write Run Log — Appends         
  execution metadata (system, path, status,       
  model_used, ms, used_fallback, dry_run, error)  
  to core_run_log, plus a core_decision_log row   
  whenever a classifier ran. Called by nearly     
  every MAIN-invoked SUB across all 5 pillars.    
                                                  
  Group 5: Operations, Documents, Media & Finance 
  Utilities                                       
                                                  
  14. CORE SUB 57 Due Check — Pure schedule math  
  engine (no external APIs) with three modes: hour
  mode, calendar_days (working days, holidays,    
  catch_up, stop-on-reply), and hours_before (pre-
  event reminders respecting quiet hours). Outputs
  due, escalate, stopped, waiting, held. Called by
  SAL3_SUB_10, SUP3_SUB_10, FIN1_SUB_10,          
  FIN3_SUB_13, FIN5_SUB_11, OPS2_SUB_13.          
  15. CORE SUB 58 Slots and Booking — Calculates  
  available slots in settings.business.timezone   
  respecting working hours, buffer_min,           
  min_notice_hours, and max_per_day, checks       
  specific slot clashes, or creates bookings in   
  Data Tables (MAIN) or Google Calendar (ALT).    
  Called by SAL2_SUB_10, SAL2_SUB_11.             
  16. CORE SUB 60 Checklist Status — Compares     
  uploaded file names/labels against required     
  checklist keywords (whole-word token matching)  
  to return received, missing, unmatched, and     
  complete. Called by FIN3_SUB_12, OPS2_SUB_11.   
  17. CORE SUB 64 Make Document — Escapes and     
  injects record fields + line tables into HTML   
  letterhead templates, writing HTML, converting  
  to PDF via Gotenberg (settings.documents.       
  pdf_url), or returning inline HTML for web      
  viewing. Called by SAL4_SUB_10, SAL4_SUB_12,    
  OPS3_SUB_10.                                    
  18. CORE SUB 65 Payment Link — Returns an       
  existing payment link, generates a UPI deep link
  from settings.payments, or creates an ALT       
  Razorpay payment link; never executes payments. 
  Called by SAL4_SUB_10, FIN1_SUB_11.             
  19. CORE SUB 66 File Intake — Generates         
  tokenized upload URLs (make_link) or writes     
  uploaded binary files to isolated folders on    
  disk (MAIN) or Google Drive (ALT). Called by    
  SUP4_SUB_10/11, FIN2_SUB_10, FIN3_SUB_11/12,    
  OPS2_SUB_10/11.                                 
  20. CORE SUB 67 Report Builder — Formats        
  structured metrics with period-over-period diffs,
  best/worst ranking, and section notes into plain
  text + HTML tables without inventing numbers.   
  Called by MKT5_SUB_10.                          
  21. CORE SUB 68 Transcribe Audio — Routes       
  audio/video to a local Whisper service (MAIN),  
  Groq/OpenAI Whisper API (ALT), or pre-supplied  
  test segments to return timestamped segments    
  (ctx.transcript). Called by MKT1_SUB_10.        
  22. CORE SUB 69 Publish Post — Validates        
  platform rules (length limits, Instagram media  
  required & no caption links), returns pretend   
  IDs in dry_run/test_mode, or posts via          
  Facebook/Instagram/LinkedIn/GBP HTTP nodes      
  (built switched off until credentialed). Called 
  by MKT2_SUB_10.                                 
  ──────                                          
  SECTION 5: How everything connects              
                                                  
      [Marketing]                                 
                                         [Support]
      MKT-1 ──> MKT-3 (brand check)               
                       SUP-2 (triage) ──┬──> SUP-1
      (status lookup)                             
        └─> mkt_posts ──> MKT-2 (schedule/publish)
                           └──> SUP-4 (returns)   
        ──> fin_refund_requests [Finance]         
                            └──> mkt_metrics ──>  
    MKT-5         ▲                               
                                                  
                 │ (low score opens ticket)       
                                                  
               SUP-5 ◄── completed work           
    (sal_bookings, ops_orders, ops_projects)      
      [Sales]                                     
                                                  
           ▲                                      
      SAL-1 ──> sal_leads ──> SAL-3 (follow-up)   
                     │                            
        │                       ▲ (stops on       
        booking)           │                      
        └──> SAL-2 (slots/book) ┴──> sal_bookings 
        ─────────> SUP-3 (reminders; reschedules  
        call SAL-2)                               
               ▲                                  
               │ (kickoff slots)                  
      SAL-4 (quote accept) ──┬──> OPS-2           
      (onboarding) ──> ops_projects / ops_tasks   
      ──> SUP-1                                   
                             └──> fin_invoices    
    [Finance]                                     
                                      │           
                                      ├──> FIN-1  
    (chase) ◄──(stops chase on paid)── FIN-4      
    (reconcile)                                   
                                      └──> OPS-3  
    (orders/stock/PO) ──> ops_orders (tracking)   
    ──> SUP-1                                     
                                                  
  Verified direct subworkflow calls and shared-   
  table handoffs across the five pillars:         
                                                  
  • Direct cross-system subworkflow calls:        
  SUP2_SUB_10 calls SUP1_SUB_10 and SUP4_SUB_10;  
  SUP3_SUB_11 calls SAL2_SUB_10 (rescheduling);   
  SAL4_SUB_11 calls OPS2_SUB_10 (accepted quote   
  triggers onboarding); OPS2_SUB_15 calls         
  SAL2_SUB_10 (completed onboarding offers kickoff
  meeting slots); MKT1_SUB_11 and MKT4_SUB_10 call
  MKT3_SUB_10 (brand checks).                     
  • Shared Data Table handoffs:                   
      • sal_leads connects SAL-1, SAL-3, SAL-4,   
      SAL-5, and SUP-2 (person/customer matching).
      • sal_bookings connects SAL-2, SAL-3 (stops 
      follow-ups once booked), SUP-1, SUP-3, and  
      SUP-5.                                      
      • fin_invoices connects SAL-4 (creates      
      invoice row on quote accept), FIN-1 (chases 
      unpaid), and FIN-4 (marks paid to stop      
      chasing).                                   
      • ops_orders, ops_projects, and ops_tasks   
      are written by OPS-2 / OPS-3 and read by    
      SUP-1 (status answers) and SUP-5 (post-     
      completion feedback).                       
      • sup_tickets receives SUP-2 triage tickets,
      SUP-5 low-score escalations, and MKT-4      
      common customer questions for newsletters.  
      • fin_refund_requests bridges approved SUP-4
      returns to Finance without moving money     
      automatically.                              
  • Universal Core backbone: All 25 systems share 
  CORE_SUB_63 (storage), CORE_SUB_55 (approval),  
  CORE_SUB_56 (sending), CORE_SUB_61 (alerts),    
  CORE_SUB_62 (logs), and CORE_MAIN_01 (error     
  alerting).                                      
  ──────                                          
  SECTION 6: Recommended /experience/ page design 
                                                  
  1. Design system & brand alignment              
                                                  
  • Reuse website/assets/site.css, site.js, and   
  website/assets/analytics/posthog.js             
  directly—same sticky .site-header, mobile drawer,
  .site-footer, Archivo typography, #f1f0ea paper,
  #e8e7df/#f8f7f3 wells/cards, #101b22 ink bands, 
  #176b8a accent, and #a4491e "You approve" signal
  color.                                          
  • Honor docs/website/DESIGN.md everywhere else  
  while adding one dedicated page stylesheet      
  (website/experience/experience.css) and vanilla 
  module (website/experience/experience.js)       
  strictly for /experience/'s interactive workflow
  explorer.                                       
                                                  
  2. Information architecture & section order     
                                                  
  1. Compact Banner Hero (.hero--banner style):   
  Outcome-first heading (See how every workflow   
  runs, step by step.), one plain sentence        
  explaining that visitors can explore all 5      
  pillars and 25 workflows interactively, plus    
  "Book a call" CTA and "Start with Marketing"    
  jump link.                                      
  2. Five-Pillar Stepper + Interactive Experience 
  Workspace (id="explorer"):                      
      • Pillar navigation pattern: Horizontal 5-  
      stop pillar bar (.stops-nav pattern adapted 
      as an accessible tablist) in the locked     
      order (1. Marketing · 2. Sales · 3. Support 
      · 4. Finance · 5. Operations), paired with a
      System Selector (5 systems per pillar)      
      directly below/beside it. Why tabs + system 
      rail instead of 25 long stacked sections: 25
      diagrams stacked vertically would bloat     
      scroll height and hide cross-system context,
      while tabs keep the visitor anchored in one 
      clean interactive workspace without         
      cluttering the page.                        
      • Three-part Interactive Explorer Layout:   
          • Left / Top Rail (System list + Quick  
          Filter): Lists the 5 systems for the    
          active pillar (MKT-1..5, etc.) with 1-  
          line outcome summaries and key badges   
          (Approval gate, Scheduled loop, Cross-  
          pillar handoff).                        
          • Center Stage (Client-Friendly Workflow
          Diagram + Step Scrubber): Displays a    
          clean SVG/HTML step-flow diagram built  
          specifically for business owners (inputs
          -> rules/processing -> decision split ->
          human approval gate -> outputs), with   
          animated path highlight and step        
          scrubber (Step 1 of N, Previous, Next,  
          Auto-step / Pause) inspired by designed-
          to-scale.                               
              • How complex structures are shown  
              honestly without confusion:         
                  • Sequential steps: Solid       
                  directional connector with      
                  numbered node.                  
                  • Conditional decisions (If /   
                  Switch): Branch fork with       
                  clickable scenario pills (e.g., 
                  "Routine question" vs "Price    
                  question" vs "Urgent issue") so 
                  the visitor switches branches   
                  interactively instead of        
                  misreading branches as parallel!
                  • Per-item loops: A clearly     
                  badged "Repeats for each due    
                  item" stack/badge on batch jobs 
                  (e.g., SAL-3, FIN-1, FIN-3, OPS-
                  1) rather than pretending       
                  parallel threads exist.         
                  • Human approval (CORE SUB 55): 
                  Rendered with AutoFlow's        
                  signature #a4491e shield tag    
                  (Pause: You approve) showing a  
                  compact preview of what the     
                  person sees (Approve / Edit /   
                  Reject).                        
                  • Cross-pillar handoffs:        
                  Clickable pill link at the exit 
                  node (e.g., "Hands off to       
                  Operations: OPS-2 Onboarding →")
                  that jumps straight to that     
                  target system in the explorer.  
                                                  
          • Right / Bottom Inspector Panel        
          ("Plain-English Guide"): Updates live   
          with the selected step: What enters,    
          What happens, What happens if something 
          is missing/wrong (Exceptions), and What 
          AutoFlow never does automatically       
          (Safety boundary).                      
          • Expandable Technical Details          
          (<details> accordion): Collapsed by     
          default inside the inspector—reveals    
          exact MAIN/SUB workflow keys (SAL1 MAIN 
          01 -> SAL1 SUB 10), CORE SUB building   
          blocks used, Data Tables read/written,  
          and MAIN vs ALT channel options for     
          technical buyers.                       
                                                  
  3. Shared Core Layer Strip (.band section):     
  Visualizes how 1 shared backbone (Normalize,    
  Rules+AI, Human Approval, Safe Send, Record     
  Store, Error Alert) powers all 25               
  workflows—clicking a Core capability highlights 
  which pillars use it.                           
  4. Cross-Pillar Journey Walkthrough (optional 3-
  preset end-to-end story switcher: e.g., "Enquiry
  → Quote → Onboarding → Invoice → Payment Match" 
  showing how SAL-1 → SAL-4 → OPS-2 → FIN-1 → FIN-
  4 pass records safely).                         
  5. Ink CTA Band & Footer (.cta-band.band--ink + 
  .site-footer): Standard "Tell us what eats your 
  week" + "Book a call" + link to /pilot/ and     
  /brief/.                                        
                                                  
  3. Responsive, Accessibility & Motion Behavior  
                                                  
  • Desktop (>= 1024px): 5-pillar tab strip on top;
  2-column or 3-zone grid (260px system selector |
  flexible interactive stage + scrubber | 340px   
  live step inspector).                           
  • Tablet (641px–1023px): Pillar strip +         
  horizontal scrollable 5-system pill selector on 
  top; stage above inspector.                     
  • Phone (<= 640px): Pillar selector + system    
  selector collapse cleanly to horizontal         
  scrollable pills/dropdown; diagram flips to     
  clean vertical step cards (1 -> 2 -> 3) with    
  tap-to-inspect details and no horizontal        
  overflow (320px–390px tested).                  
  • Keyboard & ARIA: Proper role="tablist" /      
  role="tab" (aria-selected) for pillars; ← / →   
  arrow keys step through the active workflow     
  (when focus is inside the stage/scrubber); aria-
  live="polite" on the step inspector summary;    
  native <details> for expandable technical specs;
  zero content hidden in JS-only DOM (initial     
  Marketing MKT-1 overview and SEO/semantic       
  <noscript> or structured HTML summary remain    
  crawlable).                                     
  • Motion: Subtle pulse/highlight transition     
  along active connectors only; @media (prefers-  
  reduced-motion: reduce) turns off connector     
  motion immediately while keeping full           
  click/keyboard step inspection working.         
  ──────                                          
  SECTION 7: Concrete implementation plan         
                                                  
  1. Recommended files to create / modify (once   
  approved)                                       
                                                  
  • Create:                                       
      • website/experience/index.html — Page shell
      (matching existing header, mobile drawer,   
      footer, SEO/OG/JSON-LD tags, CSP compliance).
      • website/experience/experience.css — Scoped
      styles built exclusively on site.css CSS    
      variables (--color-*, --space-*, --text-*, -
      -radius-*).                                 
      • website/experience/experience.js — Vanilla
      ES5/ES6 progressive controller (tabs, system
      switcher, scenario branch toggles, step     
      scrubber, keyboard navigation, cross-pillar 
      handoff links, Core capability highlight,   
      PostHog custom events).                     
      • website/experience/workflows-data.js (or  
      inline/JSON fetched locally) — Grounded     
      static catalog of all 5 pillars, 25 systems,
      22 Core blocks, decision branches, human    
      gates, exceptions, and technical metadata   
      derived strictly from autoflow_blueprint/.  
  • Modify:                                       
      • website/sitemap.xml — Add                 
      https://autoflow.satvik-jain.com/experience/.
      • website/llms.txt — Add /experience/ anchor.
      • Navigation links in website/index.html,   
      the 5 pillar pages, pilot/index.html,       
      brief/index.html, 404.html (e.g., adding    
      "See it work" / "Experience" to the         
      nav/drawer/footer/hero secondary links, if  
      approved).                                  
      • docs/website/DESIGN.md and website/README.
      md — Document the /experience/ route and its
      authorized interactive workflow explorer    
      exception.                                  
                                                  
                                                  
  2. Frontend data representation & handling all  
  25 systems without overwhelm                    
                                                  
  • Represent each of the 25 systems in a         
  structured schema (id, pillar, title, pain,     
  outcome, trigger, steps[], scenarios[] for      
  If/Switch branches, loopNote, humanGate,        
  safetyRules[], exceptions[], handoffs[],        
  technical: { mainWorkflows, subWorkflows,       
  coreSubs, tables, altPaths }).                  
  • Flagship highlight order per pillar (default  
  selected on load = #1 in each pillar, with all 5
  reachable via the system selector):             
      1. Marketing: MKT-1 Recordings into posts   
      (showcase audio -> rules+AI -> brand check -
      > approval), with MKT-2..5 in selector.     
      2. Sales: SAL-1 Enquiry desk (showcase      
      multi-channel normalization -> rules+AI ->  
      4-way switch -> approval), with SAL-2..5 in 
      selector.                                   
      3. Support: SUP-2 Messages sorted and routed
      (showcase rules+AI triage -> SLA clock ->   
      SUP-1/SUP-4 handoff), with SUP-1, SUP-3..5  
      in selector.                                
      4. Finance: FIN-1 Overdue invoices chased or
      FIN-2 Bills entered (showcase scheduled loop +
      reply switch / PDF check + approval), with  
      all FIN-1..5 in selector.                   
      5. Operations: OPS-2 Customer onboarding    
      (showcase intake checklist + cross-pillar   
      SAL-2 kickoff handoff) or OPS-3 Orders to   
      fulfilment, with all OPS-1..5 in selector.  
                                                  
                                                  
  3. Phased build plan (executable cleanly in one 
  task after approval)                            
                                                  
  1. Phase 1 — Data model verification: Encode all
  25 systems + 22 CORE workflows + cross-pillar   
  links into workflows-data.js directly verified  
  against registry.json and blueprint/*.py (zero  
  invented claims).                               
  2. Phase 2 — HTML shell & CSS layout: Build     
  website/experience/index.html and experience.css
  reusing site.css tokens, responsive breakpoints 
  (1200/960/640/360px), and CSP-safe asset paths. 
  3. Phase 3 — Interactive explorer &             
  accessibility: Build experience.js (pillar tabs,
  system selector, scenario branch selector, step 
  scrubber, cross-pillar jump links, Core         
  inspector, ←/→ keyboard support, prefers-       
  reduced-motion, PostHog non-PII events).        
  4. Phase 4 — Site integration: Update sitemap.  
  xml, llms.txt, navigation/footer links, README. 
  md, and DESIGN.md.                              
  5. Phase 5 — Verification: Run Playwright       
  browser tests across 320, 375, 390, 768, 1024,  
  1280, 1440, 1920px (checking zero horizontal    
  overflow, console errors,                       
  tab/step/branch/handoff interactions, keyboard  
  navigation, reduced-motion), axe-core           
  accessibility audit, and HTML/SEO metadata      
  checks.                                         
                                                  
  4. Testing plan                                 
                                                  
  • Functional: Switching all 5 pillars, all 25   
  systems, scenario branch buttons, step scrubber 
  (Prev/Next/click step), cross-pillar handoff    
  jumps, and expandable technical <details>.      
  • Responsive: Zero horizontal overflow and      
  readable layout at 320, 375, 390, 768, 1024,    
  1280, 1440, 1920px.                             
  • Accessibility: axe-core zero critical/serious 
  violations, keyboard-only navigation (Tab,      
  Enter/Space, ←/→), focus ring visibility, aria- 
  selected/aria-live updates.                     
  • CSP & Static integrity: Verify no inline      
  <script> or external unapproved hosts violate   
  website/_headers CSP.                           
  ──────                                          
  SECTION 8: Risks, unknowns and questions        
  requiring my decision                           
                                                  
  Risks & Unknowns                                
                                                  
  1. Branch deployment state: Right now           
  feature/experience-page has autoflow_blueprint/ 
  (wave 4 + model fitness tests) merged on top of 
  an older website/ snapshot? Let's be careful: we
  must verify when creating PRs whether website/  
  on feature/experience-page differs from main or 
  needs main's latest website/ files merged before
  PR—do not merge autoflow_blueprint/ secrets/docs
  into website/ deploy root. (Also                
  autoflow_blueprint/install/registry.json        
  documents what is built vs ALT stubs switched   
  off; copy must clearly distinguish standard     
  capability from optional integrations so no non-
  existent live connector is promised.)           
  2. CSP (unsafe-inline / self-hosted JS):        
  website/_headers restricts scripts to 'self',   
  PostHog, and Cloudflare Insights. All           
  /experience/ code must be static .js/.css files 
  inside website/.                                
  3. Rule tension in docs/website/DESIGN.md:      
  DESIGN.md currently states "Header: logo, four  
  links, one Book a call button" and "No dense    
  workflow diagrams." Adding /experience/ to the  
  header requires either replacing one link,      
  adding a 5th link (or placing it in Hero        
  secondary CTA + Footer), and documenting        
  /experience/'s interactive diagram exception in 
  DESIGN.md.
  4. Unknown: Whether any real screenshot (data-  
  slot) or live demo sandbox link should be       
  surfaced, or strictly illustrative interactive  
  workflow simulations based on the blueprint     
  rules.
  
  Questions for your decision before I start      
  building
  
  1. Navigation placement: Where should           
  /experience/ be linked from?
      • (a) Add "Experience" (or "How it works" ->
      /experience/) in the top desktop nav (4 or 5
      links), mobile drawer, footer, and a        
      secondary CTA on the homepage hero.         
      • (b) Keep the 4 desktop nav links unchanged
      and feature /experience/ in the homepage    
      hero secondary link, mobile drawer, and     
      footer.
  2. Copy framing for built vs ALT tools: On      
  /experience/, should we describe integrations   
  strictly at the capability level shown in MAIN  
  (e.g., email, web forms, WhatsApp, calendar,    
  accounting export) and label optional ALT paths 
  (Google Calendar, Slack, Drive, Razorpay,       
  Shopify/Shiprocket) only where explicitly built 
  in autoflow_blueprint, omitting unbuilt ALT APIs
  (MKT-5 Graph/YT/LinkedIn stats, OPS-3 Shiprocket,
  OPS-4 Google Maps)?
  3. Default scope on first load: Should          
  /experience/ open on Marketing -> MKT-1         
  (matching the locked pillar order) or open on a 
  Cross-Pillar Overview / Sales -> SAL-1 with the 
  5-pillar bar right above it?
  4. Branch workflow for building: Should we      
  implement /experience/ right here on            
  feature/experience-page once you confirm these  
  choices?
