# AutoFlow Experience — Complete 149-Workflow & Node-Level Inventory

Generated deterministically from `autoflow_blueprint/install/registry.json`, the 149 workflow JSON files under `autoflow_blueprint/workflows/`, and `website/experience/workflows-data.js` (`window.AUTOFLOW_WORKFLOW_GRAPH`).

Every workflow key, node name, n8n node type, condition expression, edge connection, subworkflow call, table, and credential below is directly observed from those files. Where runtime data shapes or unexported settings differ per client deployment, they are marked as configured in `Config` / `settings.py` rather than invented.

## Five Business Pillars (25 Systems, 127 Workflows)

### Pillar 1: Marketing
- **Pillar Outcome:** Content goes out every week without inventing quotes or metrics.
- **Pillar Page:** `/social-media-automation/`

### System MKT-1: Recordings into posts
- **Business Use Case:** Turns long talks, calls or videos into brand-checked social drafts using verbatim quotes.
- **MAIN Entrypoints (1):** `MKT1_MAIN_01`
- **SUB Workflows (2):** `MKT1_SUB_10`, `MKT1_SUB_11`

#### `MKT1_MAIN_01` — MKT1 MAIN 01 New Recording (MAIN)
- **Purpose:** Turns an uploaded talk, podcast or video into draft posts: the best moments in the speaker's exact words with the time, each brand-checked and sent to the owner to approve. Nothing is posted.
- **Source JSON:** `autoflow_blueprint/workflows/mkt1/main/MKT1_MAIN_01.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `MKT1_SUB_10`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **Recording form** (`n8n-nodes-base.formTrigger (v2.2)`, role: `trigger`, phase: `TRIGGERS`): Public form. Path: mkt1-recording _Params:_ form: "Turn a recording into posts"
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: mkt1-main01-test _Params:_ path: `mkt1-main01-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run MKT1_SUB_10** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `MKT1_SUB_10`]: Calls MKT1_SUB_10. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** Recording form --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run MKT1_SUB_10

#### `MKT1_SUB_10` — MKT1 SUB 10 Find Moments (SUB)
- **Purpose:** Transcribes a recording (CORE SUB 68), scores every segment by fixed rules, asks the model to pick the moments (CORE SUB 50), keeps only real, safe segments and fills up from the rules, then drafts one post per moment (MKT1 SUB 11). A recording is done once.
- **Source JSON:** `autoflow_blueprint/workflows/mkt1/MKT1_SUB_10.json` (18 nodes, 19 edges)
- **Data Tables:** `mkt_posts`, `mkt_brand_rules`, `core_run_log`
- **Subworkflows Called:** `CORE_SUB_50`, `CORE_SUB_62`, `CORE_SUB_63`, `CORE_SUB_68`, `MKT1_SUB_11`
- **Credentials:** None required
- **Nodes & Logic (18):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `TRANSCRIPT`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Read the request** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `TRANSCRIPT`): The form gives the file as binary; the test webhook gives segments. One recording key per recording. _Params:_ Inline JS (8 lines): The form gives the file as binary; the test webhook gives segments. One recording key per recording.
  - **Done before?** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `TRANSCRIPT`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Plan transcription** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `TRANSCRIPT`): A recording already turned into drafts is not done again: it skips transcription (no segments). _Params:_ Inline JS (5 lines): A recording already turned into drafts is not done again: it skips transcription (no segments).
  - **Transcribe** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `TRANSCRIPT`) [calls `CORE_SUB_68`]: Calls CORE SUB 68 Transcribe Audio. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Ask for brand rules** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `MOMENTS`): Rules score each segment; the model picks; only real, safe segments stay; the rules fill up. _Params:_ Inline JS (2 lines)
  - **Brand rules** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `MOMENTS`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Ask for moments** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `MOMENTS`): Fixed rules, the editor's first pass: a number, a lesson or contrast word, talking to 'you', a good length; filler and _Params:_ Inline JS (32 lines): Fixed rules, the editor's first pass: a number, a lesson or contrast word, talking to 'you', a good length; filler and
  - **Use the model?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `MOMENTS`): Rules score each segment; the model picks; only real, safe segments stay; the rules fill up. _Params:_ ={{ $json.want_model }} [true]
  - **Ask the model** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `MOMENTS`) [calls `CORE_SUB_50`]: Calls CORE SUB 50 LLM Call. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Rules only** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `MOMENTS`): Lane node: settings.content.use_model is off, or there is no transcript. _Params:_ JSON keys: empty
  - **Pick moments** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `MOMENTS`): The model's picks count only when the segment exists, is not filler, breaks no brand rule, scores at least 0 and is not _Params:_ Inline JS (21 lines): The model's picks count only when the segment exists, is not filler, breaks no brand rule, scores at least 0 and is not
  - **Any moments?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `DRAFTS`): One post per moment: draft, brand check, owner's approval, saved (MKT1 SUB 11). Result and run log. _Params:_ ={{ !$json._none }} [true]
  - **Draft each** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `DRAFTS`) [calls `MKT1_SUB_11`]: Calls MKT1_SUB_11. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **No moments** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `DRAFTS`): Lane node: already done, no transcript, or no segment good enough. _Params:_ JSON keys: empty
  - **Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `DRAFTS`): One post per moment: draft, brand check, owner's approval, saved (MKT1 SUB 11). Result and run log. _Params:_ Inline JS (9 lines)
  - **Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `DRAFTS`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `DRAFTS`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **Use the model?:** `Yes (True)` → **Ask the model**; `No (False)` → **Rules only**
  - **Any moments?:** `Yes (True)` → **Draft each**; `No (False)` → **No moments**
- **Connections (19):** Start --> Read the request | Read the request --> Done before? | Done before? --> Plan transcription | Plan transcription --> Transcribe | Transcribe --> Ask for brand rules | Ask for brand rules --> Brand rules | Brand rules --> Ask for moments | Ask for moments --> Use the model? | Use the model? --[Yes (True)]--> Ask the model | Use the model? --[No (False)]--> Rules only | Ask the model --> Pick moments | Rules only --> Pick moments | Pick moments --> Any moments? | Any moments? --[Yes (True)]--> Draft each | Any moments? --[No (False)]--> No moments | Draft each --> Build result | No moments --> Build result | Build result --> Write run log | Write run log --> Return

#### `MKT1_SUB_11` — MKT1 SUB 11 Draft One Post (SUB)
- **Purpose:** One moment into one post: the owner's template around the speaker's exact words and time, the brand check (MKT3 SUB 10), the owner's approval (CORE SUB 55, with any brand issues on the card), saved to mkt_posts as approved or rejected. Never posts.
- **Source JSON:** `autoflow_blueprint/workflows/mkt1/MKT1_SUB_11.json` (8 nodes, 7 edges)
- **Data Tables:** `mkt_posts`, `mkt_checks`
- **Subworkflows Called:** `CORE_SUB_55`, `CORE_SUB_63`, `MKT3_SUB_10`
- **Credentials:** None required
- **Nodes & Logic (8):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `DRAFT AND CHECK`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Write the draft** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `DRAFT AND CHECK`): The owner's template around the exact quote and time; the brand check. _Params:_ Inline JS (7 lines)
  - **Brand check** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `DRAFT AND CHECK`) [calls `MKT3_SUB_10`]: Calls MKT3 SUB 10 Check Draft. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Card for approval** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `APPROVE AND SAVE`): The owner approves, edits or rejects (brand issues on the card); saved to mkt_posts. Never posts. _Params:_ Inline JS (5 lines)
  - **Owner approves** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `gate`, phase: `APPROVE AND SAVE`) [calls `CORE_SUB_55`]: Calls CORE SUB 55 Approve. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Save the post** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `APPROVE AND SAVE`): The owner approves, edits or rejects (brand issues on the card); saved to mkt_posts. Never posts. _Params:_ Inline JS (8 lines)
  - **Save** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `APPROVE AND SAVE`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `APPROVE AND SAVE`): Ending. ctx.post_saved. _Params:_ Inline JS (2 lines)
- **Connections (7):** Start --> Write the draft | Write the draft --> Brand check | Brand check --> Card for approval | Card for approval --> Owner approves | Owner approves --> Save the post | Save the post --> Save | Save --> Return

### System MKT-2: Posts scheduled
- **Business Use Case:** Publishes only pre-approved posts inside channel windows, daily caps and duplicate guards.
- **MAIN Entrypoints (1):** `MKT2_MAIN_01`
- **SUB Workflows (1):** `MKT2_SUB_10`

#### `MKT2_MAIN_01` — MKT2 MAIN 01 Posting Run (MAIN)
- **Purpose:** Every 15 minutes posts the next approved post per channel inside its window (gap, daily cap and no near copies kept), saves its link and serial, and alerts the owner about any failure or held post.
- **Source JSON:** `autoflow_blueprint/workflows/mkt2/main/MKT2_MAIN_01.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `MKT2_SUB_10`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **Every 15 minutes** (`n8n-nodes-base.scheduleTrigger (v1.2)`, role: `trigger`, phase: `TRIGGERS`): Every 15 minutes; it only posts inside a channel's window. _Params:_ schedule rule: `{"interval":[{"field":"cronExpression","expression":"*/15 * * * *"}]}`
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: mkt2-main01-test _Params:_ path: `mkt2-main01-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run MKT2_SUB_10** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `MKT2_SUB_10`]: Calls MKT2_SUB_10. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** Every 15 minutes --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run MKT2_SUB_10

#### `MKT2_SUB_10` — MKT2 SUB 10 Posting Run (SUB)
- **Purpose:** Posts the next approved post per channel when it is inside the channel's window and past today's minute, with the gap and daily cap kept and no near copy of a recent post (held for a person). CORE SUB 69 posts and reads back (dry run in tests); the post gets its serial, link and time, or a failure alert.
- **Source JSON:** `autoflow_blueprint/workflows/mkt2/MKT2_SUB_10.json` (18 nodes, 18 edges)
- **Data Tables:** `mkt_posts`, `core_run_log`
- **Subworkflows Called:** `CORE_SUB_61`, `CORE_SUB_62`, `CORE_SUB_63`, `CORE_SUB_69`
- **Credentials:** None required
- **Nodes & Logic (18):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `WHAT GOES NOW`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Ask for posts** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WHAT GOES NOW`): Approved posts only; window, today's minute, gap, daily cap, no near copy. _Params:_ Inline JS (2 lines)
  - **Posts** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `WHAT GOES NOW`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **What goes now?** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WHAT GOES NOW`): Approved posts only; window, today's minute, gap, daily cap, no near copy. _Params:_ Inline JS (41 lines): Which post goes now, per channel. Only status 'approved' with a name in approved_by. Inside a window, at or after that
  - **Anything to post?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `WHAT GOES NOW`): Approved posts only; window, today's minute, gap, daily cap, no near copy. _Params:_ ={{ !$json._none }} [true]
  - **Publish** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `POST`) [calls `CORE_SUB_69`]: Calls CORE SUB 69 Publish Post. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Nothing due** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `POST`): Lane node: no channel is in its window, or nothing approved is due, or the gap or cap holds. _Params:_ JSON keys: empty
  - **Save or alert** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `POST`): Posted: serial, link, time. Failed: status failed, the error, and an alert to the owner. _Params:_ Inline JS (9 lines): Posted: serial, link, time. Failed: status failed, the error, and an alert to the owner.
  - **Save** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `POST`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Alert** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `POST`) [calls `CORE_SUB_61`]: Calls CORE SUB 61 Alert Team. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Nothing due: on** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `POST`): Lane node: carries the empty run past the posting steps. _Params:_ JSON keys: empty
  - **Held? Tell the owner** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HELD AND FINISH`): Held near copies are marked once and the owner is told; posted and failed results are gathered. _Params:_ Inline JS (9 lines): Held near copies are marked once and the owner is told; posted and failed results are gathered.
  - **Mark held** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HELD AND FINISH`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **One item** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HELD AND FINISH`): Back to one item after the per-row saves. _Params:_ Inline JS (2 lines)
  - **Tell the owner** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HELD AND FINISH`) [calls `CORE_SUB_61`]: Calls CORE SUB 61 Alert Team. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HELD AND FINISH`): Near copies held and the owner told; result and a run-log row. _Params:_ Inline JS (4 lines)
  - **Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HELD AND FINISH`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HELD AND FINISH`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **Anything to post?:** `Yes (True)` → **Publish**; `No (False)` → **Nothing due**
- **Connections (18):** Start --> Ask for posts | Ask for posts --> Posts | Posts --> What goes now? | What goes now? --> Anything to post? | Anything to post? --[Yes (True)]--> Publish | Anything to post? --[No (False)]--> Nothing due | Publish --> Save or alert | Save or alert --> Save | Save --> Alert | Alert --> Held? Tell the owner | Nothing due --> Nothing due: on | Nothing due: on --> Held? Tell the owner | Held? Tell the owner --> Mark held | Mark held --> One item | One item --> Tell the owner | Tell the owner --> Build result | Build result --> Write run log | Write run log --> Return

### System MKT-3: Brand check on every draft
- **Business Use Case:** Checks any social or newsletter draft against brand rules and returns exact word-level fixes.
- **MAIN Entrypoints (1):** `MKT3_MAIN_01`
- **SUB Workflows (1):** `MKT3_SUB_10`

#### `MKT3_MAIN_01` — MKT3 MAIN 01 Check (MAIN)
- **Purpose:** Checks a pasted draft against the brand sheet and returns exact fixes. Never publishes.
- **Source JSON:** `autoflow_blueprint/workflows/mkt3/main/MKT3_MAIN_01.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `MKT3_SUB_10`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **Check a draft form** (`n8n-nodes-base.formTrigger (v2.2)`, role: `trigger`, phase: `TRIGGERS`): Public form. Path: mkt3-check _Params:_ form: "Brand check"
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: mkt3-main01-test _Params:_ path: `mkt3-main01-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run MKT3_SUB_10** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `MKT3_SUB_10`]: Calls MKT3_SUB_10. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** Check a draft form --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run MKT3_SUB_10

#### `MKT3_SUB_10` — MKT3 SUB 10 Check Draft (SUB)
- **Purpose:** Checks one draft against the brand sheet: banned words, required lines, claims, names, length, links, hashtags, alt text, shouting and exclamation marks; optionally the model on tone and claims (its flags must quote the draft). Returns pass or issues, each with the quoted words and an exact fix. Never publishes.
- **Source JSON:** `autoflow_blueprint/workflows/mkt3/MKT3_SUB_10.json` (10 nodes, 10 edges)
- **Data Tables:** `mkt_brand_rules`, `mkt_checks`
- **Subworkflows Called:** `CORE_SUB_50`, `CORE_SUB_63`
- **Credentials:** None required
- **Nodes & Logic (10):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `RULES`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Ask for the brand sheet** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `RULES`): Callers set ctx.brand_request; the MAIN gives it in raw (test webhook) or as the form's Channel and Draft. _Params:_ Inline JS (5 lines): Callers set ctx.brand_request; the MAIN gives it in raw (test webhook) or as the form's Channel and Draft.
  - **Brand sheet** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `RULES`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Check by rules** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `RULES`): The brand sheet: banned, required, claims, names, limits; shouting and exclamation marks. _Params:_ Inline JS (35 lines)
  - **Ask the model?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `MODEL`): Tone and claims the rules did not catch (CORE SUB 50); a flag must quote the draft. _Params:_ ={{ $json.brand_model }} [true]
  - **Ask the model** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `MODEL`) [calls `CORE_SUB_50`]: Calls CORE SUB 50 LLM Call. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Rules are enough** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `MODEL`): Lane node: the model is off, or the rules already found a tone or claim problem. _Params:_ JSON keys: empty
  - **Result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `MODEL`): Tone and claims the rules did not catch (CORE SUB 50); a flag must quote the draft. _Params:_ Inline JS (31 lines): A model flag counts only if its quote is in the draft. The result is pass, or the issues with their exact fixes.
  - **Save the check** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SAVE`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE`): Ending. ctx.brand_check (and ctx.result): result, issues [{kind, quote, fix, by}]. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **Ask the model?:** `Yes (True)` → **Ask the model**; `No (False)` → **Rules are enough**
- **Connections (10):** Start --> Ask for the brand sheet | Ask for the brand sheet --> Brand sheet | Brand sheet --> Check by rules | Check by rules --> Ask the model? | Ask the model? --[Yes (True)]--> Ask the model | Ask the model? --[No (False)]--> Rules are enough | Ask the model --> Result | Rules are enough --> Result | Result --> Save the check | Save the check --> Return

### System MKT-4: Newsletter drafted
- **Business Use Case:** Compiles a monthly newsletter strictly from real posts, updates and FAQs for the owner.
- **MAIN Entrypoints (2):** `MKT4_MAIN_01`, `MKT4_MAIN_02`
- **SUB Workflows (2):** `MKT4_SUB_10`, `MKT4_SUB_11`

#### `MKT4_MAIN_01` — MKT4 MAIN 01 Monthly Draft (MAIN)
- **Purpose:** On the 1st of each month drafts the newsletter from last month's posts, updates and common questions only, checks every link and the brand rules, and sends the draft to the owner. Never sends to the list.
- **Source JSON:** `autoflow_blueprint/workflows/mkt4/main/MKT4_MAIN_01.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `MKT4_SUB_10`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **First of each month** (`n8n-nodes-base.scheduleTrigger (v1.2)`, role: `trigger`, phase: `TRIGGERS`): 09:40 on the 1st: last month's draft. _Params:_ schedule rule: `{"interval":[{"field":"cronExpression","expression":"40 9 1 * *"}]}`
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: mkt4-main01-test _Params:_ path: `mkt4-main01-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run MKT4_SUB_10** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `MKT4_SUB_10`]: Calls MKT4_SUB_10. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** First of each month --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run MKT4_SUB_10

#### `MKT4_MAIN_02` — MKT4 MAIN 02 Add an Update (MAIN)
- **Purpose:** The owner adds a win, launch, event or case study for the newsletter.
- **Source JSON:** `autoflow_blueprint/workflows/mkt4/main/MKT4_MAIN_02.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `MKT4_SUB_11`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **Update form** (`n8n-nodes-base.formTrigger (v2.2)`, role: `trigger`, phase: `TRIGGERS`): Public form. Path: mkt4-update _Params:_ form: "Add an update for the newsletter"
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: mkt4-main02-test _Params:_ path: `mkt4-main02-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run MKT4_SUB_11** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `MKT4_SUB_11`]: Calls MKT4_SUB_11. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** Update form --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run MKT4_SUB_11

#### `MKT4_SUB_10` — MKT4 SUB 10 Draft Newsletter (SUB)
- **Purpose:** Gathers the month's posts, updates and common questions, drafts the newsletter from them only, checks every link (a broken one is taken out and listed), runs the brand check, and sends the draft to the owner. Never to the list.
- **Source JSON:** `autoflow_blueprint/workflows/mkt4/MKT4_SUB_10.json` (18 nodes, 18 edges)
- **Data Tables:** `mkt_posts`, `mkt_updates`, `sup_tickets`, `mkt_newsletters`
- **Subworkflows Called:** `CORE_SUB_56`, `CORE_SUB_63`, `MKT3_SUB_10`
- **Credentials:** None required
- **Nodes & Logic (18):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `GATHER AND DRAFT`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Which month?** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `GATHER AND DRAFT`): The month's posts, updates and support questions; main story, items, question, call to action, subjects. _Params:_ Inline JS (11 lines)
  - **Posts** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `GATHER AND DRAFT`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Ask for updates** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `GATHER AND DRAFT`): The month's posts, updates and support questions; main story, items, question, call to action, subjects. _Params:_ Inline JS (2 lines)
  - **Updates** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `GATHER AND DRAFT`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Ask for questions** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `GATHER AND DRAFT`): The month's posts, updates and support questions; main story, items, question, call to action, subjects. _Params:_ Inline JS (2 lines)
  - **Questions** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `GATHER AND DRAFT`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Draft** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `GATHER AND DRAFT`): From the month's material only. Main story: the latest launch, win or case study, else the latest post. Then up to _Params:_ Inline JS (28 lines): From the month's material only. Main story: the latest launch, win or case study, else the latest post. Then up to
  - **Check on the web?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `LINKS`): Every link opened once; a broken one is taken out and listed. _Params:_ ={{ !!$json._link && $json.test_mode !== true }} [true]
  - **Open the link** (`n8n-nodes-base.httpRequest (v4.2)`, role: `io`, phase: `LINKS`): Opens each link once. A status of 400 or more, or no answer, is a broken link. _Params:_ GET ={{ $json._link }}
  - **Test: link status given** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `LINKS`): Lane node: test mode (raw.link_status) or no link to check. _Params:_ JSON keys: empty
  - **Fix the links** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `LINKS`): A broken link is taken out of the draft and listed for the owner. Nothing else changes. _Params:_ Inline JS (11 lines): A broken link is taken out of the draft and listed for the owner. Nothing else changes.
  - **Brand check** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `CHECK AND SEND TO THE OWNER`) [calls `MKT3_SUB_10`]: Calls MKT3 SUB 10 Check Draft. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Draft to the owner** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHECK AND SEND TO THE OWNER`): Brand check (MKT3 SUB 10); the draft with subject options to the owner only; saved. _Params:_ Inline JS (6 lines)
  - **Send to the owner** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `CHECK AND SEND TO THE OWNER`) [calls `CORE_SUB_56`]: Calls CORE SUB 56 Send Message. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Save the draft** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHECK AND SEND TO THE OWNER`): Brand check (MKT3 SUB 10); the draft with subject options to the owner only; saved. _Params:_ Inline JS (8 lines)
  - **Save** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `CHECK AND SEND TO THE OWNER`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHECK AND SEND TO THE OWNER`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **Check on the web?:** `Yes (True)` → **Open the link**; `No (False)` → **Test: link status given**
- **Connections (18):** Start --> Which month? | Which month? --> Posts | Posts --> Ask for updates | Ask for updates --> Updates | Updates --> Ask for questions | Ask for questions --> Questions | Questions --> Draft | Draft --> Check on the web? | Check on the web? --[Yes (True)]--> Open the link | Check on the web? --[No (False)]--> Test: link status given | Open the link --> Fix the links | Test: link status given --> Fix the links | Fix the links --> Brand check | Brand check --> Draft to the owner | Draft to the owner --> Send to the owner | Send to the owner --> Save the draft | Save the draft --> Save | Save --> Return

#### `MKT4_SUB_11` — MKT4 SUB 11 Add Update (SUB)
- **Purpose:** Saves a win, launch, event or case study for the newsletter.
- **Source JSON:** `autoflow_blueprint/workflows/mkt4/MKT4_SUB_11.json` (4 nodes, 3 edges)
- **Data Tables:** `mkt_updates`
- **Subworkflows Called:** `CORE_SUB_63`
- **Credentials:** None required
- **Nodes & Logic (4):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `SAVE`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Read the form** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE`): One update for the month's newsletter. _Params:_ Inline JS (5 lines)
  - **Save** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SAVE`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE`): Ending. _Params:_ Inline JS (2 lines)
- **Connections (3):** Start --> Read the form | Read the form --> Save | Save --> Return

### System MKT-5: One performance report
- **Business Use Case:** Delivers a consistent monthly report comparing real table numbers against the month before.
- **MAIN Entrypoints (1):** `MKT5_MAIN_01`
- **SUB Workflows (1):** `MKT5_SUB_10`

#### `MKT5_MAIN_01` — MKT5 MAIN 01 Monthly Report (MAIN)
- **Purpose:** On the 2nd of each month sends the owner one marketing report: the same numbers as always against the month before, best and worst post, leads by source, and three observations that each name a number from the report.
- **Source JSON:** `autoflow_blueprint/workflows/mkt5/main/MKT5_MAIN_01.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `MKT5_SUB_10`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **Second of each month** (`n8n-nodes-base.scheduleTrigger (v1.2)`, role: `trigger`, phase: `TRIGGERS`): 10:35 on the 2nd: last month's report. _Params:_ schedule rule: `{"interval":[{"field":"cronExpression","expression":"35 10 2 * *"}]}`
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: mkt5-main01-test _Params:_ path: `mkt5-main01-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run MKT5_SUB_10** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `MKT5_SUB_10`]: Calls MKT5_SUB_10. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** Second of each month --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run MKT5_SUB_10

#### `MKT5_SUB_10` — MKT5 SUB 10 Make Report (SUB)
- **Purpose:** Computes the period's numbers from mkt_metrics and sal_leads against the period before, builds the report (CORE SUB 67), adds three observations that each name a number from the report (CORE SUB 50, checked; fixed ones otherwise), and sends it to the owner.
- **Source JSON:** `autoflow_blueprint/workflows/mkt5/MKT5_SUB_10.json` (17 nodes, 17 edges)
- **Data Tables:** `mkt_metrics`, `sal_leads`, `core_run_log`
- **Subworkflows Called:** `CORE_SUB_50`, `CORE_SUB_56`, `CORE_SUB_61`, `CORE_SUB_62`, `CORE_SUB_63`, `CORE_SUB_67`
- **Credentials:** None required
- **Nodes & Logic (17):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `NUMBERS`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Which period?** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `NUMBERS`): The period and the one before; metrics and leads; totals, rate, followers at period end, leads by source, posts. _Params:_ Inline JS (12 lines)
  - **Metrics** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `NUMBERS`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Ask for leads** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `NUMBERS`): The period and the one before; metrics and leads; totals, rate, followers at period end, leads by source, posts. _Params:_ Inline JS (2 lines)
  - **Leads** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `NUMBERS`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Compute** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `NUMBERS`): Totals for a period: sums of reach, engagements and clicks; followers at the end of the period (last value per channel); _Params:_ Inline JS (26 lines): Totals for a period: sums of reach, engagements and clicks; followers at the end of the period (last value per channel);
  - **Build the report** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `NUMBERS`) [calls `CORE_SUB_67`]: Calls CORE SUB 67 Report Builder. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Ask for observations** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `OBSERVATIONS`): Three observations, each naming a number in the report (CORE SUB 50, checked), else fixed ones. _Params:_ Inline JS (6 lines)
  - **Use the model?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `OBSERVATIONS`): Three observations, each naming a number in the report (CORE SUB 50, checked), else fixed ones. _Params:_ ={{ $json.want_model }} [true]
  - **Ask the model** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `OBSERVATIONS`) [calls `CORE_SUB_50`]: Calls CORE SUB 50 LLM Call. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Fixed observations only** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `OBSERVATIONS`): Lane node: settings.reporting.use_model is off. _Params:_ JSON keys: empty
  - **Check the observations** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `OBSERVATIONS`): An observation counts only if it names a number that is in the report. Missing ones are filled with fixed observations. _Params:_ Inline JS (26 lines): An observation counts only if it names a number that is in the report. Missing ones are filled with fixed observations.
  - **Send to the owner** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SEND`) [calls `CORE_SUB_56`]: Calls CORE SUB 56 Send Message. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Tell the owner** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SEND`) [calls `CORE_SUB_61`]: Calls CORE SUB 61 Alert Team. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SEND`): The report to the owner by email and chat; result and a run-log row. _Params:_ Inline JS (5 lines)
  - **Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SEND`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SEND`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **Use the model?:** `Yes (True)` → **Ask the model**; `No (False)` → **Fixed observations only**
- **Connections (17):** Start --> Which period? | Which period? --> Metrics | Metrics --> Ask for leads | Ask for leads --> Leads | Leads --> Compute | Compute --> Build the report | Build the report --> Ask for observations | Ask for observations --> Use the model? | Use the model? --[Yes (True)]--> Ask the model | Use the model? --[No (False)]--> Fixed observations only | Ask the model --> Check the observations | Fixed observations only --> Check the observations | Check the observations --> Send to the owner | Send to the owner --> Tell the owner | Tell the owner --> Build result | Build result --> Write run log | Write run log --> Return

### Pillar 2: Sales
- **Pillar Outcome:** Every enquiry gets a fast, safe reply and no lead slips through.
- **Pillar Page:** `/sales-automation/`

### System SAL-1: Enquiry desk
- **Business Use Case:** Captures every sales enquiry, classifies intent/urgency, drafts a safe reply and sends a daily scorecard.
- **MAIN Entrypoints (5):** `SAL1_MAIN_01`, `SAL1_MAIN_02`, `SAL1_MAIN_03`, `SAL1_MAIN_04`, `SAL1_MAIN_05`
- **SUB Workflows (1):** `SAL1_SUB_10`

#### `SAL1_MAIN_01` — SAL1 MAIN 01 Form Enquiry (MAIN)
- **Purpose:** MAIN intake for the demo. A web form enquiry gets a reply, a lead record and a team alert.
- **Source JSON:** `autoflow_blueprint/workflows/sal1/main/SAL1_MAIN_01.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `SAL1_SUB_10`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **Enquiry form** (`n8n-nodes-base.formTrigger (v2.2)`, role: `trigger`, phase: `MAIN INTAKE: FORM ENQUIRY`): Public form. Path: sal1-enquiry _Params:_ form: "Send us your enquiry"
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `MAIN INTAKE: FORM ENQUIRY`): Credential: Header Auth named 'AutoFlow Test Key'. Path: sal1-main01-test _Params:_ path: `sal1-main01-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every SAL-1 run carries. raw = what the trigger received. _Params:_ Inline JS (11 lines): Builds the context every SAL-1 run carries. raw = what the trigger received.
  - **Run SAL1 SUB 10** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `SAL1_SUB_10`]: Calls SAL1_SUB_10. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** Enquiry form --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run SAL1 SUB 10

#### `SAL1_MAIN_02` — SAL1 MAIN 02 Email Enquiry (MAIN)
- **Purpose:** ALT intake. New emails in the enquiry inbox go through the same steps. Auto-replies are logged, not answered.
- **Source JSON:** `autoflow_blueprint/workflows/sal1/alt/SAL1_MAIN_02.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `SAL1_SUB_10`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook; IMAP 'AutoFlow Enquiry Inbox'
- **Nodes & Logic (7):**
  - **New email** (`n8n-nodes-base.emailReadImap (v2)`, role: `trigger`, phase: `ALT INTAKE: EMAIL ENQUIRY`): Credential: IMAP for the inbox this system watches. _Params:_ JSON keys: mailbox, postProcessAction, format, downloadAttachments, options
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `ALT INTAKE: EMAIL ENQUIRY`): Credential: Header Auth named 'AutoFlow Test Key'. Path: sal1-main02-test _Params:_ path: `sal1-main02-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every SAL-1 run carries. raw = what the trigger received. _Params:_ Inline JS (11 lines): Builds the context every SAL-1 run carries. raw = what the trigger received.
  - **Run SAL1 SUB 10** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `SAL1_SUB_10`]: Calls SAL1_SUB_10. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** New email --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run SAL1 SUB 10

#### `SAL1_MAIN_03` — SAL1 MAIN 03 Daily Scorecard (MAIN)
- **Purpose:** Once a day: counts enquiries by status and intent, the ones not finished yet (waiting for approval, or stopped) and the average time to first reply, and posts the numbers to the team.
- **Source JSON:** `autoflow_blueprint/workflows/sal1/main/SAL1_MAIN_03.json` (8 nodes, 7 edges)
- **Data Tables:** None
- **Subworkflows Called:** `CORE_SUB_61`, `CORE_SUB_63`
- **Credentials:** None required
- **Nodes & Logic (8):**
  - **Every day at 9:00** (`n8n-nodes-base.scheduleTrigger (v1.2)`, role: `trigger`, phase: `EVERY MORNING`): Runs on cron 0 9 * * * (instance time zone). _Params:_ schedule rule: `{"interval":[{"field":"cronExpression","expression":"0 9 * * *"}]}`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads settings. Stops if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads settings. Stops if the kill switch is on. _Params:_ JSON keys: empty
  - **Ask for enquiries** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `COUNT AND POST`): Reads enquiries, counts the last 24 hours, posts to the team. _Params:_ Inline JS (2 lines)
  - **Read enquiries** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `COUNT AND POST`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Count the day** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `COUNT AND POST`): Reads enquiries, counts the last 24 hours, posts to the team. _Params:_ Inline JS (11 lines): A row keeps the status 'received' until its run finishes: it is waiting for an approval, or its run stopped.
  - **Post scorecard** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `COUNT AND POST`) [calls `CORE_SUB_61`]: Calls CORE SUB 61 Alert Team. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Ask for enquiries**
- **Connections (7):** Every day at 9:00 --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Ask for enquiries | Ask for enquiries --> Read enquiries | Read enquiries --> Count the day | Count the day --> Post scorecard

#### `SAL1_MAIN_04` — SAL1 MAIN 04 WhatsApp Enquiry (MAIN)
- **Purpose:** ALT intake. WhatsApp messages from the Cloud API go through the same steps; replies go back on WhatsApp.
- **Source JSON:** `autoflow_blueprint/workflows/sal1/alt/SAL1_MAIN_04.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `SAL1_SUB_10`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **WhatsApp webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `ALT INTAKE: WHATSAPP ENQUIRY`): Path: sal1-whatsapp _Params:_ path: `sal1-whatsapp`, method: `POST`
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `ALT INTAKE: WHATSAPP ENQUIRY`): Credential: Header Auth named 'AutoFlow Test Key'. Path: sal1-main04-test _Params:_ path: `sal1-main04-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every SAL-1 run carries. raw = what the trigger received. _Params:_ Inline JS (11 lines): Builds the context every SAL-1 run carries. raw = what the trigger received.
  - **Run SAL1 SUB 10** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `SAL1_SUB_10`]: Calls SAL1_SUB_10. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** WhatsApp webhook --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run SAL1 SUB 10

#### `SAL1_MAIN_05` — SAL1 MAIN 05 Webhook Enquiry (MAIN)
- **Purpose:** ALT intake. Any system that can POST JSON (website, CRM, ad lead forms) feeds the same steps.
- **Source JSON:** `autoflow_blueprint/workflows/sal1/alt/SAL1_MAIN_05.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `SAL1_SUB_10`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook; Header Auth 'AutoFlow Intake Key'
- **Nodes & Logic (7):**
  - **Enquiry webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `ALT INTAKE: WEBHOOK ENQUIRY`): Credential: Header Auth named 'AutoFlow Test Key'. Path: sal1-enquiry-in _Params:_ path: `sal1-enquiry-in`, method: `POST`
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `ALT INTAKE: WEBHOOK ENQUIRY`): Credential: Header Auth named 'AutoFlow Test Key'. Path: sal1-main05-test _Params:_ path: `sal1-main05-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every SAL-1 run carries. raw = what the trigger received. _Params:_ Inline JS (11 lines): Builds the context every SAL-1 run carries. raw = what the trigger received.
  - **Run SAL1 SUB 10** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `SAL1_SUB_10`]: Calls SAL1_SUB_10. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** Enquiry webhook --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run SAL1 SUB 10

#### `SAL1_SUB_10` — SAL1 SUB 10 Process Enquiry (SUB)
- **Purpose:** Runs the enquiry through every step: read, record, classify, choose a path, draft, approve, send, alert, log. Returns ctx.result for scoring.
- **Source JSON:** `autoflow_blueprint/workflows/sal1/SAL1_SUB_10.json` (22 nodes, 25 edges)
- **Data Tables:** `sal_leads`, `sal1_enquiries`, `core_run_log`, `core_decision_log`
- **Subworkflows Called:** `CORE_SUB_51`, `CORE_SUB_52`, `CORE_SUB_53`, `CORE_SUB_54`, `CORE_SUB_55`, `CORE_SUB_56`, `CORE_SUB_61`, `CORE_SUB_62`, `CORE_SUB_63`
- **Credentials:** None required
- **Nodes & Logic (22):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `START`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Prepare context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `START`): Takes the context from an intake MAIN. _Params:_ Inline JS (4 lines)
  - **Normalize message** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `READ AND RECORD`) [calls `CORE_SUB_51`]: Calls CORE SUB 51 Normalize Message. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Match and save lead** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `READ AND RECORD`) [calls `CORE_SUB_52`]: Calls CORE SUB 52 Match and Save Record. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Classify message** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `UNDERSTAND AND ROUTE`) [calls `CORE_SUB_53`]: Calls CORE SUB 53 Classify Message. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Choose path** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `UNDERSTAND AND ROUTE`): Path rules, in order. One place to change routing for a client. _Params:_ Inline JS (23 lines): Path rules, in order. One place to change routing for a client.
  - **Which path?** (`n8n-nodes-base.switch (v3.2)`, role: `decision`, phase: `UNDERSTAND AND ROUTE`): Labels the message, then picks one of four paths. _Params:_ log_only: ={{ $json.path }} == log_only | support_handoff: ={{ $json.path }} == support_handoff | fallback: ={{ $json.path }} == fallback | sales_reply: ={{ $json.path }} == sales_reply
  - **Log only** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `WRITE, APPROVE, SEND`): Spam, auto-replies, job applications and sales pitches. No reply, no alert. _Params:_ JSON keys: empty
  - **Prepare support alert** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WRITE, APPROVE, SEND`): Rows from the top: spam is only logged. A customer goes to Support. AI down: fixed message. Sales: draft, approve if needed, send. _Params:_ Inline JS (2 lines)
  - **Fixed acknowledgement** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WRITE, APPROVE, SEND`): The model failed. A safe fixed message goes out and the team gets the raw message. _Params:_ Inline JS (7 lines): The model failed. A safe fixed message goes out and the team gets the raw message.
  - **Draft reply** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `WRITE, APPROVE, SEND`) [calls `CORE_SUB_54`]: Calls CORE SUB 54 Draft Message. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Prepare outbound** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WRITE, APPROVE, SEND`): Rows from the top: spam is only logged. A customer goes to Support. AI down: fixed message. Sales: draft, approve if needed, send. _Params:_ Inline JS (10 lines)
  - **Needs approval?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `WRITE, APPROVE, SEND`): Rows from the top: spam is only logged. A customer goes to Support. AI down: fixed message. Sales: draft, approve if needed, send. _Params:_ ={{ $json.needs_approval }} [true]
  - **Ask approver** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `gate`, phase: `WRITE, APPROVE, SEND`) [calls `CORE_SUB_55`]: Calls CORE SUB 55 Approve. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Apply decision** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WRITE, APPROVE, SEND`): Rows from the top: spam is only logged. A customer goes to Support. AI down: fixed message. Sales: draft, approve if needed, send. _Params:_ Inline JS (5 lines)
  - **Send reply** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `WRITE, APPROVE, SEND`) [calls `CORE_SUB_56`]: Calls CORE SUB 56 Send Message. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Finish record** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `FINISH`): Works out the final status and the result row, then updates the enquiry. _Params:_ Inline JS (18 lines): Works out the final status and the result row, then updates the enquiry.
  - **Update enquiry** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `FINISH`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Build team alert** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `FINISH`): Updates the enquiry, alerts the team, writes the run log, returns ctx.result. _Params:_ Inline JS (10 lines)
  - **Alert team** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `FINISH`) [calls `CORE_SUB_61`]: Calls CORE SUB 61 Alert Team. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `FINISH`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `FINISH`): Updates the enquiry, alerts the team, writes the run log, returns ctx.result. _Params:_ Inline JS (4 lines)
- **Decision Branches:**
  - **Which path?:** `log_only` → **Log only**; `support_handoff` → **Prepare support alert**; `fallback` → **Fixed acknowledgement**; `sales_reply` → **Draft reply**
  - **Needs approval?:** `Yes (True)` → **Ask approver**; `No (False)` → **Send reply**
- **Connections (25):** Start --> Prepare context | Prepare context --> Normalize message | Normalize message --> Match and save lead | Match and save lead --> Classify message | Classify message --> Choose path | Choose path --> Which path? | Which path? --[log_only]--> Log only | Which path? --[support_handoff]--> Prepare support alert | Which path? --[fallback]--> Fixed acknowledgement | Which path? --[sales_reply]--> Draft reply | Draft reply --> Prepare outbound | Prepare outbound --> Needs approval? | Needs approval? --[Yes (True)]--> Ask approver | Needs approval? --[No (False)]--> Send reply | Ask approver --> Apply decision | Apply decision --> Send reply | Fixed acknowledgement --> Send reply | Send reply --> Finish record | Prepare support alert --> Finish record | Log only --> Finish record | Finish record --> Update enquiry | Update enquiry --> Build team alert | Build team alert --> Alert team | Alert team --> Write run log | Write run log --> Return result

### System SAL-2: First meeting booked
- **Business Use Case:** Sends 2–3 real free slots with one-click booking links and handles click races without double-booking.
- **MAIN Entrypoints (2):** `SAL2_MAIN_01`, `SAL2_MAIN_02`
- **SUB Workflows (2):** `SAL2_SUB_10`, `SAL2_SUB_11`

#### `SAL2_MAIN_01` — SAL2 MAIN 01 Offer Slots (MAIN)
- **Purpose:** Sends a lead two or three free meeting times, each with its own booking link, after a person approves the message.
- **Source JSON:** `autoflow_blueprint/workflows/sal2/main/SAL2_MAIN_01.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `SAL2_SUB_10`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **Owner form: offer times** (`n8n-nodes-base.formTrigger (v2.2)`, role: `trigger`, phase: `TRIGGERS`): Public form. Path: sal2-offer _Params:_ form: "Offer meeting times"
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: sal2-main01-test _Params:_ path: `sal2-main01-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run SAL2 SUB 10 Offer Slots** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `SAL2_SUB_10`]: Calls SAL2 SUB 10 Offer Slots. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** Owner form: offer times --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run SAL2 SUB 10 Offer Slots

#### `SAL2_MAIN_02` — SAL2 MAIN 02 Slot Picked (MAIN)
- **Purpose:** Runs when a lead clicks one of the offered times: books it if it is still free and shows a short page.
- **Source JSON:** `autoflow_blueprint/workflows/sal2/main/SAL2_MAIN_02.json` (10 nodes, 9 edges)
- **Data Tables:** None
- **Subworkflows Called:** `SAL2_SUB_11`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (10):**
  - **Lead clicks a time** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Path: sal2-pick _Params:_ path: `sal2-pick`, method: `GET`
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: sal2-main02-test _Params:_ path: `sal2-main02-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run SAL2 SUB 11 Book Slot** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `SAL2_SUB_11`]: Calls SAL2 SUB 11 Book Slot. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Answer a link?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `REPLY`): True when a person clicked the link: they get a page. The test webhook gets the JSON result. _Params:_ ={{ $json.channel === 'link' }} [true]
  - **Show page** (`n8n-nodes-base.respondToWebhook (v1.1)`, role: `io`, phase: `REPLY`): Sends the page the person sees after clicking the link. _Params:_ JSON keys: respondWith, responseBody, options
  - **Return result** (`n8n-nodes-base.respondToWebhook (v1.1)`, role: `io`, phase: `REPLY`): Ending for the test webhook: answers with the result as JSON. _Params:_ JSON keys: respondWith, options
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
  - **Answer a link?:** `Yes (True)` → **Show page**; `No (False)` → **Return result**
- **Connections (9):** Lead clicks a time --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run SAL2 SUB 11 Book Slot | Run SAL2 SUB 11 Book Slot --> Answer a link? | Answer a link? --[Yes (True)]--> Show page | Answer a link? --[No (False)]--> Return result

#### `SAL2_SUB_10` — SAL2 SUB 10 Offer Slots (SUB)
- **Purpose:** Finds free slots for a lead, saves each one as an offer with its own link, and sends the offer after approval. Returns ctx.result (offered, no slots, or not sent).
- **Source JSON:** `autoflow_blueprint/workflows/sal2/SAL2_SUB_10.json` (22 nodes, 21 edges)
- **Data Tables:** `sal_bookings`, `core_run_log`
- **Subworkflows Called:** `CORE_SUB_54`, `CORE_SUB_55`, `CORE_SUB_56`, `CORE_SUB_58`, `CORE_SUB_61`, `CORE_SUB_62`, `CORE_SUB_63`
- **Credentials:** None required
- **Nodes & Logic (22):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `READ LEAD AND FIND SLOTS`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Read lead** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ LEAD AND FIND SLOTS`): ctx.raw = { name, email, phone, service, lead_key, replaces_booking }  (owner form, SAL-1, or SUP-3 for a change) _Params:_ Inline JS (15 lines): ctx.raw = { name, email, phone, service, lead_key, replaces_booking }  (owner form, SAL-1, or SUP-3 for a change)
  - **Find free slots** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `READ LEAD AND FIND SLOTS`) [calls `CORE_SUB_58`]: Calls CORE SUB 58 Slots and Booking. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Slots and an email?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `READ LEAD AND FIND SLOTS`): Reads the lead and finds free slots (CORE SUB 58: hours, time zone, buffer, daily cap). No slot or no email: the team is told to arrange it by hand. _Params:_ ={{ ($json.slots || []).length > 0 && !$json.invalid }} [true]
  - **No slots or no email** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ LEAD AND FIND SLOTS`): Reads the lead and finds free slots (CORE SUB 58: hours, time zone, buffer, daily cap). No slot or no email: the team is told to arrange it by hand. _Params:_ Inline JS (4 lines)
  - **Tell the team** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `READ LEAD AND FIND SLOTS`) [calls `CORE_SUB_61`]: Calls CORE SUB 61 Alert Team. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **No slot: Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ LEAD AND FIND SLOTS`): Reads the lead and finds free slots (CORE SUB 58: hours, time zone, buffer, daily cap). No slot or no email: the team is told to arrange it by hand. _Params:_ Inline JS (7 lines)
  - **No slot: Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `READ LEAD AND FIND SLOTS`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **No slot: Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ LEAD AND FIND SLOTS`): Ending. ctx.result for the caller. _Params:_ Inline JS (2 lines)
  - **One item per slot** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE THE OFFER`): One row per slot, status offered, each with its own random link token. _Params:_ Inline JS (5 lines)
  - **Make link tokens** (`n8n-nodes-base.crypto (v2)`, role: `logic`, phase: `SAVE THE OFFER`): Makes a random token for a one-time link. _Params:_ JSON keys: action, dataPropertyName, encodingType, stringLength
  - **Offer rows** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE THE OFFER`): One row per slot, status offered, each with its own random link token. _Params:_ Inline JS (7 lines)
  - **Save offered slot** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SAVE THE OFFER`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Build offer message** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WRITE THE OFFER`): The owner's offer template, filled with the slot links. _Params:_ Inline JS (22 lines): Month names are fixed here: some Node versions write "Sept", others "Sep".
  - **Write offer** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `WRITE THE OFFER`) [calls `CORE_SUB_54`]: Calls CORE SUB 54 Draft Message. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Offer to send** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WRITE THE OFFER`): The owner's offer template, filled with the slot links. _Params:_ Inline JS (3 lines)
  - **Approve offer** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `gate`, phase: `APPROVE AND SEND`) [calls `CORE_SUB_55`]: Calls CORE SUB 55 Approve. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Approved?** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `APPROVE AND SEND`): A person approves (CORE SUB 55), then CORE SUB 56 sends. _Params:_ Inline JS (5 lines)
  - **Send offer** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `APPROVE AND SEND`) [calls `CORE_SUB_56`]: Calls CORE SUB 56 Send Message. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `FINISH`): Result for the caller and one run-log row. _Params:_ Inline JS (7 lines)
  - **Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `FINISH`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `FINISH`): Ending. ctx.result for the caller. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **Slots and an email?:** `Yes (True)` → **One item per slot**; `No (False)` → **No slots or no email**
- **Connections (21):** Start --> Read lead | Read lead --> Find free slots | Find free slots --> Slots and an email? | Slots and an email? --[Yes (True)]--> One item per slot | Slots and an email? --[No (False)]--> No slots or no email | No slots or no email --> Tell the team | Tell the team --> No slot: Build result | No slot: Build result --> No slot: Write run log | No slot: Write run log --> No slot: Return | One item per slot --> Make link tokens | Make link tokens --> Offer rows | Offer rows --> Save offered slot | Save offered slot --> Build offer message | Build offer message --> Write offer | Write offer --> Offer to send | Offer to send --> Approve offer | Approve offer --> Approved? | Approved? --> Send offer | Send offer --> Build result | Build result --> Write run log | Write run log --> Return

#### `SAL2_SUB_11` — SAL2 SUB 11 Book Slot (SUB)
- **Purpose:** Books the slot behind a clicked link: checks the token, checks the slot again, books it, closes the other offered times and sends the confirmation. A taken slot gets new times offered.
- **Source JSON:** `autoflow_blueprint/workflows/sal2/SAL2_SUB_11.json` (37 nodes, 37 edges)
- **Data Tables:** `sal_bookings`, `core_run_log`
- **Subworkflows Called:** `CORE_SUB_54`, `CORE_SUB_55`, `CORE_SUB_56`, `CORE_SUB_58`, `CORE_SUB_61`, `CORE_SUB_62`, `CORE_SUB_63`, `SAL2_SUB_10`
- **Credentials:** None required
- **Nodes & Logic (37):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `CHECK THE LINK`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Read click** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHECK THE LINK`): Finds the offer by its token. An unknown, used or expired link ends here with a short page. _Params:_ Inline JS (4 lines)
  - **Find the offer** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `CHECK THE LINK`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Check offer** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHECK THE LINK`): Finds the offer by its token. An unknown, used or expired link ends here with a short page. _Params:_ Inline JS (10 lines)
  - **Offer still open?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `CHECK THE LINK`): Finds the offer by its token. An unknown, used or expired link ends here with a short page. _Params:_ ={{ !$json.stop }} [true]
  - **Stop: Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHECK THE LINK`): Finds the offer by its token. An unknown, used or expired link ends here with a short page. _Params:_ Inline JS (31 lines): Month names are fixed here: some Node versions write "Sept", others "Sep".
  - **Stop: Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `CHECK THE LINK`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Stop: Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHECK THE LINK`): Ending. ctx.result and ctx.page_html. _Params:_ Inline JS (2 lines)
  - **Check the slot again** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `BOOK`) [calls `CORE_SUB_58`]: Calls CORE SUB 58 Slots and Booking. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Slot free?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `BOOK`): Checks the time again (CORE SUB 58) and books it. If someone else got the same time first, or it is no longer free, the offer is marked and fresh times are sent (SAL2 SUB 10). _Params:_ ={{ ($json.slot_check || {}).free === true }} [true]
  - **Mark booked** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `BOOK`): Checks the time again (CORE SUB 58) and books it. If someone else got the same time first, or it is no longer free, the offer is marked and fresh times are sent (SAL2 SUB 10). _Params:_ Inline JS (4 lines)
  - **Not free any more** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `BOOK`): Lane node: carries a slot that is no longer free along the empty row to 'Slot is taken'. _Params:_ JSON keys: empty
  - **Save booking** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `BOOK`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Read booked again** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `BOOK`): Checks the time again (CORE SUB 58) and books it. If someone else got the same time first, or it is no longer free, the offer is marked and fresh times are sent (SAL2 SUB 10). _Params:_ Inline JS (3 lines)
  - **List booked** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `BOOK`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Who won?** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `BOOK`): Two people may click the same time at once. Both rows are 'booked' for a moment; the earlier booking wins, the other is undone. _Params:_ Inline JS (10 lines): Two people may click the same time at once. Both rows are 'booked' for a moment; the earlier booking wins, the other is undone.
  - **Lost the race?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `BOOK`): Checks the time again (CORE SUB 58) and books it. If someone else got the same time first, or it is no longer free, the offer is marked and fresh times are sent (SAL2 SUB 10). _Params:_ ={{ $json.lost_race === true }} [true]
  - **Slot is taken** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `BOOK`): The time went to someone else (or is no longer free). Mark this offer and send fresh times. _Params:_ Inline JS (6 lines): The time went to someone else (or is no longer free). Mark this offer and send fresh times.
  - **Save taken** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `BOOK`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **New offer request** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `BOOK`): Checks the time again (CORE SUB 58) and books it. If someone else got the same time first, or it is no longer free, the offer is marked and fresh times are sent (SAL2 SUB 10). _Params:_ Inline JS (4 lines)
  - **Offer new times** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `BOOK`) [calls `SAL2_SUB_10`]: Calls SAL2 SUB 10 Offer Slots. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Taken: Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `BOOK`): Checks the time again (CORE SUB 58) and books it. If someone else got the same time first, or it is no longer free, the offer is marked and fresh times are sent (SAL2 SUB 10). _Params:_ Inline JS (31 lines): Month names are fixed here: some Node versions write "Sept", others "Sep".
  - **Taken: Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `BOOK`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Taken: Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `BOOK`): Ending. ctx.result and ctx.page_html. _Params:_ Inline JS (2 lines)
  - **Read my other offers** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `CLOSE THE REST`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Close the rest** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CLOSE THE REST`): The other times in this offer expire. If this booking replaces an earlier one (a change asked for in SUP-3), that one is cancelled. _Params:_ Inline JS (8 lines): The other times in this offer expire. If this booking replaces an earlier one (a change asked for in SUP-3), that one is cancelled.
  - **Save closed offers** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `CLOSE THE REST`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Build confirmation** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CONFIRM`): The owner's confirmation template, approved by a person, then sent; the team is told. _Params:_ Inline JS (18 lines): Month names are fixed here: some Node versions write "Sept", others "Sep".
  - **Write confirmation** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `CONFIRM`) [calls `CORE_SUB_54`]: Calls CORE SUB 54 Draft Message. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Confirmation to send** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CONFIRM`): The owner's confirmation template, approved by a person, then sent; the team is told. _Params:_ Inline JS (3 lines)
  - **Approve confirmation** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `gate`, phase: `CONFIRM`) [calls `CORE_SUB_55`]: Calls CORE SUB 55 Approve. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Send if approved** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CONFIRM`): The owner's confirmation template, approved by a person, then sent; the team is told. _Params:_ Inline JS (6 lines)
  - **Send confirmation** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `CONFIRM`) [calls `CORE_SUB_56`]: Calls CORE SUB 56 Send Message. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Tell the team** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `CONFIRM`) [calls `CORE_SUB_61`]: Calls CORE SUB 61 Alert Team. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `FINISH`): Result, page text and a run-log row. _Params:_ Inline JS (31 lines): Month names are fixed here: some Node versions write "Sept", others "Sep".
  - **Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `FINISH`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `FINISH`): Ending. ctx.result and ctx.page_html. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **Offer still open?:** `Yes (True)` → **Check the slot again**; `No (False)` → **Stop: Build result**
  - **Slot free?:** `Yes (True)` → **Mark booked**; `No (False)` → **Not free any more**
  - **Lost the race?:** `Yes (True)` → **Slot is taken**; `No (False)` → **Read my other offers**
- **Connections (37):** Start --> Read click | Read click --> Find the offer | Find the offer --> Check offer | Check offer --> Offer still open? | Offer still open? --[Yes (True)]--> Check the slot again | Offer still open? --[No (False)]--> Stop: Build result | Stop: Build result --> Stop: Write run log | Stop: Write run log --> Stop: Return | Check the slot again --> Slot free? | Slot free? --[Yes (True)]--> Mark booked | Slot free? --[No (False)]--> Not free any more | Not free any more --> Slot is taken | Mark booked --> Save booking | Save booking --> Read booked again | Read booked again --> List booked | List booked --> Who won? | Who won? --> Lost the race? | Lost the race? --[Yes (True)]--> Slot is taken | Lost the race? --[No (False)]--> Read my other offers | Slot is taken --> Save taken | Save taken --> New offer request | New offer request --> Offer new times | Offer new times --> Taken: Build result | Taken: Build result --> Taken: Write run log | Taken: Write run log --> Taken: Return | Read my other offers --> Close the rest | Close the rest --> Save closed offers | Save closed offers --> Build confirmation | Build confirmation --> Write confirmation | Write confirmation --> Confirmation to send | Confirmation to send --> Approve confirmation | Approve confirmation --> Send if approved | Send if approved --> Send confirmation | Send confirmation --> Tell the team | Tell the team --> Build result | Build result --> Write run log | Write run log --> Return

### System SAL-3: Follow-up of quiet leads
- **Business Use Case:** Follows up silent leads on days 2, 5, 10 and 21, stopping immediately on reply, booking or opt-out.
- **MAIN Entrypoints (1):** `SAL3_MAIN_01`
- **SUB Workflows (2):** `SAL3_SUB_10`, `SAL3_SUB_11`

#### `SAL3_MAIN_01` — SAL3 MAIN 01 Follow-up Run (MAIN)
- **Purpose:** Each working morning sends the quiet leads the follow-up step that is due (day 2, 5, 10, closing note on day 21), after a person approves each one. Stops at once when a lead replies, books or opts out.
- **Source JSON:** `autoflow_blueprint/workflows/sal3/main/SAL3_MAIN_01.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `SAL3_SUB_10`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **Each working morning** (`n8n-nodes-base.scheduleTrigger (v1.2)`, role: `trigger`, phase: `TRIGGERS`): 10:40 Monday to Saturday (instance time zone). Holidays and hours are checked again inside, from settings.business. _Params:_ schedule rule: `{"interval":[{"field":"cronExpression","expression":"40 10 * * 1-6"}]}`
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: sal3-main01-test _Params:_ path: `sal3-main01-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run SAL3 SUB 10 Follow Up Leads** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `SAL3_SUB_10`]: Calls SAL3 SUB 10 Follow Up Leads. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** Each working morning --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run SAL3 SUB 10 Follow Up Leads

#### `SAL3_SUB_10` — SAL3 SUB 10 Follow Up Leads (SUB)
- **Purpose:** The daily follow-up run: finds the quiet leads that are due today (CORE SUB 57, working days and holidays), saves who stopped (replied, booked, opted out), and runs SAL3 SUB 11 for each due lead.
- **Source JSON:** `autoflow_blueprint/workflows/sal3/SAL3_SUB_10.json` (23 nodes, 23 edges)
- **Data Tables:** `sal_leads`, `sal_bookings`, `sal1_enquiries`, `core_run_log`
- **Subworkflows Called:** `CORE_SUB_57`, `CORE_SUB_62`, `CORE_SUB_63`, `SAL3_SUB_11`
- **Credentials:** None required
- **Nodes & Logic (23):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `CHECK THE DAY`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Check the day** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHECK THE DAY`): Only on a working day, in business hours, not on a holiday. Otherwise nothing is read or sent: the bottom row ends the run. _Params:_ Inline JS (14 lines): Messages go out only on a working day, inside business hours, never on a holiday.
  - **Working time?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `CHECK THE DAY`): Only on a working day, in business hours, not on a holiday. Otherwise nothing is read or sent: the bottom row ends the run. _Params:_ ={{ !$json.not_now }} [true]
  - **Not now: Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHECK THE DAY`): Only on a working day, in business hours, not on a holiday. Otherwise nothing is read or sent: the bottom row ends the run. _Params:_ Inline JS (4 lines)
  - **Not now: Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `CHECK THE DAY`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Not now: Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHECK THE DAY`): Ending outside working time: nothing was read or sent. _Params:_ Inline JS (2 lines)
  - **List leads** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `READ RECORDS`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Ask for bookings** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ RECORDS`): Leads, booked meetings and enquiries (for the lead's own service). _Params:_ Inline JS (2 lines)
  - **List bookings** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `READ RECORDS`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Ask for enquiries** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ RECORDS`): Leads, booked meetings and enquiries (for the lead's own service). _Params:_ Inline JS (2 lines)
  - **List enquiries** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `READ RECORDS`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Prepare leads** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WHO IS DUE`): Joins leads with bookings and enquiries, picks the open leads, and asks CORE SUB 57 (calendar days) who is due. _Params:_ Inline JS (32 lines): Joins leads with bookings and enquiries, picks the open leads, and asks CORE SUB 57 (calendar days) who is due.
  - **Who is due?** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `WHO IS DUE`) [calls `CORE_SUB_57`]: Calls CORE SUB 57 Due Check. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Plan the run** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WHO IS DUE`): The stops are saved once (status leaves the open list, so the lead is not read again). Due leads go to SAL3 SUB 11. _Params:_ Inline JS (12 lines): The stops are saved once (status leaves the open list, so the lead is not read again). Due leads go to SAL3 SUB 11.
  - **Anyone due?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `WHO IS DUE`): Open leads only. CORE SUB 57 in calendar-day mode: due today, stopped (replied, booked, opted out), closed, held by the daily cap, or waiting. _Params:_ ={{ ($json.due_leads || []).length > 0 }} [true]
  - **One item per lead** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `FOLLOW UP`): One item per due lead, without the big lists, so each SAL3 SUB 11 run carries only what it needs. _Params:_ Inline JS (4 lines): One item per due lead, without the big lists, so each SAL3 SUB 11 run carries only what it needs.
  - **Follow up one lead** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `FOLLOW UP`) [calls `SAL3_SUB_11`]: Calls SAL3 SUB 11 Send One Follow-up. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Nobody due** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `FOLLOW UP`): Lane node: a day with nobody due goes straight to saving the stops. _Params:_ JSON keys: empty
  - **Stop updates** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE STOPS AND FINISH`): Saves who stopped and why, then the result and a run-log row. _Params:_ Inline JS (6 lines)
  - **Save stops** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SAVE STOPS AND FINISH`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE STOPS AND FINISH`): Saves who stopped and why, then the result and a run-log row. _Params:_ Inline JS (6 lines)
  - **Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SAVE STOPS AND FINISH`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE STOPS AND FINISH`): Ending. ctx.result: today, due, sent, stopped, held, waiting. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **Working time?:** `Yes (True)` → **List leads**; `No (False)` → **Not now: Build result**
  - **Anyone due?:** `Yes (True)` → **One item per lead**; `No (False)` → **Nobody due**
- **Connections (23):** Start --> Check the day | Check the day --> Working time? | Working time? --[Yes (True)]--> List leads | Working time? --[No (False)]--> Not now: Build result | Not now: Build result --> Not now: Write run log | Not now: Write run log --> Not now: Return | List leads --> Ask for bookings | Ask for bookings --> List bookings | List bookings --> Ask for enquiries | Ask for enquiries --> List enquiries | List enquiries --> Prepare leads | Prepare leads --> Who is due? | Who is due? --> Plan the run | Plan the run --> Anyone due? | Anyone due? --[Yes (True)]--> One item per lead | Anyone due? --[No (False)]--> Nobody due | One item per lead --> Follow up one lead | Follow up one lead --> Stop updates | Nobody due --> Stop updates | Stop updates --> Save stops | Save stops --> Build result | Build result --> Write run log | Write run log --> Return

#### `SAL3_SUB_11` — SAL3 SUB 11 Send One Follow-up (SUB)
- **Purpose:** Sends one lead the follow-up step that is due: the owner's template with the lead's own service, approval by a person, then the send. Saves the step. After the closing note the lead is closed and the owner gets one line.
- **Source JSON:** `autoflow_blueprint/workflows/sal3/SAL3_SUB_11.json` (14 nodes, 13 edges)
- **Data Tables:** `sal_leads`
- **Subworkflows Called:** `CORE_SUB_54`, `CORE_SUB_55`, `CORE_SUB_56`, `CORE_SUB_61`, `CORE_SUB_63`
- **Credentials:** None required
- **Nodes & Logic (14):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `WRITE`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Write follow-up** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WRITE`): ctx._each = one due lead from SAL3 SUB 10: { record_key, name, email, _topic, _named, _anchor, _attempt, _final, _due_day } _Params:_ Inline JS (7 lines): ctx._each = one due lead from SAL3 SUB 10: { record_key, name, email, _topic, _named, _anchor, _attempt, _final, _due_day }
  - **Write the message** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `WRITE`) [calls `CORE_SUB_54`]: Calls CORE SUB 54 Draft Message. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Follow-up to send** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WRITE`): The owner's template for this step (CORE SUB 54), with the lead's own service or request. Facts come from the record. _Params:_ Inline JS (4 lines)
  - **Approve follow-up** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `gate`, phase: `APPROVE AND SEND`) [calls `CORE_SUB_55`]: Calls CORE SUB 55 Approve. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Approved?** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `APPROVE AND SEND`): A person approves (CORE SUB 55), then CORE SUB 56 sends. _Params:_ Inline JS (5 lines)
  - **Send follow-up** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `APPROVE AND SEND`) [calls `CORE_SUB_56`]: Calls CORE SUB 56 Send Message. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Save the step** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE THE STEP`): Sent: step and dates saved. Said no: paused. No answer: nothing changes, due again next run. _Params:_ Inline JS (32 lines): Sent (or a dry run in test mode): the step moves on. A person said no: the lead is paused. No answer yet: nothing
  - **Save lead** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SAVE THE STEP`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Closed now?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SAVE THE STEP`): Sent: step and dates saved. Said no: paused. No answer: nothing changes, due again next run. _Params:_ ={{ $json.result.outcome === 'closed' }} [true]
  - **Note for the owner** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `FINISH`): After the closing note the owner gets one line. Returns ctx.result. _Params:_ Inline JS (4 lines)
  - **Tell the owner** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `FINISH`) [calls `CORE_SUB_61`]: Calls CORE SUB 61 Alert Team. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Closed: Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `FINISH`): Ending. Only ctx.result goes back, so the caller does not carry every lead's settings. _Params:_ Inline JS (2 lines)
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `FINISH`): Ending. Only ctx.result goes back. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **Closed now?:** `Yes (True)` → **Note for the owner**; `No (False)` → **Return**
- **Connections (13):** Start --> Write follow-up | Write follow-up --> Write the message | Write the message --> Follow-up to send | Follow-up to send --> Approve follow-up | Approve follow-up --> Approved? | Approved? --> Send follow-up | Send follow-up --> Save the step | Save the step --> Save lead | Save lead --> Closed now? | Closed now? --[Yes (True)]--> Note for the owner | Closed now? --[No (False)]--> Return | Note for the owner --> Tell the owner | Tell the owner --> Closed: Return

### System SAL-4: Quotes and proposals
- **Business Use Case:** Calculates exact versioned quotes strictly from your price list and triggers invoicing + onboarding on acceptance.
- **MAIN Entrypoints (3):** `SAL4_MAIN_01`, `SAL4_MAIN_02`, `SAL4_MAIN_03`
- **SUB Workflows (3):** `SAL4_SUB_10`, `SAL4_SUB_11`, `SAL4_SUB_12`

#### `SAL4_MAIN_01` — SAL4 MAIN 01 Make Quote (MAIN)
- **Purpose:** Prices a quote from the price list only, lays it out on the letterhead with a version number, and sends it with an accept link after a person approves; a discount over the limit waits for the owner; an item not on the list stops it.
- **Source JSON:** `autoflow_blueprint/workflows/sal4/main/SAL4_MAIN_01.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `SAL4_SUB_10`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **Owner form: make a quote** (`n8n-nodes-base.formTrigger (v2.2)`, role: `trigger`, phase: `TRIGGERS`): Public form. Path: sal4-quote-make _Params:_ form: "Make a quote"
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: sal4-main01-test _Params:_ path: `sal4-main01-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run SAL4 SUB 10 Make Quote** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `SAL4_SUB_10`]: Calls SAL4 SUB 10 Make Quote. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** Owner form: make a quote --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run SAL4 SUB 10 Make Quote

#### `SAL4_MAIN_02` — SAL4 MAIN 02 Accept (MAIN)
- **Purpose:** When the customer accepts the latest valid quote: quote accepted, invoice row for Finance, the lead becomes a customer and OPS-2 onboarding starts.
- **Source JSON:** `autoflow_blueprint/workflows/sal4/main/SAL4_MAIN_02.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `SAL4_SUB_11`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **Accept form** (`n8n-nodes-base.formTrigger (v2.2)`, role: `trigger`, phase: `TRIGGERS`): Public form. Path: sal4-accept _Params:_ form: "Accept the quote"
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: sal4-main02-test _Params:_ path: `sal4-main02-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run SAL4 SUB 11 Accept Quote** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `SAL4_SUB_11`]: Calls SAL4 SUB 11 Accept Quote. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** Accept form --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run SAL4 SUB 11 Accept Quote

#### `SAL4_MAIN_03` — SAL4 MAIN 03 View Quote (MAIN)
- **Purpose:** Shows the quote page behind the link in the message.
- **Source JSON:** `autoflow_blueprint/workflows/sal4/main/SAL4_MAIN_03.json` (10 nodes, 9 edges)
- **Data Tables:** None
- **Subworkflows Called:** `SAL4_SUB_12`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (10):**
  - **Quote link** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Path: sal4-quote _Params:_ path: `sal4-quote`, method: `GET`
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: sal4-main03-test _Params:_ path: `sal4-main03-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run SAL4 SUB 12 Show Quote** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `SAL4_SUB_12`]: Calls SAL4 SUB 12 Show Quote. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Answer a link?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `REPLY`): True when a person clicked the link: they get a page. The test webhook gets the JSON result. _Params:_ ={{ $json.channel === 'link' }} [true]
  - **Show page** (`n8n-nodes-base.respondToWebhook (v1.1)`, role: `io`, phase: `REPLY`): Sends the page the person sees after clicking the link. _Params:_ JSON keys: respondWith, responseBody, options
  - **Return result** (`n8n-nodes-base.respondToWebhook (v1.1)`, role: `io`, phase: `REPLY`): Ending for the test webhook: answers with the result as JSON. _Params:_ JSON keys: respondWith, options
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
  - **Answer a link?:** `Yes (True)` → **Show page**; `No (False)` → **Return result**
- **Connections (9):** Quote link --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run SAL4 SUB 12 Show Quote | Run SAL4 SUB 12 Show Quote --> Answer a link? | Answer a link? --[Yes (True)]--> Show page | Answer a link? --[No (False)]--> Return result

#### `SAL4_SUB_10` — SAL4 SUB 10 Make Quote (SUB)
- **Purpose:** Prices a quote only from the price list (minimums, bundles, rush, travel, GST per item, rounding), stops and tells the owner if an item is not on the list, numbers it with a version, lays it out on the letterhead (CORE SUB 64), adds the accept link and an advance pay link (CORE SUB 65), and sends it after a person approves (CORE SUB 55, 56). A discount above the limit waits for the owner.
- **Source JSON:** `autoflow_blueprint/workflows/sal4/SAL4_SUB_10.json` (29 nodes, 28 edges)
- **Data Tables:** `sal_price_list`, `sal_quotes`, `sal_leads`, `core_run_log`
- **Subworkflows Called:** `CORE_SUB_54`, `CORE_SUB_55`, `CORE_SUB_56`, `CORE_SUB_61`, `CORE_SUB_62`, `CORE_SUB_63`, `CORE_SUB_64`, `CORE_SUB_65`
- **Credentials:** None required
- **Nodes & Logic (29):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `READ`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Read the request** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ`): raw = { name, email, service, items: [{ item, qty }] or 'Items' text ('Logo design x 1' per line), discount_pct, rush, travel_km, customer_state } _Params:_ Inline JS (9 lines): raw = { name, email, service, items: [{ item, qty }] or 'Items' text ('Logo design x 1' per line), discount_pct, rush, travel_km, customer_state }
  - **Price list** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `READ`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Ask for quotes** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ`): The request (items and quantities), the price list, earlier quotes and the lead. _Params:_ Inline JS (3 lines)
  - **All quotes** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `READ`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Ask for the lead** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ`): The request (items and quantities), the price list, earlier quotes and the lead. _Params:_ Inline JS (3 lines)
  - **The lead** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `READ`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Price the quote** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `PRICE`): Everything in paise (whole numbers). Half a paisa rounds up. _Params:_ Inline JS (56 lines): Everything in paise (whole numbers). Half a paisa rounds up.
  - **All items on the list?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `PRICE`): Only from the price list, in paise: minimums, bundles, discount, rush, travel, GST per item, round off; number and version. An item not on the list stops the quote and the owner is told (bottom row). _Params:_ ={{ $json.quote.ok }} [true]
  - **Missing items** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `PRICE`): Only from the price list, in paise: minimums, bundles, discount, rush, travel, GST per item, round off; number and version. An item not on the list stops the quote and the owner is told (bottom row). _Params:_ Inline JS (4 lines)
  - **Tell the owner** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `PRICE`) [calls `CORE_SUB_61`]: Calls CORE SUB 61 Alert Team. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Owner: Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `PRICE`): Only from the price list, in paise: minimums, bundles, discount, rush, travel, GST per item, round off; number and version. An item not on the list stops the quote and the owner is told (bottom row). _Params:_ Inline JS (2 lines)
  - **Owner: Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `PRICE`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Owner: Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `PRICE`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
  - **Make the document** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `DOCUMENT AND LINKS`) [calls `CORE_SUB_64`]: Calls CORE SUB 64 Make Document. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Make a token** (`n8n-nodes-base.crypto (v2)`, role: `logic`, phase: `DOCUMENT AND LINKS`): One-time token for the accept link and the quote page. _Params:_ JSON keys: action, dataPropertyName, encodingType, stringLength
  - **Ask for the pay link** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `DOCUMENT AND LINKS`): The quote on the letterhead (CORE SUB 64), a one-time token, the advance pay link (CORE SUB 65). _Params:_ Inline JS (5 lines)
  - **Pay link** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `DOCUMENT AND LINKS`) [calls `CORE_SUB_65`]: Calls CORE SUB 65 Payment Link. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Ask for the message** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `APPROVE AND SEND`): Everything in paise (whole numbers). Half a paisa rounds up. _Params:_ Inline JS (43 lines): Everything in paise (whole numbers). Half a paisa rounds up.
  - **Write the message** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `APPROVE AND SEND`) [calls `CORE_SUB_54`]: Calls CORE SUB 54 Draft Message. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Message to approve** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `APPROVE AND SEND`): Everything in paise (whole numbers). Half a paisa rounds up. _Params:_ Inline JS (46 lines): Everything in paise (whole numbers). Half a paisa rounds up.
  - **Approve** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `gate`, phase: `APPROVE AND SEND`) [calls `CORE_SUB_55`]: Calls CORE SUB 55 Approve. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Approved?** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `APPROVE AND SEND`): The message with the view and accept links (CORE SUB 54); a person approves with totals, margin and flags (CORE SUB 55); sent (CORE SUB 56). _Params:_ Inline JS (4 lines)
  - **Send** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `APPROVE AND SEND`) [calls `CORE_SUB_56`]: Calls CORE SUB 56 Send Message. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Save the quote** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE AND FINISH`): Everything in paise (whole numbers). Half a paisa rounds up. _Params:_ Inline JS (54 lines): Everything in paise (whole numbers). Half a paisa rounds up.
  - **Save** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SAVE AND FINISH`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE AND FINISH`): The new version saved, the old one superseded, the lead marked quoted; result and a run-log row. _Params:_ Inline JS (2 lines)
  - **Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SAVE AND FINISH`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE AND FINISH`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **All items on the list?:** `Yes (True)` → **Make the document**; `No (False)` → **Missing items**
- **Connections (28):** Start --> Read the request | Read the request --> Price list | Price list --> Ask for quotes | Ask for quotes --> All quotes | All quotes --> Ask for the lead | Ask for the lead --> The lead | The lead --> Price the quote | Price the quote --> All items on the list? | All items on the list? --[Yes (True)]--> Make the document | All items on the list? --[No (False)]--> Missing items | Missing items --> Tell the owner | Tell the owner --> Owner: Build result | Owner: Build result --> Owner: Write run log | Owner: Write run log --> Owner: Return | Make the document --> Make a token | Make a token --> Ask for the pay link | Ask for the pay link --> Pay link | Pay link --> Ask for the message | Ask for the message --> Write the message | Write the message --> Message to approve | Message to approve --> Approve | Approve --> Approved? | Approved? --> Send | Send --> Save the quote | Save the quote --> Save | Save --> Build result | Build result --> Write run log | Write run log --> Return

#### `SAL4_SUB_11` — SAL4 SUB 11 Accept Quote (SUB)
- **Purpose:** The customer accepts through the one-time link: only the latest version, sent and still valid. The quote is marked accepted, the lead becomes a customer, an invoice row is made for Finance to issue, and OPS-2 onboarding starts (OPS2 SUB 10). The owner is told.
- **Source JSON:** `autoflow_blueprint/workflows/sal4/SAL4_SUB_11.json` (14 nodes, 13 edges)
- **Data Tables:** `sal_quotes`, `sal_leads`, `fin_invoices`, `ops_onboarding`
- **Subworkflows Called:** `CORE_SUB_61`, `CORE_SUB_63`, `OPS2_SUB_10`
- **Credentials:** None required
- **Nodes & Logic (14):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `CHECK`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Read the token** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHECK`): Only the latest version, sent and not expired. _Params:_ Inline JS (3 lines)
  - **Find the quote** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `CHECK`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Can it be accepted?** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHECK`): Only the latest version, sent and not expired. _Params:_ Inline JS (6 lines)
  - **Accepted?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `CHECK`): Only the latest version, sent and not expired. _Params:_ ={{ !$json.stop }} [true]
  - **Plan the writes** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ACCEPT`): Quote accepted, invoice row to issue for Finance, lead becomes a customer, OPS-2 onboarding starts; the owner is told. _Params:_ Inline JS (7 lines)
  - **Refused** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ACCEPT`): Quote accepted, invoice row to issue for Finance, lead becomes a customer, OPS-2 onboarding starts; the owner is told. _Params:_ Inline JS (2 lines)
  - **Save** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ACCEPT`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Refused: Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ACCEPT`): Ending for a refused link. ctx.result. _Params:_ Inline JS (2 lines)
  - **Ask for onboarding** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ACCEPT`): OPS-2 starts with the same customer and service; its welcome pack waits for its own approval. _Params:_ Inline JS (5 lines): OPS-2 starts with the same customer and service; its welcome pack waits for its own approval.
  - **Start onboarding** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ACCEPT`) [calls `OPS2_SUB_10`]: Calls OPS2 SUB 10 Start Onboarding. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Tell the owner** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ACCEPT`): Quote accepted, invoice row to issue for Finance, lead becomes a customer, OPS-2 onboarding starts; the owner is told. _Params:_ Inline JS (4 lines)
  - **Alert** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ACCEPT`) [calls `CORE_SUB_61`]: Calls CORE SUB 61 Alert Team. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ACCEPT`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **Accepted?:** `Yes (True)` → **Plan the writes**; `No (False)` → **Refused**
- **Connections (13):** Start --> Read the token | Read the token --> Find the quote | Find the quote --> Can it be accepted? | Can it be accepted? --> Accepted? | Accepted? --[Yes (True)]--> Plan the writes | Accepted? --[No (False)]--> Refused | Plan the writes --> Save | Save --> Ask for onboarding | Ask for onboarding --> Start onboarding | Start onboarding --> Tell the owner | Tell the owner --> Alert | Alert --> Return | Refused --> Refused: Return

#### `SAL4_SUB_12` — SAL4 SUB 12 Show Quote (SUB)
- **Purpose:** Shows a quote as a page from its saved lines, behind the one-time link in the message.
- **Source JSON:** `autoflow_blueprint/workflows/sal4/SAL4_SUB_12.json` (6 nodes, 5 edges)
- **Data Tables:** `sal_quotes`
- **Subworkflows Called:** `CORE_SUB_63`, `CORE_SUB_64`
- **Credentials:** None required
- **Nodes & Logic (6):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `SHOW`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Read the link** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SHOW`): The quote from its saved lines, as a page (CORE SUB 64 inline). _Params:_ Inline JS (3 lines)
  - **Find the quote** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SHOW`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Ask for the page** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SHOW`): Everything in paise (whole numbers). Half a paisa rounds up. _Params:_ Inline JS (47 lines): Everything in paise (whole numbers). Half a paisa rounds up.
  - **Make the page** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SHOW`) [calls `CORE_SUB_64`]: Calls CORE SUB 64 Make Document. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SHOW`): Ending. ctx.page is the HTML. _Params:_ Inline JS (2 lines)
- **Connections (5):** Start --> Read the link | Read the link --> Find the quote | Find the quote --> Ask for the page | Ask for the page --> Make the page | Make the page --> Return

### System SAL-5: Outbound to a clean list
- **Business Use Case:** Filters uploaded CSVs against leads and opt-outs, quotes a real website fact and requires approval per message.
- **MAIN Entrypoints (3):** `SAL5_MAIN_01`, `SAL5_MAIN_02`, `SAL5_MAIN_03`
- **SUB Workflows (4):** `SAL5_SUB_10`, `SAL5_SUB_11`, `SAL5_SUB_12`, `SAL5_SUB_13`

#### `SAL5_MAIN_01` — SAL5 MAIN 01 Upload List (MAIN)
- **Purpose:** Imports a CSV list of companies: keeps those that fit the filters and have an email, drops anyone already on the list, already a lead or opted out, and saves every row with the reason. Sends nothing.
- **Source JSON:** `autoflow_blueprint/workflows/sal5/main/SAL5_MAIN_01.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `SAL5_SUB_10`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **List upload form** (`n8n-nodes-base.formTrigger (v2.2)`, role: `trigger`, phase: `TRIGGERS`): Public form. Path: sal5-list _Params:_ form: "Upload a prospect list"
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: sal5-main01-test _Params:_ path: `sal5-main01-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run SAL5_SUB_10** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `SAL5_SUB_10`]: Calls SAL5_SUB_10. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** List upload form --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run SAL5_SUB_10

#### `SAL5_MAIN_02` — SAL5 MAIN 02 Daily Outreach (MAIN)
- **Purpose:** On working days writes to a few prospects within the daily cap: each note quotes a sentence from the company's own website, a person approves every message before it is sent, one follow-up, and opt-outs are honoured.
- **Source JSON:** `autoflow_blueprint/workflows/sal5/main/SAL5_MAIN_02.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `SAL5_SUB_11`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **Weekdays 10:05** (`n8n-nodes-base.scheduleTrigger (v1.2)`, role: `trigger`, phase: `TRIGGERS`): 10:05 on working days, in the business time zone. _Params:_ schedule rule: `{"interval":[{"field":"cronExpression","expression":"5 10 * * 1-5"}]}`
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: sal5-main02-test _Params:_ path: `sal5-main02-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run SAL5_SUB_11** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `SAL5_SUB_11`]: Calls SAL5_SUB_11. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** Weekdays 10:05 --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run SAL5_SUB_11

#### `SAL5_MAIN_03` — SAL5 MAIN 03 Opt Out (MAIN)
- **Purpose:** Records a 'stop' and marks every prospect with that email or company domain opted out for good.
- **Source JSON:** `autoflow_blueprint/workflows/sal5/main/SAL5_MAIN_03.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `SAL5_SUB_13`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **Opt-out form** (`n8n-nodes-base.formTrigger (v2.2)`, role: `trigger`, phase: `TRIGGERS`): Public form. Path: sal5-optout _Params:_ form: "Record an opt-out"
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: sal5-main03-test _Params:_ path: `sal5-main03-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run SAL5_SUB_13** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `SAL5_SUB_13`]: Calls SAL5_SUB_13. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** Opt-out form --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run SAL5_SUB_13

#### `SAL5_SUB_10` — SAL5 SUB 10 Import List (SUB)
- **Purpose:** Reads a CSV list of companies, keeps only those that fit the filters (trade, city, staff) and have an email, and drops anyone already on the list, already a lead or opted out. Every row is saved as new or skipped with the reason. Sends nothing.
- **Source JSON:** `autoflow_blueprint/workflows/sal5/SAL5_SUB_10.json` (16 nodes, 16 edges)
- **Data Tables:** `sal_prospects`, `sal_leads`, `sal_optouts`, `core_run_log`
- **Subworkflows Called:** `CORE_SUB_62`, `CORE_SUB_63`
- **Credentials:** None required
- **Nodes & Logic (16):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `READ THE LIST`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Is there a file?** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ THE LIST`): A CSV upload, or rows from the test webhook, in one clean shape. _Params:_ Inline JS (3 lines)
  - **Which file?** (`n8n-nodes-base.switch (v3.2)`, role: `decision`, phase: `READ THE LIST`): A CSV upload, or rows from the test webhook, in one clean shape. _Params:_ csv: ={{ $json.file_kind }} == csv | none: ={{ $json.file_kind }} == none
  - **Read CSV** (`n8n-nodes-base.extractFromFile (v1)`, role: `logic`, phase: `READ THE LIST`): One item per company, with the list's own column names. _Params:_ JSON keys: operation, binaryPropertyName, options
  - **Rows in the request** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `READ THE LIST`): Lane node: the test webhook sends the rows. _Params:_ JSON keys: empty
  - **Clean the rows** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ THE LIST`): Any column names in, one shape out. The key is the website's domain, else a company email's domain, else the email. _Params:_ Inline JS (17 lines): Any column names in, one shape out. The key is the website's domain, else a company email's domain, else the email.
  - **Leads** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `CHECK EVERY ROW`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Ask for prospects** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHECK EVERY ROW`): Email, filters, twice in the list, already on the list, already a lead, opted out. _Params:_ Inline JS (2 lines)
  - **Prospects** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `CHECK EVERY ROW`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Ask for opt-outs** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHECK EVERY ROW`): Email, filters, twice in the list, already on the list, already a lead, opted out. _Params:_ Inline JS (2 lines)
  - **Opt-outs** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `CHECK EVERY ROW`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Sort the rows** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHECK EVERY ROW`): The seller's checks, in order: an email to write to, the ideal-customer filters, the list itself, existing prospects, _Params:_ Inline JS (36 lines): The seller's checks, in order: an email to write to, the ideal-customer filters, the list itself, existing prospects,
  - **Save** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SAVE`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE`): New and skipped rows with the reason; result and run log. Nothing is sent. _Params:_ Inline JS (4 lines)
  - **Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SAVE`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **Which file?:** `csv` → **Read CSV**; `none` → **Rows in the request**
- **Connections (16):** Start --> Is there a file? | Is there a file? --> Which file? | Which file? --[csv]--> Read CSV | Which file? --[none]--> Rows in the request | Read CSV --> Clean the rows | Rows in the request --> Clean the rows | Clean the rows --> Leads | Leads --> Ask for prospects | Ask for prospects --> Prospects | Prospects --> Ask for opt-outs | Ask for opt-outs --> Opt-outs | Opt-outs --> Sort the rows | Sort the rows --> Save | Save --> Build result | Build result --> Write run log | Write run log --> Return

#### `SAL5_SUB_11` — SAL5 SUB 11 Daily Outreach (SUB)
- **Purpose:** Picks today's prospects within the daily cap (follow-ups first, then new ones), never anyone who opted out, replied or was rejected, and runs SAL5 SUB 12 for each.
- **Source JSON:** `autoflow_blueprint/workflows/sal5/SAL5_SUB_11.json` (12 nodes, 12 edges)
- **Data Tables:** `sal_prospects`, `sal_optouts`, `core_run_log`
- **Subworkflows Called:** `CORE_SUB_62`, `CORE_SUB_63`, `SAL5_SUB_12`
- **Credentials:** None required
- **Nodes & Logic (12):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `TODAY'S LIST`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Ask for prospects** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `TODAY'S LIST`): Prospects and opt-outs; follow-ups due first, then new ones, within the daily cap. _Params:_ Inline JS (2 lines)
  - **Prospects** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `TODAY'S LIST`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Ask for opt-outs** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `TODAY'S LIST`): Prospects and opt-outs; follow-ups due first, then new ones, within the daily cap. _Params:_ Inline JS (2 lines)
  - **Opt-outs** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `TODAY'S LIST`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Pick today's list** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `TODAY'S LIST`): Prospects and opt-outs; follow-ups due first, then new ones, within the daily cap. _Params:_ Inline JS (23 lines): The cap counts every message sent today, first notes and follow-ups. Follow-ups that are due go first.
  - **Anyone today?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `ONE BY ONE`): SAL5 SUB 12 per prospect: website fact, message, a person approves, send. _Params:_ ={{ !$json._none }} [true]
  - **Write and send each** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ONE BY ONE`) [calls `SAL5_SUB_12`]: Calls SAL5 SUB 12 Write One Message. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Nobody today** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `ONE BY ONE`): Lane node: the cap is used, or nobody is due. _Params:_ JSON keys: empty
  - **Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ONE BY ONE`): SAL5 SUB 12 per prospect: website fact, message, a person approves, send. _Params:_ Inline JS (7 lines)
  - **Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ONE BY ONE`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ONE BY ONE`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **Anyone today?:** `Yes (True)` → **Write and send each**; `No (False)` → **Nobody today**
- **Connections (12):** Start --> Ask for prospects | Ask for prospects --> Prospects | Prospects --> Ask for opt-outs | Ask for opt-outs --> Opt-outs | Opt-outs --> Pick today's list | Pick today's list --> Anyone today? | Anyone today? --[Yes (True)]--> Write and send each | Anyone today? --[No (False)]--> Nobody today | Write and send each --> Build result | Nobody today --> Build result | Build result --> Write run log | Write run log --> Return

#### `SAL5_SUB_12` — SAL5 SUB 12 Write One Message (SUB)
- **Purpose:** For one prospect: reads the company's website and takes one specific sentence from it, writes a short note (or the one follow-up) that quotes it, asks a person to approve (CORE SUB 55), sends only if approved (CORE SUB 56) and saves the outcome. No fact on the site = no message.
- **Source JSON:** `autoflow_blueprint/workflows/sal5/SAL5_SUB_12.json` (15 nodes, 16 edges)
- **Data Tables:** `sal_prospects`
- **Subworkflows Called:** `CORE_SUB_55`, `CORE_SUB_56`, `CORE_SUB_63`
- **Credentials:** None required
- **Nodes & Logic (15):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `WEBSITE FACT`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Which page?** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WEBSITE FACT`): A first note needs the website; a follow-up reuses the fact already found. Test mode reads raw.pages[domain]. _Params:_ Inline JS (5 lines): A first note needs the website; a follow-up reuses the fact already found. Test mode reads raw.pages[domain].
  - **Fetch the site?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `WEBSITE FACT`): The home page once; the most specific sentence on it. A follow-up reuses the fact. _Params:_ ={{ $json._fetch }} [true]
  - **Open the website** (`n8n-nodes-base.httpRequest (v4.2)`, role: `io`, phase: `WEBSITE FACT`): One GET of the company's home page. No answer or an error page = no fact. _Params:_ GET ={{ $json.prospect.website }}
  - **Page given or follow-up** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `WEBSITE FACT`): Lane node: test mode gives the page; a follow-up needs no page. _Params:_ JSON keys: empty
  - **Find a fact and write** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WEBSITE FACT`): The website's own words: scripts and menus out, then the most specific sentence (a number, a year, a new branch, a _Params:_ Inline JS (27 lines): The website's own words: scripts and menus out, then the most specific sentence (a number, a year, a new branch, a
  - **Anything to send?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `APPROVE AND SEND`): A person approves every message (CORE SUB 55); sent only if approved (CORE SUB 56). _Params:_ ={{ $json.has_message }} [true]
  - **Person approves** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `gate`, phase: `APPROVE AND SEND`) [calls `CORE_SUB_55`]: Calls CORE SUB 55 Approve. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **No fact: skip** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `APPROVE AND SEND`): Lane node: no specific sentence on the website, so no message. _Params:_ JSON keys: empty
  - **Send if approved** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `APPROVE AND SEND`): A person approves every message (CORE SUB 55); sent only if approved (CORE SUB 56). _Params:_ Inline JS (4 lines)
  - **Send** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `APPROVE AND SEND`) [calls `CORE_SUB_56`]: Calls CORE SUB 56 Send Message. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **No fact: on** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `APPROVE AND SEND`): Lane node: carries the no-fact path past the sending steps. _Params:_ JSON keys: empty
  - **Save the prospect** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `APPROVE AND SEND`): sent: touches + 1, the next follow-up date (or none after the last touch). Rejected or no fact: never picked again. _Params:_ Inline JS (12 lines): sent: touches + 1, the next follow-up date (or none after the last touch). Rejected or no fact: never picked again.
  - **Save** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `APPROVE AND SEND`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `APPROVE AND SEND`): Ending. ctx.touch. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **Fetch the site?:** `Yes (True)` → **Open the website**; `No (False)` → **Page given or follow-up**
  - **Anything to send?:** `Yes (True)` → **Person approves**; `No (False)` → **No fact: skip**
- **Connections (16):** Start --> Which page? | Which page? --> Fetch the site? | Fetch the site? --[Yes (True)]--> Open the website | Fetch the site? --[No (False)]--> Page given or follow-up | Open the website --> Find a fact and write | Page given or follow-up --> Find a fact and write | Find a fact and write --> Anything to send? | Anything to send? --[Yes (True)]--> Person approves | Anything to send? --[No (False)]--> No fact: skip | Person approves --> Send if approved | Send if approved --> Send | Send --> Save the prospect | No fact: skip --> No fact: on | No fact: on --> Save the prospect | Save the prospect --> Save | Save --> Return

#### `SAL5_SUB_13` — SAL5 SUB 13 Opt Out (SUB)
- **Purpose:** Records a 'stop' for an email (and its company domain unless it is free mail) and marks every matching prospect opted out, so nobody there is written to again.
- **Source JSON:** `autoflow_blueprint/workflows/sal5/SAL5_SUB_13.json` (6 nodes, 5 edges)
- **Data Tables:** `sal_optouts`, `sal_prospects`
- **Subworkflows Called:** `CORE_SUB_63`
- **Credentials:** None required
- **Nodes & Logic (6):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `STOP MEANS STOP`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Ask for prospects** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `STOP MEANS STOP`): The opt-out is saved and every matching prospect is marked; nobody there is written to again. _Params:_ Inline JS (2 lines)
  - **Prospects** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `STOP MEANS STOP`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Plan the writes** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `STOP MEANS STOP`): The opt-out is saved and every matching prospect is marked; nobody there is written to again. _Params:_ Inline JS (11 lines)
  - **Save** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `STOP MEANS STOP`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `STOP MEANS STOP`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Connections (5):** Start --> Ask for prospects | Ask for prospects --> Prospects | Prospects --> Plan the writes | Plan the writes --> Save | Save --> Return

### Pillar 3: Customer Support
- **Pillar Outcome:** Routine questions are answered from live records; risky cases go to a person.
- **Pillar Page:** `/customer-support-automation/`

### System SUP-1: Status questions answered
- **Business Use Case:** Answers 'where is my order / booking / project?' strictly from live operational records.
- **MAIN Entrypoints (1):** `SUP1_MAIN_01`
- **SUB Workflows (1):** `SUP1_SUB_10`

#### `SUP1_MAIN_01` — SUP1 MAIN 01 Status Question (MAIN)
- **Purpose:** Answers a 'where is my order / booking / project' question from the record, asks which one when there are several, and passes it to the owner when the record has no answer.
- **Source JSON:** `autoflow_blueprint/workflows/sup1/main/SUP1_MAIN_01.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `SUP1_SUB_10`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **Status ticket** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: sup1-status _Params:_ path: `sup1-status`, method: `POST`
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: sup1-main01-test _Params:_ path: `sup1-main01-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run SUP1 SUB 10 Answer Status** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `SUP1_SUB_10`]: Calls SUP1 SUB 10 Answer Status. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** Status ticket --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run SUP1 SUB 10 Answer Status

#### `SUP1_SUB_10` — SUP1 SUB 10 Answer Status (SUB)
- **Purpose:** Answers a 'where is my ...' question from the record: finds the customer's order, booking or project (a number picks one; several and no number: asks which), writes the answer from the record only, approval, send. No record, a stale record or a late order with no new date goes to the ticket's owner.
- **Source JSON:** `autoflow_blueprint/workflows/sup1/SUP1_SUB_10.json` (28 nodes, 28 edges)
- **Data Tables:** `ops_orders`, `sal_bookings`, `ops_projects`, `ops_tasks`, `sup_tickets`, `core_run_log`
- **Subworkflows Called:** `CORE_SUB_54`, `CORE_SUB_55`, `CORE_SUB_56`, `CORE_SUB_61`, `CORE_SUB_62`, `CORE_SUB_63`
- **Credentials:** None required
- **Nodes & Logic (28):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `READ`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Read the question** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ`): From SUP-2: ctx.message, ctx.person and ctx.ticket. From the test webhook: raw = { name, email, text, ticket_key }. _Params:_ Inline JS (8 lines): From SUP-2: ctx.message, ctx.person and ctx.ticket. From the test webhook: raw = { name, email, text, ticket_key }.
  - **List orders** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `READ`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Ask for bookings** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ`): The question, and every order, booking, project and task (CORE SUB 63). _Params:_ Inline JS (2 lines)
  - **List bookings** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `READ`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Ask for projects** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ`): The question, and every order, booking, project and task (CORE SUB 63). _Params:_ Inline JS (2 lines)
  - **List projects** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `READ`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Ask for tasks** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ`): The question, and every order, booking, project and task (CORE SUB 63). _Params:_ Inline JS (2 lines)
  - **List tasks** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `READ`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Find the item** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `FIND AND DECIDE`): Only the customer's own items. A number picks one; one open item is the one; several: ask; none, stale, or late with no new date: the owner. _Params:_ Inline JS (42 lines): Month names are fixed here: some Node versions write "Sept", others "Sep".
  - **Decide** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `FIND AND DECIDE`): Only the customer's own items. A number picks one; one open item is the one; several: ask; none, stale, or late with no new date: the owner. _Params:_ Inline JS (48 lines): Month names are fixed here: some Node versions write "Sept", others "Sep".
  - **Answer, ask or owner?** (`n8n-nodes-base.switch (v3.2)`, role: `decision`, phase: `FIND AND DECIDE`): Only the customer's own items. A number picks one; one open item is the one; several: ask; none, stale, or late with no new date: the owner. _Params:_ answer: ={{ $json.next }} == answer | ask: ={{ $json.next }} == ask | owner: ={{ $json.next }} == owner
  - **Ask which one** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `FIND AND DECIDE`): Lane node: several open items and no number. The fixed question goes the same way as an answer. _Params:_ JSON keys: empty
  - **Write the message** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ANSWER OR HAND OVER`) [calls `CORE_SUB_54`]: Calls CORE SUB 54 Draft Message. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Note for the owner** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ANSWER OR HAND OVER`): Top row: the template filled from the record only (CORE SUB 54), approved (CORE SUB 55), sent (CORE SUB 56); the ticket gets its first reply time. Bottom row: the ticket's owner gets a note with the reason. _Params:_ Inline JS (5 lines)
  - **Message to send** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ANSWER OR HAND OVER`): Top row: the template filled from the record only (CORE SUB 54), approved (CORE SUB 55), sent (CORE SUB 56); the ticket gets its first reply time. Bottom row: the ticket's owner gets a note with the reason. _Params:_ Inline JS (3 lines)
  - **Tell the owner** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ANSWER OR HAND OVER`) [calls `CORE_SUB_61`]: Calls CORE SUB 61 Alert Team. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Approve** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `gate`, phase: `ANSWER OR HAND OVER`) [calls `CORE_SUB_55`]: Calls CORE SUB 55 Approve. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Approved?** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ANSWER OR HAND OVER`): Top row: the template filled from the record only (CORE SUB 54), approved (CORE SUB 55), sent (CORE SUB 56); the ticket gets its first reply time. Bottom row: the ticket's owner gets a note with the reason. _Params:_ Inline JS (5 lines)
  - **Send** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ANSWER OR HAND OVER`) [calls `CORE_SUB_56`]: Calls CORE SUB 56 Send Message. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Save on the ticket** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ANSWER OR HAND OVER`): Answered: first reply time on the ticket; a delivered or cancelled order closes it. Asked: the ticket stays open. _Params:_ Inline JS (9 lines): Answered: first reply time on the ticket; a delivered or cancelled order closes it. Asked: the ticket stays open.
  - **Save it** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ANSWER OR HAND OVER`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ANSWER OR HAND OVER`): Top row: the template filled from the record only (CORE SUB 54), approved (CORE SUB 55), sent (CORE SUB 56); the ticket gets its first reply time. Bottom row: the ticket's owner gets a note with the reason. _Params:_ Inline JS (2 lines)
  - **Owner: Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ANSWER OR HAND OVER`): Top row: the template filled from the record only (CORE SUB 54), approved (CORE SUB 55), sent (CORE SUB 56); the ticket gets its first reply time. Bottom row: the ticket's owner gets a note with the reason. _Params:_ Inline JS (2 lines)
  - **Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ANSWER OR HAND OVER`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Owner: Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ANSWER OR HAND OVER`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ANSWER OR HAND OVER`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
  - **Owner: Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ANSWER OR HAND OVER`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **Answer, ask or owner?:** `answer` → **Write the message**; `ask` → **Ask which one**; `owner` → **Note for the owner**
- **Connections (28):** Start --> Read the question | Read the question --> List orders | List orders --> Ask for bookings | Ask for bookings --> List bookings | List bookings --> Ask for projects | Ask for projects --> List projects | List projects --> Ask for tasks | Ask for tasks --> List tasks | List tasks --> Find the item | Find the item --> Decide | Decide --> Answer, ask or owner? | Answer, ask or owner? --[answer]--> Write the message | Answer, ask or owner? --[ask]--> Ask which one | Answer, ask or owner? --[owner]--> Note for the owner | Ask which one --> Write the message | Write the message --> Message to send | Message to send --> Approve | Approve --> Approved? | Approved? --> Send | Send --> Save on the ticket | Save on the ticket --> Save it | Save it --> Build result | Build result --> Write run log | Write run log --> Return | Note for the owner --> Tell the owner | Tell the owner --> Owner: Build result | Owner: Build result --> Owner: Write run log | Owner: Write run log --> Owner: Return

### System SUP-2: Messages sorted and routed
- **Business Use Case:** Triages support messages by topic and urgency, assigns an owner, tracks SLA clocks and hands off status/returns.
- **MAIN Entrypoints (3):** `SUP2_MAIN_01`, `SUP2_MAIN_02`, `SUP2_MAIN_03`
- **SUB Workflows (3):** `SUP2_SUB_10`, `SUP2_SUB_11`, `SUP2_SUB_12`

#### `SUP2_MAIN_01` — SUP2 MAIN 01 Support Intake (MAIN)
- **Purpose:** Every support message gets a topic, an urgency, one owner and a reply-by time; the customer is acknowledged and an urgent one alerts its owner at once.
- **Source JSON:** `autoflow_blueprint/workflows/sup2/main/SUP2_MAIN_01.json` (8 nodes, 7 edges)
- **Data Tables:** None
- **Subworkflows Called:** `SUP2_SUB_10`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (8):**
  - **Support form** (`n8n-nodes-base.formTrigger (v2.2)`, role: `trigger`, phase: `TRIGGERS`): Public form. Path: sup2-support _Params:_ form: "Contact support"
  - **Forwarded message** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: sup2-in _Params:_ path: `sup2-in`, method: `POST`
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: sup2-main01-test _Params:_ path: `sup2-main01-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run SUP2 SUB 10 Triage** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `SUP2_SUB_10`]: Calls SUP2 SUB 10 Triage. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (7):** Support form --> Config | Forwarded message --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run SUP2 SUB 10 Triage

#### `SUP2_MAIN_02` — SUP2 MAIN 02 Reply Clock (MAIN)
- **Purpose:** Every 15 minutes warns before a reply-by time is missed and alerts when it is.
- **Source JSON:** `autoflow_blueprint/workflows/sup2/main/SUP2_MAIN_02.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `SUP2_SUB_11`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **Every 15 minutes** (`n8n-nodes-base.scheduleTrigger (v1.2)`, role: `trigger`, phase: `TRIGGERS`): Runs on cron */15 * * * * (instance time zone). _Params:_ schedule rule: `{"interval":[{"field":"cronExpression","expression":"*/15 * * * *"}]}`
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: sup2-main02-test _Params:_ path: `sup2-main02-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run SUP2 SUB 11 Watch the Clock** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `SUP2_SUB_11`]: Calls SUP2 SUB 11 Watch the Clock. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** Every 15 minutes --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run SUP2 SUB 11 Watch the Clock

#### `SUP2_MAIN_03` — SUP2 MAIN 03 Replied (MAIN)
- **Purpose:** The owner marks a ticket answered, so the reply clock stops.
- **Source JSON:** `autoflow_blueprint/workflows/sup2/main/SUP2_MAIN_03.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `SUP2_SUB_12`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **Owner form: replied** (`n8n-nodes-base.formTrigger (v2.2)`, role: `trigger`, phase: `TRIGGERS`): Public form. Path: sup2-replied _Params:_ form: "Ticket answered"
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: sup2-main03-test _Params:_ path: `sup2-main03-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run SUP2 SUB 12 Mark Replied** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `SUP2_SUB_12`]: Calls SUP2 SUB 12 Mark Replied. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** Owner form: replied --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run SUP2 SUB 12 Mark Replied

#### `SUP2_SUB_10` — SUP2 SUB 10 Triage (SUB)
- **Purpose:** Sorts one support message: finds the customer, labels topic and urgency (rules first, the model only when unclear), joins an open ticket on the same topic, picks the owner by skill and load, sets the reply-by time, acknowledges, and alerts the owner at once when it is urgent.
- **Source JSON:** `autoflow_blueprint/workflows/sup2/SUP2_SUB_10.json` (34 nodes, 37 edges)
- **Data Tables:** `sal_leads`, `sup_tickets`, `core_run_log`, `core_decision_log`
- **Subworkflows Called:** `CORE_SUB_50`, `CORE_SUB_51`, `CORE_SUB_52`, `CORE_SUB_54`, `CORE_SUB_55`, `CORE_SUB_56`, `CORE_SUB_61`, `CORE_SUB_62`, `CORE_SUB_63`, `SUP1_SUB_10`, `SUP4_SUB_10`
- **Credentials:** None required
- **Nodes & Logic (34):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `READ AND FIND`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Prepare** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ AND FIND`): In test mode the message arrives at the replay's clock, so joining and reply-by times use the same clock. _Params:_ Inline JS (6 lines): In test mode the message arrives at the replay's clock, so joining and reply-by times use the same clock.
  - **Read the message** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `READ AND FIND`) [calls `CORE_SUB_51`]: Calls CORE SUB 51 Normalize Message. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Find the customer** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `READ AND FIND`) [calls `CORE_SUB_52`]: Calls CORE SUB 52 Match and Save Record. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Label by rules** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `LABEL`): Fixed rules first. One clear topic by its words: done. No topic words but urgent words: an incident (a legal threat is a _Params:_ Inline JS (41 lines): Fixed rules first. One clear topic by its words: done. No topic words but urgent words: an incident (a legal threat is a
  - **Clear by rules?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `LABEL`): Fixed rules decide a clear topic and any urgent words. The model (CORE SUB 50) only when the words are not clear; its answer is checked against the label set. _Params:_ ={{ !!$json.triage.topic }} [true]
  - **Skip the model** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `LABEL`): Lane node: the rules found one clear topic. _Params:_ JSON keys: empty
  - **Ask the model** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `LABEL`) [calls `CORE_SUB_50`]: Calls CORE SUB 50 LLM Call. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Check the label** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `LABEL`): The model's topic must be one of the allowed ones; a bad answer gives 'other' and a person sorts it. Urgency only goes up. _Params:_ Inline JS (14 lines): The model's topic must be one of the allowed ones; a bad answer gives 'other' and a person sorts it. Urgency only goes up.
  - **Their tickets** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ROUTE`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Ask for open tickets** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ROUTE`): Joins an open ticket on the same topic, or opens a new one: key-customer owner, else the least loaded person for the topic; reply-by time from the urgency. _Params:_ Inline JS (2 lines)
  - **All open tickets** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ROUTE`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Route** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ROUTE`): Joins an open ticket on the same topic, or opens a new one: key-customer owner, else the least loaded person for the topic; reply-by time from the urgency. _Params:_ Inline JS (40 lines): Month names are fixed here: some Node versions write "Sept", others "Sep".
  - **Save the ticket** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ROUTE`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Acknowledge** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ACKNOWLEDGE`): The fixed acknowledgement with the ticket number, the owner and the reply-by time. A person approves unless auto_send_ack is on. _Params:_ Inline JS (4 lines)
  - **Write the acknowledgement** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ACKNOWLEDGE`) [calls `CORE_SUB_54`]: Calls CORE SUB 54 Draft Message. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Acknowledgement to send** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ACKNOWLEDGE`): The fixed acknowledgement with the ticket number, the owner and the reply-by time. A person approves unless auto_send_ack is on. _Params:_ Inline JS (6 lines)
  - **Ask a person?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `ACKNOWLEDGE`): The fixed acknowledgement with the ticket number, the owner and the reply-by time. A person approves unless auto_send_ack is on. _Params:_ ={{ $json.ask_person === true }} [true]
  - **Approve** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `gate`, phase: `ACKNOWLEDGE`) [calls `CORE_SUB_55`]: Calls CORE SUB 55 Approve. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Sends by itself** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `ACKNOWLEDGE`): Lane node: the owner switched the acknowledgement to send without approval. _Params:_ JSON keys: empty
  - **Approved?** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ACKNOWLEDGE`): The fixed acknowledgement with the ticket number, the owner and the reply-by time. A person approves unless auto_send_ack is on. _Params:_ Inline JS (5 lines)
  - **Skip approval** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `ACKNOWLEDGE`): Lane node: carries the no-approval path along the empty row. _Params:_ JSON keys: empty
  - **Send** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ACKNOWLEDGE`) [calls `CORE_SUB_56`]: Calls CORE SUB 56 Send Message. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Urgent alert** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ALERT`): An urgent ticket alerts its owner now. _Params:_ Inline JS (7 lines)
  - **Save the acknowledgement** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ALERT`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Tell the owner** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ALERT`) [calls `CORE_SUB_61`]: Calls CORE SUB 61 Alert Team. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Hand over?** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): A status question goes on to SUP-1 and a return or refund to SUP-4, when this client has them (settings.triage.handoff). _Params:_ Inline JS (10 lines): A status question goes on to SUP-1 and a return or refund to SUP-4, when this client has them (settings.triage.handoff).
  - **Which system?** (`n8n-nodes-base.switch (v3.2)`, role: `decision`, phase: `HAND OVER`): A status question goes to SUP-1, a return or refund to SUP-4, when settings.triage.handoff says so. _Params:_ none: ={{ $json.handoff_to || 'none' }} == none | SUP-1: ={{ $json.handoff_to || 'none' }} == SUP-1 | SUP-4: ={{ $json.handoff_to || 'none' }} == SUP-4
  - **No hand-over** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `HAND OVER`): Lane node: no other system takes this topic, or the ticket joined an open one. _Params:_ JSON keys: empty
  - **Status answer (SUP-1)** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `SUP1_SUB_10`]: Calls SUP1 SUB 10 Answer Status. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return check (SUP-4)** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `SUP4_SUB_10`]: Calls SUP4 SUB 10 Check Return. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `FINISH`): Result (with the hand-over's result) and a run-log row. _Params:_ Inline JS (11 lines): After a hand-over the other system's result is kept under 'handoff'; this ticket's own key and acknowledgement come back.
  - **Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `FINISH`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `FINISH`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **Clear by rules?:** `Yes (True)` → **Skip the model**; `No (False)` → **Ask the model**
  - **Ask a person?:** `Yes (True)` → **Approve**; `No (False)` → **Sends by itself**
  - **Which system?:** `none` → **No hand-over**; `SUP-1` → **Status answer (SUP-1)**; `SUP-4` → **Return check (SUP-4)**
- **Connections (37):** Start --> Prepare | Prepare --> Read the message | Read the message --> Find the customer | Find the customer --> Label by rules | Label by rules --> Clear by rules? | Clear by rules? --[Yes (True)]--> Skip the model | Clear by rules? --[No (False)]--> Ask the model | Skip the model --> Check the label | Ask the model --> Check the label | Check the label --> Their tickets | Their tickets --> Ask for open tickets | Ask for open tickets --> All open tickets | All open tickets --> Route | Route --> Save the ticket | Save the ticket --> Acknowledge | Acknowledge --> Write the acknowledgement | Write the acknowledgement --> Acknowledgement to send | Acknowledgement to send --> Ask a person? | Ask a person? --[Yes (True)]--> Approve | Ask a person? --[No (False)]--> Sends by itself | Approve --> Approved? | Approved? --> Send | Sends by itself --> Skip approval | Skip approval --> Send | Send --> Urgent alert | Urgent alert --> Save the acknowledgement | Save the acknowledgement --> Tell the owner | Tell the owner --> Hand over? | Hand over? --> Which system? | Which system? --[none]--> No hand-over | Which system? --[SUP-1]--> Status answer (SUP-1) | Which system? --[SUP-4]--> Return check (SUP-4) | No hand-over --> Build result | Status answer (SUP-1) --> Build result | Return check (SUP-4) --> Build result | Build result --> Write run log | Write run log --> Return

#### `SUP2_SUB_11` — SUP2 SUB 11 Watch the Clock (SUB)
- **Purpose:** Every 15 minutes: open tickets with no reply yet. Alerts the owner shortly before the reply-by time, and the team when it is missed. Each alert once per ticket.
- **Source JSON:** `autoflow_blueprint/workflows/sup2/SUP2_SUB_11.json` (10 nodes, 9 edges)
- **Data Tables:** `sup_tickets`, `core_run_log`
- **Subworkflows Called:** `CORE_SUB_61`, `CORE_SUB_62`, `CORE_SUB_63`
- **Credentials:** None required
- **Nodes & Logic (10):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `WHO IS LATE`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Ask for open tickets** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WHO IS LATE`): Open tickets with no reply: due soon (warn) or past their reply-by time (missed). Each once. _Params:_ Inline JS (2 lines)
  - **Open tickets** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `WHO IS LATE`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Who is late?** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WHO IS LATE`): warn: reply-by inside warn_minutes_before and no warning yet. missed: reply-by passed and no 'missed' alert yet. _Params:_ Inline JS (17 lines): warn: reply-by inside warn_minutes_before and no warning yet. missed: reply-by passed and no 'missed' alert yet.
  - **Save alert marks** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `WHO IS LATE`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **One alert** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ALERT AND FINISH`): Back to one item after the per-row saves. _Params:_ Inline JS (2 lines)
  - **Tell the team** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ALERT AND FINISH`) [calls `CORE_SUB_61`]: Calls CORE SUB 61 Alert Team. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ALERT AND FINISH`): One alert listing them; result and a run-log row. _Params:_ Inline JS (2 lines)
  - **Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ALERT AND FINISH`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ALERT AND FINISH`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Connections (9):** Start --> Ask for open tickets | Ask for open tickets --> Open tickets | Open tickets --> Who is late? | Who is late? --> Save alert marks | Save alert marks --> One alert | One alert --> Tell the team | Tell the team --> Build result | Build result --> Write run log | Write run log --> Return

#### `SUP2_SUB_12` — SUP2 SUB 12 Mark Replied (SUB)
- **Purpose:** Saves the time of the first reply on a ticket, so the clock stops watching it.
- **Source JSON:** `autoflow_blueprint/workflows/sup2/SUP2_SUB_12.json` (5 nodes, 4 edges)
- **Data Tables:** `sup_tickets`, `core_run_log`
- **Subworkflows Called:** `CORE_SUB_62`, `CORE_SUB_63`
- **Credentials:** None required
- **Nodes & Logic (5):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `SAVE THE REPLY TIME`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Read the ticket** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE THE REPLY TIME`): First reply time (and closed, if ticked) on the ticket. _Params:_ Inline JS (8 lines)
  - **Save** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SAVE THE REPLY TIME`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SAVE THE REPLY TIME`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE THE REPLY TIME`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Connections (4):** Start --> Read the ticket | Read the ticket --> Save | Save --> Write run log | Write run log --> Return

### System SUP-3: Reminders and rescheduling
- **Business Use Case:** Sends 24h and 2h visit reminders with one-click confirm/change/cancel links, rebooking safely via SAL-2.
- **MAIN Entrypoints (3):** `SUP3_MAIN_01`, `SUP3_MAIN_02`, `SUP3_MAIN_03`
- **SUB Workflows (4):** `SUP3_SUB_10`, `SUP3_SUB_11`, `SUP3_SUB_12`, `SUP3_SUB_13`

#### `SUP3_MAIN_01` — SUP3 MAIN 01 Reminder Run (MAIN)
- **Purpose:** Every 15 minutes sends the 24-hour and 2-hour visit reminders that are due, with confirm, change and cancel links. Never in quiet hours, never for a cancelled visit.
- **Source JSON:** `autoflow_blueprint/workflows/sup3/main/SUP3_MAIN_01.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `SUP3_SUB_10`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **Every 15 minutes** (`n8n-nodes-base.scheduleTrigger (v1.2)`, role: `trigger`, phase: `TRIGGERS`): Every 15 minutes, day and night. Quiet hours are checked inside (settings.reminders.quiet). _Params:_ schedule rule: `{"interval":[{"field":"cronExpression","expression":"*/15 * * * *"}]}`
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: sup3-main01-test _Params:_ path: `sup3-main01-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run SUP3 SUB 10 Reminder Run** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `SUP3_SUB_10`]: Calls SUP3 SUB 10 Reminder Run. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** Every 15 minutes --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run SUP3 SUB 10 Reminder Run

#### `SUP3_MAIN_02` — SUP3 MAIN 02 Customer Answer (MAIN)
- **Purpose:** Runs when a customer answers a reminder, by link or in words: confirms, offers new times, cancels, or hands an unclear reply to a person.
- **Source JSON:** `autoflow_blueprint/workflows/sup3/main/SUP3_MAIN_02.json` (11 nodes, 10 edges)
- **Data Tables:** None
- **Subworkflows Called:** `SUP3_SUB_11`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (11):**
  - **Customer clicks an answer** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Path: sup3-answer _Params:_ path: `sup3-answer`, method: `GET`
  - **Reply in words** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: sup3-reply _Params:_ path: `sup3-reply`, method: `POST`
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: sup3-main02-test _Params:_ path: `sup3-main02-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run SUP3 SUB 11 Handle Answer** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `SUP3_SUB_11`]: Calls SUP3 SUB 11 Handle Answer. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Answer a link?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `REPLY`): True when a person clicked the link: they get a page. The test webhook gets the JSON result. _Params:_ ={{ $json.channel === 'link' }} [true]
  - **Show page** (`n8n-nodes-base.respondToWebhook (v1.1)`, role: `io`, phase: `REPLY`): Sends the page the person sees after clicking the link. _Params:_ JSON keys: respondWith, responseBody, options
  - **Return result** (`n8n-nodes-base.respondToWebhook (v1.1)`, role: `io`, phase: `REPLY`): Ending for the test webhook: answers with the result as JSON. _Params:_ JSON keys: respondWith, options
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
  - **Answer a link?:** `Yes (True)` → **Show page**; `No (False)` → **Return result**
- **Connections (10):** Customer clicks an answer --> Config | Reply in words --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run SUP3 SUB 11 Handle Answer | Run SUP3 SUB 11 Handle Answer --> Answer a link? | Answer a link? --[Yes (True)]--> Show page | Answer a link? --[No (False)]--> Return result

#### `SUP3_MAIN_03` — SUP3 MAIN 03 Visit Outcome (MAIN)
- **Purpose:** The owner marks a visit attended or no-show, so the no-show pattern can be seen.
- **Source JSON:** `autoflow_blueprint/workflows/sup3/main/SUP3_MAIN_03.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `SUP3_SUB_12`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **Owner form: visit outcome** (`n8n-nodes-base.formTrigger (v2.2)`, role: `trigger`, phase: `TRIGGERS`): Public form. Path: sup3-outcome _Params:_ form: "Visit outcome"
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: sup3-main03-test _Params:_ path: `sup3-main03-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run SUP3 SUB 12 Mark Outcome** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `SUP3_SUB_12`]: Calls SUP3 SUB 12 Mark Outcome. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** Owner form: visit outcome --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run SUP3 SUB 12 Mark Outcome

#### `SUP3_SUB_10` — SUP3 SUB 10 Reminder Run (SUB)
- **Purpose:** Every 15 minutes: finds the booked visits whose 24-hour or 2-hour reminder is due (CORE SUB 57, quiet hours) and runs SUP3 SUB 13 for each. Cancelled visits never get one.
- **Source JSON:** `autoflow_blueprint/workflows/sup3/SUP3_SUB_10.json` (13 nodes, 13 edges)
- **Data Tables:** `sal_bookings`, `core_run_log`
- **Subworkflows Called:** `CORE_SUB_57`, `CORE_SUB_62`, `CORE_SUB_63`, `SUP3_SUB_13`
- **Credentials:** None required
- **Nodes & Logic (13):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `WHO NEEDS A REMINDER`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Ask for visits** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WHO NEEDS A REMINDER`): Booked visits in the next 25 hours. CORE SUB 57 (hours before): 24-hour reminder, 2-hour reminder, or wait; nothing in quiet hours; never for a cancelled visit. _Params:_ Inline JS (2 lines)
  - **List booked visits** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `WHO NEEDS A REMINDER`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Prepare reminders** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WHO NEEDS A REMINDER`): Only visits in the next 25 hours. A service left out of same_day_for gets no 2-hour reminder. _Params:_ Inline JS (12 lines): Only visits in the next 25 hours. A service left out of same_day_for gets no 2-hour reminder.
  - **Which are due?** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `WHO NEEDS A REMINDER`) [calls `CORE_SUB_57`]: Calls CORE SUB 57 Due Check. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Plan the run** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WHO NEEDS A REMINDER`): Booked visits in the next 25 hours. CORE SUB 57 (hours before): 24-hour reminder, 2-hour reminder, or wait; nothing in quiet hours; never for a cancelled visit. _Params:_ Inline JS (7 lines)
  - **Anyone due?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `WHO NEEDS A REMINDER`): Booked visits in the next 25 hours. CORE SUB 57 (hours before): 24-hour reminder, 2-hour reminder, or wait; nothing in quiet hours; never for a cancelled visit. _Params:_ ={{ ($json.due_visits || []).length > 0 }} [true]
  - **One item per visit** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SEND`): SUP3 SUB 13 once per due reminder, one after another. _Params:_ Inline JS (3 lines)
  - **Send one reminder** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SEND`) [calls `SUP3_SUB_13`]: Calls SUP3 SUB 13 Send One Reminder. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Nobody due** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SEND`): Lane node: nothing due in this run. _Params:_ JSON keys: empty
  - **Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `FINISH`): Result and a run-log row. _Params:_ Inline JS (6 lines)
  - **Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `FINISH`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `FINISH`): Ending. ctx.result: due, sent, waiting, quiet. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **Anyone due?:** `Yes (True)` → **One item per visit**; `No (False)` → **Nobody due**
- **Connections (13):** Start --> Ask for visits | Ask for visits --> List booked visits | List booked visits --> Prepare reminders | Prepare reminders --> Which are due? | Which are due? --> Plan the run | Plan the run --> Anyone due? | Anyone due? --[Yes (True)]--> One item per visit | Anyone due? --[No (False)]--> Nobody due | One item per visit --> Send one reminder | Send one reminder --> Build result | Nobody due --> Build result | Build result --> Write run log | Write run log --> Return

#### `SUP3_SUB_11` — SUP3 SUB 11 Handle Answer (SUB)
- **Purpose:** Reads a customer's answer to a reminder (a link or words): confirm saves it, change offers new times through SAL2 SUB 10, cancel frees the slot and tells the team, anything unclear goes to a person.
- **Source JSON:** `autoflow_blueprint/workflows/sup3/SUP3_SUB_11.json` (33 nodes, 32 edges)
- **Data Tables:** `sal_bookings`, `core_run_log`
- **Subworkflows Called:** `CORE_SUB_61`, `CORE_SUB_62`, `CORE_SUB_63`, `SAL2_SUB_10`
- **Credentials:** None required
- **Nodes & Logic (33):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `READ THE ANSWER`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Read answer** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ THE ANSWER`): raw = { t, a } from a link, or { from, text } from a reply in words (WhatsApp or email, forwarded to this webhook). _Params:_ Inline JS (8 lines): raw = { t, a } from a link, or { from, text } from a reply in words (WhatsApp or email, forwarded to this webhook).
  - **Find the visit** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `READ THE ANSWER`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Find the meaning** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ THE ANSWER`): Finds the visit by the link's token, or the person's next booked visit for a reply in words. Fixed word rules: change, cancel, confirm; anything else goes to a person. _Params:_ Inline JS (36 lines): A link says what it means. Words go through the fixed rules. A reply is matched to the person's next booked visit.
  - **What do they want?** (`n8n-nodes-base.switch (v3.2)`, role: `decision`, phase: `READ THE ANSWER`): Finds the visit by the link's token, or the person's next booked visit for a reply in words. Fixed word rules: change, cancel, confirm; anything else goes to a person. _Params:_ confirm: ={{ $json.next }} == confirm | change: ={{ $json.next }} == change | cancel: ={{ $json.next }} == cancel | person: ={{ $json.next }} == person | stop: ={{ $json.next }} == stop
  - **Save confirmation** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ACT`): Confirm: saved. Change: new times offered (SAL2 SUB 10), the visit stays until a new one is booked. Cancel: slot freed, team told. Unclear: a person is told. Each path ends in its own row. _Params:_ Inline JS (4 lines)
  - **Ask for new times** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ACT`): The visit stays booked until a new time is picked; SAL2 SUB 11 then cancels it (replaces_booking). _Params:_ Inline JS (6 lines): The visit stays booked until a new time is picked; SAL2 SUB 11 then cancels it (replaces_booking).
  - **Cancel the visit** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ACT`): Confirm: saved. Change: new times offered (SAL2 SUB 10), the visit stays until a new one is booked. Cancel: slot freed, team told. Unclear: a person is told. Each path ends in its own row. _Params:_ Inline JS (6 lines)
  - **Hand to a person** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ACT`): Confirm: saved. Change: new times offered (SAL2 SUB 10), the visit stays until a new one is booked. Cancel: slot freed, team told. Unclear: a person is told. Each path ends in its own row. _Params:_ Inline JS (4 lines)
  - **Nothing to do** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `ACT`): Lane node: an unknown link, a cancelled or past visit. Carries the path along the empty row. _Params:_ JSON keys: empty
  - **Save confirmed** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ACT`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Count the change** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ACT`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Save cancelled** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ACT`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Tell a person** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ACT`) [calls `CORE_SUB_61`]: Calls CORE SUB 61 Alert Team. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Offer request** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ACT`): Confirm: saved. Change: new times offered (SAL2 SUB 10), the visit stays until a new one is booked. Cancel: slot freed, team told. Unclear: a person is told. Each path ends in its own row. _Params:_ Inline JS (3 lines)
  - **Tell the team** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ACT`) [calls `CORE_SUB_61`]: Calls CORE SUB 61 Alert Team. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Offer new times** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ACT`) [calls `SAL2_SUB_10`]: Calls SAL2 SUB 10 Offer Slots. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Read the offer** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ACT`): Confirm: saved. Change: new times offered (SAL2 SUB 10), the visit stays until a new one is booked. Cancel: slot freed, team told. Unclear: a person is told. Each path ends in its own row. _Params:_ Inline JS (4 lines)
  - **Confirm: Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ACT`): Confirm: saved. Change: new times offered (SAL2 SUB 10), the visit stays until a new one is booked. Cancel: slot freed, team told. Unclear: a person is told. Each path ends in its own row. _Params:_ Inline JS (27 lines): Month names are fixed here: some Node versions write "Sept", others "Sep".
  - **Change: Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ACT`): Confirm: saved. Change: new times offered (SAL2 SUB 10), the visit stays until a new one is booked. Cancel: slot freed, team told. Unclear: a person is told. Each path ends in its own row. _Params:_ Inline JS (27 lines): Month names are fixed here: some Node versions write "Sept", others "Sep".
  - **Cancel: Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ACT`): Confirm: saved. Change: new times offered (SAL2 SUB 10), the visit stays until a new one is booked. Cancel: slot freed, team told. Unclear: a person is told. Each path ends in its own row. _Params:_ Inline JS (27 lines): Month names are fixed here: some Node versions write "Sept", others "Sep".
  - **Person: Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ACT`): Confirm: saved. Change: new times offered (SAL2 SUB 10), the visit stays until a new one is booked. Cancel: slot freed, team told. Unclear: a person is told. Each path ends in its own row. _Params:_ Inline JS (27 lines): Month names are fixed here: some Node versions write "Sept", others "Sep".
  - **Stop: Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ACT`): Confirm: saved. Change: new times offered (SAL2 SUB 10), the visit stays until a new one is booked. Cancel: slot freed, team told. Unclear: a person is told. Each path ends in its own row. _Params:_ Inline JS (27 lines): Month names are fixed here: some Node versions write "Sept", others "Sep".
  - **Confirm: Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ACT`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Change: Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ACT`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Cancel: Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ACT`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Person: Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ACT`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Stop: Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ACT`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Confirm: Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ACT`): Ending. ctx.result and ctx.page_html. _Params:_ Inline JS (2 lines)
  - **Change: Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ACT`): Ending. ctx.result and ctx.page_html. _Params:_ Inline JS (2 lines)
  - **Cancel: Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ACT`): Ending. ctx.result and ctx.page_html. _Params:_ Inline JS (2 lines)
  - **Person: Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ACT`): Ending. ctx.result and ctx.page_html. _Params:_ Inline JS (2 lines)
  - **Stop: Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ACT`): Ending. ctx.result and ctx.page_html. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **What do they want?:** `confirm` → **Save confirmation**; `change` → **Ask for new times**; `cancel` → **Cancel the visit**; `person` → **Hand to a person**; `stop` → **Nothing to do**
- **Connections (32):** Start --> Read answer | Read answer --> Find the visit | Find the visit --> Find the meaning | Find the meaning --> What do they want? | What do they want? --[confirm]--> Save confirmation | What do they want? --[change]--> Ask for new times | What do they want? --[cancel]--> Cancel the visit | What do they want? --[person]--> Hand to a person | What do they want? --[stop]--> Nothing to do | Nothing to do --> Stop: Build result | Save confirmation --> Save confirmed | Save confirmed --> Confirm: Build result | Confirm: Build result --> Confirm: Write run log | Confirm: Write run log --> Confirm: Return | Ask for new times --> Count the change | Count the change --> Offer request | Offer request --> Offer new times | Offer new times --> Read the offer | Read the offer --> Change: Build result | Change: Build result --> Change: Write run log | Change: Write run log --> Change: Return | Cancel the visit --> Save cancelled | Save cancelled --> Tell the team | Tell the team --> Cancel: Build result | Cancel: Build result --> Cancel: Write run log | Cancel: Write run log --> Cancel: Return | Hand to a person --> Tell a person | Tell a person --> Person: Build result | Person: Build result --> Person: Write run log | Person: Write run log --> Person: Return | Stop: Build result --> Stop: Write run log | Stop: Write run log --> Stop: Return

#### `SUP3_SUB_12` — SUP3 SUB 12 Mark Outcome (SUB)
- **Purpose:** Saves what happened at a visit (attended or no-show), so no-shows can be counted.
- **Source JSON:** `autoflow_blueprint/workflows/sup3/SUP3_SUB_12.json` (6 nodes, 5 edges)
- **Data Tables:** `sal_bookings`, `core_run_log`
- **Subworkflows Called:** `CORE_SUB_62`, `CORE_SUB_63`
- **Credentials:** None required
- **Nodes & Logic (6):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `SAVE THE OUTCOME`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Read outcome** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE THE OUTCOME`): Attended or no-show, saved on the visit. _Params:_ Inline JS (9 lines)
  - **Save outcome** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SAVE THE OUTCOME`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `FINISH`): Result and a run-log row. _Params:_ Inline JS (4 lines)
  - **Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `FINISH`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `FINISH`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Connections (5):** Start --> Read outcome | Read outcome --> Save outcome | Save outcome --> Build result | Build result --> Write run log | Write run log --> Return

#### `SUP3_SUB_13` — SUP3 SUB 13 Send One Reminder (SUB)
- **Purpose:** Sends one visit reminder: the owner's template with the prep note and the confirm, change and cancel links. A person approves it unless the owner switched reminders to send by themselves. Saves when it went out.
- **Source JSON:** `autoflow_blueprint/workflows/sup3/SUP3_SUB_13.json` (14 nodes, 14 edges)
- **Data Tables:** `sal_bookings`
- **Subworkflows Called:** `CORE_SUB_54`, `CORE_SUB_55`, `CORE_SUB_56`, `CORE_SUB_63`
- **Credentials:** None required
- **Nodes & Logic (14):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `WRITE`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Make answer token** (`n8n-nodes-base.crypto (v2)`, role: `logic`, phase: `WRITE`): Makes a random token for a one-time link. _Params:_ JSON keys: action, dataPropertyName, encodingType, stringLength
  - **Write reminder** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WRITE`): Answer links (one token per visit), the prep note and the owner's template (CORE SUB 54). Marked as asked first, so a slow approval is not asked twice. _Params:_ Inline JS (31 lines): Month names are fixed here: some Node versions write "Sept", others "Sep".
  - **Hold the reminder** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `WRITE`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Write the message** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `WRITE`) [calls `CORE_SUB_54`]: Calls CORE SUB 54 Draft Message. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Reminder to send** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WRITE`): Answer links (one token per visit), the prep note and the owner's template (CORE SUB 54). Marked as asked first, so a slow approval is not asked twice. _Params:_ Inline JS (5 lines)
  - **Ask a person?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `WRITE`): True unless the owner set reminders.auto_send = true after approving the template once (rule 2 of the TUC sheet). _Params:_ ={{ $json.ask_person === true }} [true]
  - **Approve reminder** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `gate`, phase: `APPROVE`) [calls `CORE_SUB_55`]: Calls CORE SUB 55 Approve. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Sends by itself** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `APPROVE`): Lane node: the owner switched reminders to send without approval. _Params:_ JSON keys: empty
  - **Approved?** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `APPROVE`): A person approves (CORE SUB 55) unless reminders send by themselves. _Params:_ Inline JS (5 lines)
  - **Send reminder** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SEND AND SAVE`) [calls `CORE_SUB_56`]: Calls CORE SUB 56 Send Message. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Save reminder** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SEND AND SAVE`): The time it went out, or why it did not. Any value stops the next run from sending this stage again. _Params:_ Inline JS (9 lines): The time it went out, or why it did not. Any value stops the next run from sending this stage again.
  - **Save it** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SEND AND SAVE`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SEND AND SAVE`): Ending. Only ctx.result goes back. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **Ask a person?:** `Yes (True)` → **Approve reminder**; `No (False)` → **Sends by itself**
- **Connections (14):** Start --> Make answer token | Make answer token --> Write reminder | Write reminder --> Hold the reminder | Hold the reminder --> Write the message | Write the message --> Reminder to send | Reminder to send --> Ask a person? | Ask a person? --[Yes (True)]--> Approve reminder | Ask a person? --[No (False)]--> Sends by itself | Approve reminder --> Approved? | Approved? --> Send reminder | Sends by itself --> Send reminder | Send reminder --> Save reminder | Save reminder --> Save it | Save it --> Return

### System SUP-4: Returns and refunds checked
- **Business Use Case:** Checks return requests against written policy and creates Finance refund requests only after human approval.
- **MAIN Entrypoints (2):** `SUP4_MAIN_01`, `SUP4_MAIN_02`
- **SUB Workflows (2):** `SUP4_SUB_10`, `SUP4_SUB_11`

#### `SUP4_MAIN_01` — SUP4 MAIN 01 Return Request (MAIN)
- **Purpose:** Checks a return or refund request against the written policy and recommends; asks for a photo when needed; an unclear case goes to a person with the open question. A person approves every reply. No money moves.
- **Source JSON:** `autoflow_blueprint/workflows/sup4/main/SUP4_MAIN_01.json` (8 nodes, 7 edges)
- **Data Tables:** None
- **Subworkflows Called:** `SUP4_SUB_10`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (8):**
  - **Return form** (`n8n-nodes-base.formTrigger (v2.2)`, role: `trigger`, phase: `TRIGGERS`): Public form. Path: sup4-return _Params:_ form: "Return or refund request"
  - **Return ticket** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: sup4-return-ticket _Params:_ path: `sup4-return-ticket`, method: `POST`
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: sup4-main01-test _Params:_ path: `sup4-main01-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run SUP4 SUB 10 Check Return** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `SUP4_SUB_10`]: Calls SUP4 SUB 10 Check Return. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (7):** Return form --> Config | Return ticket --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run SUP4 SUB 10 Check Return

#### `SUP4_MAIN_02` — SUP4 MAIN 02 Photo Upload (MAIN)
- **Purpose:** When a customer adds the photo through the link, checks the case again with it.
- **Source JSON:** `autoflow_blueprint/workflows/sup4/main/SUP4_MAIN_02.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `SUP4_SUB_11`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **Photo upload form** (`n8n-nodes-base.formTrigger (v2.2)`, role: `trigger`, phase: `TRIGGERS`): Public form. Path: sup4-photos _Params:_ form: "Add a photo"
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: sup4-main02-test _Params:_ path: `sup4-main02-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run SUP4 SUB 11 Photo Received** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `SUP4_SUB_11`]: Calls SUP4 SUB 11 Photo Received. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** Photo upload form --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run SUP4 SUB 11 Photo Received

#### `SUP4_SUB_10` — SUP4 SUB 10 Check Return (SUB)
- **Purpose:** Checks one return or refund request against the written policy: finds the order and the item, the reason, the days since delivery, the item type and the photo. Recommends return and refund, exchange, partial refund or refuse; asks for a photo when one is needed; sends an unclear case to a person with the open question. A person approves every reply; an approved refund becomes a request for Finance. No money moves.
- **Source JSON:** `autoflow_blueprint/workflows/sup4/SUP4_SUB_10.json` (30 nodes, 30 edges)
- **Data Tables:** `ops_orders`, `sup_returns`, `fin_refund_requests`, `core_run_log`
- **Subworkflows Called:** `CORE_SUB_54`, `CORE_SUB_55`, `CORE_SUB_56`, `CORE_SUB_61`, `CORE_SUB_62`, `CORE_SUB_63`, `CORE_SUB_66`
- **Credentials:** None required
- **Nodes & Logic (30):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `READ`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Read the request** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ`): From SUP-2: ctx.message, ctx.ticket. From the form or the test webhook: raw = { name, email, text, order, photos, ticket_key }. _Params:_ Inline JS (10 lines): From SUP-2: ctx.message, ctx.ticket. From the form or the test webhook: raw = { name, email, text, order, photos, ticket_key }.
  - **Their orders** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `READ`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Ask for returns** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ`): The request, and this customer's orders and earlier returns (CORE SUB 63). _Params:_ Inline JS (2 lines)
  - **Their returns** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `READ`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Apply the policy** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `POLICY`): Order (a number, or their one recent delivery), item, reason code, days since delivery, item type, photo. Clear: a recommendation. Photo missing: ask for it. Unclear: a person, with the question. _Params:_ Inline JS (74 lines): 1. The order: a number in the message (only theirs), else their one delivered order within the exchange window.
  - **What next?** (`n8n-nodes-base.switch (v3.2)`, role: `decision`, phase: `POLICY`): Order (a number, or their one recent delivery), item, reason code, days since delivery, item type, photo. Clear: a recommendation. Photo missing: ask for it. Unclear: a person, with the question. _Params:_ recommend: ={{ $json.policy.next }} == recommend | ask_proof: ={{ $json.policy.next }} == ask_proof | person: ={{ $json.policy.next }} == person
  - **Recommend** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `POLICY`): Lane node: the policy gives a clear recommendation; the reply says it, and a person approves. _Params:_ JSON keys: empty
  - **Make a token** (`n8n-nodes-base.crypto (v2)`, role: `logic`, phase: `POLICY`): Random token for the one-time photo link. _Params:_ JSON keys: action, dataPropertyName, encodingType, stringLength
  - **Question for a person** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `POLICY`): Order (a number, or their one recent delivery), item, reason code, days since delivery, item type, photo. Clear: a recommendation. Photo missing: ask for it. Unclear: a person, with the question. _Params:_ Inline JS (7 lines)
  - **Ask for the link** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `POLICY`): Order (a number, or their one recent delivery), item, reason code, days since delivery, item type, photo. Clear: a recommendation. Photo missing: ask for it. Unclear: a person, with the question. _Params:_ Inline JS (4 lines)
  - **Tell a person** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `POLICY`) [calls `CORE_SUB_61`]: Calls CORE SUB 61 Alert Team. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Photo link** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `POLICY`) [calls `CORE_SUB_66`]: Calls CORE SUB 66 File Intake. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Photo request** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `POLICY`): Order (a number, or their one recent delivery), item, reason code, days since delivery, item type, photo. Clear: a recommendation. Photo missing: ask for it. Unclear: a person, with the question. _Params:_ Inline JS (4 lines)
  - **Write the reply** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `REPLY AND DECIDE`) [calls `CORE_SUB_54`]: Calls CORE SUB 54 Draft Message. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Person: Save the case** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `REPLY AND DECIDE`): One row per case: inserted the first time, updated after a photo arrives. _Params:_ Inline JS (7 lines): One row per case: inserted the first time, updated after a photo arrives.
  - **Reply to approve** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `REPLY AND DECIDE`): The card names the recommendation, the reason and who decides. Every reply waits for a person. _Params:_ Inline JS (8 lines): The card names the recommendation, the reason and who decides. Every reply waits for a person.
  - **Person: Save it** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `REPLY AND DECIDE`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Approve** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `gate`, phase: `REPLY AND DECIDE`) [calls `CORE_SUB_55`]: Calls CORE SUB 55 Approve. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Person: Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `REPLY AND DECIDE`): The policy's reply (CORE SUB 54); a person approves it and so decides the case (CORE SUB 55); an approved refund is a request row for Finance; then it is sent (CORE SUB 56). _Params:_ Inline JS (7 lines)
  - **Read the decision** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `REPLY AND DECIDE`): A person's yes decides the case. Only an approved refund becomes a request for Finance (status requested). Nothing is paid. _Params:_ Inline JS (13 lines): A person's yes decides the case. Only an approved refund becomes a request for Finance (status requested). Nothing is paid.
  - **Person: Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `REPLY AND DECIDE`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Request for Finance** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `REPLY AND DECIDE`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Person: Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `REPLY AND DECIDE`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
  - **Send** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `REPLY AND DECIDE`) [calls `CORE_SUB_56`]: Calls CORE SUB 56 Send Message. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Save the case** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE AND FINISH`): One row per case: inserted the first time, updated after a photo arrives. _Params:_ Inline JS (7 lines): One row per case: inserted the first time, updated after a photo arrives.
  - **Save it** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SAVE AND FINISH`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE AND FINISH`): One row per case with its reason code; result and a run-log row. (An unclear case is saved in the row below the reply, with the open question.) _Params:_ Inline JS (7 lines)
  - **Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SAVE AND FINISH`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE AND FINISH`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **What next?:** `recommend` → **Recommend**; `ask_proof` → **Make a token**; `person` → **Question for a person**
- **Connections (30):** Start --> Read the request | Read the request --> Their orders | Their orders --> Ask for returns | Ask for returns --> Their returns | Their returns --> Apply the policy | Apply the policy --> What next? | What next? --[recommend]--> Recommend | What next? --[ask_proof]--> Make a token | What next? --[person]--> Question for a person | Recommend --> Write the reply | Make a token --> Ask for the link | Ask for the link --> Photo link | Photo link --> Photo request | Photo request --> Write the reply | Write the reply --> Reply to approve | Reply to approve --> Approve | Approve --> Read the decision | Read the decision --> Request for Finance | Request for Finance --> Send | Send --> Save the case | Question for a person --> Tell a person | Tell a person --> Person: Save the case | Person: Save the case --> Person: Save it | Person: Save it --> Person: Build result | Person: Build result --> Person: Write run log | Person: Write run log --> Person: Return | Save the case --> Save it | Save it --> Build result | Build result --> Write run log | Write run log --> Return

#### `SUP4_SUB_11` — SUP4 SUB 11 Photo Received (SUB)
- **Purpose:** Takes the photo a customer added through the one-time link: finds the case by its token, saves the files (CORE SUB 66) and checks the case again with the photo (SUP4 SUB 10).
- **Source JSON:** `autoflow_blueprint/workflows/sup4/SUP4_SUB_11.json` (11 nodes, 10 edges)
- **Data Tables:** `sup_returns`
- **Subworkflows Called:** `CORE_SUB_63`, `CORE_SUB_66`, `SUP4_SUB_10`
- **Credentials:** None required
- **Nodes & Logic (11):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `FIND THE CASE`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Read upload** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `FIND THE CASE`): The one-time token finds the case; it must be waiting for a photo. _Params:_ Inline JS (4 lines)
  - **Find the case** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `FIND THE CASE`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Case waiting?** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `FIND THE CASE`): The one-time token finds the case; it must be waiting for a photo. _Params:_ Inline JS (6 lines)
  - **Link valid?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `FIND THE CASE`): The one-time token finds the case; it must be waiting for a photo. _Params:_ ={{ !$json.stop }} [true]
  - **Save the photos** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `CHECK AGAIN`) [calls `CORE_SUB_66`]: Calls CORE SUB 66 File Intake. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Refused** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHECK AGAIN`): Saves the photos (CORE SUB 66) and runs the policy again with the photo (SUP4 SUB 10). _Params:_ Inline JS (2 lines)
  - **Check again** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHECK AGAIN`): The same request, now with the photo, goes through the policy again; the case keeps its key. _Params:_ Inline JS (6 lines): The same request, now with the photo, goes through the policy again; the case keeps its key.
  - **Refused: Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHECK AGAIN`): Ending for a bad link. ctx.result. _Params:_ Inline JS (2 lines)
  - **Check the case** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `CHECK AGAIN`) [calls `SUP4_SUB_10`]: Calls SUP4 SUB 10 Check Return. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHECK AGAIN`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **Link valid?:** `Yes (True)` → **Save the photos**; `No (False)` → **Refused**
- **Connections (10):** Start --> Read upload | Read upload --> Find the case | Find the case --> Case waiting? | Case waiting? --> Link valid? | Link valid? --[Yes (True)]--> Save the photos | Link valid? --[No (False)]--> Refused | Save the photos --> Check again | Check again --> Check the case | Check the case --> Return | Refused --> Refused: Return

### System SUP-5: Feedback and reviews
- **Business Use Case:** Sends post-completion rating asks with a neutral public review link, tickets low scores and gates review replies.
- **MAIN Entrypoints (3):** `SUP5_MAIN_01`, `SUP5_MAIN_02`, `SUP5_MAIN_03`
- **SUB Workflows (4):** `SUP5_SUB_10`, `SUP5_SUB_11`, `SUP5_SUB_12`, `SUP5_SUB_13`

#### `SUP5_MAIN_01` — SUP5 MAIN 01 Ask Run (MAIN)
- **Purpose:** Each working morning asks customers whose visit, order or project finished a day ago how it went, with the same public review link for everyone; never the same customer twice inside the gap.
- **Source JSON:** `autoflow_blueprint/workflows/sup5/main/SUP5_MAIN_01.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `SUP5_SUB_10`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **Each working morning** (`n8n-nodes-base.scheduleTrigger (v1.2)`, role: `trigger`, phase: `TRIGGERS`): 11:25 Monday to Saturday (instance time zone). _Params:_ schedule rule: `{"interval":[{"field":"cronExpression","expression":"25 11 * * 1-6"}]}`
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: sup5-main01-test _Params:_ path: `sup5-main01-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run SUP5 SUB 10 Ask Run** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `SUP5_SUB_10`]: Calls SUP5 SUB 10 Ask Run. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** Each working morning --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run SUP5 SUB 10 Ask Run

#### `SUP5_MAIN_02` — SUP5 MAIN 02 Rating (MAIN)
- **Purpose:** Saves a customer's rating; a low score opens a ticket and tells the owner.
- **Source JSON:** `autoflow_blueprint/workflows/sup5/main/SUP5_MAIN_02.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `SUP5_SUB_12`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **Rating form** (`n8n-nodes-base.formTrigger (v2.2)`, role: `trigger`, phase: `TRIGGERS`): Public form. Path: sup5-rating _Params:_ form: "How did we do?"
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: sup5-main02-test _Params:_ path: `sup5-main02-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run SUP5 SUB 12 Save Rating** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `SUP5_SUB_12`]: Calls SUP5 SUB 12 Save Rating. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** Rating form --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run SUP5 SUB 12 Save Rating

#### `SUP5_MAIN_03` — SUP5 MAIN 03 Review Replies (MAIN)
- **Purpose:** Drafts a reply to a new public review; a person approves every one before it is posted (Google is ALT).
- **Source JSON:** `autoflow_blueprint/workflows/sup5/main/SUP5_MAIN_03.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `SUP5_SUB_13`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **New review** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: sup5-review _Params:_ path: `sup5-review`, method: `POST`
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: sup5-main03-test _Params:_ path: `sup5-main03-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run SUP5 SUB 13 Reply to Review** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `SUP5_SUB_13`]: Calls SUP5 SUB 13 Reply to Review. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** New review --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run SUP5 SUB 13 Reply to Review

#### `SUP5_SUB_10` — SUP5 SUB 10 Ask Run (SUB)
- **Purpose:** Each working morning: customers whose visit, order or project was completed a day ago and who were not asked inside the gap get one ask (SUP5 SUB 11). Never the same customer twice inside the gap.
- **Source JSON:** `autoflow_blueprint/workflows/sup5/SUP5_SUB_10.json` (21 nodes, 21 edges)
- **Data Tables:** `sal_bookings`, `ops_orders`, `ops_projects`, `sup_feedback`, `core_run_log`
- **Subworkflows Called:** `CORE_SUB_62`, `CORE_SUB_63`, `SUP5_SUB_11`
- **Credentials:** None required
- **Nodes & Logic (21):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `CHECK THE DAY`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Check the day** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHECK THE DAY`): Only in business hours. Otherwise the bottom row ends the run. _Params:_ Inline JS (12 lines)
  - **Working time?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `CHECK THE DAY`): Only in business hours. Otherwise the bottom row ends the run. _Params:_ ={{ !$json.not_now }} [true]
  - **Not now: Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHECK THE DAY`): Only in business hours. Otherwise the bottom row ends the run. _Params:_ Inline JS (2 lines)
  - **Not now: Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `CHECK THE DAY`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Not now: Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHECK THE DAY`): Ending outside working time. _Params:_ Inline JS (2 lines)
  - **List bookings** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `WHO TO ASK`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Ask for orders** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WHO TO ASK`): Completed visits, orders and projects, a day old; one ask per customer; nobody asked inside the gap. _Params:_ Inline JS (2 lines)
  - **List orders** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `WHO TO ASK`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Ask for projects** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WHO TO ASK`): Completed visits, orders and projects, a day old; one ask per customer; nobody asked inside the gap. _Params:_ Inline JS (2 lines)
  - **List projects** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `WHO TO ASK`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Ask for feedback rows** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WHO TO ASK`): Completed visits, orders and projects, a day old; one ask per customer; nobody asked inside the gap. _Params:_ Inline JS (2 lines)
  - **List feedback** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `WHO TO ASK`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Who to ask** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WHO TO ASK`): Completed visits, orders and projects, a day old; one ask per customer; nobody asked inside the gap. _Params:_ Inline JS (34 lines): Completed items: visits attended, orders delivered, projects closed. One ask per customer: the newest item. Never a
  - **Anyone?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `WHO TO ASK`): Completed visits, orders and projects, a day old; one ask per customer; nobody asked inside the gap. _Params:_ ={{ ($json.to_ask || []).length > 0 }} [true]
  - **One item per customer** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ASK`): SUP5 SUB 11 once per customer. _Params:_ Inline JS (3 lines)
  - **Ask one customer** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ASK`) [calls `SUP5_SUB_11`]: Calls SUP5 SUB 11 Ask One. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Nobody to ask** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `ASK`): Lane node: nobody due today. _Params:_ JSON keys: empty
  - **Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `FINISH`): Result and a run-log row. _Params:_ Inline JS (5 lines)
  - **Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `FINISH`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `FINISH`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **Working time?:** `Yes (True)` → **List bookings**; `No (False)` → **Not now: Build result**
  - **Anyone?:** `Yes (True)` → **One item per customer**; `No (False)` → **Nobody to ask**
- **Connections (21):** Start --> Check the day | Check the day --> Working time? | Working time? --[Yes (True)]--> List bookings | Working time? --[No (False)]--> Not now: Build result | Not now: Build result --> Not now: Write run log | Not now: Write run log --> Not now: Return | List bookings --> Ask for orders | Ask for orders --> List orders | List orders --> Ask for projects | Ask for projects --> List projects | List projects --> Ask for feedback rows | Ask for feedback rows --> List feedback | List feedback --> Who to ask | Who to ask --> Anyone? | Anyone? --[Yes (True)]--> One item per customer | Anyone? --[No (False)]--> Nobody to ask | One item per customer --> Ask one customer | Ask one customer --> Build result | Nobody to ask --> Build result | Build result --> Write run log | Write run log --> Return

#### `SUP5_SUB_11` — SUP5 SUB 11 Ask One (SUB)
- **Purpose:** Asks one customer how it went: the rating link (one per customer) and the same public review link everyone gets.
- **Source JSON:** `autoflow_blueprint/workflows/sup5/SUP5_SUB_11.json` (14 nodes, 14 edges)
- **Data Tables:** `sup_feedback`
- **Subworkflows Called:** `CORE_SUB_54`, `CORE_SUB_55`, `CORE_SUB_56`, `CORE_SUB_63`
- **Credentials:** None required
- **Nodes & Logic (14):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `ASK`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Make rating token** (`n8n-nodes-base.crypto (v2)`, role: `logic`, phase: `ASK`): Makes a random token for a one-time link. _Params:_ JSON keys: action, dataPropertyName, encodingType, stringLength
  - **Write the ask** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ASK`): The rating link (its own token) and the same review link for everyone; approved unless switched off; sent. _Params:_ Inline JS (7 lines)
  - **Write the message** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ASK`) [calls `CORE_SUB_54`]: Calls CORE SUB 54 Draft Message. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Message to send** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ASK`): The rating link (its own token) and the same review link for everyone; approved unless switched off; sent. _Params:_ Inline JS (4 lines)
  - **Ask a person?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `ASK`): The rating link (its own token) and the same review link for everyone; approved unless switched off; sent. _Params:_ ={{ $json.ask_person === true }} [true]
  - **Approve** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `gate`, phase: `ASK`) [calls `CORE_SUB_55`]: Calls CORE SUB 55 Approve. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Sends by itself** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `ASK`): Lane node: the owner switched this message to send without approval. _Params:_ JSON keys: empty
  - **Approved?** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ASK`): The rating link (its own token) and the same review link for everyone; approved unless switched off; sent. _Params:_ Inline JS (5 lines)
  - **Skip approval** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `ASK`): Lane node: carries the no-approval path along the empty row. _Params:_ JSON keys: empty
  - **Send** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ASK`) [calls `CORE_SUB_56`]: Calls CORE SUB 56 Send Message. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Save the ask** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE`): A row per ask, saved whatever happened, so the gap rule sees it. asked_at only when it went out. _Params:_ Inline JS (9 lines): A row per ask, saved whatever happened, so the gap rule sees it. asked_at only when it went out.
  - **Save it** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SAVE`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **Ask a person?:** `Yes (True)` → **Approve**; `No (False)` → **Sends by itself**
- **Connections (14):** Write the ask --> Write the message | Write the message --> Message to send | Message to send --> Ask a person? | Ask a person? --[Yes (True)]--> Approve | Ask a person? --[No (False)]--> Sends by itself | Approve --> Approved? | Approved? --> Send | Sends by itself --> Skip approval | Skip approval --> Send | Start --> Make rating token | Make rating token --> Write the ask | Send --> Save the ask | Save the ask --> Save it | Save it --> Return

#### `SUP5_SUB_12` — SUP5 SUB 12 Save Rating (SUB)
- **Purpose:** Saves a customer's rating and comment, gives the comment a theme by rules, and for a low score opens a ticket in SUP-2's table and tells the owner.
- **Source JSON:** `autoflow_blueprint/workflows/sup5/SUP5_SUB_12.json` (15 nodes, 14 edges)
- **Data Tables:** `sup_feedback`, `sup_tickets`, `core_run_log`
- **Subworkflows Called:** `CORE_SUB_61`, `CORE_SUB_62`, `CORE_SUB_63`
- **Credentials:** None required
- **Nodes & Logic (15):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `READ`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Read the rating** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ`): The token finds the ask; a theme from the comment's words; low score -> a ticket. A bad link, no score or a second rating ends in the bottom row. _Params:_ Inline JS (5 lines)
  - **Find the ask** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `READ`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Theme and score** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ`): Theme: the first theme whose words are in the comment. Low score: open a ticket (SUP-2's table) and tell the owner. _Params:_ Inline JS (21 lines): Theme: the first theme whose words are in the comment. Low score: open a ticket (SUP-2's table) and tell the owner.
  - **Valid?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `READ`): The token finds the ask; a theme from the comment's words; low score -> a ticket. A bad link, no score or a second rating ends in the bottom row. _Params:_ ={{ !$json.stop }} [true]
  - **Stop: Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ`): The token finds the ask; a theme from the comment's words; low score -> a ticket. A bad link, no score or a second rating ends in the bottom row. _Params:_ Inline JS (2 lines)
  - **Stop: Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `READ`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Stop: Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
  - **Rows to save** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE AND TELL`): The rating on the ask; a ticket in sup_tickets (SUP-2 watches its reply-by time); the owner is told. _Params:_ Inline JS (2 lines)
  - **Save** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SAVE AND TELL`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **One item** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE AND TELL`): Back to one item after the saves. _Params:_ Inline JS (2 lines)
  - **Tell the owner** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SAVE AND TELL`) [calls `CORE_SUB_61`]: Calls CORE SUB 61 Alert Team. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE AND TELL`): The rating on the ask; a ticket in sup_tickets (SUP-2 watches its reply-by time); the owner is told. _Params:_ Inline JS (2 lines)
  - **Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SAVE AND TELL`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE AND TELL`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **Valid?:** `Yes (True)` → **Rows to save**; `No (False)` → **Stop: Build result**
- **Connections (14):** Start --> Read the rating | Read the rating --> Find the ask | Find the ask --> Theme and score | Theme and score --> Valid? | Valid? --[Yes (True)]--> Rows to save | Valid? --[No (False)]--> Stop: Build result | Stop: Build result --> Stop: Write run log | Stop: Write run log --> Stop: Return | Rows to save --> Save | Save --> One item | One item --> Tell the owner | Tell the owner --> Build result | Build result --> Write run log | Write run log --> Return

#### `SUP5_SUB_13` — SUP5 SUB 13 Reply to Review (SUB)
- **Purpose:** Drafts a reply to one public review from the owner's templates, has a person approve it, and only then posts it (ALT: Google Business Profile). Nothing is posted without approval.
- **Source JSON:** `autoflow_blueprint/workflows/sup5/SUP5_SUB_13.json` (16 nodes, 16 edges)
- **Data Tables:** `sup_reviews`
- **Subworkflows Called:** `CORE_SUB_54`, `CORE_SUB_55`, `CORE_SUB_63`
- **Credentials:** ALT Google Business Profile: OAuth2 'AutoFlow Google Business'
- **Nodes & Logic (16):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `DRAFT AND APPROVE`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Write the reply** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `DRAFT AND APPROVE`): 4 or 5 stars: thanks. 3 or less: an apology and an offline next step. The model is not used: a public reply is a fact the _Params:_ Inline JS (10 lines): 4 or 5 stars: thanks. 3 or less: an apology and an offline next step. The model is not used: a public reply is a fact the
  - **Write the message** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `DRAFT AND APPROVE`) [calls `CORE_SUB_54`]: Calls CORE SUB 54 Draft Message. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Always a person** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `DRAFT AND APPROVE`): Every public reply is approved by a person. There is no switch for this. _Params:_ Inline JS (2 lines)
  - **Approve** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `gate`, phase: `DRAFT AND APPROVE`) [calls `CORE_SUB_55`]: Calls CORE SUB 55 Approve. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Approved?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `DRAFT AND APPROVE`): Thanks for 4-5 stars, an apology and an offline next step for 3 or less (owner templates). A person approves every public reply. Not approved: saved, never posted (bottom row). _Params:_ ={{ ($json.approval || {}).decision === 'approved' }} [true]
  - **Not approved: save** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `DRAFT AND APPROVE`): Thanks for 4-5 stars, an apology and an offline next step for 3 or less (owner templates). A person approves every public reply. Not approved: saved, never posted (bottom row). _Params:_ Inline JS (6 lines)
  - **Not approved: save it** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `DRAFT AND APPROVE`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Not approved: Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `DRAFT AND APPROVE`): Ending: nothing posted. _Params:_ Inline JS (2 lines)
  - **Reply to post** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `POST`): Posted only when live (not a dry run or a test) and a Google location is set (ALT); else saved only. _Params:_ Inline JS (3 lines)
  - **Post for real?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `POST`): False in a dry run or a test, or when no Google location is set: the approved reply is only saved. _Params:_ ={{ $json.post.live === true }} [true]
  - **ALT: Post to Google** (`n8n-nodes-base.httpRequest (v4.2)`, role: `io`, phase: `POST`): ALT. Google Business Profile API: reply to a review. Credential: OAuth2 'AutoFlow Google Business'. _Params:_ PUT ={{ 'https://mybusiness.googleapis.com/v4/' + $json.settings.feedback.gbp_location + '/reviews/' + $json.post.review_id + '/reply' }}
  - **Saved only** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `POST`): Lane node: a dry run, a test, or no Google location. _Params:_ JSON keys: empty
  - **Save the reply** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE`): The review and its reply. _Params:_ Inline JS (6 lines)
  - **Save it** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SAVE`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **Approved?:** `Yes (True)` → **Reply to post**; `No (False)` → **Not approved: save**
  - **Post for real?:** `Yes (True)` → **ALT: Post to Google**; `No (False)` → **Saved only**
- **Connections (16):** Start --> Write the reply | Write the reply --> Write the message | Write the message --> Always a person | Always a person --> Approve | Approve --> Approved? | Approved? --[Yes (True)]--> Reply to post | Approved? --[No (False)]--> Not approved: save | Not approved: save --> Not approved: save it | Not approved: save it --> Not approved: Return | Reply to post --> Post for real? | Post for real? --[Yes (True)]--> ALT: Post to Google | Post for real? --[No (False)]--> Saved only | ALT: Post to Google --> Save the reply | Saved only --> Save the reply | Save the reply --> Save it | Save it --> Return

### Pillar 4: Finance & Documents
- **Pillar Outcome:** Invoices, bills, documents, payments and deadlines stay on track with human sign-off.
- **Pillar Page:** `/finance-document-automation/`

### System FIN-1: Overdue invoices chased
- **Business Use Case:** Sends staged invoice reminders (-5, 0, +3, +7, +15) with pay links, pauses on promises/disputes and escalates +30 to a call.
- **MAIN Entrypoints (2):** `FIN1_MAIN_01`, `FIN1_MAIN_02`
- **SUB Workflows (3):** `FIN1_SUB_10`, `FIN1_SUB_11`, `FIN1_SUB_12`

#### `FIN1_MAIN_01` — FIN1 MAIN 01 Invoice Chase (MAIN)
- **Purpose:** Each working morning sends the invoice notes that are due (5 days before, on the due day, +3, +7, +15) after a person approves each one, and tells the owner to call at +30. Paid, promised and disputed invoices are skipped.
- **Source JSON:** `autoflow_blueprint/workflows/fin1/main/FIN1_MAIN_01.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `FIN1_SUB_10`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **Each working morning** (`n8n-nodes-base.scheduleTrigger (v1.2)`, role: `trigger`, phase: `TRIGGERS`): 10:50 Monday to Saturday (instance time zone). Hours and holidays are checked again inside. _Params:_ schedule rule: `{"interval":[{"field":"cronExpression","expression":"50 10 * * 1-6"}]}`
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: fin1-main01-test _Params:_ path: `fin1-main01-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run FIN1 SUB 10 Chase Run** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `FIN1_SUB_10`]: Calls FIN1 SUB 10 Chase Run. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** Each working morning --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run FIN1 SUB 10 Chase Run

#### `FIN1_MAIN_02` — FIN1 MAIN 02 Customer Reply (MAIN)
- **Purpose:** Reads a customer's reply to an invoice note: a dispute stops the chase, 'paid' goes to the owner to check, a promise with a date pauses the chase until then.
- **Source JSON:** `autoflow_blueprint/workflows/fin1/main/FIN1_MAIN_02.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `FIN1_SUB_12`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **Reply in words** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: fin1-reply _Params:_ path: `fin1-reply`, method: `POST`
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: fin1-main02-test _Params:_ path: `fin1-main02-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run FIN1 SUB 12 Read Reply** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `FIN1_SUB_12`]: Calls FIN1 SUB 12 Read Reply. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** Reply in words --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run FIN1 SUB 12 Read Reply

#### `FIN1_SUB_10` — FIN1 SUB 10 Chase Run (SUB)
- **Purpose:** The daily chase: reads open invoices, skips paid, promised and disputed ones, finds the stage each one is due for (CORE SUB 57, calendar days from the due date) and runs FIN1 SUB 11 for each.
- **Source JSON:** `autoflow_blueprint/workflows/fin1/FIN1_SUB_10.json` (21 nodes, 21 edges)
- **Data Tables:** `fin_invoices`, `core_run_log`
- **Subworkflows Called:** `CORE_SUB_57`, `CORE_SUB_61`, `CORE_SUB_62`, `CORE_SUB_63`, `FIN1_SUB_11`
- **Credentials:** None required
- **Nodes & Logic (21):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `CHECK THE DAY`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Check the day** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHECK THE DAY`): Only on a working day, in business hours, not on a holiday. Otherwise the bottom row ends the run. _Params:_ Inline JS (13 lines)
  - **Working time?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `CHECK THE DAY`): Only on a working day, in business hours, not on a holiday. Otherwise the bottom row ends the run. _Params:_ ={{ !$json.not_now }} [true]
  - **Not now: Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHECK THE DAY`): Only on a working day, in business hours, not on a holiday. Otherwise the bottom row ends the run. _Params:_ Inline JS (4 lines)
  - **Not now: Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `CHECK THE DAY`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Not now: Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHECK THE DAY`): Ending outside working time: nothing was read or sent. _Params:_ Inline JS (2 lines)
  - **List invoices** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `WHO IS DUE`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Prepare invoices** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WHO IS DUE`): Open invoices. Paid, disputed or promised ones get no note. CORE SUB 57: the stage due today; an invoice found late gets today's stage, not an old one. _Params:_ Inline JS (22 lines): Payment check first: paid (balance 0), disputed and promised invoices get no note. A promise pauses until its date.
  - **Who is due?** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `WHO IS DUE`) [calls `CORE_SUB_57`]: Calls CORE SUB 57 Due Check. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Plan the run** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WHO IS DUE`): Open invoices. Paid, disputed or promised ones get no note. CORE SUB 57: the stage due today; an invoice found late gets today's stage, not an old one. _Params:_ Inline JS (9 lines)
  - **Anyone due?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `WHO IS DUE`): Open invoices. Paid, disputed or promised ones get no note. CORE SUB 57: the stage due today; an invoice found late gets today's stage, not an old one. _Params:_ ={{ ($json.due_invoices || []).length > 0 }} [true]
  - **One item per invoice** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHASE`): FIN1 SUB 11 once per due invoice, one after another. _Params:_ Inline JS (3 lines)
  - **Chase one invoice** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `CHASE`) [calls `FIN1_SUB_11`]: Calls FIN1 SUB 11 Send One Note. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Nobody due** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `CHASE`): Lane node: no note due today. _Params:_ JSON keys: empty
  - **Status updates** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE AND FINISH`): Saves the new status of paid, disputed and no-email invoices, so they are not read again. A new dispute tells the owner. _Params:_ Inline JS (10 lines): Saves the new status of paid, disputed and no-email invoices, so they are not read again. A new dispute tells the owner.
  - **Save statuses** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SAVE AND FINISH`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **One alert** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE AND FINISH`): Back to one item after the per-row saves. _Params:_ Inline JS (2 lines)
  - **Tell the owner** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SAVE AND FINISH`) [calls `CORE_SUB_61`]: Calls CORE SUB 61 Alert Team. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE AND FINISH`): Paid, disputed and no-email invoices get their new status; a new dispute tells the owner. Then the result and a run-log row. _Params:_ Inline JS (6 lines)
  - **Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SAVE AND FINISH`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE AND FINISH`): Ending. ctx.result: today, due, sent, stopped, promised, waiting. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **Working time?:** `Yes (True)` → **List invoices**; `No (False)` → **Not now: Build result**
  - **Anyone due?:** `Yes (True)` → **One item per invoice**; `No (False)` → **Nobody due**
- **Connections (21):** Start --> Check the day | Check the day --> Working time? | Working time? --[Yes (True)]--> List invoices | Working time? --[No (False)]--> Not now: Build result | Not now: Build result --> Not now: Write run log | Not now: Write run log --> Not now: Return | List invoices --> Prepare invoices | Prepare invoices --> Who is due? | Who is due? --> Plan the run | Plan the run --> Anyone due? | Anyone due? --[Yes (True)]--> One item per invoice | Anyone due? --[No (False)]--> Nobody due | One item per invoice --> Chase one invoice | Chase one invoice --> Status updates | Nobody due --> Status updates | Status updates --> Save statuses | Save statuses --> One alert | One alert --> Tell the owner | Tell the owner --> Build result | Build result --> Write run log | Write run log --> Return

#### `FIN1_SUB_11` — FIN1 SUB 11 Send One Note (SUB)
- **Purpose:** Sends one invoice the note for its stage: amounts and dates from the row, a pay link, approval by a person, then the send. Saves the stage and a log row. The +30 stage is a phone call: the owner is told, nothing is sent.
- **Source JSON:** `autoflow_blueprint/workflows/fin1/FIN1_SUB_11.json` (20 nodes, 19 edges)
- **Data Tables:** `fin_invoices`, `fin_reminder_log`
- **Subworkflows Called:** `CORE_SUB_54`, `CORE_SUB_55`, `CORE_SUB_56`, `CORE_SUB_61`, `CORE_SUB_63`, `CORE_SUB_65`
- **Credentials:** None required
- **Nodes & Logic (20):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `PLAN`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Plan the note** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `PLAN`): The balance (amount minus paid) and the stage. The +30 stage is a call: the owner is told (bottom row) and nothing goes to the customer. _Params:_ Inline JS (11 lines)
  - **A call?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `PLAN`): True for the +30 stage: a person phones the customer. Nothing is sent to the customer. _Params:_ ={{ $json.is_call === true }} [true]
  - **Call note for the owner** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `PLAN`): The balance (amount minus paid) and the stage. The +30 stage is a call: the owner is told (bottom row) and nothing goes to the customer. _Params:_ Inline JS (17 lines): Month names are fixed here: some Node versions write "Sept", others "Sep".
  - **Tell the owner** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `PLAN`) [calls `CORE_SUB_61`]: Calls CORE SUB 61 Alert Team. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Save the call stage** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `PLAN`): The balance (amount minus paid) and the stage. The +30 stage is a call: the owner is told (bottom row) and nothing goes to the customer. _Params:_ Inline JS (5 lines)
  - **Save call** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `PLAN`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Call: Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `PLAN`): Ending for the call stage. _Params:_ Inline JS (2 lines)
  - **Get the pay link** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `WRITE`) [calls `CORE_SUB_65`]: Calls CORE SUB 65 Payment Link. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Write note** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WRITE`): Pay link (CORE SUB 65: the link on the row, or UPI), then the stage's template with every number from the row (CORE SUB 54). _Params:_ Inline JS (31 lines): Month names are fixed here: some Node versions write "Sept", others "Sep".
  - **Write the message** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `WRITE`) [calls `CORE_SUB_54`]: Calls CORE SUB 54 Draft Message. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Note to send** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WRITE`): Pay link (CORE SUB 65: the link on the row, or UPI), then the stage's template with every number from the row (CORE SUB 54). _Params:_ Inline JS (4 lines)
  - **Approve note** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `gate`, phase: `APPROVE AND SEND`) [calls `CORE_SUB_55`]: Calls CORE SUB 55 Approve. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Approved?** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `APPROVE AND SEND`): A person approves every note (CORE SUB 55); CORE SUB 56 sends. _Params:_ Inline JS (5 lines)
  - **Send note** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `APPROVE AND SEND`) [calls `CORE_SUB_56`]: Calls CORE SUB 56 Send Message. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Save the stage** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE`): Sent (or a dry run in test mode): the stage is saved. A person said no: the chase pauses with the owner. No answer: nothing _Params:_ Inline JS (14 lines): Sent (or a dry run in test mode): the stage is saved. A person said no: the chase pauses with the owner. No answer: nothing
  - **Save invoice** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SAVE`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Log the note** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE`): The stage on the invoice and one row in the note log. _Params:_ Inline JS (6 lines)
  - **Save log row** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SAVE`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **A call?:** `Yes (True)` → **Call note for the owner**; `No (False)` → **Get the pay link**
- **Connections (19):** Start --> Plan the note | Plan the note --> A call? | A call? --[Yes (True)]--> Call note for the owner | A call? --[No (False)]--> Get the pay link | Call note for the owner --> Tell the owner | Tell the owner --> Save the call stage | Save the call stage --> Save call | Save call --> Call: Return | Get the pay link --> Write note | Write note --> Write the message | Write the message --> Note to send | Note to send --> Approve note | Approve note --> Approved? | Approved? --> Send note | Send note --> Save the stage | Save the stage --> Save invoice | Save invoice --> Log the note | Log the note --> Save log row | Save log row --> Return

#### `FIN1_SUB_12` — FIN1 SUB 12 Read Reply (SUB)
- **Purpose:** Reads a customer's reply to an invoice note with fixed rules: a dispute stops the chase and tells the owner, 'paid' asks the owner to check, a promise with a date pauses the chase until then, anything else goes to a person.
- **Source JSON:** `autoflow_blueprint/workflows/fin1/FIN1_SUB_12.json` (17 nodes, 19 edges)
- **Data Tables:** `fin_invoices`, `core_run_log`
- **Subworkflows Called:** `CORE_SUB_61`, `CORE_SUB_62`, `CORE_SUB_63`
- **Credentials:** None required
- **Nodes & Logic (17):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `READ THE REPLY`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Read reply** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ THE REPLY`): Finds the customer's open invoices and reads the reply with fixed rules (dispute, paid, a promise with a date). Anything else goes to a person. _Params:_ Inline JS (13 lines)
  - **Find their invoices** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `READ THE REPLY`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Find the meaning** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ THE REPLY`): Fixed rules. Dispute wins (it stops the chase), then "paid" (the owner checks), then a promise with a date we can read. _Params:_ Inline JS (45 lines): Fixed rules. Dispute wins (it stops the chase), then "paid" (the owner checks), then a promise with a date we can read.
  - **What did they say?** (`n8n-nodes-base.switch (v3.2)`, role: `decision`, phase: `READ THE REPLY`): Finds the customer's open invoices and reads the reply with fixed rules (dispute, paid, a promise with a date). Anything else goes to a person. _Params:_ dispute: ={{ $json.next }} == dispute | paid: ={{ $json.next }} == paid | promise: ={{ $json.next }} == promise | person: ={{ $json.next }} == person
  - **Stop for dispute** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ACT`): Dispute: the chase stops. Paid: the owner checks. Promise: the chase waits for the date. Then the owner is told. _Params:_ Inline JS (5 lines)
  - **Owner checks payment** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ACT`): The chase stops until the owner sees the money (then marks it paid) or puts the invoice back to open. _Params:_ Inline JS (6 lines): The chase stops until the owner sees the money (then marks it paid) or puts the invoice back to open.
  - **Pause until the promise** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ACT`): Dispute: the chase stops. Paid: the owner checks. Promise: the chase waits for the date. Then the owner is told. _Params:_ Inline JS (5 lines)
  - **Hand to a person** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ACT`): Dispute: the chase stops. Paid: the owner checks. Promise: the chase waits for the date. Then the owner is told. _Params:_ Inline JS (4 lines)
  - **To the save step** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `ACT`): Lane node: carries the 'paid' path along its own row. _Params:_ JSON keys: empty
  - **To the save step 2** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `ACT`): Lane node: carries the promise path along its own row. _Params:_ JSON keys: empty
  - **To the save step 3** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `ACT`): Lane node: carries the person path along its own row. _Params:_ JSON keys: empty
  - **Save the change** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ACT`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Tell the owner** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ACT`) [calls `CORE_SUB_61`]: Calls CORE SUB 61 Alert Team. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ACT`): Dispute: the chase stops. Paid: the owner checks. Promise: the chase waits for the date. Then the owner is told. _Params:_ Inline JS (5 lines)
  - **Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ACT`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ACT`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **What did they say?:** `dispute` → **Stop for dispute**; `paid` → **Owner checks payment**; `promise` → **Pause until the promise**; `person` → **Hand to a person**
- **Connections (19):** Start --> Read reply | Read reply --> Find their invoices | Find their invoices --> Find the meaning | Find the meaning --> What did they say? | What did they say? --[dispute]--> Stop for dispute | What did they say? --[paid]--> Owner checks payment | What did they say? --[promise]--> Pause until the promise | What did they say? --[person]--> Hand to a person | Stop for dispute --> Save the change | Owner checks payment --> To the save step | Pause until the promise --> To the save step 2 | Hand to a person --> To the save step 3 | To the save step --> Save the change | To the save step 2 --> Save the change | To the save step 3 --> Save the change | Save the change --> Tell the owner | Tell the owner --> Build result | Build result --> Write run log | Write run log --> Return

### System FIN-2: Bills and receipts entered
- **Business Use Case:** Extracts supplier bills (rules first), checks GSTIN/totals/duplicates/MSME dates, gates high bills and exports CSVs.
- **MAIN Entrypoints (3):** `FIN2_MAIN_01`, `FIN2_MAIN_02`, `FIN2_MAIN_03`
- **SUB Workflows (3):** `FIN2_SUB_10`, `FIN2_SUB_11`, `FIN2_SUB_12`

#### `FIN2_MAIN_01` — FIN2 MAIN 01 Bill Upload (MAIN)
- **Purpose:** When someone uploads supplier bills, reads and checks each one (GSTIN, sums, duplicate, date), codes it and saves it as a draft with a pay date; above the limit the approver decides; a failed check goes to a person.
- **Source JSON:** `autoflow_blueprint/workflows/fin2/main/FIN2_MAIN_01.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `FIN2_SUB_10`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **Bill upload form** (`n8n-nodes-base.formTrigger (v2.2)`, role: `trigger`, phase: `TRIGGERS`): Public form. Path: fin2-bills _Params:_ form: "Add supplier bills"
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: fin2-main01-test _Params:_ path: `fin2-main01-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run FIN2 SUB 10 Receive Bills** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `FIN2_SUB_10`]: Calls FIN2 SUB 10 Receive Bills. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** Bill upload form --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run FIN2 SUB 10 Receive Bills

#### `FIN2_MAIN_02` — FIN2 MAIN 02 Bills Inbox (MAIN)
- **Purpose:** ALT path: reads bills that arrive in the bills mailbox and enters them like the upload form. Stays off until the IMAP credential is added.
- **Source JSON:** `autoflow_blueprint/workflows/fin2/main/FIN2_MAIN_02.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `FIN2_SUB_10`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **ALT: Bills mailbox (IMAP)** (`n8n-nodes-base.emailReadImap (v2)`, role: `trigger`, phase: `TRIGGERS`) [DISABLED/ALT-OFF]: Switched off until you use it. Add the credential, then enable this node. ALT. Credential: IMAP for the bills mailbox. Attachments arrive as binary. Off until the credential exists. _Params:_ JSON keys: mailbox, postProcessAction, format, options
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: fin2-main02-test _Params:_ path: `fin2-main02-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run FIN2 SUB 10 Receive Bills** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `FIN2_SUB_10`]: Calls FIN2 SUB 10 Receive Bills. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** ALT: Bills mailbox (IMAP) --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run FIN2 SUB 10 Receive Bills

#### `FIN2_MAIN_03` — FIN2 MAIN 03 Export (MAIN)
- **Purpose:** Each Monday makes one CSV of the draft and approved bills not yet exported, in the books' layout, for a person to import and post.
- **Source JSON:** `autoflow_blueprint/workflows/fin2/main/FIN2_MAIN_03.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `FIN2_SUB_12`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **Each Monday** (`n8n-nodes-base.scheduleTrigger (v1.2)`, role: `trigger`, phase: `TRIGGERS`): 11:20 on Mondays (instance time zone). _Params:_ schedule rule: `{"interval":[{"field":"cronExpression","expression":"20 11 * * 1"}]}`
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: fin2-main03-test _Params:_ path: `fin2-main03-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run FIN2 SUB 12 Export for the Books** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `FIN2_SUB_12`]: Calls FIN2 SUB 12 Export for the Books. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** Each Monday --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run FIN2 SUB 12 Export for the Books

#### `FIN2_SUB_10` — FIN2 SUB 10 Receive Bills (SUB)
- **Purpose:** Takes the bill files from the upload form or the inbox: saves them (CORE SUB 66), takes the text of each PDF, and enters each bill on its own (FIN2 SUB 11). Returns one line per bill.
- **Source JSON:** `autoflow_blueprint/workflows/fin2/FIN2_SUB_10.json` (11 nodes, 10 edges)
- **Data Tables:** `fin_bills`, `core_run_log`
- **Subworkflows Called:** `CORE_SUB_62`, `CORE_SUB_66`, `FIN2_SUB_11`
- **Credentials:** None required
- **Nodes & Logic (11):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `SAVE AND READ`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Read upload** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE AND READ`): Test mode: raw.files = [{ name, text }]. Live: the files are binary on this item. _Params:_ Inline JS (6 lines): Test mode: raw.files = [{ name, text }]. Live: the files are binary on this item.
  - **Save the files** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SAVE AND READ`) [calls `CORE_SUB_66`]: Calls CORE SUB 66 File Intake. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **One item per file** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE AND READ`): Files written to disk are read back to get their text; test files carry their text in the request. _Params:_ Inline JS (5 lines): Files written to disk are read back to get their text; test files carry their text in the request.
  - **Read file back** (`n8n-nodes-base.readWriteFile (v1.1)`, role: `io`, phase: `SAVE AND READ`): Reads each saved file back so its text can be taken. A test file (test://) gives an error item, which is fine. _Params:_ JSON keys: operation, fileSelector, options
  - **Take the text** (`n8n-nodes-base.extractFromFile (v1)`, role: `logic`, phase: `SAVE AND READ`): PDF text. A photo or a scan gives no text: that bill goes to a person. _Params:_ JSON keys: operation, binaryPropertyName, options
  - **One bill each** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ENTER AND FINISH`): Every node on the way keeps one item per file in the same order, so item i is file i. A test file keeps its own text. _Params:_ Inline JS (9 lines): Every node on the way keeps one item per file in the same order, so item i is file i. A test file keeps its own text.
  - **Enter each bill** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ENTER AND FINISH`) [calls `FIN2_SUB_11`]: Calls FIN2 SUB 11 Enter One Bill. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ENTER AND FINISH`): One bill at a time through FIN2 SUB 11; one result line per bill and a run-log row. _Params:_ Inline JS (9 lines)
  - **Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ENTER AND FINISH`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ENTER AND FINISH`): Ending. ctx.result.bills. _Params:_ Inline JS (2 lines)
- **Connections (10):** Start --> Read upload | Read upload --> Save the files | Save the files --> One item per file | One item per file --> Read file back | Read file back --> Take the text | Take the text --> One bill each | One bill each --> Enter each bill | Enter each bill --> Build result | Build result --> Write run log | Write run log --> Return

#### `FIN2_SUB_11` — FIN2 SUB 11 Enter One Bill (SUB)
- **Purpose:** Reads one bill (rules first, the model only for a missing bill number, date or total), checks it (GSTIN, sums, duplicate, date), codes it to the supplier's usual account, sets the pay date (MSME limit), asks the approver above the limit and saves it as a draft. Anything that fails a check goes to a person.
- **Source JSON:** `autoflow_blueprint/workflows/fin2/FIN2_SUB_11.json` (19 nodes, 20 edges)
- **Data Tables:** `fin_bills`, `fin_suppliers`
- **Subworkflows Called:** `CORE_SUB_55`, `CORE_SUB_59`, `CORE_SUB_61`, `CORE_SUB_63`
- **Credentials:** None required
- **Nodes & Logic (19):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `READ`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Read with rules** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ`): Labels, dates, amounts and the GSTIN by rules. The model (CORE SUB 59) only for a missing bill number, date or total. _Params:_ Inline JS (94 lines): Indian bills write the day first: 05/03/2027 is 5 March.
  - **All found by rules?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `READ`): Labels, dates, amounts and the GSTIN by rules. The model (CORE SUB 59) only for a missing bill number, date or total. _Params:_ ={{ !$json.need_model }} [true]
  - **Skip the model** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `READ`): Lane node: the rules found the bill number, the date and the total. _Params:_ JSON keys: empty
  - **Read with the model** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `READ`) [calls `CORE_SUB_59`]: Calls CORE SUB 59 Read Document. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Merge and find supplier** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ`): Labels, dates, amounts and the GSTIN by rules. The model (CORE SUB 59) only for a missing bill number, date or total. _Params:_ Inline JS (94 lines): Indian bills write the day first: 05/03/2027 is 5 March.
  - **List suppliers** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `CHECK`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Which supplier?** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHECK`): Supplier by GSTIN or name; duplicate (same supplier and bill number); GSTIN check digit; tax sums; date; usual account; pay date (MSME 45 or 15 days). _Params:_ Inline JS (92 lines): Indian bills write the day first: 05/03/2027 is 5 March.
  - **Earlier bills** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `CHECK`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Check the bill** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHECK`): Supplier by GSTIN or name; duplicate (same supplier and bill number); GSTIN check digit; tax sums; date; usual account; pay date (MSME 45 or 15 days). _Params:_ Inline JS (137 lines): Indian bills write the day first: 05/03/2027 is 5 March.
  - **Needs the approver?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `APPROVE AND SAVE`): Above the limit and clean: the approver decides (CORE SUB 55). The bill is saved; a failed check alerts a person. _Params:_ ={{ $json.check.status === 'awaiting_approval' }} [true]
  - **No approval needed** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `APPROVE AND SAVE`): Lane node: under the limit, or it already goes to a person for a failed check. _Params:_ JSON keys: empty
  - **Approve** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `gate`, phase: `APPROVE AND SAVE`) [calls `CORE_SUB_55`]: Calls CORE SUB 55 Approve. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Read the decision** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `APPROVE AND SAVE`): Approved only by the approver's answer. No answer keeps it waiting; a rejection is kept as rejected. _Params:_ Inline JS (7 lines): Approved only by the approver's answer. No answer keeps it waiting; a rejection is kept as rejected.
  - **Save the bill** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `APPROVE AND SAVE`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Tell a person?** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `APPROVE AND SAVE`): Above the limit and clean: the approver decides (CORE SUB 55). The bill is saved; a failed check alerts a person. _Params:_ Inline JS (7 lines)
  - **Alert** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `APPROVE AND SAVE`) [calls `CORE_SUB_61`]: Calls CORE SUB 61 Alert Team. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `FINISH`): One result line for this bill. _Params:_ Inline JS (7 lines)
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `FINISH`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **All found by rules?:** `Yes (True)` → **Skip the model**; `No (False)` → **Read with the model**
  - **Needs the approver?:** `Yes (True)` → **Approve**; `No (False)` → **No approval needed**
- **Connections (20):** Start --> Read with rules | Read with rules --> All found by rules? | All found by rules? --[Yes (True)]--> Skip the model | All found by rules? --[No (False)]--> Read with the model | Skip the model --> Merge and find supplier | Read with the model --> Merge and find supplier | Merge and find supplier --> List suppliers | List suppliers --> Which supplier? | Which supplier? --> Earlier bills | Earlier bills --> Check the bill | Check the bill --> Needs the approver? | Needs the approver? --[Yes (True)]--> Approve | Needs the approver? --[No (False)]--> No approval needed | Approve --> Read the decision | No approval needed --> Read the decision | Read the decision --> Save the bill | Save the bill --> Tell a person? | Tell a person? --> Alert | Alert --> Build result | Build result --> Return

#### `FIN2_SUB_12` — FIN2 SUB 12 Export for the Books (SUB)
- **Purpose:** Makes one CSV, in the column layout of the client's books, of every draft or approved bill not yet exported, writes it to the files folder (not in test mode) and marks those bills exported. A person imports and posts it.
- **Source JSON:** `autoflow_blueprint/workflows/fin2/FIN2_SUB_12.json` (13 nodes, 13 edges)
- **Data Tables:** `fin_bills`, `core_run_log`
- **Subworkflows Called:** `CORE_SUB_61`, `CORE_SUB_62`, `CORE_SUB_63`
- **Credentials:** None required
- **Nodes & Logic (13):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `MAKE THE CSV`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Ask for bills** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `MAKE THE CSV`): Draft and approved bills not exported yet, in the books' column layout. _Params:_ Inline JS (2 lines)
  - **List bills** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `MAKE THE CSV`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Make the CSV** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `MAKE THE CSV`): Only draft and approved bills that were not exported before. A cell with a comma or a quote is quoted. _Params:_ Inline JS (14 lines): Only draft and approved bills that were not exported before. A cell with a comma or a quote is quoted.
  - **Write the file?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `WRITE AND MARK`): Writes the file (not in a test), marks the bills exported, tells the owner. _Params:_ ={{ $json.write_file }} [true]
  - **Write CSV** (`n8n-nodes-base.readWriteFile (v1.1)`, role: `io`, phase: `WRITE AND MARK`): Writes the CSV on the n8n machine (inside N8N_RESTRICT_FILE_ACCESS_TO). _Params:_ JSON keys: operation, fileName, dataPropertyName, options
  - **Test or dry run** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `WRITE AND MARK`): Lane node: in test mode or dry run the CSV is only returned, not written. _Params:_ JSON keys: empty
  - **Mark exported** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WRITE AND MARK`): Writes the file (not in a test), marks the bills exported, tells the owner. _Params:_ Inline JS (5 lines)
  - **Save marks** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `WRITE AND MARK`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WRITE AND MARK`): Writes the file (not in a test), marks the bills exported, tells the owner. _Params:_ Inline JS (6 lines)
  - **Tell the owner** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `WRITE AND MARK`) [calls `CORE_SUB_61`]: Calls CORE SUB 61 Alert Team. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `WRITE AND MARK`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WRITE AND MARK`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **Write the file?:** `Yes (True)` → **Write CSV**; `No (False)` → **Test or dry run**
- **Connections (13):** Start --> Ask for bills | Ask for bills --> List bills | List bills --> Make the CSV | Make the CSV --> Write the file? | Write the file? --[Yes (True)]--> Write CSV | Write the file? --[No (False)]--> Test or dry run | Write CSV --> Mark exported | Test or dry run --> Mark exported | Mark exported --> Save marks | Save marks --> Build result | Build result --> Tell the owner | Tell the owner --> Write run log | Write run log --> Return

### System FIN-3: Missing documents chased
- **Business Use Case:** Sends per-client document checklists, verifies uploaded PDFs, chases only missing items and escalates near deadlines.
- **MAIN Entrypoints (3):** `FIN3_MAIN_01`, `FIN3_MAIN_02`, `FIN3_MAIN_03`
- **SUB Workflows (5):** `FIN3_SUB_10`, `FIN3_SUB_11`, `FIN3_SUB_12`, `FIN3_SUB_13`, `FIN3_SUB_14`

#### `FIN3_MAIN_01` — FIN3 MAIN 01 New Period (MAIN)
- **Purpose:** On the 1st of each month (or from the owner form) sends each client the checklist of documents for the period, made for their client type, with one upload link.
- **Source JSON:** `autoflow_blueprint/workflows/fin3/main/FIN3_MAIN_01.json` (8 nodes, 7 edges)
- **Data Tables:** None
- **Subworkflows Called:** `FIN3_SUB_10`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (8):**
  - **First of each month** (`n8n-nodes-base.scheduleTrigger (v1.2)`, role: `trigger`, phase: `TRIGGERS`): 10:55 on the 1st (instance time zone): asks every monthly client for last month's documents. _Params:_ schedule rule: `{"interval":[{"field":"cronExpression","expression":"55 10 1 * *"}]}`
  - **Owner form: one client** (`n8n-nodes-base.formTrigger (v2.2)`, role: `trigger`, phase: `TRIGGERS`): Public form. Path: fin3-new _Params:_ form: "Ask a client for documents"
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: fin3-main01-test _Params:_ path: `fin3-main01-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run FIN3 SUB 10 Make Requests** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `FIN3_SUB_10`]: Calls FIN3 SUB 10 Make Requests. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (7):** First of each month --> Config | Owner form: one client --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run FIN3 SUB 10 Make Requests

#### `FIN3_MAIN_02` — FIN3 MAIN 02 Upload (MAIN)
- **Purpose:** Runs when a client uploads documents: checks each file (which document, right period, readable, not locked), updates the checklist and sends a receipt.
- **Source JSON:** `autoflow_blueprint/workflows/fin3/main/FIN3_MAIN_02.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `FIN3_SUB_12`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **Client upload form** (`n8n-nodes-base.formTrigger (v2.2)`, role: `trigger`, phase: `TRIGGERS`): Public form. Path: fin3-upload _Params:_ form: "Upload your documents"
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: fin3-main02-test _Params:_ path: `fin3-main02-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run FIN3 SUB 12 Receive Upload** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `FIN3_SUB_12`]: Calls FIN3 SUB 12 Receive Upload. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** Client upload form --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run FIN3 SUB 12 Receive Upload

#### `FIN3_MAIN_03` — FIN3 MAIN 03 Chase Run (MAIN)
- **Purpose:** Each working morning reminds clients about the documents still missing (only those) and tells the accountant when a deadline is close.
- **Source JSON:** `autoflow_blueprint/workflows/fin3/main/FIN3_MAIN_03.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `FIN3_SUB_13`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **Each working morning** (`n8n-nodes-base.scheduleTrigger (v1.2)`, role: `trigger`, phase: `TRIGGERS`): 11:05 Monday to Saturday (instance time zone). _Params:_ schedule rule: `{"interval":[{"field":"cronExpression","expression":"5 11 * * 1-6"}]}`
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: fin3-main03-test _Params:_ path: `fin3-main03-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run FIN3 SUB 13 Chase Missing** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `FIN3_SUB_13`]: Calls FIN3 SUB 13 Chase Missing. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** Each working morning --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run FIN3 SUB 13 Chase Missing

#### `FIN3_SUB_10` — FIN3 SUB 10 Make Requests (SUB)
- **Purpose:** Finds the clients who need a document checklist for the period (all active clients of that period type, or one client from the owner form), skips those who already have one, and runs FIN3 SUB 11 for each.
- **Source JSON:** `autoflow_blueprint/workflows/fin3/FIN3_SUB_10.json` (13 nodes, 13 edges)
- **Data Tables:** `fin_clients`, `fin_doc_requests`, `core_run_log`
- **Subworkflows Called:** `CORE_SUB_62`, `CORE_SUB_63`, `FIN3_SUB_11`
- **Credentials:** None required
- **Nodes & Logic (13):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `WHO NEEDS A CHECKLIST`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Which period?** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WHO NEEDS A CHECKLIST`): Last month (or the period on the owner form). Active clients of that period type without a request yet. _Params:_ Inline JS (16 lines): The schedule on the 1st asks for last month's documents. The owner form names the client and the period.
  - **List clients** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `WHO NEEDS A CHECKLIST`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Ask for requests** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WHO NEEDS A CHECKLIST`): Last month (or the period on the owner form). Active clients of that period type without a request yet. _Params:_ Inline JS (2 lines)
  - **List requests** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `WHO NEEDS A CHECKLIST`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Who needs one?** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WHO NEEDS A CHECKLIST`): Last month (or the period on the owner form). Active clients of that period type without a request yet. _Params:_ Inline JS (9 lines)
  - **Anyone?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `WHO NEEDS A CHECKLIST`): Last month (or the period on the owner form). Active clients of that period type without a request yet. _Params:_ ={{ ($json.todo || []).length > 0 }} [true]
  - **One item per client** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `REQUEST`): FIN3 SUB 11 once per client. _Params:_ Inline JS (3 lines)
  - **Request one client** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `REQUEST`) [calls `FIN3_SUB_11`]: Calls FIN3 SUB 11 Send One Request. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Nobody new** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `REQUEST`): Lane node: every client already has a request for this period. _Params:_ JSON keys: empty
  - **Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `FINISH`): Result and a run-log row. _Params:_ Inline JS (5 lines)
  - **Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `FINISH`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `FINISH`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **Anyone?:** `Yes (True)` → **One item per client**; `No (False)` → **Nobody new**
- **Connections (13):** Start --> Which period? | Which period? --> List clients | List clients --> Ask for requests | Ask for requests --> List requests | List requests --> Who needs one? | Who needs one? --> Anyone? | Anyone? --[Yes (True)]--> One item per client | Anyone? --[No (False)]--> Nobody new | One item per client --> Request one client | Request one client --> Build result | Nobody new --> Build result | Build result --> Write run log | Write run log --> Return

#### `FIN3_SUB_11` — FIN3 SUB 11 Send One Request (SUB)
- **Purpose:** Makes one client's document request for a period: saves the request and one row per checklist item, makes the upload link (CORE SUB 66) and sends the checklist with an example of each document after approval.
- **Source JSON:** `autoflow_blueprint/workflows/fin3/FIN3_SUB_11.json` (18 nodes, 18 edges)
- **Data Tables:** `fin_doc_requests`, `fin_doc_items`
- **Subworkflows Called:** `CORE_SUB_54`, `CORE_SUB_55`, `CORE_SUB_56`, `CORE_SUB_63`, `CORE_SUB_66`
- **Credentials:** None required
- **Nodes & Logic (18):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `MAKE THE REQUEST`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Make upload token** (`n8n-nodes-base.crypto (v2)`, role: `logic`, phase: `MAKE THE REQUEST`): Makes a random token for a one-time link. _Params:_ JSON keys: action, dataPropertyName, encodingType, stringLength
  - **Plan the request** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `MAKE THE REQUEST`): The client type's checklist, the deadline for the period, the upload link (CORE SUB 66); the request and one row per item are saved. _Params:_ Inline JS (34 lines): period: 'YYYY-MM' (monthly) or 'FY YYYY-YY' (yearly, April to March). Returns { from, to, label } as YYYY-MM-DD.
  - **Make upload link** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `MAKE THE REQUEST`) [calls `CORE_SUB_66`]: Calls CORE SUB 66 File Intake. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Rows to save** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `MAKE THE REQUEST`): The request row first, then one row per checklist item. _Params:_ Inline JS (5 lines): The request row first, then one row per checklist item.
  - **Save rows** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `MAKE THE REQUEST`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Write request** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WRITE AND SEND`): The checklist with an example of each document (CORE SUB 54); a person approves unless the owner switched it off (CORE SUB 55); CORE SUB 56 sends. _Params:_ Inline JS (20 lines): Month names are fixed here: some Node versions write "Sept", others "Sep".
  - **Write the message** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `WRITE AND SEND`) [calls `CORE_SUB_54`]: Calls CORE SUB 54 Draft Message. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Message to send** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WRITE AND SEND`): The checklist with an example of each document (CORE SUB 54); a person approves unless the owner switched it off (CORE SUB 55); CORE SUB 56 sends. _Params:_ Inline JS (5 lines)
  - **Ask a person?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `WRITE AND SEND`): The checklist with an example of each document (CORE SUB 54); a person approves unless the owner switched it off (CORE SUB 55); CORE SUB 56 sends. _Params:_ ={{ $json.ask_person === true }} [true]
  - **Approve** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `gate`, phase: `WRITE AND SEND`) [calls `CORE_SUB_55`]: Calls CORE SUB 55 Approve. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Sends by itself** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `WRITE AND SEND`): Lane node: the owner switched these messages to send without approval. _Params:_ JSON keys: empty
  - **Approved?** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WRITE AND SEND`): The checklist with an example of each document (CORE SUB 54); a person approves unless the owner switched it off (CORE SUB 55); CORE SUB 56 sends. _Params:_ Inline JS (5 lines)
  - **Skip approval** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `WRITE AND SEND`): Lane node: carries the no-approval path along the empty row to the send step. _Params:_ JSON keys: empty
  - **Send** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `WRITE AND SEND`) [calls `CORE_SUB_56`]: Calls CORE SUB 56 Send Message. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Save sent time** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE`): When it went out. Returns ctx.result. _Params:_ Inline JS (7 lines)
  - **Save request** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SAVE`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **Ask a person?:** `Yes (True)` → **Approve**; `No (False)` → **Sends by itself**
- **Connections (18):** Write request --> Write the message | Write the message --> Message to send | Message to send --> Ask a person? | Ask a person? --[Yes (True)]--> Approve | Ask a person? --[No (False)]--> Sends by itself | Approve --> Approved? | Approved? --> Send | Sends by itself --> Skip approval | Skip approval --> Send | Start --> Make upload token | Make upload token --> Plan the request | Plan the request --> Make upload link | Make upload link --> Rows to save | Rows to save --> Save rows | Save rows --> Write request | Send --> Save sent time | Save sent time --> Save request | Save request --> Return

#### `FIN3_SUB_12` — FIN3 SUB 12 Receive Upload (SUB)
- **Purpose:** Takes the files a client uploaded: saves them (CORE SUB 66), reads and checks each one (which item, right period, readable, not locked), updates the checklist (CORE SUB 60), sends a receipt and tells a person about any file the check is unsure about.
- **Source JSON:** `autoflow_blueprint/workflows/fin3/FIN3_SUB_12.json` (30 nodes, 30 edges)
- **Data Tables:** `fin_doc_requests`, `fin_doc_items`, `core_run_log`
- **Subworkflows Called:** `CORE_SUB_54`, `CORE_SUB_55`, `CORE_SUB_56`, `CORE_SUB_61`, `CORE_SUB_62`, `CORE_SUB_63`, `CORE_SUB_66`
- **Credentials:** None required
- **Nodes & Logic (30):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `FIND THE REQUEST`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Read upload** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `FIND THE REQUEST`): The token in the link finds the request. An unknown or closed link ends in the bottom row. _Params:_ Inline JS (5 lines)
  - **Find the request** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `FIND THE REQUEST`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Request open?** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `FIND THE REQUEST`): The binary files stay on the first item (CORE SUB 63 does not carry them), so they are taken from 'Read upload'. _Params:_ Inline JS (11 lines): The binary files stay on the first item (CORE SUB 63 does not carry them), so they are taken from 'Read upload'.
  - **Link valid?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `FIND THE REQUEST`): The token in the link finds the request. An unknown or closed link ends in the bottom row. _Params:_ ={{ !$json.stop }} [true]
  - **Stop: Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `FIND THE REQUEST`): The token in the link finds the request. An unknown or closed link ends in the bottom row. _Params:_ Inline JS (8 lines)
  - **Stop: Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `FIND THE REQUEST`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Stop: Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `FIND THE REQUEST`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
  - **Save the files** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SAVE AND READ`) [calls `CORE_SUB_66`]: Calls CORE SUB 66 File Intake. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **One item per file** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE AND READ`): Files written to disk are read back to get their text; test files carry their text in the request. _Params:_ Inline JS (6 lines): Files written to disk are read back to get their text; test files carry their text in the request.
  - **Read file back** (`n8n-nodes-base.readWriteFile (v1.1)`, role: `io`, phase: `SAVE AND READ`): Reads each saved file back so its text can be checked. A test file (test://) gives an error item, which is fine. _Params:_ JSON keys: operation, fileSelector, options
  - **Take the text** (`n8n-nodes-base.extractFromFile (v1)`, role: `logic`, phase: `SAVE AND READ`): PDF text. A locked PDF, a photo or a scan gives an error item, which the check marks. _Params:_ JSON keys: operation, binaryPropertyName, options
  - **Check each file** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHECK`): Each file: which item (name, then text), readable, not locked, dates inside the period. Unsure goes to a person. The checklist rows are updated. _Params:_ Inline JS (54 lines): period: 'YYYY-MM' (monthly) or 'FY YYYY-YY' (yearly, April to March). Returns { from, to, label } as YYYY-MM-DD.
  - **Ask for item rows** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHECK`): Each file: which item (name, then text), readable, not locked, dates inside the period. Unsure goes to a person. The checklist rows are updated. _Params:_ Inline JS (2 lines)
  - **List item rows** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `CHECK`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Update the checklist** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHECK`): Received beats review beats flagged beats missing. An item already received stays received. _Params:_ Inline JS (19 lines): Received beats review beats flagged beats missing. An item already received stays received.
  - **Save the checklist** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `CHECK`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Write receipt** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `RECEIPT`): What arrived, what has a problem and what is still needed; approved unless switched off; a person is told about files to check. _Params:_ Inline JS (22 lines): period: 'YYYY-MM' (monthly) or 'FY YYYY-YY' (yearly, April to March). Returns { from, to, label } as YYYY-MM-DD.
  - **Write the message** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `RECEIPT`) [calls `CORE_SUB_54`]: Calls CORE SUB 54 Draft Message. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Message to send** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `RECEIPT`): What arrived, what has a problem and what is still needed; approved unless switched off; a person is told about files to check. _Params:_ Inline JS (5 lines)
  - **Ask a person?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `RECEIPT`): What arrived, what has a problem and what is still needed; approved unless switched off; a person is told about files to check. _Params:_ ={{ $json.ask_person === true }} [true]
  - **Approve** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `gate`, phase: `RECEIPT`) [calls `CORE_SUB_55`]: Calls CORE SUB 55 Approve. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Sends by itself** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `RECEIPT`): Lane node: the owner switched these messages to send without approval. _Params:_ JSON keys: empty
  - **Approved?** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `RECEIPT`): What arrived, what has a problem and what is still needed; approved unless switched off; a person is told about files to check. _Params:_ Inline JS (5 lines)
  - **Skip approval** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `RECEIPT`): Lane node: carries the no-approval path along the empty row to the send step. _Params:_ JSON keys: empty
  - **Send** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `RECEIPT`) [calls `CORE_SUB_56`]: Calls CORE SUB 56 Send Message. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Tell a person** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `RECEIPT`) [calls `CORE_SUB_61`]: Calls CORE SUB 61 Alert Team. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `FINISH`): Result and a run-log row. _Params:_ Inline JS (8 lines)
  - **Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `FINISH`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `FINISH`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **Link valid?:** `Yes (True)` → **Save the files**; `No (False)` → **Stop: Build result**
  - **Ask a person?:** `Yes (True)` → **Approve**; `No (False)` → **Sends by itself**
- **Connections (30):** Write receipt --> Write the message | Write the message --> Message to send | Message to send --> Ask a person? | Ask a person? --[Yes (True)]--> Approve | Ask a person? --[No (False)]--> Sends by itself | Approve --> Approved? | Approved? --> Send | Sends by itself --> Skip approval | Skip approval --> Send | Start --> Read upload | Read upload --> Find the request | Find the request --> Request open? | Request open? --> Link valid? | Link valid? --[Yes (True)]--> Save the files | Link valid? --[No (False)]--> Stop: Build result | Stop: Build result --> Stop: Write run log | Stop: Write run log --> Stop: Return | Save the files --> One item per file | One item per file --> Read file back | Read file back --> Take the text | Take the text --> Check each file | Check each file --> Ask for item rows | Ask for item rows --> List item rows | List item rows --> Update the checklist | Update the checklist --> Save the checklist | Save the checklist --> Write receipt | Send --> Tell a person | Tell a person --> Build result | Build result --> Write run log | Write run log --> Return

#### `FIN3_SUB_13` — FIN3 SUB 13 Chase Missing (SUB)
- **Purpose:** Each working morning: open requests with documents still missing get a reminder when one is due (CORE SUB 57, days from the request); near the deadline the accountant is told once.
- **Source JSON:** `autoflow_blueprint/workflows/fin3/FIN3_SUB_13.json` (23 nodes, 23 edges)
- **Data Tables:** `fin_doc_requests`, `fin_doc_items`, `core_run_log`
- **Subworkflows Called:** `CORE_SUB_57`, `CORE_SUB_61`, `CORE_SUB_62`, `CORE_SUB_63`, `FIN3_SUB_14`
- **Credentials:** None required
- **Nodes & Logic (23):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `CHECK THE DAY`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Check the day** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHECK THE DAY`): Only on a working day, in business hours. Otherwise the bottom row ends the run. _Params:_ Inline JS (13 lines)
  - **Working time?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `CHECK THE DAY`): Only on a working day, in business hours. Otherwise the bottom row ends the run. _Params:_ ={{ !$json.not_now }} [true]
  - **Not now: Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHECK THE DAY`): Only on a working day, in business hours. Otherwise the bottom row ends the run. _Params:_ Inline JS (4 lines)
  - **Not now: Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `CHECK THE DAY`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Not now: Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHECK THE DAY`): Ending outside working time. _Params:_ Inline JS (2 lines)
  - **List open requests** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `WHO IS DUE`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Ask for items** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WHO IS DUE`): Open requests that were sent and still miss something. CORE SUB 57: a reminder on the set days after the request. Near the deadline: the accountant. _Params:_ Inline JS (2 lines)
  - **List items** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `WHO IS DUE`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Prepare** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WHO IS DUE`): Open requests that were sent and still miss something. CORE SUB 57: a reminder on the set days after the request. Near the deadline: the accountant. _Params:_ Inline JS (26 lines): Requests that were sent and still miss something. Missing = 'missing' or 'flagged' (a file that did not count).
  - **Who is due?** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `WHO IS DUE`) [calls `CORE_SUB_57`]: Calls CORE SUB 57 Due Check. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Plan the run** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WHO IS DUE`): Open requests that were sent and still miss something. CORE SUB 57: a reminder on the set days after the request. Near the deadline: the accountant. _Params:_ Inline JS (7 lines)
  - **Anyone due?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `WHO IS DUE`): Open requests that were sent and still miss something. CORE SUB 57: a reminder on the set days after the request. Near the deadline: the accountant. _Params:_ ={{ ($json.due_requests || []).length > 0 }} [true]
  - **One item per request** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `REMIND`): FIN3 SUB 14 once per due request. _Params:_ Inline JS (3 lines)
  - **Remind one client** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `REMIND`) [calls `FIN3_SUB_14`]: Calls FIN3 SUB 14 Send One Reminder. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Nobody due** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `REMIND`): Lane node: no reminder due today. _Params:_ JSON keys: empty
  - **Escalations** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ESCALATE AND FINISH`): Near the deadline the accountant gets one message listing every client still missing documents; each request is marked. _Params:_ Inline JS (10 lines): Near the deadline the accountant gets one message listing every client still missing documents; each request is marked.
  - **Save escalations** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ESCALATE AND FINISH`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **One alert** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ESCALATE AND FINISH`): Back to one item after the per-row saves. _Params:_ Inline JS (2 lines)
  - **Tell the accountant** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ESCALATE AND FINISH`) [calls `CORE_SUB_61`]: Calls CORE SUB 61 Alert Team. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ESCALATE AND FINISH`): One message to the accountant for requests near the deadline (once each), then the result. _Params:_ Inline JS (5 lines)
  - **Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ESCALATE AND FINISH`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ESCALATE AND FINISH`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **Working time?:** `Yes (True)` → **List open requests**; `No (False)` → **Not now: Build result**
  - **Anyone due?:** `Yes (True)` → **One item per request**; `No (False)` → **Nobody due**
- **Connections (23):** Start --> Check the day | Check the day --> Working time? | Working time? --[Yes (True)]--> List open requests | Working time? --[No (False)]--> Not now: Build result | Not now: Build result --> Not now: Write run log | Not now: Write run log --> Not now: Return | List open requests --> Ask for items | Ask for items --> List items | List items --> Prepare | Prepare --> Who is due? | Who is due? --> Plan the run | Plan the run --> Anyone due? | Anyone due? --[Yes (True)]--> One item per request | Anyone due? --[No (False)]--> Nobody due | One item per request --> Remind one client | Remind one client --> Escalations | Nobody due --> Escalations | Escalations --> Save escalations | Save escalations --> One alert | One alert --> Tell the accountant | Tell the accountant --> Build result | Build result --> Write run log | Write run log --> Return

#### `FIN3_SUB_14` — FIN3 SUB 14 Send One Reminder (SUB)
- **Purpose:** Reminds one client about the documents still missing for a period, listing only those, with the same upload link.
- **Source JSON:** `autoflow_blueprint/workflows/fin3/FIN3_SUB_14.json` (13 nodes, 13 edges)
- **Data Tables:** `fin_doc_requests`
- **Subworkflows Called:** `CORE_SUB_54`, `CORE_SUB_55`, `CORE_SUB_56`, `CORE_SUB_63`
- **Credentials:** None required
- **Nodes & Logic (13):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `WRITE AND SEND`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Write reminder** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WRITE AND SEND`): Only the missing items (and why a file did not count); approved unless switched off; sent. _Params:_ Inline JS (27 lines): period: 'YYYY-MM' (monthly) or 'FY YYYY-YY' (yearly, April to March). Returns { from, to, label } as YYYY-MM-DD.
  - **Write the message** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `WRITE AND SEND`) [calls `CORE_SUB_54`]: Calls CORE SUB 54 Draft Message. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Message to send** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WRITE AND SEND`): Only the missing items (and why a file did not count); approved unless switched off; sent. _Params:_ Inline JS (5 lines)
  - **Ask a person?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `WRITE AND SEND`): Only the missing items (and why a file did not count); approved unless switched off; sent. _Params:_ ={{ $json.ask_person === true }} [true]
  - **Approve** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `gate`, phase: `WRITE AND SEND`) [calls `CORE_SUB_55`]: Calls CORE SUB 55 Approve. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Sends by itself** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `WRITE AND SEND`): Lane node: the owner switched these messages to send without approval. _Params:_ JSON keys: empty
  - **Approved?** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WRITE AND SEND`): Only the missing items (and why a file did not count); approved unless switched off; sent. _Params:_ Inline JS (5 lines)
  - **Skip approval** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `WRITE AND SEND`): Lane node: carries the no-approval path along the empty row to the send step. _Params:_ JSON keys: empty
  - **Send** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `WRITE AND SEND`) [calls `CORE_SUB_56`]: Calls CORE SUB 56 Send Message. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Save reminder** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE`): Reminder count and time. _Params:_ Inline JS (8 lines)
  - **Save it** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SAVE`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **Ask a person?:** `Yes (True)` → **Approve**; `No (False)` → **Sends by itself**
- **Connections (13):** Write reminder --> Write the message | Write the message --> Message to send | Message to send --> Ask a person? | Ask a person? --[Yes (True)]--> Approve | Ask a person? --[No (False)]--> Sends by itself | Approve --> Approved? | Approved? --> Send | Sends by itself --> Skip approval | Skip approval --> Send | Send --> Save reminder | Save reminder --> Save it | Save it --> Return | Start --> Write reminder

### System FIN-4: Payments matched
- **Business Use Case:** Matches bank credits and gateway captures to open invoices (with TDS/fees) without forcing ambiguous guesses.
- **MAIN Entrypoints (3):** `FIN4_MAIN_01`, `FIN4_MAIN_02`, `FIN4_MAIN_03`
- **SUB Workflows (2):** `FIN4_SUB_10`, `FIN4_SUB_11`

#### `FIN4_MAIN_01` — FIN4 MAIN 01 Statement Upload (MAIN)
- **Purpose:** When a bank statement is uploaded, matches the money in to open invoices (sure, maybe or not matched, each with a reason), marks sure matches paid, and sends a person one list of the rest. No money moves.
- **Source JSON:** `autoflow_blueprint/workflows/fin4/main/FIN4_MAIN_01.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `FIN4_SUB_10`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **Statement upload form** (`n8n-nodes-base.formTrigger (v2.2)`, role: `trigger`, phase: `TRIGGERS`): Public form. Path: fin4-statement _Params:_ form: "Upload a bank statement"
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: fin4-main01-test _Params:_ path: `fin4-main01-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run FIN4 SUB 10 Match Statement** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `FIN4_SUB_10`]: Calls FIN4 SUB 10 Match Statement. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** Statement upload form --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run FIN4 SUB 10 Match Statement

#### `FIN4_MAIN_02` — FIN4 MAIN 02 Person Decides (MAIN)
- **Purpose:** A person confirms a bank line against invoices or marks it as not a customer payment.
- **Source JSON:** `autoflow_blueprint/workflows/fin4/main/FIN4_MAIN_02.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `FIN4_SUB_11`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **Person decides form** (`n8n-nodes-base.formTrigger (v2.2)`, role: `trigger`, phase: `TRIGGERS`): Public form. Path: fin4-decide _Params:_ form: "Settle a bank line"
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: fin4-main02-test _Params:_ path: `fin4-main02-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run FIN4 SUB 11 Person Decides** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `FIN4_SUB_11`]: Calls FIN4 SUB 11 Person Decides. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** Person decides form --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run FIN4 SUB 11 Person Decides

#### `FIN4_MAIN_03` — FIN4 MAIN 03 Gateway Payment (MAIN)
- **Purpose:** ALT: a payment gateway event (Razorpay payment.captured) is matched like a statement line.
- **Source JSON:** `autoflow_blueprint/workflows/fin4/main/FIN4_MAIN_03.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `FIN4_SUB_10`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **ALT: Gateway payment** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: fin4-gateway _Params:_ path: `fin4-gateway`, method: `POST`
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: fin4-main03-test _Params:_ path: `fin4-main03-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run FIN4 SUB 10 Match Statement** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `FIN4_SUB_10`]: Calls FIN4 SUB 10 Match Statement. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** ALT: Gateway payment --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run FIN4 SUB 10 Match Statement

#### `FIN4_SUB_10` — FIN4 SUB 10 Match Statement (SUB)
- **Purpose:** Reads a bank statement or gateway lines, keeps the money in, drops lines already imported, matches the rest to open invoices (CORE SUB 70), marks sure matches paid or part paid on the invoice (with TDS and fee), saves every line with its status and reason, and sends a person one list of the maybes and leftovers.
- **Source JSON:** `autoflow_blueprint/workflows/fin4/FIN4_SUB_10.json` (19 nodes, 20 edges)
- **Data Tables:** `fin_payments`, `fin_invoices`, `core_run_log`
- **Subworkflows Called:** `CORE_SUB_61`, `CORE_SUB_62`, `CORE_SUB_63`, `CORE_SUB_70`
- **Credentials:** None required
- **Nodes & Logic (19):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `READ`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Is there a file?** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ`): The upload form gives the file as binary; the test webhook and the gateway event give lines in raw. _Params:_ Inline JS (5 lines): The upload form gives the file as binary; the test webhook and the gateway event give lines in raw.
  - **Which file?** (`n8n-nodes-base.switch (v3.2)`, role: `decision`, phase: `READ`): CSV or Excel from the form (columns found by name), or lines from the test or a gateway event. Money in only. _Params:_ csv: ={{ $json.file_kind }} == csv | xlsx: ={{ $json.file_kind }} == xlsx | none: ={{ $json.file_kind }} == none
  - **Read CSV** (`n8n-nodes-base.extractFromFile (v1)`, role: `logic`, phase: `READ`): One item per statement row, with the bank's own column names. _Params:_ JSON keys: operation, binaryPropertyName, options
  - **Read Excel** (`n8n-nodes-base.extractFromFile (v1)`, role: `logic`, phase: `READ`): One item per statement row, with the bank's own column names. _Params:_ JSON keys: operation, binaryPropertyName, options
  - **Lines in the request** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `READ`): Lane node: test lines, or one gateway event. _Params:_ JSON keys: empty
  - **Clean the lines** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ`): Bank statements differ by bank: the columns are found by their names. Only money in (credits) is kept. _Params:_ Inline JS (37 lines): Bank statements differ by bank: the columns are found by their names. Only money in (credits) is kept.
  - **Imported before** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `MATCH`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Ask for invoices** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `MATCH`): Drops lines imported before; open invoices; CORE SUB 70 with the TDS rates, the gateway fee and the tolerance. _Params:_ Inline JS (4 lines)
  - **Open invoices** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `MATCH`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Ask for matches** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `MATCH`): Drops lines imported before; open invoices; CORE SUB 70 with the TDS rates, the gateway fee and the tolerance. _Params:_ Inline JS (4 lines)
  - **Match** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `MATCH`) [calls `CORE_SUB_70`]: Calls CORE SUB 70 Match Records. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Plan the writes** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE AND LIST`): Every line is saved with its status and reason. A sure match adds cash, TDS and fee to the invoice's paid amount; _Params:_ Inline JS (23 lines): Every line is saved with its status and reason. A sure match adds cash, TDS and fee to the invoice's paid amount;
  - **Save** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SAVE AND LIST`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **List for a person** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE AND LIST`): One message: every maybe with its candidates and reason, then every leftover. Nothing is left out. _Params:_ Inline JS (11 lines): One message: every maybe with its candidates and reason, then every leftover. Nothing is left out.
  - **Tell a person** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SAVE AND LIST`) [calls `CORE_SUB_61`]: Calls CORE SUB 61 Alert Team. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE AND LIST`): Every line saved with its status and reason; sure matches update the invoice; one list for a person. _Params:_ Inline JS (5 lines)
  - **Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SAVE AND LIST`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE AND LIST`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **Which file?:** `csv` → **Read CSV**; `xlsx` → **Read Excel**; `none` → **Lines in the request**
- **Connections (20):** Start --> Is there a file? | Is there a file? --> Which file? | Which file? --[csv]--> Read CSV | Which file? --[xlsx]--> Read Excel | Which file? --[none]--> Lines in the request | Read CSV --> Clean the lines | Read Excel --> Clean the lines | Lines in the request --> Clean the lines | Clean the lines --> Imported before | Imported before --> Ask for invoices | Ask for invoices --> Open invoices | Open invoices --> Ask for matches | Ask for matches --> Match | Match --> Plan the writes | Plan the writes --> Save | Save --> List for a person | List for a person --> Tell a person | Tell a person --> Build result | Build result --> Write run log | Write run log --> Return

#### `FIN4_SUB_11` — FIN4 SUB 11 Person Decides (SUB)
- **Purpose:** A person settles one bank line: confirms it against one or more invoices (the invoice is marked paid or part paid) or marks it as not a customer payment. The line keeps who decided.
- **Source JSON:** `autoflow_blueprint/workflows/fin4/FIN4_SUB_11.json` (8 nodes, 7 edges)
- **Data Tables:** `fin_payments`, `fin_invoices`
- **Subworkflows Called:** `CORE_SUB_63`
- **Credentials:** None required
- **Nodes & Logic (8):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `DECIDE`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Read the form** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `DECIDE`): Confirm against invoices (paid or part paid) or mark not a customer payment. _Params:_ Inline JS (5 lines)
  - **The line** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `DECIDE`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Ask for invoices** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `DECIDE`): Confirm against invoices (paid or part paid) or mark not a customer payment. _Params:_ Inline JS (3 lines)
  - **Invoices** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `DECIDE`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Plan** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `DECIDE`): The person's invoices get the line's amount in order of their balance; the last one takes what is left. _Params:_ Inline JS (19 lines): The person's invoices get the line's amount in order of their balance; the last one takes what is left.
  - **Save** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `DECIDE`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `DECIDE`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Connections (7):** Start --> Read the form | Read the form --> The line | The line --> Ask for invoices | Ask for invoices --> Invoices | Invoices --> Plan | Plan --> Save | Save --> Return

### System FIN-5: Deadlines tracked
- **Business Use Case:** Builds a 3-month compliance calendar per entity, reminds ahead of due dates and respects government extensions.
- **MAIN Entrypoints (3):** `FIN5_MAIN_01`, `FIN5_MAIN_02`, `FIN5_MAIN_03`
- **SUB Workflows (3):** `FIN5_SUB_10`, `FIN5_SUB_11`, `FIN5_SUB_12`

#### `FIN5_MAIN_01` — FIN5 MAIN 01 Make Calendar (MAIN)
- **Purpose:** On the 1st of each month makes the next three months' deadlines for every entity from the rules, and sends the owner one list to check.
- **Source JSON:** `autoflow_blueprint/workflows/fin5/main/FIN5_MAIN_01.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `FIN5_SUB_10`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **First of each month** (`n8n-nodes-base.scheduleTrigger (v1.2)`, role: `trigger`, phase: `TRIGGERS`): 10:35 on the 1st (instance time zone). _Params:_ schedule rule: `{"interval":[{"field":"cronExpression","expression":"35 10 1 * *"}]}`
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: fin5-main01-test _Params:_ path: `fin5-main01-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run FIN5 SUB 10 Make Calendar** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `FIN5_SUB_10`]: Calls FIN5 SUB 10 Make Calendar. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** First of each month --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run FIN5 SUB 10 Make Calendar

#### `FIN5_MAIN_02` — FIN5 MAIN 02 Reminder Run (MAIN)
- **Purpose:** Each morning reminds the owner 10, 5, 2 and 0 days before each open deadline, and every day once one is overdue.
- **Source JSON:** `autoflow_blueprint/workflows/fin5/main/FIN5_MAIN_02.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `FIN5_SUB_11`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **Each morning** (`n8n-nodes-base.scheduleTrigger (v1.2)`, role: `trigger`, phase: `TRIGGERS`): 09:50 every day (instance time zone); deadlines do not wait for working days. _Params:_ schedule rule: `{"interval":[{"field":"cronExpression","expression":"50 9 * * *"}]}`
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: fin5-main02-test _Params:_ path: `fin5-main02-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run FIN5 SUB 11 Reminder Run** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `FIN5_SUB_11`]: Calls FIN5 SUB 11 Reminder Run. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** Each morning --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run FIN5 SUB 11 Reminder Run

#### `FIN5_MAIN_03` — FIN5 MAIN 03 Done or Moved (MAIN)
- **Purpose:** The owner marks a deadline done (with the acknowledgement number) or moved by a notice; reminders follow.
- **Source JSON:** `autoflow_blueprint/workflows/fin5/main/FIN5_MAIN_03.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `FIN5_SUB_12`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **Owner form: done or moved** (`n8n-nodes-base.formTrigger (v2.2)`, role: `trigger`, phase: `TRIGGERS`): Public form. Path: fin5-done _Params:_ form: "Deadline done or moved"
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: fin5-main03-test _Params:_ path: `fin5-main03-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run FIN5 SUB 12 Done or Moved** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `FIN5_SUB_12`]: Calls FIN5 SUB 12 Done or Moved. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** Owner form: done or moved --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run FIN5 SUB 12 Done or Moved

#### `FIN5_SUB_10` — FIN5 SUB 10 Make Calendar (SUB)
- **Purpose:** Builds the next months' deadlines for every entity from the rules and its profile, adds the new ones (never touching a row that is done or moved by hand), and sends the owner one list to check.
- **Source JSON:** `autoflow_blueprint/workflows/fin5/FIN5_SUB_10.json` (10 nodes, 9 edges)
- **Data Tables:** `fin_deadlines`, `core_run_log`
- **Subworkflows Called:** `CORE_SUB_61`, `CORE_SUB_62`, `CORE_SUB_63`
- **Credentials:** None required
- **Nodes & Logic (10):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `RULES`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Read the window** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `RULES`): The window (today to the end of the third month), the rule engine per entity profile, only new rows saved. _Params:_ Inline JS (14 lines)
  - **List deadlines** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `RULES`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Run the rules** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `RULES`): The rule engine. From a profile and a window of months it lists every deadline: {obligation, period, due_date, group}. _Params:_ Inline JS (62 lines): The rule engine. From a profile and a window of months it lists every deadline: {obligation, period, due_date, group}.
  - **Save new deadlines** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `RULES`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Digest for the owner** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `DIGEST AND FINISH`): One list to the owner to check; result and a run-log row. _Params:_ Inline JS (7 lines)
  - **Tell the owner** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `DIGEST AND FINISH`) [calls `CORE_SUB_61`]: Calls CORE SUB 61 Alert Team. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `DIGEST AND FINISH`): One list to the owner to check; result and a run-log row. _Params:_ Inline JS (3 lines)
  - **Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `DIGEST AND FINISH`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `DIGEST AND FINISH`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Connections (9):** Start --> Read the window | Read the window --> List deadlines | List deadlines --> Run the rules | Run the rules --> Save new deadlines | Save new deadlines --> Digest for the owner | Digest for the owner --> Tell the owner | Tell the owner --> Build result | Build result --> Write run log | Write run log --> Return

#### `FIN5_SUB_11` — FIN5 SUB 11 Reminder Run (SUB)
- **Purpose:** Each morning: open deadlines get a reminder 10, 5, 2 and 0 days before (CORE SUB 57, catching up to today's step), and an alert every day once overdue. Done ones get nothing.
- **Source JSON:** `autoflow_blueprint/workflows/fin5/FIN5_SUB_11.json` (12 nodes, 11 edges)
- **Data Tables:** `fin_deadlines`, `core_run_log`
- **Subworkflows Called:** `CORE_SUB_57`, `CORE_SUB_61`, `CORE_SUB_62`, `CORE_SUB_63`
- **Credentials:** None required
- **Nodes & Logic (12):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `WHO TO REMIND`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Ask for open deadlines** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WHO TO REMIND`): Open deadlines: a reminder 10, 5, 2 and 0 days before (CORE SUB 57); overdue ones every day. _Params:_ Inline JS (2 lines)
  - **Open deadlines** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `WHO TO REMIND`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Prepare** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WHO TO REMIND`): Open deadlines: a reminder 10, 5, 2 and 0 days before (CORE SUB 57); overdue ones every day. _Params:_ Inline JS (18 lines): Reminders count down to the due date every day of the week (deadlines do not wait for working days).
  - **Which reminders?** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `WHO TO REMIND`) [calls `CORE_SUB_57`]: Calls CORE SUB 57 Due Check. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Plan alerts** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ALERT AND FINISH`): One alert per run listing every reminder and every overdue deadline; each row is marked so it is not repeated today. _Params:_ Inline JS (15 lines): One alert per run listing every reminder and every overdue deadline; each row is marked so it is not repeated today.
  - **Save marks** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ALERT AND FINISH`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **One alert** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ALERT AND FINISH`): Back to one item after the per-row saves. _Params:_ Inline JS (2 lines)
  - **Tell the owner** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ALERT AND FINISH`) [calls `CORE_SUB_61`]: Calls CORE SUB 61 Alert Team. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ALERT AND FINISH`): One alert listing them; each row marked; result and a run-log row. _Params:_ Inline JS (2 lines)
  - **Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ALERT AND FINISH`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ALERT AND FINISH`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Connections (11):** Start --> Ask for open deadlines | Ask for open deadlines --> Open deadlines | Open deadlines --> Prepare | Prepare --> Which reminders? | Which reminders? --> Plan alerts | Plan alerts --> Save marks | Save marks --> One alert | One alert --> Tell the owner | Tell the owner --> Build result | Build result --> Write run log | Write run log --> Return

#### `FIN5_SUB_12` — FIN5 SUB 12 Done or Moved (SUB)
- **Purpose:** Marks a deadline done with its acknowledgement number (reminders stop), or moves it to a new date announced by a notice (the new date wins over the rule).
- **Source JSON:** `autoflow_blueprint/workflows/fin5/FIN5_SUB_12.json` (5 nodes, 4 edges)
- **Data Tables:** `fin_deadlines`, `core_run_log`
- **Subworkflows Called:** `CORE_SUB_62`, `CORE_SUB_63`
- **Credentials:** None required
- **Nodes & Logic (5):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `DONE OR MOVED`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Read the form** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `DONE OR MOVED`): Done needs an acknowledgement number. Moved needs a new date and the notice it came from. _Params:_ Inline JS (11 lines): Done needs an acknowledgement number. Moved needs a new date and the notice it came from.
  - **Save** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `DONE OR MOVED`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `DONE OR MOVED`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `DONE OR MOVED`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Connections (4):** Start --> Read the form | Read the form --> Save | Save --> Write run log | Write run log --> Return

### Pillar 5: Operations
- **Pillar Outcome:** Tools stay synced, customers onboard cleanly, and work starts on time.
- **Pillar Page:** `/operations-automation/`

### System OPS-1: Tools kept in sync
- **Business Use Case:** Syncs customer records between business tools using an approved field map without duplicates or deletions.
- **MAIN Entrypoints (2):** `OPS1_MAIN_01`, `OPS1_MAIN_02`
- **SUB Workflows (2):** `OPS1_SUB_10`, `OPS1_SUB_11`

#### `OPS1_MAIN_01` — OPS1 MAIN 01 Nightly Sync (MAIN)
- **Purpose:** Every night syncs each pair of tools by its field map: copies changes, creates missing records in the target, logs every change and reports conflicts, duplicates and missing records. Never deletes.
- **Source JSON:** `autoflow_blueprint/workflows/ops1/main/OPS1_MAIN_01.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `OPS1_SUB_11`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **Each night** (`n8n-nodes-base.scheduleTrigger (v1.2)`, role: `trigger`, phase: `TRIGGERS`): 01:40 every night (instance time zone). _Params:_ schedule rule: `{"interval":[{"field":"cronExpression","expression":"40 1 * * *"}]}`
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: ops1-main01-test _Params:_ path: `ops1-main01-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run OPS1 SUB 11 All Maps** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `OPS1_SUB_11`]: Calls OPS1 SUB 11 All Maps. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** Each night --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run OPS1 SUB 11 All Maps

#### `OPS1_MAIN_02` — OPS1 MAIN 02 Record Changed (MAIN)
- **Purpose:** When the source tool reports changed records, syncs those records at once by the map.
- **Source JSON:** `autoflow_blueprint/workflows/ops1/main/OPS1_MAIN_02.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `OPS1_SUB_10`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **Record changed** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: ops1-changed _Params:_ path: `ops1-changed`, method: `POST`
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: ops1-main02-test _Params:_ path: `ops1-main02-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run OPS1 SUB 10 Sync One Map** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `OPS1_SUB_10`]: Calls OPS1 SUB 10 Sync One Map. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** Record changed --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run OPS1 SUB 10 Sync One Map

#### `OPS1_SUB_10` — OPS1 SUB 10 Sync One Map (SUB)
- **Purpose:** Syncs one pair of tools by its field map: finds the same record on both sides by key (CORE SUB 70), copies each field the way the map says, creates a missing record in the target, logs every change, and reports conflicts the map leaves to a person, duplicates and records missing in the source. Never deletes. In dry run it only returns the list of changes.
- **Source JSON:** `autoflow_blueprint/workflows/ops1/OPS1_SUB_10.json` (14 nodes, 13 edges)
- **Data Tables:** `ops_contacts_crm`, `ops_contacts_books`, `ops_sync_log`, `core_run_log`
- **Subworkflows Called:** `CORE_SUB_61`, `CORE_SUB_62`, `CORE_SUB_63`, `CORE_SUB_70`
- **Credentials:** None required
- **Nodes & Logic (14):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `READ AND MATCH`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Pick the map** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ AND MATCH`): Both sides of the map; the same record found by key, in the map's order (CORE SUB 70). _Params:_ Inline JS (6 lines)
  - **Source records** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `READ AND MATCH`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Ask for target** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ AND MATCH`): Both sides of the map; the same record found by key, in the map's order (CORE SUB 70). _Params:_ Inline JS (3 lines)
  - **Target records** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `READ AND MATCH`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Ask for matches** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ AND MATCH`): Both sides of the map; the same record found by key, in the map's order (CORE SUB 70). _Params:_ Inline JS (7 lines): Duplicates on the source side are found against the whole source, so a change event cannot hide them.
  - **Match** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `READ AND MATCH`) [calls `CORE_SUB_70`]: Calls CORE SUB 70 Match Records. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Plan the changes** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHANGE, LOG AND REPORT`): The changes one map asks for. Pure: rows and matches in, changes and reports out. Never a delete. _Params:_ Inline JS (53 lines): The changes one map asks for. Pure: rows and matches in, changes and reports out. Never a delete.
  - **Write** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `CHANGE, LOG AND REPORT`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Report** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHANGE, LOG AND REPORT`): Each field the way the map says; missing records created in the target; a log row per change; conflicts, duplicates and missing records reported. Never a delete. _Params:_ Inline JS (7 lines)
  - **Tell a person** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `CHANGE, LOG AND REPORT`) [calls `CORE_SUB_61`]: Calls CORE SUB 61 Alert Team. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHANGE, LOG AND REPORT`): Each field the way the map says; missing records created in the target; a log row per change; conflicts, duplicates and missing records reported. Never a delete. _Params:_ Inline JS (5 lines)
  - **Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `CHANGE, LOG AND REPORT`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHANGE, LOG AND REPORT`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Connections (13):** Start --> Pick the map | Pick the map --> Source records | Source records --> Ask for target | Ask for target --> Target records | Target records --> Ask for matches | Ask for matches --> Match | Match --> Plan the changes | Plan the changes --> Write | Write --> Report | Report --> Tell a person | Tell a person --> Build result | Build result --> Write run log | Write run log --> Return

#### `OPS1_SUB_11` — OPS1 SUB 11 All Maps (SUB)
- **Purpose:** Runs OPS1 SUB 10 once for every map in settings.sync.maps and returns one line per map.
- **Source JSON:** `autoflow_blueprint/workflows/ops1/OPS1_SUB_11.json` (4 nodes, 3 edges)
- **Data Tables:** `core_run_log`
- **Subworkflows Called:** `OPS1_SUB_10`
- **Credentials:** None required
- **Nodes & Logic (4):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `EVERY MAP`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **One item per map** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `EVERY MAP`): One run of OPS1 SUB 10 per map. _Params:_ Inline JS (3 lines)
  - **Sync each map** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `EVERY MAP`) [calls `OPS1_SUB_10`]: Calls OPS1 SUB 10 Sync One Map. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `EVERY MAP`): Ending. ctx.result.maps. _Params:_ Inline JS (3 lines)
- **Connections (3):** Start --> One item per map | One item per map --> Sync each map | Sync each map --> Return

### System OPS-2: Customer onboarding
- **Business Use Case:** Welcomes signed customers, collects service inputs via one link, chases missing items and opens project + kickoff slots.
- **MAIN Entrypoints (4):** `OPS2_MAIN_01`, `OPS2_MAIN_02`, `OPS2_MAIN_03`, `OPS2_MAIN_04`
- **SUB Workflows (6):** `OPS2_SUB_10`, `OPS2_SUB_11`, `OPS2_SUB_12`, `OPS2_SUB_13`, `OPS2_SUB_14`, `OPS2_SUB_15`

#### `OPS2_MAIN_01` — OPS2 MAIN 01 New Customer (MAIN)
- **Purpose:** When a customer signs (owner form, or a commitment from another system) sends the welcome pack and one intake form after approval.
- **Source JSON:** `autoflow_blueprint/workflows/ops2/main/OPS2_MAIN_01.json` (8 nodes, 7 edges)
- **Data Tables:** None
- **Subworkflows Called:** `OPS2_SUB_10`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (8):**
  - **Owner form: new customer** (`n8n-nodes-base.formTrigger (v2.2)`, role: `trigger`, phase: `TRIGGERS`): Public form. Path: ops2-new _Params:_ form: "New customer"
  - **Commitment from a system** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: ops2-commitment _Params:_ path: `ops2-commitment`, method: `POST`
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: ops2-main01-test _Params:_ path: `ops2-main01-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run OPS2 SUB 10 Start Onboarding** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `OPS2_SUB_10`]: Calls OPS2 SUB 10 Start Onboarding. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (7):** Owner form: new customer --> Config | Commitment from a system --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run OPS2 SUB 10 Start Onboarding

#### `OPS2_MAIN_02` — OPS2 MAIN 02 Intake (MAIN)
- **Purpose:** Runs when a customer fills the intake form: saves answers and files, works out what is missing, opens the project with its tasks when the customer's part is complete.
- **Source JSON:** `autoflow_blueprint/workflows/ops2/main/OPS2_MAIN_02.json` (9 nodes, 8 edges)
- **Data Tables:** None
- **Subworkflows Called:** `OPS2_SUB_11`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (9):**
  - **Intake form: Website build** (`n8n-nodes-base.formTrigger (v2.2)`, role: `trigger`, phase: `TRIGGERS`): Public form. Path: ops2-intake-website _Params:_ form: "Website build: what we need from you"
  - **Intake form: Paid ads** (`n8n-nodes-base.formTrigger (v2.2)`, role: `trigger`, phase: `TRIGGERS`): Public form. Path: ops2-intake-ads _Params:_ form: "Paid ads: what we need from you"
  - **Intake form: Social media management** (`n8n-nodes-base.formTrigger (v2.2)`, role: `trigger`, phase: `TRIGGERS`): Public form. Path: ops2-intake-social _Params:_ form: "Social media management: what we need from you"
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: ops2-main02-test _Params:_ path: `ops2-main02-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run OPS2 SUB 11 Receive Intake** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `OPS2_SUB_11`]: Calls OPS2 SUB 11 Receive Intake. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (8):** Intake form: Website build --> Config | Intake form: Paid ads --> Config | Intake form: Social media management --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run OPS2 SUB 11 Receive Intake

#### `OPS2_MAIN_03` — OPS2 MAIN 03 Owner Check (MAIN)
- **Purpose:** The owner ticks contract signed or advance paid; when every input and check is in, the customer is ready to start.
- **Source JSON:** `autoflow_blueprint/workflows/ops2/main/OPS2_MAIN_03.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `OPS2_SUB_12`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **Owner form: ready check** (`n8n-nodes-base.formTrigger (v2.2)`, role: `trigger`, phase: `TRIGGERS`): Public form. Path: ops2-check _Params:_ form: "Ready-to-start check"
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: ops2-main03-test _Params:_ path: `ops2-main03-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run OPS2 SUB 12 Owner Check** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `OPS2_SUB_12`]: Calls OPS2 SUB 12 Owner Check. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** Owner form: ready check --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run OPS2 SUB 12 Owner Check

#### `OPS2_MAIN_04` — OPS2 MAIN 04 Reminder Run (MAIN)
- **Purpose:** Each working morning reminds customers about the intake items still missing (only those).
- **Source JSON:** `autoflow_blueprint/workflows/ops2/main/OPS2_MAIN_04.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `OPS2_SUB_13`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **Each working morning** (`n8n-nodes-base.scheduleTrigger (v1.2)`, role: `trigger`, phase: `TRIGGERS`): 11:15 Monday to Friday (instance time zone). _Params:_ schedule rule: `{"interval":[{"field":"cronExpression","expression":"15 11 * * 1-5"}]}`
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: ops2-main04-test _Params:_ path: `ops2-main04-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run OPS2 SUB 13 Remind Missing** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `OPS2_SUB_13`]: Calls OPS2 SUB 13 Remind Missing. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** Each working morning --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run OPS2 SUB 13 Remind Missing

#### `OPS2_SUB_10` — OPS2 SUB 10 Start Onboarding (SUB)
- **Purpose:** Starts a new customer's onboarding: saves the onboarding row, makes the intake link (CORE SUB 66) and sends the welcome pack (what happens next, who is who, the one form) after approval.
- **Source JSON:** `autoflow_blueprint/workflows/ops2/OPS2_SUB_10.json` (27 nodes, 27 edges)
- **Data Tables:** `ops_onboarding`, `core_run_log`
- **Subworkflows Called:** `CORE_SUB_54`, `CORE_SUB_55`, `CORE_SUB_56`, `CORE_SUB_61`, `CORE_SUB_62`, `CORE_SUB_63`, `CORE_SUB_66`
- **Credentials:** None required
- **Nodes & Logic (27):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `CHECK`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Make intake token** (`n8n-nodes-base.crypto (v2)`, role: `logic`, phase: `CHECK`): Makes a random token for a one-time link. _Params:_ JSON keys: action, dataPropertyName, encodingType, stringLength
  - **Read customer** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHECK`): raw = { name, email, service, owner, customer_key, source } from the owner form or another system (a won deal, a payment). _Params:_ Inline JS (12 lines): raw = { name, email, service, owner, customer_key, source } from the owner form or another system (a won deal, a payment).
  - **Already onboarding?** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `CHECK`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **New and valid?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `CHECK`): A known service, an email, and no onboarding yet for this customer. Otherwise the owner is told (bottom row). _Params:_ ={{ !$json.bad && !(($json.store_result || {}).rows || []).length }} [true]
  - **Not started** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHECK`): A known service, an email, and no onboarding yet for this customer. Otherwise the owner is told (bottom row). _Params:_ Inline JS (5 lines)
  - **Tell the owner** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `CHECK`) [calls `CORE_SUB_61`]: Calls CORE SUB 61 Alert Team. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Stop: Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHECK`): A known service, an email, and no onboarding yet for this customer. Otherwise the owner is told (bottom row). _Params:_ Inline JS (2 lines)
  - **Stop: Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `CHECK`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Stop: Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHECK`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
  - **Make intake link** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SAVE`) [calls `CORE_SUB_66`]: Calls CORE SUB 66 File Intake. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Save onboarding** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE`): The intake link (CORE SUB 66) and the onboarding row. _Params:_ Inline JS (7 lines)
  - **Save the row** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SAVE`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Write welcome** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WELCOME`): The welcome pack: what happens next, who is who, the one form. Approved unless switched off; sent. _Params:_ Inline JS (7 lines)
  - **Write the message** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `WELCOME`) [calls `CORE_SUB_54`]: Calls CORE SUB 54 Draft Message. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Message to send** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WELCOME`): The welcome pack: what happens next, who is who, the one form. Approved unless switched off; sent. _Params:_ Inline JS (5 lines)
  - **Ask a person?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `WELCOME`): The welcome pack: what happens next, who is who, the one form. Approved unless switched off; sent. _Params:_ ={{ $json.ask_person === true }} [true]
  - **Approve** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `gate`, phase: `WELCOME`) [calls `CORE_SUB_55`]: Calls CORE SUB 55 Approve. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Sends by itself** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `WELCOME`): Lane node: the owner switched these messages to send without approval. _Params:_ JSON keys: empty
  - **Approved?** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WELCOME`): The welcome pack: what happens next, who is who, the one form. Approved unless switched off; sent. _Params:_ Inline JS (5 lines)
  - **Skip approval** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `WELCOME`): Lane node: carries the no-approval path along the empty row. _Params:_ JSON keys: empty
  - **Send** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `WELCOME`) [calls `CORE_SUB_56`]: Calls CORE SUB 56 Send Message. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Save welcome time** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `FINISH`): Welcome time saved, result and a run-log row. _Params:_ Inline JS (7 lines)
  - **Save it** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `FINISH`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `FINISH`): Welcome time saved, result and a run-log row. _Params:_ Inline JS (2 lines)
  - **Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `FINISH`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `FINISH`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **New and valid?:** `Yes (True)` → **Make intake link**; `No (False)` → **Not started**
  - **Ask a person?:** `Yes (True)` → **Approve**; `No (False)` → **Sends by itself**
- **Connections (27):** Write welcome --> Write the message | Write the message --> Message to send | Message to send --> Ask a person? | Ask a person? --[Yes (True)]--> Approve | Ask a person? --[No (False)]--> Sends by itself | Approve --> Approved? | Approved? --> Send | Sends by itself --> Skip approval | Skip approval --> Send | Start --> Make intake token | Make intake token --> Read customer | Read customer --> Already onboarding? | Already onboarding? --> New and valid? | New and valid? --[Yes (True)]--> Make intake link | New and valid? --[No (False)]--> Not started | Not started --> Tell the owner | Tell the owner --> Stop: Build result | Stop: Build result --> Stop: Write run log | Stop: Write run log --> Stop: Return | Make intake link --> Save onboarding | Save onboarding --> Save the row | Save the row --> Write welcome | Send --> Save welcome time | Save welcome time --> Save it | Save it --> Build result | Build result --> Write run log | Write run log --> Return

#### `OPS2_SUB_11` — OPS2 SUB 11 Receive Intake (SUB)
- **Purpose:** Takes what a customer sent through the intake form: saves the answers and the files (CORE SUB 66), works out what is still missing, opens the project when the customer's part is complete, and says when work can start.
- **Source JSON:** `autoflow_blueprint/workflows/ops2/OPS2_SUB_11.json` (19 nodes, 19 edges)
- **Data Tables:** `ops_onboarding`, `core_run_log`
- **Subworkflows Called:** `CORE_SUB_61`, `CORE_SUB_62`, `CORE_SUB_63`, `CORE_SUB_66`, `OPS2_SUB_15`
- **Credentials:** None required
- **Nodes & Logic (19):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `READ THE INTAKE`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Read intake** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ THE INTAKE`): The token finds the onboarding; answers and files are matched to the service's intake items and the files saved (CORE SUB 66). An unknown link ends in the bottom row. _Params:_ Inline JS (5 lines)
  - **Find the onboarding** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `READ THE INTAKE`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Match the answers** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ THE INTAKE`): Form answers come under each field's label; files come as binary keys named after the field. Test mode: raw.fields and raw.files. _Params:_ Inline JS (20 lines): Form answers come under each field's label; files come as binary keys named after the field. Test mode: raw.fields and raw.files.
  - **Link valid?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `READ THE INTAKE`): The token finds the onboarding; answers and files are matched to the service's intake items and the files saved (CORE SUB 66). An unknown link ends in the bottom row. _Params:_ ={{ !$json.stop }} [true]
  - **Save the files** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `READ THE INTAKE`) [calls `CORE_SUB_66`]: Calls CORE SUB 66 File Intake. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Stop: Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ THE INTAKE`): The token finds the onboarding; answers and files are matched to the service's intake items and the files saved (CORE SUB 66). An unknown link ends in the bottom row. _Params:_ Inline JS (2 lines)
  - **Stop: Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `READ THE INTAKE`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Stop: Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ THE INTAKE`): Ending for an unknown link. _Params:_ Inline JS (2 lines)
  - **Work out the status** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `STATUS`): Works out what is still missing and the status. Customer part: every required intake item. Owner part: every owner check. _Params:_ Inline JS (25 lines): Works out what is still missing and the status. Customer part: every required intake item. Owner part: every owner check.
  - **Save the status** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `STATUS`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Open the project now?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `STATUS`): What is still missing (customer and owner parts). The first time the customer's part is complete the project opens (OPS2 SUB 15). _Params:_ ={{ $json.open_project === true }} [true]
  - **Open the project** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `STATUS`) [calls `OPS2_SUB_15`]: Calls OPS2 SUB 15 Open Project. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **No project yet** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `STATUS`): Lane node: the customer's part is not complete, or the project is already open. _Params:_ JSON keys: empty
  - **Ready note** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READY AND FINISH`): When every input and every owner check is in: ready, and the owner is told. Result and a run-log row. _Params:_ Inline JS (5 lines)
  - **Tell the owner** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `READY AND FINISH`) [calls `CORE_SUB_61`]: Calls CORE SUB 61 Alert Team. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READY AND FINISH`): When every input and every owner check is in: ready, and the owner is told. Result and a run-log row. _Params:_ Inline JS (6 lines)
  - **Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `READY AND FINISH`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READY AND FINISH`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **Link valid?:** `Yes (True)` → **Save the files**; `No (False)` → **Stop: Build result**
  - **Open the project now?:** `Yes (True)` → **Open the project**; `No (False)` → **No project yet**
- **Connections (19):** Start --> Read intake | Read intake --> Find the onboarding | Find the onboarding --> Match the answers | Match the answers --> Link valid? | Link valid? --[Yes (True)]--> Save the files | Link valid? --[No (False)]--> Stop: Build result | Stop: Build result --> Stop: Write run log | Stop: Write run log --> Stop: Return | Save the files --> Work out the status | Work out the status --> Save the status | Save the status --> Open the project now? | Open the project now? --[Yes (True)]--> Open the project | Open the project now? --[No (False)]--> No project yet | Open the project --> Ready note | No project yet --> Ready note | Ready note --> Tell the owner | Tell the owner --> Build result | Build result --> Write run log | Write run log --> Return

#### `OPS2_SUB_12` — OPS2 SUB 12 Owner Check (SUB)
- **Purpose:** Saves an owner's tick on the ready-to-start list (contract signed, advance paid) and works out whether work can start.
- **Source JSON:** `autoflow_blueprint/workflows/ops2/OPS2_SUB_12.json` (19 nodes, 19 edges)
- **Data Tables:** `ops_onboarding`, `core_run_log`
- **Subworkflows Called:** `CORE_SUB_61`, `CORE_SUB_62`, `CORE_SUB_63`, `OPS2_SUB_15`
- **Credentials:** None required
- **Nodes & Logic (19):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `READ THE TICK`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Read the tick** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ THE TICK`): Contract signed or advance paid, for one onboarding. A bad one ends in the bottom row. _Params:_ Inline JS (7 lines)
  - **Find the onboarding** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `READ THE TICK`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Add the tick** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ THE TICK`): Contract signed or advance paid, for one onboarding. A bad one ends in the bottom row. _Params:_ Inline JS (5 lines)
  - **Valid?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `READ THE TICK`): Contract signed or advance paid, for one onboarding. A bad one ends in the bottom row. _Params:_ ={{ !$json.stop }} [true]
  - **Tick added** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `READ THE TICK`): Lane node: on to the shared status step. _Params:_ JSON keys: empty
  - **Stop: Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ THE TICK`): Contract signed or advance paid, for one onboarding. A bad one ends in the bottom row. _Params:_ Inline JS (2 lines)
  - **Stop: Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `READ THE TICK`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Stop: Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ THE TICK`): Ending for a bad tick. _Params:_ Inline JS (2 lines)
  - **Work out the status** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `STATUS`): Works out what is still missing and the status. Customer part: every required intake item. Owner part: every owner check. _Params:_ Inline JS (25 lines): Works out what is still missing and the status. Customer part: every required intake item. Owner part: every owner check.
  - **Save the status** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `STATUS`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Open the project now?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `STATUS`): What is still missing (customer and owner parts). The first time the customer's part is complete the project opens (OPS2 SUB 15). _Params:_ ={{ $json.open_project === true }} [true]
  - **Open the project** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `STATUS`) [calls `OPS2_SUB_15`]: Calls OPS2 SUB 15 Open Project. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **No project yet** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `STATUS`): Lane node: the customer's part is not complete, or the project is already open. _Params:_ JSON keys: empty
  - **Ready note** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READY AND FINISH`): When every input and every owner check is in: ready, and the owner is told. Result and a run-log row. _Params:_ Inline JS (5 lines)
  - **Tell the owner** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `READY AND FINISH`) [calls `CORE_SUB_61`]: Calls CORE SUB 61 Alert Team. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READY AND FINISH`): When every input and every owner check is in: ready, and the owner is told. Result and a run-log row. _Params:_ Inline JS (6 lines)
  - **Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `READY AND FINISH`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READY AND FINISH`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **Valid?:** `Yes (True)` → **Tick added**; `No (False)` → **Stop: Build result**
  - **Open the project now?:** `Yes (True)` → **Open the project**; `No (False)` → **No project yet**
- **Connections (19):** Start --> Read the tick | Read the tick --> Find the onboarding | Find the onboarding --> Add the tick | Add the tick --> Valid? | Valid? --[Yes (True)]--> Tick added | Valid? --[No (False)]--> Stop: Build result | Stop: Build result --> Stop: Write run log | Stop: Write run log --> Stop: Return | Tick added --> Work out the status | Work out the status --> Save the status | Save the status --> Open the project now? | Open the project now? --[Yes (True)]--> Open the project | Open the project now? --[No (False)]--> No project yet | Open the project --> Ready note | No project yet --> Ready note | Ready note --> Tell the owner | Tell the owner --> Build result | Build result --> Write run log | Write run log --> Return

#### `OPS2_SUB_13` — OPS2 SUB 13 Remind Missing (SUB)
- **Purpose:** Each working morning: customers whose intake is not complete get a reminder when one is due (CORE SUB 57, days from the welcome), listing only what is missing.
- **Source JSON:** `autoflow_blueprint/workflows/ops2/OPS2_SUB_13.json` (18 nodes, 18 edges)
- **Data Tables:** `ops_onboarding`, `core_run_log`
- **Subworkflows Called:** `CORE_SUB_57`, `CORE_SUB_61`, `CORE_SUB_62`, `CORE_SUB_63`, `OPS2_SUB_14`
- **Credentials:** None required
- **Nodes & Logic (18):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `CHECK THE DAY`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Check the day** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHECK THE DAY`): Only on a working day, in business hours. Otherwise the bottom row ends the run. _Params:_ Inline JS (13 lines)
  - **Working time?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `CHECK THE DAY`): Only on a working day, in business hours. Otherwise the bottom row ends the run. _Params:_ ={{ !$json.not_now }} [true]
  - **Not now: Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHECK THE DAY`): Only on a working day, in business hours. Otherwise the bottom row ends the run. _Params:_ Inline JS (4 lines)
  - **Not now: Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `CHECK THE DAY`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Not now: Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHECK THE DAY`): Ending outside working time. _Params:_ Inline JS (2 lines)
  - **List waiting customers** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `WHO IS DUE`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Prepare** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WHO IS DUE`): Works out what is still missing and the status. Customer part: every required intake item. Owner part: every owner check. _Params:_ Inline JS (20 lines): Works out what is still missing and the status. Customer part: every required intake item. Owner part: every owner check.
  - **Who is due?** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `WHO IS DUE`) [calls `CORE_SUB_57`]: Calls CORE SUB 57 Due Check. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Plan the run** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WHO IS DUE`): Customers still missing intake items. CORE SUB 57: a reminder on the set days after the welcome. _Params:_ Inline JS (7 lines)
  - **Anyone due?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `WHO IS DUE`): Customers still missing intake items. CORE SUB 57: a reminder on the set days after the welcome. _Params:_ ={{ ($json.due_list || []).length > 0 }} [true]
  - **One item per customer** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `REMIND`): OPS2 SUB 14 once per due customer. _Params:_ Inline JS (3 lines)
  - **Remind one customer** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `REMIND`) [calls `OPS2_SUB_14`]: Calls OPS2 SUB 14 Send One Reminder. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Nobody due** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `REMIND`): Lane node: no reminder due today. _Params:_ JSON keys: empty
  - **Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `FINISH`): The owner hears about customers who got every reminder and are still not complete. Result and a run-log row. _Params:_ Inline JS (6 lines)
  - **Tell the owner** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `FINISH`) [calls `CORE_SUB_61`]: Calls CORE SUB 61 Alert Team. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `FINISH`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `FINISH`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **Working time?:** `Yes (True)` → **List waiting customers**; `No (False)` → **Not now: Build result**
  - **Anyone due?:** `Yes (True)` → **One item per customer**; `No (False)` → **Nobody due**
- **Connections (18):** Start --> Check the day | Check the day --> Working time? | Working time? --[Yes (True)]--> List waiting customers | Working time? --[No (False)]--> Not now: Build result | Not now: Build result --> Not now: Write run log | Not now: Write run log --> Not now: Return | List waiting customers --> Prepare | Prepare --> Who is due? | Who is due? --> Plan the run | Plan the run --> Anyone due? | Anyone due? --[Yes (True)]--> One item per customer | Anyone due? --[No (False)]--> Nobody due | One item per customer --> Remind one customer | Remind one customer --> Build result | Nobody due --> Build result | Build result --> Tell the owner | Tell the owner --> Write run log | Write run log --> Return

#### `OPS2_SUB_14` — OPS2 SUB 14 Send One Reminder (SUB)
- **Purpose:** Reminds one customer about the intake items still missing, listing only those, with the same form link.
- **Source JSON:** `autoflow_blueprint/workflows/ops2/OPS2_SUB_14.json` (13 nodes, 13 edges)
- **Data Tables:** `ops_onboarding`
- **Subworkflows Called:** `CORE_SUB_54`, `CORE_SUB_55`, `CORE_SUB_56`, `CORE_SUB_63`
- **Credentials:** None required
- **Nodes & Logic (13):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `WRITE AND SEND`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Write reminder** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WRITE AND SEND`): Only the missing items; approved unless switched off; sent. _Params:_ Inline JS (5 lines)
  - **Write the message** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `WRITE AND SEND`) [calls `CORE_SUB_54`]: Calls CORE SUB 54 Draft Message. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Message to send** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WRITE AND SEND`): Only the missing items; approved unless switched off; sent. _Params:_ Inline JS (5 lines)
  - **Ask a person?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `WRITE AND SEND`): Only the missing items; approved unless switched off; sent. _Params:_ ={{ $json.ask_person === true }} [true]
  - **Approve** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `gate`, phase: `WRITE AND SEND`) [calls `CORE_SUB_55`]: Calls CORE SUB 55 Approve. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Sends by itself** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `WRITE AND SEND`): Lane node: the owner switched these messages to send without approval. _Params:_ JSON keys: empty
  - **Approved?** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `WRITE AND SEND`): Only the missing items; approved unless switched off; sent. _Params:_ Inline JS (5 lines)
  - **Skip approval** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `WRITE AND SEND`): Lane node: carries the no-approval path along the empty row. _Params:_ JSON keys: empty
  - **Send** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `WRITE AND SEND`) [calls `CORE_SUB_56`]: Calls CORE SUB 56 Send Message. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Save reminder** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE`): Reminder count and time. _Params:_ Inline JS (8 lines)
  - **Save it** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SAVE`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **Ask a person?:** `Yes (True)` → **Approve**; `No (False)` → **Sends by itself**
- **Connections (13):** Write reminder --> Write the message | Write the message --> Message to send | Message to send --> Ask a person? | Ask a person? --[Yes (True)]--> Approve | Ask a person? --[No (False)]--> Sends by itself | Approve --> Approved? | Approved? --> Send | Sends by itself --> Skip approval | Skip approval --> Send | Start --> Write reminder | Send --> Save reminder | Save reminder --> Save it | Save it --> Return

#### `OPS2_SUB_15` — OPS2 SUB 15 Open Project (SUB)
- **Purpose:** Opens the project once the customer's part is complete: the project row and every template task with its owner and due date, kickoff times offered (SAL2 SUB 10), and the owner told.
- **Source JSON:** `autoflow_blueprint/workflows/ops2/OPS2_SUB_15.json` (8 nodes, 7 edges)
- **Data Tables:** `ops_projects`, `ops_tasks`
- **Subworkflows Called:** `CORE_SUB_61`, `CORE_SUB_63`, `SAL2_SUB_10`
- **Credentials:** None required
- **Nodes & Logic (8):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `PROJECT AND TASKS`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Plan the project** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `PROJECT AND TASKS`): The service's task template: each task with its owner (from the team list) and a due date. _Params:_ Inline JS (17 lines)
  - **Save project and tasks** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `PROJECT AND TASKS`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Kickoff request** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `KICKOFF AND OWNER`): Kickoff times offered through SAL2 SUB 10 (approval, then send); the owner is told. _Params:_ Inline JS (4 lines)
  - **Offer kickoff times** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `KICKOFF AND OWNER`) [calls `SAL2_SUB_10`]: Calls SAL2 SUB 10 Offer Slots. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Owner note** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `KICKOFF AND OWNER`): Kickoff times offered through SAL2 SUB 10 (approval, then send); the owner is told. _Params:_ Inline JS (6 lines)
  - **Tell the owner** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `KICKOFF AND OWNER`) [calls `CORE_SUB_61`]: Calls CORE SUB 61 Alert Team. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `KICKOFF AND OWNER`): Ending. The project, its tasks and the kickoff offer. _Params:_ Inline JS (3 lines)
- **Connections (7):** Start --> Plan the project | Plan the project --> Save project and tasks | Save project and tasks --> Kickoff request | Kickoff request --> Offer kickoff times | Offer kickoff times --> Owner note | Owner note --> Tell the owner | Tell the owner --> Return

### System OPS-3: Orders to fulfilment
- **Business Use Case:** Checks payment/COD risk, reserves stock atomically, drafts reorder POs for approval and updates shipping tracking.
- **MAIN Entrypoints (3):** `OPS3_MAIN_01`, `OPS3_MAIN_02`, `OPS3_MAIN_03`
- **SUB Workflows (3):** `OPS3_SUB_10`, `OPS3_SUB_11`, `OPS3_SUB_12`

#### `OPS3_MAIN_01` — OPS3 MAIN 01 New Order (MAIN)
- **Purpose:** Checks each new order (payment or cash-on-delivery risk, stock), places it with a packing task or holds it for a person, and drafts a purchase order for the owner when a SKU reaches its reorder point.
- **Source JSON:** `autoflow_blueprint/workflows/ops3/main/OPS3_MAIN_01.json` (8 nodes, 7 edges)
- **Data Tables:** None
- **Subworkflows Called:** `OPS3_SUB_10`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (8):**
  - **New order** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: ops3-order _Params:_ path: `ops3-order`, method: `POST`
  - **Order form** (`n8n-nodes-base.formTrigger (v2.2)`, role: `trigger`, phase: `TRIGGERS`): Public form. Path: ops3-order-form _Params:_ form: "Enter an order"
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: ops3-main01-test _Params:_ path: `ops3-main01-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run OPS3 SUB 10 Check Order** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `OPS3_SUB_10`]: Calls OPS3 SUB 10 Check Order. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (7):** New order --> Config | Order form --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run OPS3 SUB 10 Check Order

#### `OPS3_MAIN_02` — OPS3 MAIN 02 Shipped (MAIN)
- **Purpose:** The warehouse marks an order shipped with courier and tracking; stock goes down.
- **Source JSON:** `autoflow_blueprint/workflows/ops3/main/OPS3_MAIN_02.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `OPS3_SUB_11`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **Shipped form** (`n8n-nodes-base.formTrigger (v2.2)`, role: `trigger`, phase: `TRIGGERS`): Public form. Path: ops3-shipped _Params:_ form: "Order shipped"
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: ops3-main02-test _Params:_ path: `ops3-main02-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run OPS3 SUB 11 Shipped** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `OPS3_SUB_11`]: Calls OPS3 SUB 11 Shipped. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** Shipped form --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run OPS3 SUB 11 Shipped

#### `OPS3_MAIN_03` — OPS3 MAIN 03 Hold Decision (MAIN)
- **Purpose:** A person releases or cancels a held order.
- **Source JSON:** `autoflow_blueprint/workflows/ops3/main/OPS3_MAIN_03.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `OPS3_SUB_12`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **Hold decision form** (`n8n-nodes-base.formTrigger (v2.2)`, role: `trigger`, phase: `TRIGGERS`): Public form. Path: ops3-hold _Params:_ form: "Held order"
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: ops3-main03-test _Params:_ path: `ops3-main03-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run OPS3 SUB 12 Hold Decision** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `OPS3_SUB_12`]: Calls OPS3 SUB 12 Hold Decision. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** Hold decision form --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run OPS3 SUB 12 Hold Decision

#### `OPS3_SUB_10` — OPS3 SUB 10 Check Order (SUB)
- **Purpose:** Checks one new order: payment, or the cash-on-delivery risk rules; stock for every line, reserved whole or held whole (never below zero). A good order is placed and gets a packing task; a held one goes to a person with the reason. SKUs at their reorder point get a draft purchase order (CORE SUB 64) that the owner approves (CORE SUB 55).
- **Source JSON:** `autoflow_blueprint/workflows/ops3/OPS3_SUB_10.json` (21 nodes, 21 edges)
- **Data Tables:** `ops_orders`, `ops_stock`, `ops_purchase_orders`, `ops_tasks`, `core_run_log`
- **Subworkflows Called:** `CORE_SUB_55`, `CORE_SUB_61`, `CORE_SUB_62`, `CORE_SUB_63`, `CORE_SUB_64`
- **Credentials:** None required
- **Nodes & Logic (21):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `READ`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Read the order** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ`): raw = { order_no, name, email, phone, address, pin, payment: prepaid|cod, payment_status, items: [{ sku, qty, price }], channel } _Params:_ Inline JS (10 lines): raw = { order_no, name, email, phone, address, pin, payment: prepaid|cod, payment_status, items: [{ sku, qty, price }], channel }
  - **Orders** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `READ`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Ask for stock** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ`): The order, earlier orders (for duplicates and returns to origin), stock and open purchase orders. _Params:_ Inline JS (3 lines)
  - **Stock** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `READ`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Ask for purchase orders** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ`): The order, earlier orders (for duplicates and returns to origin), stock and open purchase orders. _Params:_ Inline JS (3 lines)
  - **Purchase orders** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `READ`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Check the order** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHECK`): One order: payment or cash-on-delivery risk, stock for every line (all or nothing), then the reorder points. _Params:_ Inline JS (51 lines): One order: payment or cash-on-delivery risk, stock for every line (all or nothing), then the reorder points.
  - **Any purchase order?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `CHECK`): Payment or the cash-on-delivery rules; stock for every line, reserved whole or held whole; reorder points. _Params:_ ={{ ($json.reorder || []).length > 0 }} [true]
  - **Ask for the document** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `PURCHASE ORDER`): A draft per SKU at its reorder point (CORE SUB 64); the owner approves (CORE SUB 55). _Params:_ Inline JS (8 lines)
  - **Draft the purchase order** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `PURCHASE ORDER`) [calls `CORE_SUB_64`]: Calls CORE SUB 64 Make Document. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Purchase order to approve** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `PURCHASE ORDER`): A draft per SKU at its reorder point (CORE SUB 64); the owner approves (CORE SUB 55). _Params:_ Inline JS (5 lines)
  - **Owner approves** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `gate`, phase: `PURCHASE ORDER`) [calls `CORE_SUB_55`]: Calls CORE SUB 55 Approve. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **No reorder** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `PURCHASE ORDER`): Lane node: no SKU of this order is at its reorder point (or it already has an open purchase order). _Params:_ JSON keys: empty
  - **Plan the writes** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE AND FINISH`): The order, its stock and its packing task; each purchase order as draft, or approved with who approved it. _Params:_ Inline JS (10 lines): The order, its stock and its packing task; each purchase order as draft, or approved with who approved it.
  - **Save** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SAVE AND FINISH`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Held? Tell a person** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE AND FINISH`): Order, stock, packing task and purchase orders saved; a held order goes to a person; result and a run-log row. _Params:_ Inline JS (4 lines)
  - **Alert** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SAVE AND FINISH`) [calls `CORE_SUB_61`]: Calls CORE SUB 61 Alert Team. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE AND FINISH`): Order, stock, packing task and purchase orders saved; a held order goes to a person; result and a run-log row. _Params:_ Inline JS (5 lines)
  - **Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SAVE AND FINISH`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE AND FINISH`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **Any purchase order?:** `Yes (True)` → **Ask for the document**; `No (False)` → **No reorder**
- **Connections (21):** Start --> Read the order | Read the order --> Orders | Orders --> Ask for stock | Ask for stock --> Stock | Stock --> Ask for purchase orders | Ask for purchase orders --> Purchase orders | Purchase orders --> Check the order | Check the order --> Any purchase order? | Any purchase order? --[Yes (True)]--> Ask for the document | Any purchase order? --[No (False)]--> No reorder | Ask for the document --> Draft the purchase order | Draft the purchase order --> Purchase order to approve | Purchase order to approve --> Owner approves | Owner approves --> Plan the writes | No reorder --> Plan the writes | Plan the writes --> Save | Save --> Held? Tell a person | Held? Tell a person --> Alert | Alert --> Build result | Build result --> Write run log | Write run log --> Return

#### `OPS3_SUB_11` — OPS3 SUB 11 Shipped (SUB)
- **Purpose:** The warehouse marks an order shipped with the courier and the tracking link: the order is shipped (SUP-1 can now answer with the tracking), the packing task is done, and the stock goes down (on hand and reserved).
- **Source JSON:** `autoflow_blueprint/workflows/ops3/OPS3_SUB_11.json` (8 nodes, 7 edges)
- **Data Tables:** `ops_orders`, `ops_stock`, `ops_tasks`
- **Subworkflows Called:** `CORE_SUB_63`
- **Credentials:** None required
- **Nodes & Logic (8):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `SHIP`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Read the form** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SHIP`): Placed orders only, with courier and tracking; the packing task is done; stock down. _Params:_ Inline JS (5 lines)
  - **The order** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SHIP`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Ask for stock** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SHIP`): Placed orders only, with courier and tracking; the packing task is done; stock down. _Params:_ Inline JS (3 lines)
  - **Stock** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SHIP`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Plan** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SHIP`): Only a placed order ships, and only with a tracking link. Stock: on hand and reserved both go down by the quantity. _Params:_ Inline JS (14 lines): Only a placed order ships, and only with a tracking link. Stock: on hand and reserved both go down by the quantity.
  - **Save** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SHIP`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SHIP`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Connections (7):** Start --> Read the form | Read the form --> The order | The order --> Ask for stock | Ask for stock --> Stock | Stock --> Plan | Plan --> Save | Save --> Return

#### `OPS3_SUB_12` — OPS3 SUB 12 Hold Decision (SUB)
- **Purpose:** A person settles a held order: release it (stock is reserved if it is there, never below zero) or cancel it.
- **Source JSON:** `autoflow_blueprint/workflows/ops3/OPS3_SUB_12.json` (8 nodes, 7 edges)
- **Data Tables:** `ops_orders`, `ops_stock`, `ops_tasks`
- **Subworkflows Called:** `CORE_SUB_63`
- **Credentials:** None required
- **Nodes & Logic (8):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `DECIDE`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Read the form** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `DECIDE`): Release (stock reserved only if it is there) or cancel a held order. _Params:_ Inline JS (4 lines)
  - **The order** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `DECIDE`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Ask for stock** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `DECIDE`): Release (stock reserved only if it is there) or cancel a held order. _Params:_ Inline JS (3 lines)
  - **Stock** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `DECIDE`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Plan** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `DECIDE`): Release (stock reserved only if it is there) or cancel a held order. _Params:_ Inline JS (15 lines)
  - **Save** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `DECIDE`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `DECIDE`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Connections (7):** Start --> Read the form | Read the form --> The order | The order --> Ask for stock | Ask for stock --> Stock | Stock --> Plan | Plan --> Save | Save --> Return

### System OPS-4: Scheduling and dispatch
- **Business Use Case:** Plans tomorrow's field schedule honoring skills, leave, windows and urgent room, dispatching after approval.
- **MAIN Entrypoints (2):** `OPS4_MAIN_01`, `OPS4_MAIN_02`
- **SUB Workflows (2):** `OPS4_SUB_10`, `OPS4_SUB_11`

#### `OPS4_MAIN_01` — OPS4 MAIN 01 Evening Plan (MAIN)
- **Purpose:** Each evening plans tomorrow's jobs (skill, leave, window, travel, urgent room), shows the dispatcher the plan and the jobs not placed, and after approval sends day sheets and customer windows.
- **Source JSON:** `autoflow_blueprint/workflows/ops4/main/OPS4_MAIN_01.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `OPS4_SUB_10`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **Each evening** (`n8n-nodes-base.scheduleTrigger (v1.2)`, role: `trigger`, phase: `TRIGGERS`): 18:10 every day (instance time zone): plans tomorrow. _Params:_ schedule rule: `{"interval":[{"field":"cronExpression","expression":"10 18 * * *"}]}`
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: ops4-main01-test _Params:_ path: `ops4-main01-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run OPS4 SUB 10 Plan the Day** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `OPS4_SUB_10`]: Calls OPS4 SUB 10 Plan the Day. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** Each evening --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run OPS4 SUB 10 Plan the Day

#### `OPS4_MAIN_02` — OPS4 MAIN 02 Job Done (MAIN)
- **Purpose:** Staff mark a job done, or not done with the reason.
- **Source JSON:** `autoflow_blueprint/workflows/ops4/main/OPS4_MAIN_02.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `OPS4_SUB_11`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **Job done form** (`n8n-nodes-base.formTrigger (v2.2)`, role: `trigger`, phase: `TRIGGERS`): Public form. Path: ops4-done _Params:_ form: "Job done"
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: ops4-main02-test _Params:_ path: `ops4-main02-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run OPS4 SUB 11 Job Done** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `OPS4_SUB_11`]: Calls OPS4 SUB 11 Job Done. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** Job done form --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run OPS4 SUB 11 Job Done

#### `OPS4_SUB_10` — OPS4 SUB 10 Plan the Day (SUB)
- **Purpose:** Plans tomorrow: each job to someone with the skill, not on leave, inside the window, with short travel and urgent room kept; jobs that do not fit are listed with the reason. The dispatcher approves the plan (CORE SUB 55); then the jobs are saved, each person gets their day sheet and each customer their time window (CORE SUB 54, 56).
- **Source JSON:** `autoflow_blueprint/workflows/ops4/OPS4_SUB_10.json` (19 nodes, 18 edges)
- **Data Tables:** `ops_jobs`, `ops_staff`, `core_run_log`
- **Subworkflows Called:** `CORE_SUB_54`, `CORE_SUB_55`, `CORE_SUB_56`, `CORE_SUB_62`, `CORE_SUB_63`
- **Credentials:** None required
- **Nodes & Logic (19):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `PLAN`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Which day?** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `PLAN`): Tomorrow's jobs and the staff; skill, leave, shift, window, travel by PIN, urgent room, most jobs per person. _Params:_ Inline JS (11 lines)
  - **Jobs** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `PLAN`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Ask for staff** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `PLAN`): Tomorrow's jobs and the staff; skill, leave, shift, window, travel by PIN, urgent room, most jobs per person. _Params:_ Inline JS (3 lines)
  - **Staff** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `PLAN`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Make the plan** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `PLAN`): Tomorrow's plan. Jobs in order: priority, then the earliest window, then the longest. Each job goes to the person who _Params:_ Inline JS (53 lines): Tomorrow's plan. Jobs in order: priority, then the earliest window, then the longest. Each job goes to the person who
  - **Dispatcher approves** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `gate`, phase: `APPROVE`) [calls `CORE_SUB_55`]: Calls CORE SUB 55 Approve. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Approved?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `APPROVE`): The dispatcher sees the plan, the jobs not placed with their reasons, and the notices (CORE SUB 55). _Params:_ ={{ ($json.approval || {}).decision === 'approved' }} [true]
  - **Not approved** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `APPROVE`): The dispatcher sees the plan, the jobs not placed with their reasons, and the notices (CORE SUB 55). _Params:_ Inline JS (3 lines)
  - **Not approved: Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `APPROVE`): Ending when the plan is not approved. Nothing saved or sent. _Params:_ Inline JS (2 lines)
  - **Plan the writes** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE AND SEND`): Every job gets its person and time (or the reason it was not placed); then one notice per person and one per customer. _Params:_ Inline JS (9 lines): Every job gets its person and time (or the reason it was not placed); then one notice per person and one per customer.
  - **Save the plan** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SAVE AND SEND`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **One notice each** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE AND SEND`): Jobs saved with person and time; a day sheet per person and a time window per customer (CORE SUB 54, 56). _Params:_ Inline JS (10 lines)
  - **Write the notice** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SAVE AND SEND`) [calls `CORE_SUB_54`]: Calls CORE SUB 54 Draft Message. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Notice to send** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE AND SEND`): The dispatcher's approval of the plan covers these fixed-wording notices (listed in the approval card). _Params:_ Inline JS (4 lines): The dispatcher's approval of the plan covers these fixed-wording notices (listed in the approval card).
  - **Send** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SAVE AND SEND`) [calls `CORE_SUB_56`]: Calls CORE SUB 56 Send Message. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE AND SEND`): Jobs saved with person and time; a day sheet per person and a time window per customer (CORE SUB 54, 56). _Params:_ Inline JS (7 lines)
  - **Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SAVE AND SEND`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE AND SEND`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **Approved?:** `Yes (True)` → **Plan the writes**; `No (False)` → **Not approved**
- **Connections (18):** Start --> Which day? | Which day? --> Jobs | Jobs --> Ask for staff | Ask for staff --> Staff | Staff --> Make the plan | Make the plan --> Dispatcher approves | Dispatcher approves --> Approved? | Approved? --[Yes (True)]--> Plan the writes | Approved? --[No (False)]--> Not approved | Not approved --> Not approved: Return | Plan the writes --> Save the plan | Save the plan --> One notice each | One notice each --> Write the notice | Write the notice --> Notice to send | Notice to send --> Send | Send --> Build result | Build result --> Write run log | Write run log --> Return

#### `OPS4_SUB_11` — OPS4 SUB 11 Job Done (SUB)
- **Purpose:** A staff member marks a job done, or not done with the reason (the dispatcher is told).
- **Source JSON:** `autoflow_blueprint/workflows/ops4/OPS4_SUB_11.json` (5 nodes, 4 edges)
- **Data Tables:** `ops_jobs`
- **Subworkflows Called:** `CORE_SUB_61`, `CORE_SUB_63`
- **Credentials:** None required
- **Nodes & Logic (5):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `DONE`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Read the form** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `DONE`): Done, or not done with the reason for the dispatcher. _Params:_ Inline JS (6 lines)
  - **Save** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `DONE`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Tell the dispatcher** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `DONE`) [calls `CORE_SUB_61`]: Calls CORE SUB 61 Alert Team. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `DONE`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Connections (4):** Start --> Read the form | Read the form --> Save | Save --> Tell the dispatcher | Tell the dispatcher --> Return

### System OPS-5: Hiring shortlist
- **Business Use Case:** Strips identity lines, checks must-haves by rules, scores nice-to-haves with verified CV quotes and gates data erasure.
- **MAIN Entrypoints (4):** `OPS5_MAIN_01`, `OPS5_MAIN_02`, `OPS5_MAIN_03`, `OPS5_MAIN_04`
- **SUB Workflows (4):** `OPS5_SUB_10`, `OPS5_SUB_11`, `OPS5_SUB_12`, `OPS5_SUB_13`

#### `OPS5_MAIN_01` — OPS5 MAIN 01 Application (MAIN)
- **Purpose:** Reads each application without the identity lines, checks the must-haves, scores the nice-to-haves with quotes from the CV, saves the candidate and sends an approved 'we received it'.
- **Source JSON:** `autoflow_blueprint/workflows/ops5/main/OPS5_MAIN_01.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `OPS5_SUB_10`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **Application form** (`n8n-nodes-base.formTrigger (v2.2)`, role: `trigger`, phase: `TRIGGERS`): Public form. Path: ops5-apply _Params:_ form: "Apply for a job"
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: ops5-main01-test _Params:_ path: `ops5-main01-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run OPS5 SUB 10 Screen Candidate** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `OPS5_SUB_10`]: Calls OPS5 SUB 10 Screen Candidate. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** Application form --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run OPS5 SUB 10 Screen Candidate

#### `OPS5_MAIN_02` — OPS5 MAIN 02 Shortlist (MAIN)
- **Purpose:** Sends the hiring manager a role's ranked list with the evidence.
- **Source JSON:** `autoflow_blueprint/workflows/ops5/main/OPS5_MAIN_02.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `OPS5_SUB_11`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **Shortlist form** (`n8n-nodes-base.formTrigger (v2.2)`, role: `trigger`, phase: `TRIGGERS`): Public form. Path: ops5-shortlist _Params:_ form: "Ranked list"
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: ops5-main02-test _Params:_ path: `ops5-main02-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run OPS5 SUB 11 Ranked List** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `OPS5_SUB_11`]: Calls OPS5 SUB 11 Ranked List. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** Shortlist form --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run OPS5 SUB 11 Ranked List

#### `OPS5_MAIN_03` — OPS5 MAIN 03 Decision (MAIN)
- **Purpose:** Invitations for the shortlist and regrets for everyone else, each approved.
- **Source JSON:** `autoflow_blueprint/workflows/ops5/main/OPS5_MAIN_03.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `OPS5_SUB_12`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **Decision form** (`n8n-nodes-base.formTrigger (v2.2)`, role: `trigger`, phase: `TRIGGERS`): Public form. Path: ops5-decide _Params:_ form: "Shortlist decision"
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: ops5-main03-test _Params:_ path: `ops5-main03-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run OPS5 SUB 12 Decision** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `OPS5_SUB_12`]: Calls OPS5 SUB 12 Decision. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** Decision form --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run OPS5 SUB 12 Decision

#### `OPS5_MAIN_04` — OPS5 MAIN 04 Retention (MAIN)
- **Purpose:** Nightly: asks a person to approve erasing candidates past their delete date.
- **Source JSON:** `autoflow_blueprint/workflows/ops5/main/OPS5_MAIN_04.json` (7 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `OPS5_SUB_13`
- **Credentials:** Header Auth 'AutoFlow Test Key' on the test webhook
- **Nodes & Logic (7):**
  - **Each night** (`n8n-nodes-base.scheduleTrigger (v1.2)`, role: `trigger`, phase: `TRIGGERS`): 02:25 every night. _Params:_ schedule rule: `{"interval":[{"field":"cronExpression","expression":"25 2 * * *"}]}`
  - **Test webhook** (`n8n-nodes-base.webhook (v2)`, role: `trigger`, phase: `TRIGGERS`): Credential: Header Auth named 'AutoFlow Test Key'. Path: ops5-main04-test _Params:_ path: `ops5-main04-test`, method: `POST`
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `SETTINGS AND SAFETY`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Kill switch on?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ ={{ $json.settings.kill_switch }} [true]
  - **Stopped by kill switch** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SETTINGS AND SAFETY`): Loads every setting. Stops here if the kill switch is on. _Params:_ JSON keys: empty
  - **Build context** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `HAND OVER`): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock. _Params:_ Inline JS (19 lines): Builds the context every run carries. raw = what the trigger received. In test mode raw.now sets the clock.
  - **Run OPS5 SUB 13 Retention** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `HAND OVER`) [calls `OPS5_SUB_13`]: Calls OPS5 SUB 13 Retention. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
- **Decision Branches:**
  - **Kill switch on?:** `Yes (True)` → **Stopped by kill switch**; `No (False)` → **Build context**
- **Connections (6):** Each night --> Config | Test webhook --> Config | Config --> Kill switch on? | Kill switch on? --[Yes (True)]--> Stopped by kill switch | Kill switch on? --[No (False)]--> Build context | Build context --> Run OPS5 SUB 13 Retention

#### `OPS5_SUB_10` — OPS5 SUB 10 Screen Candidate (SUB)
- **Purpose:** Reads one application: takes out name, contact, gender, age and college lines, checks the must-haves by rules (unknown goes to a person, never a knock-out), finds nice-to-haves by the rubric's words, asks the model only about the rest and keeps only points with a quote that is really in the CV, saves the candidate with a delete date, and sends the 'we received it' message after approval.
- **Source JSON:** `autoflow_blueprint/workflows/ops5/OPS5_SUB_10.json` (24 nodes, 25 edges)
- **Data Tables:** `ops_candidates`, `core_run_log`
- **Subworkflows Called:** `CORE_SUB_50`, `CORE_SUB_54`, `CORE_SUB_55`, `CORE_SUB_56`, `CORE_SUB_62`, `CORE_SUB_63`
- **Credentials:** None required
- **Nodes & Logic (24):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `CV TEXT`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Is there a CV file?** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CV TEXT`): The form gives the CV as a file; only its text is used and kept (the file itself is not stored). _Params:_ Inline JS (4 lines): The form gives the CV as a file; only its text is used and kept (the file itself is not stored).
  - **CV file?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `CV TEXT`): The CV's text from the PDF (the file is not kept), or cv_text in the request. _Params:_ ={{ $json.has_cv_file }} [true]
  - **Take the CV text** (`n8n-nodes-base.extractFromFile (v1)`, role: `logic`, phase: `CV TEXT`): PDF text. A scan gives no text: the application is refused as 'no readable CV text' and a person looks. _Params:_ JSON keys: operation, binaryPropertyName, options
  - **CV text in the request** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `CV TEXT`): Lane node: test mode or another tool sends cv_text. _Params:_ JSON keys: empty
  - **CV text in** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CV TEXT`): The CV's text from the PDF (the file is not kept), or cv_text in the request. _Params:_ Inline JS (3 lines)
  - **Read the application** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ`): Identity out, must-haves by rules, nice-to-haves by the rubric's words with the line that proves each one. _Params:_ Inline JS (48 lines): Identity out, must-haves by rules, nice-to-haves by the rubric's words with the line that proves each one.
  - **Application usable?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `READ`): Identity lines out; must-haves by rules; nice-to-haves by the rubric's words. No consent or no CV: stop (bottom row). _Params:_ ={{ !$json.stop }} [true]
  - **Not usable** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ`): Identity lines out; must-haves by rules; nice-to-haves by the rubric's words. No consent or no CV: stop (bottom row). _Params:_ Inline JS (2 lines)
  - **Not usable: Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ`): Ending: no consent, unknown role or no CV text. Nothing saved. _Params:_ Inline JS (2 lines)
  - **Ask the model?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `EVIDENCE`): The model (CORE SUB 50) only for points the words missed; a point counts only with a quote found in the CV. _Params:_ ={{ $json.need_model }} [true]
  - **Ask the model** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `EVIDENCE`) [calls `CORE_SUB_50`]: Calls CORE SUB 50 LLM Call. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Words found all** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `EVIDENCE`): Lane node: the rubric's words found every nice-to-have, or none are left to ask about. _Params:_ JSON keys: empty
  - **Score with evidence** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `EVIDENCE`): Identity out, must-haves by rules, nice-to-haves by the rubric's words with the line that proves each one. _Params:_ Inline JS (52 lines): Identity out, must-haves by rules, nice-to-haves by the rubric's words with the line that proves each one.
  - **Write the message** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ACKNOWLEDGE AND SAVE`) [calls `CORE_SUB_54`]: Calls CORE SUB 54 Draft Message. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Message to approve** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ACKNOWLEDGE AND SAVE`): 'We received it' after approval (CORE SUB 54, 55, 56); the candidate saved with a delete date. _Params:_ Inline JS (3 lines)
  - **Approve** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `gate`, phase: `ACKNOWLEDGE AND SAVE`) [calls `CORE_SUB_55`]: Calls CORE SUB 55 Approve. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Approved?** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ACKNOWLEDGE AND SAVE`): 'We received it' after approval (CORE SUB 54, 55, 56); the candidate saved with a delete date. _Params:_ Inline JS (4 lines)
  - **Send** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ACKNOWLEDGE AND SAVE`) [calls `CORE_SUB_56`]: Calls CORE SUB 56 Send Message. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Save the candidate** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ACKNOWLEDGE AND SAVE`): 'We received it' after approval (CORE SUB 54, 55, 56); the candidate saved with a delete date. _Params:_ Inline JS (5 lines)
  - **Save** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ACKNOWLEDGE AND SAVE`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Build result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ACKNOWLEDGE AND SAVE`): 'We received it' after approval (CORE SUB 54, 55, 56); the candidate saved with a delete date. _Params:_ Inline JS (2 lines)
  - **Write run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ACKNOWLEDGE AND SAVE`) [calls `CORE_SUB_62`]: Calls CORE SUB 62 Write Run Log. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ACKNOWLEDGE AND SAVE`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **CV file?:** `Yes (True)` → **Take the CV text**; `No (False)` → **CV text in the request**
  - **Application usable?:** `Yes (True)` → **Ask the model?**; `No (False)` → **Not usable**
  - **Ask the model?:** `Yes (True)` → **Ask the model**; `No (False)` → **Words found all**
- **Connections (25):** Start --> Is there a CV file? | Is there a CV file? --> CV file? | CV file? --[Yes (True)]--> Take the CV text | CV file? --[No (False)]--> CV text in the request | Take the CV text --> CV text in | CV text in --> Read the application | CV text in the request --> Read the application | Read the application --> Application usable? | Application usable? --[Yes (True)]--> Ask the model? | Application usable? --[No (False)]--> Not usable | Not usable --> Not usable: Return | Ask the model? --[Yes (True)]--> Ask the model | Ask the model? --[No (False)]--> Words found all | Ask the model --> Score with evidence | Words found all --> Score with evidence | Score with evidence --> Write the message | Write the message --> Message to approve | Message to approve --> Approve | Approve --> Approved? | Approved? --> Send | Send --> Save the candidate | Save the candidate --> Save | Save --> Build result | Build result --> Write run log | Write run log --> Return

#### `OPS5_SUB_11` — OPS5 SUB 11 Ranked List (SUB)
- **Purpose:** Sends the hiring manager one role's ranked list: candidates who meet every must-have, by score, each with the quotes that earned the points; then those to check by hand; then how many were not a fit. The manager decides.
- **Source JSON:** `autoflow_blueprint/workflows/ops5/OPS5_SUB_11.json` (6 nodes, 5 edges)
- **Data Tables:** `ops_candidates`
- **Subworkflows Called:** `CORE_SUB_61`, `CORE_SUB_63`
- **Credentials:** None required
- **Nodes & Logic (6):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `RANK`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Ask for candidates** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `RANK`): Must-haves met, by score, with the quotes; then those to check; then the count not a fit. _Params:_ Inline JS (3 lines)
  - **Candidates** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `RANK`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Rank** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `RANK`): Must-haves met, by score, with the quotes; then those to check; then the count not a fit. _Params:_ Inline JS (9 lines)
  - **Tell the manager** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `RANK`) [calls `CORE_SUB_61`]: Calls CORE SUB 61 Alert Team. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `RANK`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Connections (5):** Start --> Ask for candidates | Ask for candidates --> Candidates | Candidates --> Rank | Rank --> Tell the manager | Tell the manager --> Return

#### `OPS5_SUB_12` — OPS5 SUB 12 Decision (SUB)
- **Purpose:** The manager names the shortlist for a role: those candidates get an invitation, every other applicant a regret; each message is approved by a person (CORE SUB 55) before it goes.
- **Source JSON:** `autoflow_blueprint/workflows/ops5/OPS5_SUB_12.json` (12 nodes, 11 edges)
- **Data Tables:** `ops_candidates`
- **Subworkflows Called:** `CORE_SUB_54`, `CORE_SUB_55`, `CORE_SUB_56`, `CORE_SUB_63`
- **Credentials:** None required
- **Nodes & Logic (12):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `DECIDE AND TELL`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Ask for candidates** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `DECIDE AND TELL`): Invitations for the shortlist, regrets for everyone else; each message approved by a person. _Params:_ Inline JS (4 lines)
  - **Candidates** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `DECIDE AND TELL`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **One message each** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `DECIDE AND TELL`): Invitations for the shortlist, regrets for everyone else; each message approved by a person. _Params:_ Inline JS (6 lines)
  - **Write the message** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `DECIDE AND TELL`) [calls `CORE_SUB_54`]: Calls CORE SUB 54 Draft Message. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Message to approve** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `DECIDE AND TELL`): Invitations for the shortlist, regrets for everyone else; each message approved by a person. _Params:_ Inline JS (3 lines)
  - **Approve** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `gate`, phase: `DECIDE AND TELL`) [calls `CORE_SUB_55`]: Calls CORE SUB 55 Approve. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Approved?** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `DECIDE AND TELL`): Invitations for the shortlist, regrets for everyone else; each message approved by a person. _Params:_ Inline JS (4 lines)
  - **Send** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `DECIDE AND TELL`) [calls `CORE_SUB_56`]: Calls CORE SUB 56 Send Message. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Save the decision** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `DECIDE AND TELL`): Invitations for the shortlist, regrets for everyone else; each message approved by a person. _Params:_ Inline JS (4 lines)
  - **Save** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `DECIDE AND TELL`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `DECIDE AND TELL`): Ending. ctx.result. _Params:_ Inline JS (5 lines)
- **Connections (11):** Start --> Ask for candidates | Ask for candidates --> Candidates | Candidates --> One message each | One message each --> Write the message | Write the message --> Message to approve | Message to approve --> Approve | Approve --> Approved? | Approved? --> Send | Send --> Save the decision | Save the decision --> Save | Save --> Return

#### `OPS5_SUB_13` — OPS5 SUB 13 Retention (SUB)
- **Purpose:** Finds candidates past their delete date and asks a person to approve erasing them (CORE SUB 55). Only after a yes are their name, contact, CV text and evidence blanked; the row keeps the role, the decision and the dates.
- **Source JSON:** `autoflow_blueprint/workflows/ops5/OPS5_SUB_13.json` (11 nodes, 10 edges)
- **Data Tables:** `ops_candidates`
- **Subworkflows Called:** `CORE_SUB_55`, `CORE_SUB_63`
- **Credentials:** None required
- **Nodes & Logic (11):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `ERASE AFTER A YES`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Ask for candidates** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ERASE AFTER A YES`): Past the delete date: a person approves; then personal data is blanked. _Params:_ Inline JS (2 lines)
  - **Candidates** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ERASE AFTER A YES`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Past the date** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ERASE AFTER A YES`): Past the delete date: a person approves; then personal data is blanked. _Params:_ Inline JS (5 lines)
  - **Anyone due?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `ERASE AFTER A YES`): Past the delete date: a person approves; then personal data is blanked. _Params:_ ={{ $json.due.length > 0 }} [true]
  - **Person approves** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `gate`, phase: `ERASE AFTER A YES`) [calls `CORE_SUB_55`]: Calls CORE SUB 55 Approve. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Nobody due** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `ERASE AFTER A YES`): Lane node: nobody is past the delete date. _Params:_ JSON keys: empty
  - **Plan** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ERASE AFTER A YES`): Past the delete date: a person approves; then personal data is blanked. _Params:_ Inline JS (6 lines)
  - **Nobody: Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ERASE AFTER A YES`): Ending when nobody is due. _Params:_ Inline JS (2 lines)
  - **Save** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ERASE AFTER A YES`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ERASE AFTER A YES`): Ending. ctx.result. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **Anyone due?:** `Yes (True)` → **Person approves**; `No (False)` → **Nobody due**
- **Connections (10):** Start --> Ask for candidates | Ask for candidates --> Candidates | Candidates --> Past the date | Past the date --> Anyone due? | Anyone due? --[Yes (True)]--> Person approves | Anyone due? --[No (False)]--> Nobody due | Person approves --> Plan | Plan --> Save | Save --> Return | Nobody due --> Nobody: Return

## Shared CORE Layer (22 Workflows)

#### `CORE_MAIN_01` — CORE MAIN 01 Error Alert (MAIN)
- **Purpose:** Runs when any AutoFlow workflow fails. Tells the team which workflow and which step failed, with a link to the run.
- **Source JSON:** `autoflow_blueprint/workflows/core/CORE_MAIN_01.json` (5 nodes, 4 edges)
- **Data Tables:** None
- **Subworkflows Called:** `CORE_SUB_61`
- **Credentials:** Uses CORE SUB 61 credentials
- **Nodes & Logic (5):**
  - **Error Trigger** (`n8n-nodes-base.errorTrigger (v1)`, role: `trigger`, phase: `CATCH THE FAILURE`): Set as the error workflow on every AutoFlow MAIN (install.py does this). Never on a SUB. _Params:_ JSON keys: empty
  - **Config** (`n8n-nodes-base.set (v3.4)`, role: `logic`, phase: `CATCH THE FAILURE`): All settings for this workflow. Change values here, nowhere else. _Params:_ Set node parameters in JSON
  - **Describe the failure** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `TELL THE TEAM`): Names the workflow, the step and the error, with a link to the run. _Params:_ Inline JS (7 lines): Never report a failure of the alert path itself. That is how an error loop starts.
  - **Alert the team** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `TELL THE TEAM`) [calls `CORE_SUB_61`]: Calls CORE SUB 61 Alert Team. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Was the team told?** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `TELL THE TEAM`): An error alert that reached nobody must not look like a success. This run ends red, so the failure shows in the executions list. _Params:_ Inline JS (8 lines): An error alert that reached nobody must not look like a success. This run ends red, so the failure shows in the executions list.
- **Connections (4):** Error Trigger --> Config | Config --> Describe the failure | Describe the failure --> Alert the team | Alert the team --> Was the team told?

#### `CORE_SUB_50` — CORE SUB 50 LLM Call (SUB)
- **Purpose:** Sends one prompt to the AI model named in settings.ai and returns the answer as text and, if asked, as JSON. MAIN: OpenAI-compatible without a key (Ollama on the laptop). ALT: OpenAI-compatible with a key (OpenRouter, OpenAI, Groq) and Anthropic.
- **Source JSON:** `autoflow_blueprint/workflows/core/CORE_SUB_50.json` (7 nodes, 9 edges)
- **Data Tables:** None
- **Subworkflows Called:** None
- **Credentials:** httpHeaderAuth: 'AutoFlow AI Key' (Authorization: Bearer <key>) for ALT keyed; httpHeaderAuth: 'AutoFlow Anthropic Key' (x-api-key: <key>) for ALT Anthropic
- **Nodes & Logic (7):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `BUILD REQUEST`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Build request** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `BUILD REQUEST`): Builds one AI request per item. Reads settings.ai and llm_request from the context. _Params:_ Inline JS (30 lines): Builds one AI request per item. Reads settings.ai and llm_request from the context.
  - **Which AI route?** (`n8n-nodes-base.switch (v3.2)`, role: `decision`, phase: `BUILD REQUEST`): Reads settings.ai and the prompt. Picks the route. _Params:_ main_no_key: ={{ $json.route }} == main_no_key | alt_with_key: ={{ $json.route }} == alt_with_key | alt_anthropic: ={{ $json.route }} == alt_anthropic
  - **MAIN: Call local model** (`n8n-nodes-base.httpRequest (v4.2)`, role: `io`, phase: `CALL THE MODEL`): MAIN. OpenAI-compatible endpoint with no key, for example Ollama at http://<host>:11434/v1. _Params:_ POST ={{ $json.url }}
  - **ALT: Call model with key** (`n8n-nodes-base.httpRequest (v4.2)`, role: `io`, phase: `CALL THE MODEL`): ALT. Credential: Header Auth 'AutoFlow AI Key' = Authorization: Bearer <key>. OpenRouter, OpenAI, Groq. _Params:_ POST ={{ $json.url }}
  - **ALT: Call Anthropic** (`n8n-nodes-base.httpRequest (v4.2)`, role: `io`, phase: `CALL THE MODEL`): ALT. Credential: Header Auth 'AutoFlow Anthropic Key' = x-api-key: <key>. _Params:_ POST ={{ $json.url }}
  - **Read answer** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ THE ANSWER`): Turns any provider's answer into one shape: ctx.llm = { ok, text, data, error, provider, model_used, usage, ms }. _Params:_ Inline JS (30 lines): Turns any provider's answer into one shape: ctx.llm = { ok, text, data, error, provider, model_used, usage, ms }.
- **Decision Branches:**
  - **Which AI route?:** `main_no_key` → **MAIN: Call local model**; `alt_with_key` → **ALT: Call model with key**; `alt_anthropic` → **ALT: Call Anthropic**; `Fallback` → **MAIN: Call local model**
- **Connections (9):** Start --> Build request | Build request --> Which AI route? | Which AI route? --[main_no_key]--> MAIN: Call local model | Which AI route? --[alt_with_key]--> ALT: Call model with key | Which AI route? --[alt_anthropic]--> ALT: Call Anthropic | Which AI route? --[Fallback]--> MAIN: Call local model | MAIN: Call local model --> Read answer | ALT: Call model with key --> Read answer | ALT: Call Anthropic --> Read answer

#### `CORE_SUB_51` — CORE SUB 51 Normalize Message (SUB)
- **Purpose:** Turns a message from any channel into one common shape, ctx.message. MAIN: web form. ALT: email, WhatsApp, Telegram, any other webhook. A new channel = one new reader here.
- **Source JSON:** `autoflow_blueprint/workflows/core/CORE_SUB_51.json` (8 nodes, 11 edges)
- **Data Tables:** None
- **Subworkflows Called:** None
- **Credentials:** None required
- **Nodes & Logic (8):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `PICK THE READER`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Which channel?** (`n8n-nodes-base.switch (v3.2)`, role: `decision`, phase: `PICK THE READER`): Looks at ctx.channel and sends the message to its reader. _Params:_ form: ={{ $json.channel }} == form | email: ={{ $json.channel }} == email | whatsapp: ={{ $json.channel }} == whatsapp | telegram: ={{ $json.channel }} == telegram
  - **MAIN: Read form** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ THE MESSAGE`): MAIN: form. ALT: email, WhatsApp, Telegram, any webhook. Each makes ctx.message. _Params:_ Inline JS (13 lines)
  - **ALT: Read email** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ THE MESSAGE`): MAIN: form. ALT: email, WhatsApp, Telegram, any webhook. Each makes ctx.message. _Params:_ Inline JS (19 lines)
  - **ALT: Read WhatsApp** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ THE MESSAGE`): MAIN: form. ALT: email, WhatsApp, Telegram, any webhook. Each makes ctx.message. _Params:_ Inline JS (14 lines)
  - **ALT: Read Telegram** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ THE MESSAGE`): MAIN: form. ALT: email, WhatsApp, Telegram, any webhook. Each makes ctx.message. _Params:_ Inline JS (13 lines)
  - **ALT: Read any webhook** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ THE MESSAGE`): MAIN: form. ALT: email, WhatsApp, Telegram, any webhook. Each makes ctx.message. _Params:_ Inline JS (15 lines): Generic JSON: website forms, CRMs, ad lead forms, the demo replay script.
  - **Check and return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHECK AND RETURN`): Same checks for every channel. Adds record_id and a list of problems. _Params:_ Inline JS (16 lines): Same checks for every channel. Adds record_id and a list of problems.
- **Decision Branches:**
  - **Which channel?:** `form` → **MAIN: Read form**; `email` → **ALT: Read email**; `whatsapp` → **ALT: Read WhatsApp**; `telegram` → **ALT: Read Telegram**; `Fallback` → **ALT: Read any webhook**
- **Connections (11):** Start --> Which channel? | Which channel? --[form]--> MAIN: Read form | Which channel? --[email]--> ALT: Read email | Which channel? --[whatsapp]--> ALT: Read WhatsApp | Which channel? --[telegram]--> ALT: Read Telegram | Which channel? --[Fallback]--> ALT: Read any webhook | MAIN: Read form --> Check and return | ALT: Read email --> Check and return | ALT: Read WhatsApp --> Check and return | ALT: Read Telegram --> Check and return | ALT: Read any webhook --> Check and return

#### `CORE_SUB_52` — CORE SUB 52 Match and Save Record (SUB)
- **Purpose:** Finds the person by email, then phone, then handle. Updates them or adds them. Saves the message against them. Tells the caller if this is a new lead, a follow-up or an existing customer.
- **Source JSON:** `autoflow_blueprint/workflows/core/CORE_SUB_52.json` (8 nodes, 7 edges)
- **Data Tables:** `leads (any pillar)`, `messages table named in match_request`
- **Subworkflows Called:** `CORE_SUB_63`
- **Credentials:** None required
- **Nodes & Logic (8):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `FIND THE PERSON`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Build match keys** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `FIND THE PERSON`): ctx.match_request = { people_table: 'leads', messages_table: 'enquiries', follow_up_days: 14 } _Params:_ Inline JS (10 lines): ctx.match_request = { people_table: 'leads', messages_table: 'enquiries', follow_up_days: 14 }
  - **Find the person** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `FIND THE PERSON`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **New or existing?** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE THE PERSON`): New person: adds them. Known person: updates last contact. Flags follow-up or customer. _Params:_ Inline JS (25 lines)
  - **Save the person** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SAVE THE PERSON`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Message row** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE THE MESSAGE`): Adds one row for this message, linked to the person. _Params:_ Inline JS (10 lines)
  - **Save the message** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `SAVE THE MESSAGE`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE THE MESSAGE`): Adds one row for this message, linked to the person. _Params:_ Inline JS (2 lines)
- **Connections (7):** Start --> Build match keys | Build match keys --> Find the person | Find the person --> New or existing? | New or existing? --> Save the person | Save the person --> Message row | Message row --> Save the message | Save the message --> Return result

#### `CORE_SUB_53` — CORE SUB 53 Classify Message (SUB)
- **Purpose:** Gives a message its labels: intent, urgency, service, missing details. Fixed rules decide the clear cases (spam, auto-reply, known customer, follow-up). The AI model decides the rest. Bad AI answers fall back safely.
- **Source JSON:** `autoflow_blueprint/workflows/core/CORE_SUB_53.json` (8 nodes, 8 edges)
- **Data Tables:** None
- **Subworkflows Called:** `CORE_SUB_50`
- **Credentials:** None required
- **Nodes & Logic (8):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `RULE CHECKS`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Rule checks** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `RULE CHECKS`): Finds a service by its own words in a text. Half of the service's words must be there, and one service must clearly win. _Params:_ Inline JS (42 lines): Finds a service by its own words in a text. Half of the service's words must be there, and one service must clearly win.
  - **Decided by rules?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `RULE CHECKS`): Spam, auto-reply, known customer and follow-up are decided by fixed rules. _Params:_ ={{ $json.classification.decided }} [true]
  - **Build prompt** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ASK THE MODEL`): Builds a prompt from the services list and asks the model for labels. _Params:_ Inline JS (20 lines): The model is asked what the message GIVES, with the exact words. The check step works out what is missing.
  - **Skip: already decided** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `ASK THE MODEL`): Lane node: carries rule-decided messages past the model. _Params:_ JSON keys: empty
  - **Ask the model** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ASK THE MODEL`) [calls `CORE_SUB_50`]: Calls CORE SUB 50 LLM Call. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Check answer** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHECK AND RETURN`): Finds a service by its own words in a text. Half of the service's words must be there, and one service must clearly win. _Params:_ Inline JS (103 lines): Finds a service by its own words in a text. Half of the service's words must be there, and one service must clearly win.
  - **Return result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHECK AND RETURN`): Keeps only allowed labels. Falls back to 'unknown' if the model failed. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **Decided by rules?:** `Yes (True)` → **Skip: already decided**; `No (False)` → **Build prompt**
- **Connections (8):** Start --> Rule checks | Rule checks --> Decided by rules? | Decided by rules? --[Yes (True)]--> Skip: already decided | Decided by rules? --[No (False)]--> Build prompt | Skip: already decided --> Return result | Build prompt --> Ask the model | Ask the model --> Check answer | Check answer --> Return result

#### `CORE_SUB_54` — CORE SUB 54 Draft Message (SUB)
- **Purpose:** Writes a message (reply, follow-up, reminder) in the business's voice. Checks its own draft for prices, advice and promises. Uses a fixed template when the model fails, so a reply always exists.
- **Source JSON:** `autoflow_blueprint/workflows/core/CORE_SUB_54.json` (6 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `CORE_SUB_50`
- **Credentials:** None required
- **Nodes & Logic (6):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `BUILD PROMPT`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Build prompt** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `BUILD PROMPT`): ctx.draft_request = { purpose, to_name, ask_for: [labels], context, max_words } _Params:_ Inline JS (21 lines): ctx.draft_request = { purpose, to_name, ask_for: [labels], context, max_words }
  - **Template only?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `BUILD PROMPT`): True for a price or advice question: the fixed template writes the reply, so the model is not called. _Params:_ ={{ ($json.draft_request || {}).template_only === true }} [true]
  - **Ask the model** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ASK THE MODEL`) [calls `CORE_SUB_50`]: Calls CORE SUB 50 LLM Call. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Skip the model** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `ASK THE MODEL`): Lane node: template-only replies go straight to the check step. _Params:_ JSON keys: empty
  - **Check draft** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHECK THE DRAFT`): Risk check on the draft. Any hit = a person must approve before it is sent. _Params:_ Inline JS (81 lines): Risk check on the draft. Any hit = a person must approve before it is sent.
- **Decision Branches:**
  - **Template only?:** `Yes (True)` → **Skip the model**; `No (False)` → **Ask the model**
- **Connections (6):** Start --> Build prompt | Build prompt --> Template only? | Template only? --[Yes (True)]--> Skip the model | Template only? --[No (False)]--> Ask the model | Skip the model --> Check draft | Ask the model --> Check draft

#### `CORE_SUB_55` — CORE SUB 55 Approve (SUB)
- **Purpose:** Asks a named person to approve, edit or reject a draft. The link opens a small n8n form, so it works from any chat app. Sends one reminder if nobody answers. Test mode approves automatically for replays.
- **Source JSON:** `autoflow_blueprint/workflows/core/CORE_SUB_55.json` (15 nodes, 14 edges)
- **Data Tables:** None
- **Subworkflows Called:** `CORE_SUB_61`
- **Credentials:** None required
- **Nodes & Logic (15):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `TEST OR REAL?`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Test mode?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `TEST OR REAL?`): In test mode the decision is automatic, so a dataset can be replayed. _Params:_ ={{ $json.test_mode === true || $json.settings.test_mode === true }} [true]
  - **Auto decision for tests** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `TEST OR REAL?`): In test mode the decision is automatic, so a dataset can be replayed. _Params:_ Inline JS (3 lines)
  - **Return (test)** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `TEST OR REAL?`): Ending. Gives back ctx with ctx.approval = approved, rejected or timed_out. _Params:_ Inline JS (2 lines)
  - **Build approval card** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ASK THE APPROVER`): Sends the draft and a form link to the approver, then waits. Ends here if they answer in time. _Params:_ Inline JS (8 lines)
  - **Send card to approver** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ASK THE APPROVER`) [calls `CORE_SUB_61`]: Calls CORE SUB 61 Alert Team. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Wait for decision** (`n8n-nodes-base.wait (v1.1)`, role: `gate`, phase: `ASK THE APPROVER`): Stops here until the approver opens the link and decides, or time runs out. _Params:_ Wait resume: form
  - **Read decision** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ASK THE APPROVER`): Sends the draft and a form link to the approver, then waits. Ends here if they answer in time. _Params:_ Inline JS (8 lines)
  - **Timed out?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `ASK THE APPROVER`): Sends the draft and a form link to the approver, then waits. Ends here if they answer in time. _Params:_ ={{ $json.approval.decision }} [equals] timed_out
  - **Return decision** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ASK THE APPROVER`): Ending. Gives back ctx with ctx.approval = approved, rejected or timed_out. _Params:_ Inline JS (2 lines)
  - **Build reminder** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `REMIND ONCE`): If nobody answered, sends one reminder, waits longer, then ends with the final answer. _Params:_ Inline JS (3 lines)
  - **Send reminder** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `REMIND ONCE`) [calls `CORE_SUB_61`]: Calls CORE SUB 61 Alert Team. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Wait again** (`n8n-nodes-base.wait (v1.1)`, role: `gate`, phase: `REMIND ONCE`): Stops here until the approver opens the link and decides, or time runs out. _Params:_ Wait resume: form
  - **Read final decision** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `REMIND ONCE`): If nobody answered, sends one reminder, waits longer, then ends with the final answer. _Params:_ Inline JS (7 lines)
  - **Return final** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `REMIND ONCE`): Ending. Gives back ctx with ctx.approval = approved, rejected or timed_out. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **Test mode?:** `Yes (True)` → **Auto decision for tests**; `No (False)` → **Build approval card**
  - **Timed out?:** `Yes (True)` → **Build reminder**; `No (False)` → **Return decision**
- **Connections (14):** Start --> Test mode? | Test mode? --[Yes (True)]--> Auto decision for tests | Test mode? --[No (False)]--> Build approval card | Auto decision for tests --> Return (test) | Build approval card --> Send card to approver | Send card to approver --> Wait for decision | Wait for decision --> Read decision | Read decision --> Timed out? | Timed out? --[Yes (True)]--> Build reminder | Timed out? --[No (False)]--> Return decision | Build reminder --> Send reminder | Send reminder --> Wait again | Wait again --> Read final decision | Read final decision --> Return final

#### `CORE_SUB_56` — CORE SUB 56 Send Message (SUB)
- **Purpose:** Sends ctx.outbound on its channel. Checks the kill switch, dry run, test mode and blocked domains itself, so no caller can skip them. MAIN: email (SMTP). ALT: WhatsApp Cloud API, SMS API, Telegram, webhook.
- **Source JSON:** `autoflow_blueprint/workflows/core/CORE_SUB_56.json` (11 nodes, 15 edges)
- **Data Tables:** None
- **Subworkflows Called:** None
- **Credentials:** MAIN SMTP; ALT Header Auth 'AutoFlow WhatsApp Token' (Authorization: Bearer); ALT Header Auth 'AutoFlow SMS Key'; ALT Telegram bot; ALT Header Auth 'AutoFlow Send Webhook'
- **Nodes & Logic (11):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `CHECK SWITCHES`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Check switches** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHECK SWITCHES`): ctx.outbound = { channel, to, subject, text, cancelled } _Params:_ Inline JS (19 lines): ctx.outbound = { channel, to, subject, text, cancelled }
  - **Send for real?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `CHECK SWITCHES`): Kill switch, dry run, test mode, blocked domains. Only 'go' sends. _Params:_ ={{ $json._send.status }} [equals] go
  - **Which channel?** (`n8n-nodes-base.switch (v3.2)`, role: `decision`, phase: `CHECK SWITCHES`): Kill switch, dry run, test mode, blocked domains. Only 'go' sends. _Params:_ email: ={{ $json._send.channel }} == email | whatsapp: ={{ $json._send.channel }} == whatsapp | sms: ={{ $json._send.channel }} == sms | telegram: ={{ $json._send.channel }} == telegram | webhook: ={{ $json._send.channel }} == webhook
  - **MAIN: Email** (`n8n-nodes-base.emailSend (v2.1)`, role: `io`, phase: `SEND`): Credential: SMTP for the sending mailbox. _Params:_ JSON keys: fromEmail, toEmail, subject, emailFormat, text, options
  - **ALT: WhatsApp** (`n8n-nodes-base.httpRequest (v4.2)`, role: `io`, phase: `SEND`): ALT. WhatsApp Cloud API. Free text only inside 24 hours of the customer's last message; otherwise use an approved template. _Params:_ POST ={{ $json._send.wa_url }}
  - **ALT: SMS** (`n8n-nodes-base.httpRequest (v4.2)`, role: `io`, phase: `SEND`): ALT. Any SMS API that takes {to, text}. Twilio needs a form body: change this node when you pick Twilio. _Params:_ POST ={{ $json._send.sms_url }}
  - **ALT: Telegram** (`n8n-nodes-base.telegram (v1.2)`, role: `io`, phase: `SEND`) [DISABLED/ALT-OFF]: Switched off until you use it. Add the credential, then enable this node. Credential: Telegram bot for this client (never Aurora's bot). _Params:_ JSON keys: resource, operation, chatId, text, additionalFields
  - **ALT: Webhook** (`n8n-nodes-base.httpRequest (v4.2)`, role: `io`, phase: `SEND`): MAIN: email. ALT: WhatsApp, SMS, Telegram, webhook. _Params:_ POST ={{ $json._send.webhook_url }}
  - **Skip: not sending** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SEND`): Lane node: dry run, blocked or cancelled messages go straight to the record step. _Params:_ JSON keys: empty
  - **Record result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `RECORD RESULT`): ctx.sent = sent, dry_run, blocked or cancelled, with the reason. _Params:_ Inline JS (5 lines)
- **Decision Branches:**
  - **Send for real?:** `Yes (True)` → **Which channel?**; `No (False)` → **Skip: not sending**
  - **Which channel?:** `email` → **MAIN: Email**; `whatsapp` → **ALT: WhatsApp**; `sms` → **ALT: SMS**; `telegram` → **ALT: Telegram**; `webhook` → **ALT: Webhook**
- **Connections (15):** Start --> Check switches | Check switches --> Send for real? | Send for real? --[Yes (True)]--> Which channel? | Send for real? --[No (False)]--> Skip: not sending | Skip: not sending --> Record result | Which channel? --[email]--> MAIN: Email | Which channel? --[whatsapp]--> ALT: WhatsApp | Which channel? --[sms]--> ALT: SMS | Which channel? --[telegram]--> ALT: Telegram | Which channel? --[webhook]--> ALT: Webhook | MAIN: Email --> Record result | ALT: WhatsApp --> Record result | ALT: SMS --> Record result | ALT: Telegram --> Record result | ALT: Webhook --> Record result

#### `CORE_SUB_57` — CORE SUB 57 Due Check (SUB)
- **Purpose:** Given a list of records and a schedule, says which are due now, which should stop and which should be escalated. Used for follow-ups, reminders, document chasing and deadlines. No outside tools.
- **Source JSON:** `autoflow_blueprint/workflows/core/CORE_SUB_57.json` (2 nodes, 1 edges)
- **Data Tables:** None
- **Subworkflows Called:** None
- **Credentials:** None required
- **Nodes & Logic (2):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `FIND DUE ITEMS`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Find due items** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `FIND DUE ITEMS`): ctx.due_request = { items, now, stop_if: [{field, op: eq|ne, value, why}], attempts_field, inbound_field, ... } _Params:_ Inline JS (88 lines): ctx.due_request = { items, now, stop_if: [{field, op: eq|ne, value, why}], attempts_field, inbound_field, ... }
- **Connections (1):** Start --> Find due items

#### `CORE_SUB_58` — CORE SUB 58 Slots and Booking (SUB)
- **Purpose:** Finds free slots or books one. MAIN: bookings kept in the system's own table (no calendar login needed for a demo). ALT: Google Calendar.
- **Source JSON:** `autoflow_blueprint/workflows/core/CORE_SUB_58.json` (8 nodes, 9 edges)
- **Data Tables:** None
- **Subworkflows Called:** `CORE_SUB_63`
- **Credentials:** ALT Google Calendar OAuth2
- **Nodes & Logic (8):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `READ REQUEST`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Read request** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ REQUEST`): ctx.booking_request = { action: find_slots|check|book, duration_min, buffer_min, max_per_day, days_ahead, min_notice_hours, max_slots, slot: {start, end}, title, attendee, now } _Params:_ Inline JS (16 lines): ctx.booking_request = { action: find_slots|check|book, duration_min, buffer_min, max_per_day, days_ahead, min_notice_hours, max_slots, slot: {start, end}, title, attendee, now }
  - **Which calendar?** (`n8n-nodes-base.switch (v3.2)`, role: `decision`, phase: `READ REQUEST`): find_slots, check or book. Picks the calendar from settings.calendar.type. _Params:_ table: ={{ $json._cal.type }} == table | google: ={{ $json._cal.type }} == google
  - **MAIN: Read or write bookings table** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `CALENDAR`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **ALT: Google action?** (`n8n-nodes-base.switch (v3.2)`, role: `decision`, phase: `CALENDAR`): MAIN: the bookings table. ALT: Google Calendar. _Params:_ find_slots: ={{ $json._cal.action === 'book' ? 'book' : 'find_slots' }} == find_slots | book: ={{ $json._cal.action === 'book' ? 'book' : 'find_slots' }} == book
  - **ALT: Google busy times** (`n8n-nodes-base.googleCalendar (v1.3)`, role: `logic`, phase: `CALENDAR`) [DISABLED/ALT-OFF]: Switched off until you use it. Add the credential, then enable this node. Credential: Google Calendar. _Params:_ JSON keys: operation, calendar, returnAll, timeMin, timeMax, options
  - **ALT: Google book** (`n8n-nodes-base.googleCalendar (v1.3)`, role: `logic`, phase: `CALENDAR`) [DISABLED/ALT-OFF]: Switched off until you use it. Add the credential, then enable this node. Credential: Google Calendar. _Params:_ JSON keys: calendar, start, end, additionalFields
  - **Free slots or booking** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SLOTS OR BOOKING`): Works out free slots inside working hours from busy times (table rows or calendar events), in the business's time zone. _Params:_ Inline JS (43 lines): Works out free slots inside working hours from busy times (table rows or calendar events), in the business's time zone.
- **Decision Branches:**
  - **Which calendar?:** `table` → **MAIN: Read or write bookings table**; `google` → **ALT: Google action?**
  - **ALT: Google action?:** `find_slots` → **ALT: Google busy times**; `book` → **ALT: Google book**
- **Connections (9):** Start --> Read request | Read request --> Which calendar? | Which calendar? --[table]--> MAIN: Read or write bookings table | Which calendar? --[google]--> ALT: Google action? | ALT: Google action? --[find_slots]--> ALT: Google busy times | ALT: Google action? --[book]--> ALT: Google book | MAIN: Read or write bookings table --> Free slots or booking | ALT: Google busy times --> Free slots or booking | ALT: Google book --> Free slots or booking

#### `CORE_SUB_59` — CORE SUB 59 Read Document (SUB)
- **Purpose:** Reads a PDF or text and returns the fields asked for, with a check of required fields and totals. Uses CORE SUB 50, so it works with a local or an API model.
- **Source JSON:** `autoflow_blueprint/workflows/core/CORE_SUB_59.json` (6 nodes, 6 edges)
- **Data Tables:** None
- **Subworkflows Called:** `CORE_SUB_50`
- **Credentials:** None required
- **Nodes & Logic (6):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `GET THE TEXT`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Is there a PDF?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `GET THE TEXT`): Takes text from a PDF, or uses document_request.text. _Params:_ ={{ !!($binary && Object.keys($binary).length) }} [true]
  - **Extract text from PDF** (`n8n-nodes-base.extractFromFile (v1)`, role: `logic`, phase: `GET THE TEXT`): Takes text from a PDF, or uses document_request.text. _Params:_ JSON keys: operation, binaryPropertyName, options
  - **Build extraction prompt** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ASK THE MODEL`): ctx.document_request = { kind: 'bill', fields: [{ name, description, required }], text } _Params:_ Inline JS (13 lines): ctx.document_request = { kind: 'bill', fields: [{ name, description, required }], text }
  - **Ask the model** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `ASK THE MODEL`) [calls `CORE_SUB_50`]: Calls CORE SUB 50 LLM Call. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Check fields** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `CHECK FIELDS`): Flags missing required fields, totals that do not add up and low confidence. _Params:_ Inline JS (15 lines)
- **Decision Branches:**
  - **Is there a PDF?:** `Yes (True)` → **Extract text from PDF**; `No (False)` → **Build extraction prompt**
- **Connections (6):** Start --> Is there a PDF? | Is there a PDF? --[Yes (True)]--> Extract text from PDF | Is there a PDF? --[No (False)]--> Build extraction prompt | Extract text from PDF --> Build extraction prompt | Build extraction prompt --> Ask the model | Ask the model --> Check fields

#### `CORE_SUB_60` — CORE SUB 60 Checklist Status (SUB)
- **Purpose:** Compares what has arrived with what is needed and says what is still missing. Matches files to items by keywords in the file name or label. No outside tools.
- **Source JSON:** `autoflow_blueprint/workflows/core/CORE_SUB_60.json` (2 nodes, 1 edges)
- **Data Tables:** None
- **Subworkflows Called:** None
- **Credentials:** None required
- **Nodes & Logic (2):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `COMPARE WITH CHECKLIST`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Compare with checklist** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `COMPARE WITH CHECKLIST`): ctx.checklist_request = { items: [{ key, label, keywords: [] }], received: [{ name, item_key }] } _Params:_ Inline JS (17 lines): ctx.checklist_request = { items: [{ key, label, keywords: [] }], received: [{ name, item_key }] }
- **Connections (1):** Start --> Compare with checklist

#### `CORE_SUB_61` — CORE SUB 61 Alert Team (SUB)
- **Purpose:** Posts a short alert to the team. MAIN: Telegram. ALT: Slack, email, any webhook. Alerts still go out in dry run, marked DRY RUN. With no destination set, a dry run skips the alert and says so; a live run stops.
- **Source JSON:** `autoflow_blueprint/workflows/core/CORE_SUB_61.json` (10 nodes, 13 edges)
- **Data Tables:** None
- **Subworkflows Called:** None
- **Credentials:** MAIN Telegram bot; ALT Slack; ALT SMTP; ALT Header Auth 'AutoFlow Alert Webhook'
- **Nodes & Logic (10):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `FORMAT ALERT`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Format alert** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `FORMAT ALERT`): ctx.alert = { text, urgent, kind, skip, to_chat_id (optional, overrides settings) } _Params:_ Inline JS (24 lines): ctx.alert = { text, urgent, kind, skip, to_chat_id (optional, overrides settings) }
  - **Skip this alert?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `FORMAT ALERT`): Builds the text. Adds DRY RUN and URGENT tags. Skips if the kill switch is on, or in a dry run with no destination set. _Params:_ ={{ $json._alert.skip }} [true]
  - **Which alert channel?** (`n8n-nodes-base.switch (v3.2)`, role: `decision`, phase: `FORMAT ALERT`): Builds the text. Adds DRY RUN and URGENT tags. Skips if the kill switch is on, or in a dry run with no destination set. _Params:_ telegram: ={{ $json._alert.channel }} == telegram | slack: ={{ $json._alert.channel }} == slack | email: ={{ $json._alert.channel }} == email | webhook: ={{ $json._alert.channel }} == webhook
  - **MAIN: Telegram** (`n8n-nodes-base.telegram (v1.2)`, role: `io`, phase: `SEND TO THE TEAM`): Credential: Telegram bot for this client (never Aurora's bot). _Params:_ JSON keys: resource, operation, chatId, text, additionalFields
  - **ALT: Slack** (`n8n-nodes-base.slack (v2.3)`, role: `io`, phase: `SEND TO THE TEAM`) [DISABLED/ALT-OFF]: Switched off until you use it. Add the credential, then enable this node. Credential: Slack app with chat:write. _Params:_ JSON keys: select, channelId, text, otherOptions
  - **ALT: Email** (`n8n-nodes-base.emailSend (v2.1)`, role: `io`, phase: `SEND TO THE TEAM`) [DISABLED/ALT-OFF]: Switched off until you use it. Add the credential, then enable this node. Credential: SMTP for the sending mailbox. _Params:_ JSON keys: fromEmail, toEmail, subject, emailFormat, text, options
  - **ALT: Webhook** (`n8n-nodes-base.httpRequest (v4.2)`, role: `io`, phase: `SEND TO THE TEAM`): MAIN: Telegram. ALT: Slack, email, webhook. _Params:_ POST ={{ $json._alert.webhook_url }}
  - **Skip: no alert** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `SEND TO THE TEAM`): Lane node: skipped alerts go straight to the return step. _Params:_ JSON keys: empty
  - **Return result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `RETURN`): Marks the alert as sent or skipped. _Params:_ Inline JS (3 lines)
- **Decision Branches:**
  - **Skip this alert?:** `Yes (True)` → **Skip: no alert**; `No (False)` → **Which alert channel?**
  - **Which alert channel?:** `telegram` → **MAIN: Telegram**; `slack` → **ALT: Slack**; `email` → **ALT: Email**; `webhook` → **ALT: Webhook**
- **Connections (13):** Start --> Format alert | Format alert --> Skip this alert? | Skip this alert? --[Yes (True)]--> Skip: no alert | Skip this alert? --[No (False)]--> Which alert channel? | Skip: no alert --> Return result | Which alert channel? --[telegram]--> MAIN: Telegram | Which alert channel? --[slack]--> ALT: Slack | Which alert channel? --[email]--> ALT: Email | Which alert channel? --[webhook]--> ALT: Webhook | MAIN: Telegram --> Return result | ALT: Slack --> Return result | ALT: Email --> Return result | ALT: Webhook --> Return result

#### `CORE_SUB_62` — CORE SUB 62 Write Run Log (SUB)
- **Purpose:** Writes one row per run to run_log, and one row to decision_log when a classifier decided something. This is what the daily scorecard and model reviews read.
- **Source JSON:** `autoflow_blueprint/workflows/core/CORE_SUB_62.json` (8 nodes, 8 edges)
- **Data Tables:** `run_log`, `decision_log`
- **Subworkflows Called:** `CORE_SUB_63`
- **Credentials:** None required
- **Nodes & Logic (8):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `RUN LOG`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Build log row** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `RUN LOG`): One row per run: system, path, model, time, fallback, error. _Params:_ Inline JS (11 lines)
  - **Save run log** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `RUN LOG`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Decision to log?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `RUN LOG`): One row per run: system, path, model, time, fallback, error. _Params:_ ={{ !!($json._keep.classification && $json._keep.classification.source) }} [true]
  - **Build decision row** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `DECISION LOG`): One row per classifier decision, with a column for a person's correction. _Params:_ Inline JS (6 lines)
  - **Skip: no decision** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `DECISION LOG`): Lane node: runs without a classifier decision skip the decision log. _Params:_ JSON keys: empty
  - **Save decision** (`n8n-nodes-base.executeWorkflow (v1.2)`, role: `sub`, phase: `DECISION LOG`) [calls `CORE_SUB_63`]: Calls CORE SUB 63 Record Store. The installer fills in its id. _Params:_ Invokes target subworkflow with item/context
  - **Return result** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `RETURN`): Gives back the context unchanged. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **Decision to log?:** `Yes (True)` → **Build decision row**; `No (False)` → **Skip: no decision**
- **Connections (8):** Start --> Build log row | Build log row --> Save run log | Save run log --> Decision to log? | Decision to log? --[Yes (True)]--> Build decision row | Decision to log? --[No (False)]--> Skip: no decision | Skip: no decision --> Return result | Build decision row --> Save decision | Save decision --> Return result

#### `CORE_SUB_63` — CORE SUB 63 Record Store (SUB)
- **Purpose:** Finds, adds, updates or lists rows in a named table. MAIN: n8n Data Tables. ALT: Supabase, Google Sheets, or any HTTP API (a CRM bridge). Every table has a record_key column. Callers never talk to a store directly.
- **Source JSON:** `autoflow_blueprint/workflows/core/CORE_SUB_63.json` (25 nodes, 33 edges)
- **Data Tables:** None
- **Subworkflows Called:** None
- **Credentials:** ALT Supabase: Header Auth 'AutoFlow Supabase Key' (apikey: <service key>); ALT Google Sheets: Google Sheets OAuth2; ALT HTTP API: Header Auth 'AutoFlow Store API Key'
- **Nodes & Logic (25):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `READ REQUEST`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Read request** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ REQUEST`): ctx.store_request = { action: find|insert|update|list, table, where: [{field, value}], data: {}, limit } _Params:_ Inline JS (15 lines): ctx.store_request = { action: find|insert|update|list, table, where: [{field, value}], data: {}, limit }
  - **Other store?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `READ REQUEST`): True = an ALT store (Supabase, Google Sheets or your own API). False = n8n Data Tables, the default. _Params:_ ={{ $json._store.type !== 'datatable' }} [true]
  - **ALT: Other store** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `MAIN: N8N DATA TABLES`): Carries the ALT path past the Data Tables box. _Params:_ JSON keys: empty
  - **MAIN: Which action?** (`n8n-nodes-base.switch (v3.2)`, role: `decision`, phase: `MAIN: N8N DATA TABLES`): Find, insert, update or list rows in an n8n Data Table. Shown in the demo. The top row only carries the ALT path to the next box. _Params:_ find: ={{ $json._store.action }} == find | insert: ={{ $json._store.action }} == insert | update: ={{ $json._store.action }} == update | list: ={{ $json._store.action }} == list
  - **MAIN: One item per condition** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `MAIN: N8N DATA TABLES`): Find, insert, update or list rows in an n8n Data Table. Shown in the demo. The top row only carries the ALT path to the next box. _Params:_ Inline JS (3 lines)
  - **MAIN: Row to write** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `MAIN: N8N DATA TABLES`): Find, insert, update or list rows in an n8n Data Table. Shown in the demo. The top row only carries the ALT path to the next box. _Params:_ Inline JS (3 lines)
  - **MAIN: Table to list** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `MAIN: N8N DATA TABLES`): Find, insert, update or list rows in an n8n Data Table. Shown in the demo. The top row only carries the ALT path to the next box. _Params:_ Inline JS (3 lines)
  - **MAIN: Find rows** (`n8n-nodes-base.dataTable (v1)`, role: `logic`, phase: `MAIN: N8N DATA TABLES`): n8n Data Table. Table id comes from settings.store.tables. _Params:_ Operation: get
  - **MAIN: Insert or update?** (`n8n-nodes-base.switch (v3.2)`, role: `decision`, phase: `MAIN: N8N DATA TABLES`): Find, insert, update or list rows in an n8n Data Table. Shown in the demo. The top row only carries the ALT path to the next box. _Params:_ insert: ={{ $('Read request').first().json._store.action }} == insert | update: ={{ $('Read request').first().json._store.action }} == update
  - **MAIN: Insert row** (`n8n-nodes-base.dataTable (v1)`, role: `logic`, phase: `MAIN: N8N DATA TABLES`): n8n Data Table. Every table has a record_key column. _Params:_ Operation: insert
  - **MAIN: Update row** (`n8n-nodes-base.dataTable (v1)`, role: `logic`, phase: `MAIN: N8N DATA TABLES`): n8n Data Table. Every table has a record_key column. _Params:_ Operation: update
  - **MAIN: List rows** (`n8n-nodes-base.dataTable (v1)`, role: `logic`, phase: `MAIN: N8N DATA TABLES`): n8n Data Table. Table id comes from settings.store.tables. _Params:_ Operation: get
  - **MAIN: Collect rows** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `MAIN: N8N DATA TABLES`): Ending. Puts the rows on ctx.store_result. _Params:_ Inline JS (16 lines): Puts the rows back on the original context: ctx.store_result = { rows, count, action, table }.
  - **ALT: Which store?** (`n8n-nodes-base.switch (v3.2)`, role: `decision`, phase: `ALT: SUPABASE, SHEETS, ANY API`): Same four actions on Supabase (REST), Google Sheets or your own API. _Params:_ supabase: ={{ $json._store.type }} == supabase | http_api: ={{ $json._store.type }} == http_api | google_sheets: ={{ $json._store.type }} == google_sheets
  - **ALT: Supabase request** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ALT: SUPABASE, SHEETS, ANY API`): PostgREST: /rest/v1/<table>. Table names in Supabase = settings.store.tables keys. _Params:_ Inline JS (10 lines): PostgREST: /rest/v1/<table>. Table names in Supabase = settings.store.tables keys.
  - **ALT: Call store API** (`n8n-nodes-base.httpRequest (v4.2)`, role: `io`, phase: `ALT: SUPABASE, SHEETS, ANY API`): ALT. Any API that takes {action, table, where, data} and returns {rows: [...]}. Use for a CRM bridge. _Params:_ POST ={{ $json._store.api_url }}/records
  - **ALT: Sheets request** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ALT: SUPABASE, SHEETS, ANY API`): Same four actions on Supabase (REST), Google Sheets or your own API. _Params:_ Inline JS (4 lines)
  - **ALT: Call Supabase** (`n8n-nodes-base.httpRequest (v4.2)`, role: `io`, phase: `ALT: SUPABASE, SHEETS, ANY API`): ALT. Credential: Header Auth 'AutoFlow Supabase Key' (apikey). Also set Authorization: Bearer <same key> if RLS needs it. _Params:_ ={{ $json.method }} ={{ $json.url }}
  - **ALT: Sheets action?** (`n8n-nodes-base.switch (v3.2)`, role: `decision`, phase: `ALT: SUPABASE, SHEETS, ANY API`): Same four actions on Supabase (REST), Google Sheets or your own API. _Params:_ find: ={{ $json._action }} == find | insert: ={{ $json._action }} == insert | list: ={{ $json._action }} == list | update: ={{ $json._action }} == update
  - **ALT: Sheets find** (`n8n-nodes-base.googleSheets (v4.5)`, role: `logic`, phase: `ALT: SUPABASE, SHEETS, ANY API`) [DISABLED/ALT-OFF]: Switched off until you use it. Add the credential, then enable this node. Credential: Google Sheets. Sheet name = table name. _Params:_ JSON keys: operation, documentId, sheetName, options, filtersUI
  - **ALT: Sheets add** (`n8n-nodes-base.googleSheets (v4.5)`, role: `logic`, phase: `ALT: SUPABASE, SHEETS, ANY API`) [DISABLED/ALT-OFF]: Switched off until you use it. Add the credential, then enable this node. Credential: Google Sheets. Sheet name = table name. _Params:_ JSON keys: operation, documentId, sheetName, options, columns
  - **ALT: Sheets list** (`n8n-nodes-base.googleSheets (v4.5)`, role: `logic`, phase: `ALT: SUPABASE, SHEETS, ANY API`) [DISABLED/ALT-OFF]: Switched off until you use it. Add the credential, then enable this node. Credential: Google Sheets. Sheet name = table name. _Params:_ JSON keys: operation, documentId, sheetName, options
  - **ALT: Sheets update** (`n8n-nodes-base.googleSheets (v4.5)`, role: `logic`, phase: `ALT: SUPABASE, SHEETS, ANY API`) [DISABLED/ALT-OFF]: Switched off until you use it. Add the credential, then enable this node. Credential: Google Sheets. Sheet name = table name. _Params:_ JSON keys: operation, documentId, sheetName, options, columns
  - **ALT: Collect rows** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ALT: SUPABASE, SHEETS, ANY API`): Ending. Puts the rows on ctx.store_result. _Params:_ Inline JS (16 lines): Puts the rows back on the original context: ctx.store_result = { rows, count, action, table }.
- **Decision Branches:**
  - **Other store?:** `Yes (True)` → **ALT: Other store**; `No (False)` → **MAIN: Which action?**
  - **MAIN: Which action?:** `find` → **MAIN: One item per condition**; `insert` → **MAIN: Row to write**; `update` → **MAIN: Row to write**; `list` → **MAIN: Table to list**
  - **MAIN: Insert or update?:** `insert` → **MAIN: Insert row**; `update` → **MAIN: Update row**
  - **ALT: Which store?:** `supabase` → **ALT: Supabase request**; `http_api` → **ALT: Call store API**; `google_sheets` → **ALT: Sheets request**
  - **ALT: Sheets action?:** `find` → **ALT: Sheets find**; `insert` → **ALT: Sheets add**; `list` → **ALT: Sheets list**; `update` → **ALT: Sheets update**
- **Connections (33):** Start --> Read request | Read request --> Other store? | Other store? --[Yes (True)]--> ALT: Other store | Other store? --[No (False)]--> MAIN: Which action? | MAIN: Which action? --[find]--> MAIN: One item per condition | MAIN: Which action? --[insert]--> MAIN: Row to write | MAIN: Which action? --[update]--> MAIN: Row to write | MAIN: Which action? --[list]--> MAIN: Table to list | MAIN: One item per condition --> MAIN: Find rows | MAIN: Find rows --> MAIN: Collect rows | MAIN: Row to write --> MAIN: Insert or update? | MAIN: Insert or update? --[insert]--> MAIN: Insert row | MAIN: Insert or update? --[update]--> MAIN: Update row | MAIN: Insert row --> MAIN: Collect rows | MAIN: Update row --> MAIN: Collect rows | MAIN: Table to list --> MAIN: List rows | MAIN: List rows --> MAIN: Collect rows | ALT: Other store --> ALT: Which store? | ALT: Which store? --[supabase]--> ALT: Supabase request | ALT: Which store? --[http_api]--> ALT: Call store API | ALT: Which store? --[google_sheets]--> ALT: Sheets request | ALT: Supabase request --> ALT: Call Supabase | ALT: Call Supabase --> ALT: Collect rows | ALT: Call store API --> ALT: Collect rows | ALT: Sheets request --> ALT: Sheets action? | ALT: Sheets action? --[find]--> ALT: Sheets find | ALT: Sheets action? --[insert]--> ALT: Sheets add | ALT: Sheets action? --[list]--> ALT: Sheets list | ALT: Sheets action? --[update]--> ALT: Sheets update | ALT: Sheets find --> ALT: Collect rows | ALT: Sheets add --> ALT: Collect rows | ALT: Sheets list --> ALT: Collect rows | ALT: Sheets update --> ALT: Collect rows

#### `CORE_SUB_64` — CORE SUB 64 Make Document (SUB)
- **Purpose:** Fills a document template (quote, purchase order) with record fields and lines, on the letterhead in settings.documents. MAIN: an HTML file, turned into a PDF by a Gotenberg service when settings.documents.pdf_url is set. ALT: a Google Docs template copied and exported as PDF. Every number comes from the record.
- **Source JSON:** `autoflow_blueprint/workflows/core/CORE_SUB_64.json` (8 nodes, 9 edges)
- **Data Tables:** None
- **Subworkflows Called:** None
- **Credentials:** ALT Google Docs OAuth2
- **Nodes & Logic (8):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `FILL`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Fill the template** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `FILL`): Fills an HTML template with record fields and a table of lines. Every value is escaped; numbers come from the record. _Params:_ Inline JS (28 lines): Fills an HTML template with record fields and a table of lines. Every value is escaped; numbers come from the record.
  - **PDF, HTML or test?** (`n8n-nodes-base.switch (v3.2)`, role: `decision`, phase: `FILL`): The template with the record's fields and a lines table, on the letterhead; every value escaped. _Params:_ pdf: ={{ $json._doc_route }} == pdf | html: ={{ $json._doc_route }} == html | test: ={{ $json._doc_route }} == test
  - **PDF service (Gotenberg)** (`n8n-nodes-base.httpRequest (v4.2)`, role: `io`, phase: `FILE`): Gotenberg (a small Docker service) turns index.html into a PDF. Runs only when settings.documents.pdf_url is set; the service itself needs a yes before it is installed anywhere. _Params:_ POST ={{ $json.settings.documents.pdf_url.replace(/\/$/, '') + '/forms/chromium/convert/html' }}
  - **HTML file** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `FILE`): Lane node: no PDF service set; the HTML file is the document (it prints to PDF from any browser). _Params:_ JSON keys: empty
  - **Test: not written** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `FILE`): Lane node: in test mode, or when the caller asks for the page (inline), the HTML comes back in ctx.document.html and nothing is written. _Params:_ JSON keys: empty
  - **Write the file** (`n8n-nodes-base.readWriteFile (v1.1)`, role: `io`, phase: `FILE`): Saves the document on the n8n machine, inside N8N_RESTRICT_FILE_ACCESS_TO. _Params:_ JSON keys: operation, fileName, dataPropertyName, options
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `FILE`): Ending. ctx.document: ok, kind, file_name, path (and html in test mode). _Params:_ Inline JS (3 lines)
- **Decision Branches:**
  - **PDF, HTML or test?:** `pdf` → **PDF service (Gotenberg)**; `html` → **HTML file**; `test` → **Test: not written**
- **Connections (9):** Start --> Fill the template | Fill the template --> PDF, HTML or test? | PDF, HTML or test? --[pdf]--> PDF service (Gotenberg) | PDF, HTML or test? --[html]--> HTML file | PDF, HTML or test? --[test]--> Test: not written | PDF service (Gotenberg) --> Write the file | HTML file --> Write the file | Write the file --> Return | Test: not written --> Return

#### `CORE_SUB_65` — CORE SUB 65 Payment Link (SUB)
- **Purpose:** Gives an invoice or a quote a pay link. MAIN: the link already on the record, or a UPI pay link built from settings.payments (no account needed). ALT: a Razorpay payment link. Never moves money.
- **Source JSON:** `autoflow_blueprint/workflows/core/CORE_SUB_65.json` (6 nodes, 5 edges)
- **Data Tables:** None
- **Subworkflows Called:** None
- **Credentials:** ALT Razorpay: Basic Auth 'AutoFlow Razorpay' (key id : key secret)
- **Nodes & Logic (6):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `MAKE LINK`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Make link** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `MAKE LINK`): ctx.payment_request = { amount, currency, ref, description, customer: { name, email, phone }, existing_link } _Params:_ Inline JS (18 lines): ctx.payment_request = { amount, currency, ref, description, customer: { name, email, phone }, existing_link }
  - **Razorpay?** (`n8n-nodes-base.if (v2.2)`, role: `decision`, phase: `MAKE LINK`): The record's own link, or a UPI pay link from settings.payments. Never moves money. _Params:_ ={{ $json.payment.route === 'razorpay' }} [true]
  - **Return link** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `MAKE LINK`): Ending for the MAIN path. _Params:_ Inline JS (2 lines)
  - **ALT: Razorpay link** (`n8n-nodes-base.httpRequest (v4.2)`, role: `io`, phase: `ALT: RAZORPAY`): ALT. Razorpay Payment Links API. Credential: Basic Auth 'AutoFlow Razorpay' (key id and secret). No n8n node exists for Razorpay. _Params:_ POST https://api.razorpay.com/v1/payment_links
  - **Read Razorpay answer** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ALT: RAZORPAY`): Creates a Razorpay payment link and reads its short URL. _Params:_ Inline JS (5 lines)
- **Decision Branches:**
  - **Razorpay?:** `Yes (True)` → **ALT: Razorpay link**; `No (False)` → **Return link**
- **Connections (5):** Start --> Make link | Make link --> Razorpay? | Razorpay? --[Yes (True)]--> ALT: Razorpay link | Razorpay? --[No (False)]--> Return link | ALT: Razorpay link --> Read Razorpay answer

#### `CORE_SUB_66` — CORE SUB 66 File Intake (SUB)
- **Purpose:** Makes the upload link for a request, and saves the files a person uploaded through it. MAIN: files are written to a folder per request on the n8n machine. ALT: Google Drive. The upload form itself lives in each system's MAIN.
- **Source JSON:** `autoflow_blueprint/workflows/core/CORE_SUB_66.json` (9 nodes, 9 edges)
- **Data Tables:** None
- **Subworkflows Called:** None
- **Credentials:** ALT Google Drive OAuth2
- **Nodes & Logic (9):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `READ REQUEST`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Read request** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `READ REQUEST`): ctx.intake_request = { action: 'make_link', form_path, token }  or  { action: 'save', folder, files: [{ name, size, mime }] (test mode) } _Params:_ Inline JS (20 lines): ctx.intake_request = { action: 'make_link', form_path, token }  or  { action: 'save', folder, files: [{ name, size, mime }] (test mode) }
  - **What to do?** (`n8n-nodes-base.switch (v3.2)`, role: `decision`, phase: `READ REQUEST`): make_link: the upload link for a request. save: files from the form. _Params:_ disk: ={{ $json._intake_route }} == disk | drive: ={{ $json._intake_route }} == drive | no_binary: ={{ $json._intake_route }} == no_binary | done: ={{ $json._intake_route }} == done
  - **MAIN: One item per file** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE FILES`): A form with a file field gives one binary key per file. Write each one on its own. _Params:_ Inline JS (9 lines): A form with a file field gives one binary key per file. Write each one on its own.
  - **ALT: Upload to Drive** (`n8n-nodes-base.googleDrive (v3)`, role: `logic`, phase: `SAVE FILES`) [DISABLED/ALT-OFF]: Switched off until you use it. Add the credential, then enable this node. Credential: Google Drive OAuth2. One file per run of this node. _Params:_ JSON keys: resource, operation, name, driveId, folderId, inputDataFieldName, options
  - **No files: use the list** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE FILES`): MAIN: one file per item, written to files_root/folder. ALT: Google Drive. _Params:_ Inline JS (4 lines)
  - **Return link** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `SAVE FILES`): Ending for make_link. _Params:_ Inline JS (2 lines)
  - **MAIN: Write file** (`n8n-nodes-base.readWriteFile (v1.1)`, role: `io`, phase: `SAVE FILES`): Writes the file on the n8n machine. The folder must be inside N8N_RESTRICT_FILE_ACCESS_TO (default ~/.n8n-files). _Params:_ JSON keys: operation, fileName, dataPropertyName, options
  - **List saved files** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `LIST FILES`): Returns ctx.intake.files: name, size, type and where it was saved. _Params:_ Inline JS (5 lines)
- **Decision Branches:**
  - **What to do?:** `disk` → **MAIN: One item per file**; `drive` → **ALT: Upload to Drive**; `no_binary` → **No files: use the list**; `done` → **Return link**
- **Connections (9):** Start --> Read request | Read request --> What to do? | What to do? --[disk]--> MAIN: One item per file | What to do? --[drive]--> ALT: Upload to Drive | What to do? --[no_binary]--> No files: use the list | What to do? --[done]--> Return link | MAIN: One item per file --> MAIN: Write file | MAIN: Write file --> List saved files | ALT: Upload to Drive --> List saved files

#### `CORE_SUB_67` — CORE SUB 67 Report Builder (SUB)
- **Purpose:** Turns rows into one short report: each measure with its change against the last period, the best and the worst item, and any notes. Text for chat, HTML for email. Every number comes from the rows; the caller sends it.
- **Source JSON:** `autoflow_blueprint/workflows/core/CORE_SUB_67.json` (2 nodes, 1 edges)
- **Data Tables:** None
- **Subworkflows Called:** None
- **Credentials:** None required
- **Nodes & Logic (2):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `REPORT`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Build the report** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `REPORT`): Rows in, one short report out: each number with its change against the last period, best and worst, then the notes. _Params:_ Inline JS (28 lines): Rows in, one short report out: each number with its change against the last period, best and worst, then the notes.
- **Connections (1):** Start --> Build the report

#### `CORE_SUB_68` — CORE SUB 68 Transcribe Audio (SUB)
- **Purpose:** Audio or video to text with time stamps. MAIN: a small Whisper service at settings.transcribe.url (it needs a yes before it is installed anywhere). ALT: Groq or OpenAI Whisper with a key. Test mode: the request carries the segments. Returns ctx.transcript = { segments: [{ start, end, text }], text, minutes }.
- **Source JSON:** `autoflow_blueprint/workflows/core/CORE_SUB_68.json` (8 nodes, 10 edges)
- **Data Tables:** None
- **Subworkflows Called:** None
- **Credentials:** ALT Groq or OpenAI: Header Auth 'AutoFlow Whisper Key'
- **Nodes & Logic (8):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `ROUTE`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Which way?** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `ROUTE`): Given segments (test), the local Whisper service, the ALT API, or none. _Params:_ Inline JS (4 lines)
  - **Route** (`n8n-nodes-base.switch (v3.2)`, role: `decision`, phase: `ROUTE`): Given segments (test), the local Whisper service, the ALT API, or none. _Params:_ given: ={{ $json._tr_route }} == given | service: ={{ $json._tr_route }} == service | api: ={{ $json._tr_route }} == api | none: ={{ $json._tr_route }} == none
  - **Segments given** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `TRANSCRIBE`): Lane node: test mode or another tool sent the segments. _Params:_ JSON keys: empty
  - **Whisper service** (`n8n-nodes-base.httpRequest (v4.2)`, role: `io`, phase: `TRANSCRIBE`): A local Whisper server (whisper.cpp or faster-whisper) with an OpenAI-style /inference or /v1/audio/transcriptions. Needs a yes before install. _Params:_ POST ={{ $json.settings.transcribe.url }}
  - **ALT: Whisper API** (`n8n-nodes-base.httpRequest (v4.2)`, role: `io`, phase: `TRANSCRIBE`): ALT. Groq or OpenAI Whisper. Credential: Header Auth 'AutoFlow Whisper Key'. _Params:_ POST ={{ $json.settings.transcribe.api_url }}
  - **No service** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `TRANSCRIBE`): One call per file; the answer becomes segments with time stamps. _Params:_ Inline JS (2 lines)
  - **Segments** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `TRANSCRIBE`): One shape for every route: segments with start and end in seconds, the full text and the length in minutes. _Params:_ Inline JS (10 lines): One shape for every route: segments with start and end in seconds, the full text and the length in minutes.
- **Decision Branches:**
  - **Route:** `given` → **Segments given**; `service` → **Whisper service**; `api` → **ALT: Whisper API**; `none` → **No service**
- **Connections (10):** Start --> Which way? | Which way? --> Route | Route --[given]--> Segments given | Route --[service]--> Whisper service | Route --[api]--> ALT: Whisper API | Route --[none]--> No service | Segments given --> Segments | Whisper service --> Segments | ALT: Whisper API --> Segments | No service --> Segments

#### `CORE_SUB_69` — CORE SUB 69 Publish Post (SUB)
- **Purpose:** Posts one approved item to one channel and reads it back. Checks each platform's format first. Dry run and test mode never post: they return a pretend id. MAIN live calls (Facebook page, Instagram business, LinkedIn, Google Business Profile) are built and switched off until their credentials exist.
- **Source JSON:** `autoflow_blueprint/workflows/core/CORE_SUB_69.json` (11 nodes, 15 edges)
- **Data Tables:** None
- **Subworkflows Called:** None
- **Credentials:** Facebook Graph API (page token); LinkedIn OAuth2; Google Business Profile OAuth2
- **Nodes & Logic (11):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `FORMAT`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Check the format** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `FORMAT`): Format first: each platform's limits. Then a dry run (test or dry_run) or the live call; the live answer is read back. _Params:_ Inline JS (13 lines): Format first: each platform's limits. Then a dry run (test or dry_run) or the live call; the live answer is read back.
  - **Where?** (`n8n-nodes-base.switch (v3.2)`, role: `decision`, phase: `FORMAT`): Each platform's limits: length, media for Instagram, no links in captions. _Params:_ dry: ={{ $json._pub_route }} == dry | facebook: ={{ $json._pub_route }} == facebook | instagram: ={{ $json._pub_route }} == instagram | linkedin: ={{ $json._pub_route }} == linkedin | gbp: ={{ $json._pub_route }} == gbp | refused: ={{ $json._pub_route }} == refused
  - **Dry run: not posted** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `POST`): A pretend post. In test mode a post marked test_fail fails, so the callers' failure path can be tested. _Params:_ Inline JS (6 lines): A pretend post. In test mode a post marked test_fail fails, so the callers' failure path can be tested.
  - **LIVE: Facebook page post** (`n8n-nodes-base.httpRequest (v4.2)`, role: `io`, phase: `POST`) [DISABLED/ALT-OFF]: Switched off until you use it. Add the credential, then enable this node. Facebook page post. Switched off until the Facebook Graph API credential (page token) is added. _Params:_ POST ={{ 'https://graph.facebook.com/v21.0/' + $json.settings.social.facebook_page_id + '/feed' }}
  - **LIVE: Instagram post** (`n8n-nodes-base.httpRequest (v4.2)`, role: `io`, phase: `POST`) [DISABLED/ALT-OFF]: Switched off until you use it. Add the credential, then enable this node. Instagram business account: makes the media container (publishing it is the next call). Switched off until the credential exists. _Params:_ POST ={{ 'https://graph.facebook.com/v21.0/' + $json.settings.social.instagram_user_id + '/media' }}
  - **LIVE: LinkedIn post** (`n8n-nodes-base.httpRequest (v4.2)`, role: `io`, phase: `POST`) [DISABLED/ALT-OFF]: Switched off until you use it. Add the credential, then enable this node. A company page post. Switched off until the LinkedIn credential exists. Never the owner's personal account. _Params:_ POST https://api.linkedin.com/rest/posts
  - **LIVE: Google Business post** (`n8n-nodes-base.httpRequest (v4.2)`, role: `io`, phase: `POST`) [DISABLED/ALT-OFF]: Switched off until you use it. Add the credential, then enable this node. Google Business Profile update. Switched off until the credential exists. _Params:_ POST ={{ 'https://mybusiness.googleapis.com/v4/' + $json.settings.social.gbp_location + '/localPosts' }}
  - **Format refused** (`n8n-nodes-base.noOp (v1)`, role: `stop`, phase: `POST`): Lane node: the format check failed; ctx.published.errors says why. _Params:_ JSON keys: empty
  - **Read the answer** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `POST`): The live answer: an id means posted; anything else is an error for the caller to alert. (A read-back GET by id is the next step once live.) _Params:_ Inline JS (7 lines): The live answer: an id means posted; anything else is an error for the caller to alert. (A read-back GET by id is the next step once live.)
  - **Return** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `POST`): Ending. ctx.published: ok, id, url, errors. _Params:_ Inline JS (2 lines)
- **Decision Branches:**
  - **Where?:** `dry` → **Dry run: not posted**; `facebook` → **LIVE: Facebook page post**; `instagram` → **LIVE: Instagram post**; `linkedin` → **LIVE: LinkedIn post**; `gbp` → **LIVE: Google Business post**; `refused` → **Format refused**
- **Connections (15):** Start --> Check the format | Check the format --> Where? | Where? --[dry]--> Dry run: not posted | Where? --[facebook]--> LIVE: Facebook page post | Where? --[instagram]--> LIVE: Instagram post | Where? --[linkedin]--> LIVE: LinkedIn post | Where? --[gbp]--> LIVE: Google Business post | Where? --[refused]--> Format refused | LIVE: Facebook page post --> Read the answer | LIVE: Instagram post --> Read the answer | LIVE: LinkedIn post --> Read the answer | LIVE: Google Business post --> Read the answer | Read the answer --> Return | Dry run: not posted --> Return | Format refused --> Return

#### `CORE_SUB_70` — CORE SUB 70 Match Records (SUB)
- **Purpose:** Pairs rows from two lists with a score and a reason, and never forces a pair. Mode 'payments': bank or gateway lines to open invoices (invoice number, exact amount, TDS deducted, gateway fee, name, several invoices in one transfer). Mode 'keys': records in two tools by email, phone or another key. No outside tools.
- **Source JSON:** `autoflow_blueprint/workflows/core/CORE_SUB_70.json` (2 nodes, 1 edges)
- **Data Tables:** None
- **Subworkflows Called:** None
- **Credentials:** None required
- **Nodes & Logic (2):**
  - **Start** (`n8n-nodes-base.executeWorkflowTrigger (v1.1)`, role: `trigger`, phase: `MATCH`): Runs when another workflow calls this one. Takes the whole context object. _Params:_ Invokes target subworkflow with item/context
  - **Match** (`n8n-nodes-base.code (v2)`, role: `logic`, phase: `MATCH`): Pairs rows from two lists with a score and a reason, and never forces a pair. _Params:_ Inline JS (98 lines): Pairs rows from two lists with a score and a reason, and never forces a pair.
- **Connections (1):** Start --> Match
