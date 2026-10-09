# Benchmark report full

Generated 2026-10-04T12:58:41Z. Host linkright-server · None · 4 cores · RAM avail at start 16.51 GB · swap used 0.83 GB · Ollama 0.30.6 · n8n 2.34.6 · num_ctx 8192 · temperature 0 · seed 42

QUALIFIED = accuracy >= 85.0%, consistency >= 90.0%, format >= 95.0%, median latency <= 8.0 s (latency bar waived for embedding models). Rows: 552.

## Table 1 - Leaderboard

| Model | Kind | Size GB | Overall % | Median s | p90 s | tok/s | Consistency % | Format % | Calls | TIMEOUT | ERR | CTX_LIMIT |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| qwen2.5-coder:3b | generative | 1.93 | 71.7 | 4.1 | 14.77 | 13.75 | 60.0 | 96.4 | 138 | 0 | 0 | 0 |
| qwen2.5:3b | generative | 1.93 | 70.6 | 4.18 | 14.73 | 13.91 | 40.0 | 98.6 | 138 | 0 | 0 | 0 |
| lfm2.5-1.2b-instruct | generative | 0.73 | 56.4 | 1.78 | 5.93 | 31.12 | 53.3 | 92.8 | 138 | 0 | 0 | 0 |
| lfm2.5-vl-1.6b-extract | vision | 1.31 | 24.3 | 2.16 | 9.1 | 32.65 | 66.7 | 71.7 | 138 | 0 | 0 | 0 |

## Table 2 - Category matrix

Cell = accuracy % (median s); bold = QUALIFIED.

| Model | classification | extraction | summarisation | data_transform | mini_task | multi_step_reasoning | decision | instruction_following | tool_call_shaping | long_context | html_parsing |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| lfm2.5-1.2b-instruct | 55.6 (0.83s) | 80.6 (2.68s) | 50.7 (3.69s) | 66.6 (2.09s) | 58.3 (0.77s) | 3.7 (1.41s) | 67.2 (1.69s) | 67.7 (1.13s) | 22.5 (3.33s) | 73.9 (37.72s) | 60.5 (2.88s) |
| lfm2.5-vl-1.6b-extract | 16.7 (0.85s) | 45.7 (2.5s) | **89.3 (5.18s)** | 27.4 (1.76s) | 25.0 (1.03s) | 0.0 (1.48s) | 29.3 (1.25s) | 19.4 (1.51s) | 0.0 (3.96s) | 0.0 (43.72s) | 7.4 (6.01s) |
| qwen2.5-coder:3b | **94.4 (1.79s)** | 84.6 (5.98s) | 76.0 (11.66s) | **94.7 (6.09s)** | 41.7 (1.94s) | 3.7 (3.41s) | 72.4 (3.11s) | 45.2 (2.67s) | **95.0 (5.1s)** | 91.3 (114.04s) | 93.7 (7.01s) |
| qwen2.5:3b | 83.3 (2.03s) | 70.6 (5.79s) | 71.2 (10.15s) | 89.7 (5.78s) | 50.0 (2.07s) | 11.1 (3.25s) | 77.6 (2.96s) | 64.5 (2.44s) | **100.0 (4.64s)** | 82.6 (112.46s) | 83.8 (7.42s) |

## Table 3 - Domain matrix

Cell = accuracy % (median s); bold = QUALIFIED.

| Model | career | linkedin | influencer | trading | automation | product | coding |
| --- | --- | --- | --- | --- | --- | --- | --- |
| lfm2.5-1.2b-instruct | 71.4 (2.95s) | 57.0 (1.49s) | 47.8 (2.81s) | 37.4 (1.7s) | 62.7 (1.82s) | 50.5 (1.78s) | 60.6 (1.15s) |
| lfm2.5-vl-1.6b-extract | 38.7 (2.7s) | 19.0 (1.31s) | 7.7 (3.71s) | 20.8 (1.25s) | 23.5 (2.1s) | 32.8 (3.96s) | 15.2 (2.93s) |
| qwen2.5-coder:3b | 80.7 (6.83s) | 69.8 (3.05s) | 66.7 (5.31s) | 58.2 (3.17s) | 67.6 (5.64s) | 75.5 (4.77s) | **90.9 (2.76s)** |
| qwen2.5:3b | 82.5 (6.69s) | 71.0 (2.99s) | 68.6 (4.41s) | 59.2 (2.96s) | 71.3 (5.22s) | 71.8 (4.55s) | 60.6 (2.77s) |

## Table 4 - Recommended routing

| Task | Model | Accuracy % | Median s | Alternatives |
| --- | --- | --- | --- | --- |
| category: classification | qwen2.5-coder:3b | 94.4 | 1.79 | - |
| category: extraction | NONE - escalate to cloud | 84.6 | 5.98 | best available: qwen2.5-coder:3b |
| category: summarisation | lfm2.5-vl-1.6b-extract | 89.3 | 5.18 | - |
| category: data_transform | qwen2.5-coder:3b | 94.7 | 6.09 | - |
| category: mini_task | NONE - escalate to cloud | 58.3 | 0.77 | best available: lfm2.5-1.2b-instruct |
| category: multi_step_reasoning | NONE - escalate to cloud | 11.1 | 3.25 | best available: qwen2.5:3b |
| category: decision | NONE - escalate to cloud | 77.6 | 2.96 | best available: qwen2.5:3b |
| category: instruction_following | NONE - escalate to cloud | 67.7 | 1.13 | best available: lfm2.5-1.2b-instruct |
| category: tool_call_shaping | qwen2.5:3b | 100.0 | 4.64 | qwen2.5-coder:3b |
| category: long_context | NONE - escalate to cloud | 91.3 | 114.04 | best available: qwen2.5-coder:3b |
| category: html_parsing | NONE - escalate to cloud | 93.7 | 7.01 | best available: qwen2.5-coder:3b |
| category: embedding_similarity | NONE - escalate to cloud | - | - | best available: - |
| domain: career | NONE - escalate to cloud | 82.5 | 6.69 | best available: qwen2.5:3b |
| domain: linkedin | NONE - escalate to cloud | 71.0 | 2.99 | best available: qwen2.5:3b |
| domain: influencer | NONE - escalate to cloud | 68.6 | 4.41 | best available: qwen2.5:3b |
| domain: trading | NONE - escalate to cloud | 59.2 | 2.96 | best available: qwen2.5:3b |
| domain: automation | NONE - escalate to cloud | 71.3 | 5.22 | best available: qwen2.5:3b |
| domain: product | NONE - escalate to cloud | 75.5 | 4.77 | best available: qwen2.5-coder:3b |
| domain: coding | qwen2.5-coder:3b | 90.9 | 2.76 | - |
| domain: generic | NONE - escalate to cloud | - | - | best available: - |

## Table 5 - Regressions vs previous run

| Model | Category | Previous run | Previous % | Current % | Delta |
| --- | --- | --- | --- | --- | --- |
| lfm2.5-1.2b-instruct | classification | smoke | 33.3 | 55.6 | 22.3 |
| lfm2.5-1.2b-instruct | extraction | smoke | 87.1 | 80.6 | -6.5 |
| lfm2.5-1.2b-instruct | summarisation | smoke | 39.6 | 50.7 | 11.1 |
| lfm2.5-1.2b-instruct | data_transform | smoke | 78.6 | 66.6 | -12.0 |
| lfm2.5-1.2b-instruct | mini_task | smoke | 66.7 | 58.3 | -8.4 |
| lfm2.5-1.2b-instruct | tool_call_shaping | smoke | 41.7 | 22.5 | -19.2 |
| lfm2.5-1.2b-instruct | long_context | smoke | 100.0 | 73.9 | -26.1 |
| lfm2.5-1.2b-instruct | html_parsing | smoke | 87.8 | 60.5 | -27.3 |
| lfm2.5-vl-1.6b-extract | classification | smoke | 0.0 | 16.7 | 16.7 |
| lfm2.5-vl-1.6b-extract | extraction | smoke | 51.4 | 45.7 | -5.7 |
| lfm2.5-vl-1.6b-extract | data_transform | smoke | 4.8 | 27.4 | 22.6 |
| lfm2.5-vl-1.6b-extract | mini_task | smoke | 33.3 | 25.0 | -8.3 |
| lfm2.5-vl-1.6b-extract | decision | smoke | 16.7 | 29.3 | 12.6 |
| lfm2.5-vl-1.6b-extract | html_parsing | smoke | 0.0 | 7.4 | 7.4 |
| qwen2.5-coder:3b | classification | smoke | 100.0 | 94.4 | -5.6 |
| qwen2.5-coder:3b | extraction | smoke | 76.7 | 84.6 | 7.9 |
| qwen2.5-coder:3b | summarisation | smoke | 82.1 | 76.0 | -6.1 |
| qwen2.5-coder:3b | data_transform | smoke | 100.0 | 94.7 | -5.3 |
| qwen2.5-coder:3b | mini_task | smoke | 33.3 | 41.7 | 8.4 |
| qwen2.5-coder:3b | decision | smoke | 83.3 | 72.4 | -10.9 |
| qwen2.5-coder:3b | instruction_following | smoke | 28.6 | 45.2 | 16.6 |
| qwen2.5-coder:3b | long_context | smoke | 100.0 | 91.3 | -8.7 |
| qwen2.5:3b | classification | smoke | 100.0 | 83.3 | -16.7 |
| qwen2.5:3b | data_transform | smoke | 95.2 | 89.7 | -5.5 |
| qwen2.5:3b | mini_task | smoke | 66.7 | 50.0 | -16.7 |
| qwen2.5:3b | multi_step_reasoning | smoke | 0.0 | 11.1 | 11.1 |
| qwen2.5:3b | decision | smoke | 66.7 | 77.6 | 10.9 |
| qwen2.5:3b | instruction_following | smoke | 71.4 | 64.5 | -6.9 |
| qwen2.5:3b | long_context | smoke | 71.4 | 82.6 | 11.2 |
| qwen2.5:3b | html_parsing | smoke | 93.9 | 83.8 | -10.1 |

## Table 6 - Fail list (205 rows scoring below 0.5)

| Model | Test | Var | Status | Score | s | Raw output (200 chars) | Expected |
| --- | --- | --- | --- | --- | --- | --- | --- |
| lfm2.5-1.2b-instruct | auto_cls_01 | 0 | OK | 0.0 | 0.892 | invoice | "support" |
| lfm2.5-1.2b-instruct | li_cls_02 | 0 | OK | 0.0 | 0.859 | hiring | "thought_leadership" |
| lfm2.5-1.2b-instruct | li_cls_03 | 0 | OK | 0.0 | 0.832 | hiring | "promo" |
| lfm2.5-1.2b-instruct | li_cls_04 | 0 | OK | 0.0 | 0.826 | hiring | "personal" |
| lfm2.5-1.2b-instruct | prod_cls_02 | 0 | OK | 0.0 | 0.679 | bug | "ux" |
| lfm2.5-1.2b-instruct | trade_cls_01 | 1 | OK | 0.0 | 0.704 | Bullish | "bearish" |
| lfm2.5-1.2b-instruct | trade_cls_01 | 0 | OK | 0.0 | 0.762 | bullish | "bearish" |
| lfm2.5-1.2b-instruct | trade_cls_02 | 0 | OK | 0.0 | 0.729 | bullish | "neutral" |
| lfm2.5-1.2b-instruct | auto_dt_01 | 2 | FORMAT_FAIL | 0.0 | 1.823 | full_name: Arjun Nair   email: arjun.n@example.com   phone_e164: +91 98765 43210   source: form input | {"full_name": "Arjun Nair", "email": "arjun.n@example.com", "phone_e164": "+919876543210", "source": "typeform"} |
| lfm2.5-1.2b-instruct | li_ext_02 | 0 | OK | 0.3333 | 2.042 | {   "has_cta": true,   "cta_text": "Comment 'GUIDE'",   "hashtags": ["#productmanagement", "#careers"] } | {"has_cta": true, "cta_text": "Comment 'GUIDE' and I'll send it over", "hashtags": ["productmanagement", "careers"]} |
| lfm2.5-1.2b-instruct | career_html_02 | 0 | FORMAT_FAIL | 0.0 | 1.72 | ["Apache Spark", "Airflow", "Python", "SQL"] | {"skills": ["Apache Spark", "Airflow", "Python", "SQL"]} |
| lfm2.5-1.2b-instruct | li_html_03 | 0 | OK | 0.0 | 4.498 | Neha Kulkarni is the Head of Growth at Groww. She reported a reduction in onboarding drop-off from 38% to 29% in one quarter by removing a single field, not through redesign. The post also mentions en | "We cut onboarding drop-off from 38% to 29% in one quarter. The fix was not a redesign. It was removing one field. Threa |
| lfm2.5-1.2b-instruct | prod_html_01 | 0 | FORMAT_FAIL | 0.0 | 1.829 | ["Scheduled report emails", "Dark mode", "Faster dashboard load"] | {"requests": ["Scheduled report emails", "Dark mode", "Faster dashboard load"], "votes": [142, 97, 88]} |
| lfm2.5-1.2b-instruct | if_gwt_01 | 2 | OK | 0.0 | 4.223 | Given a scenario where an organization needs to send scheduled report emails, the process typically involves:  **When** there is a need to automate the sending of periodic reports via email, such as m | "" |
| lfm2.5-1.2b-instruct | if_hashtags_01 | 0 | OK | 0.0 | 0.987 | career growth product leadership skills #careerswitch #productmindset | "" |
| lfm2.5-1.2b-instruct | if_number_only_01 | 0 | OK | 0.0 | 0.544 | 290.00 | "37.00" |
| lfm2.5-1.2b-instruct | if_order_01 | 0 | OK | 0.0 | 0.855 | zeta,alpha,mango,beta | "alpha,beta,mango,zeta" |
| lfm2.5-1.2b-instruct | if_yes_no_01 | 0 | OK | 0.0 | 0.421 | no | "yes" |
| lfm2.5-1.2b-instruct | li_long_01 | 0 | OK | 0.0 | 5.49 | Kiran | "Ritu" |
| lfm2.5-1.2b-instruct | prod_long_01 | 0 | OK | 0.0 | 41.545 | Out of scope items: Section 1, Section 2, Section 3, Section 4, Section 5, Section 6, Section 7, Section 8, Section 9, Section 10, Section 11, Section 12, Section 13, Section 14, Section 15, Section 1 | "" |
| lfm2.5-1.2b-instruct | trade_long_01 | 0 | OK | 0.0 | 37.763 | 25% | "25" |
| lfm2.5-1.2b-instruct | auto_mini_01 | 0 | OK | 0.0 | 0.635 | nimbustudio.in | "nimbusstudio.in" |
| lfm2.5-1.2b-instruct | career_mini_02 | 0 | OK | 0.0 | 0.617 | 5 | "9" |
| lfm2.5-1.2b-instruct | code_mini_01 | 0 | OK | 0.0 | 0.78 | count | "run" |
| lfm2.5-1.2b-instruct | infl_mini_01 | 0 | OK | 0.0 | 0.747 | 528.00 | "4.35" |
| lfm2.5-1.2b-instruct | trade_mini_02 | 0 | OK | 0.0 | 0.652 | 1.92 | "2.54" |
| lfm2.5-1.2b-instruct | auto_ms_01 | 0 | OK | 0.0 | 1.759 | ```json {   "emails_per_day": 336,   "minutes_per_day": 24 } ``` | {"emails_per_day": 518, "minutes_per_day": 35} |
| lfm2.5-1.2b-instruct | career_ms_02 | 0 | FORMAT_FAIL | 0.0 | 1.288 | "A: 0.25, B")   0.5 | {"better": "A", "difference_lakhs": 3.0} |
| lfm2.5-1.2b-instruct | code_ms_01 | 0 | OK | 0.0 | 1.151 | run | "load_order" |
| lfm2.5-1.2b-instruct | infl_ms_01 | 0 | OK | 0.0 | 0.622 | 15 | "3" |
| lfm2.5-1.2b-instruct | li_ms_01 | 0 | FORMAT_FAIL | 0.0 | 1.843 | Post: Post A   Rate: 0.47    Post: Post B   Rate: 0.45 | {"post": "B", "rate": 4.52} |
| lfm2.5-1.2b-instruct | prod_ms_01 | 0 | OK | 0.0 | 0.778 | 1 | "57" |
| lfm2.5-1.2b-instruct | trade_ms_01 | 0 | OK | 0.0 | 1.522 | {   "position_size": 5000,   "risk_reward": 1.2 } | {"position_size": 200, "risk_reward": 2.4} |
| lfm2.5-1.2b-instruct | trade_ms_01 | 1 | OK | 0.0 | 1.761 | {   "position_size": "500 shares",   "risk_reward": "R:R = (Target - Risk) / Risk" } | {"position_size": 200, "risk_reward": 2.4} |
| lfm2.5-1.2b-instruct | trade_ms_01 | 2 | OK | 0.0 | 5.281 | Here's the output in JSON format based on your requirements:  ```json {   "position_size": 3,   "risk_reward": 0.85 } ```  **Explanation:**   - **Position Size:** Based on the entry price (100) and st | {"position_size": 200, "risk_reward": 2.4} |
| lfm2.5-1.2b-instruct | trade_ms_02 | 0 | OK | 0.0 | 0.678 | 1200 | "4365" |
| lfm2.5-1.2b-instruct | trade_ms_03 | 0 | OK | 0.0 | 0.717 | 1476.4 | "1493.91" |
| lfm2.5-1.2b-instruct | auto_sum_01 | 0 | OK | 0.2 | 2.978 | The workflow experienced a series of retries due to hitting the Gmail trigger rate limit, with some messages failing because of an "insufficient permission" error when attempting to append data. Ultim | "" |
| lfm2.5-1.2b-instruct | career_sum_01 | 1 | OK | 0.3333 | 3.942 | - Define the role's strategic impact on reducing onboarding drop-off and improving conversion rates for Meesho’s seller funnel.   - Outline key responsibilities including collaboration with design, da | "" |
| lfm2.5-1.2b-instruct | prod_sum_01 | 0 | OK | 0.0 | 1.942 | - Performance Issues   - User Interface Improvements   - Accessibility Features   | "" |
| lfm2.5-1.2b-instruct | prod_sum_02 | 0 | OK | 0.1667 | 3.915 | - Users rarely create a second workflow, lacking guidance on automation next steps   - Proposal introduces a suggested workflow card from connected apps to address this   - Goal is to increase second- | "" |
| lfm2.5-1.2b-instruct | auto_tool_02 | 0 | FORMAT_FAIL | 0.0 | 1.834 | search_posts(query="n8n", days=30) | {"tool": "search_posts", "args": {"query": "n8n", "days": 30}} |
| lfm2.5-1.2b-instruct | career_tool_01 | 0 | FORMAT_FAIL | 0.0 | 3.488 | I'm sorry, but I can't set reminders or schedule tasks directly. However, you can use your preferred calendar or reminder app to create a task for following up with the Razorpay recruiter on 2026-10-1 | {"tool": "create_task", "args": {"due": "2026-10-12", "priority": "medium"}} |
| lfm2.5-1.2b-instruct | code_tool_01 | 0 | FORMAT_FAIL | 0.0 | 2.672 | I'm sorry, but I can't perform that request. The provided functions do not include any capability to modify or add content to "sync.py" or handle file operations in that specific way. | {"tool": "edit_file", "args": {"path": "sync.py", "action": "modify"}} |
| lfm2.5-1.2b-instruct | infl_tool_01 | 1 | OK | 0.0 | 7.953 | {   "search_posts": "fitness creators 50_000_to_200_000",   "find_creators": {     "niche": "fitness",     "min_followers": 50000,     "max_followers": 200000   },   "send_email": {     "to": "user@ex | {"tool": "find_creators", "args": {"niche": "fitness", "min_followers": 50000, "max_followers": 200000}} |
| lfm2.5-1.2b-instruct | infl_tool_01 | 2 | OK | 0.0 | 7.324 | ```json {   "search_posts": "fitness influencers",   "find_creators": {     "niche": "fitness",     "min_followers": 50000,     "max_followers": 200000   },   "send_email": {     "to": "user@example.c | {"tool": "find_creators", "args": {"niche": "fitness", "min_followers": 50000, "max_followers": 200000}} |
| lfm2.5-1.2b-instruct | infl_tool_01 | 0 | FORMAT_FAIL | 0.0 | 2.817 | <\|tool_call_start\|>[find_creators(niche="fitness", min_followers=50000, max_followers=200000)]<\|tool_call_end\|>I am searching for fitness creators whose follower counts fall within the range of 50,000 | {"tool": "find_creators", "args": {"niche": "fitness", "min_followers": 50000, "max_followers": 200000}} |
| lfm2.5-1.2b-instruct | trade_tool_01 | 0 | FORMAT_FAIL | 0.0 | 3.163 | I don't have access to real-time financial data or market information. For the latest stock price of Infosys, please check a reliable financial news source or your brokerage platform. Let me know if t | {"tool": "get_quote", "args": {"ticker": "INFY"}} |
| lfm2.5-vl-1.6b-extract | auto_cls_01 | 0 | FORMAT_FAIL | 0.0 | 0.928 | spam"} | "support" |
| lfm2.5-vl-1.6b-extract | auto_cls_02 | 0 | OK | 0.0 | 0.852 | spam" | "invoice" |
| lfm2.5-vl-1.6b-extract | career_cls_01 | 0 | FORMAT_FAIL | 0.0 | 0.737 | mid"} | "senior" |
| lfm2.5-vl-1.6b-extract | career_cls_02 | 0 | FORMAT_FAIL | 0.0 | 0.725 | mid"} | "junior" |
| lfm2.5-vl-1.6b-extract | code_cls_01 | 0 | OK | 0.0 | 0.925 | logic_error" | "null_reference" |
| lfm2.5-vl-1.6b-extract | code_cls_02 | 0 | OK | 0.0 | 1.001 | logic_error" | "import_error" |
| lfm2.5-vl-1.6b-extract | li_cls_01 | 2 | FORMAT_FAIL | 0.0 | 1.007 | personal"} | "hiring" |
| lfm2.5-vl-1.6b-extract | li_cls_01 | 1 | FORMAT_FAIL | 0.0 | 0.961 | personal"} | "hiring" |
| lfm2.5-vl-1.6b-extract | li_cls_01 | 0 | FORMAT_FAIL | 0.0 | 0.873 | personal"} | "hiring" |
| lfm2.5-vl-1.6b-extract | li_cls_02 | 0 | FORMAT_FAIL | 0.0 | 0.857 | personal"} | "thought_leadership" |
| lfm2.5-vl-1.6b-extract | li_cls_03 | 0 | FORMAT_FAIL | 0.0 | 0.891 | personal"} | "promo" |
| lfm2.5-vl-1.6b-extract | li_cls_04 | 0 | FORMAT_FAIL | 0.0 | 0.891 | personal"} | "personal" |
| lfm2.5-vl-1.6b-extract | prod_cls_02 | 0 | OK | 0.0 | 0.707 | bug" | "ux" |
| lfm2.5-vl-1.6b-extract | trade_cls_01 | 2 | OK | 0.0 | 0.808 | bullish" | "bearish" |
| lfm2.5-vl-1.6b-extract | trade_cls_02 | 0 | OK | 0.0 | 0.708 | bullish" | "neutral" |
| lfm2.5-vl-1.6b-extract | auto_dt_01 | 2 | FORMAT_FAIL | 0.0 | 2.426 | {"form": "typeform", "answers": {"first": "arjun", "last": "nair", "mail": "arjun.n@example.com", "mobile": "98765 43210"}}} | {"full_name": "Arjun Nair", "email": "arjun.n@example.com", "phone_e164": "+919876543210", "source": "typeform"} |
| lfm2.5-vl-1.6b-extract | auto_dt_01 | 0 | FORMAT_FAIL | 0.0 | 2.175 | {"form":"typeform", "answers": {"first": "arjun", "last": "nair", "mail": "arjun.n@example.com", "mobile": "98765 43210"}}} | {"full_name": "Arjun Nair", "email": "arjun.n@example.com", "phone_e164": "+919876543210", "source": "typeform"} |
| lfm2.5-vl-1.6b-extract | auto_dt_01 | 1 | FORMAT_FAIL | 0.0 | 2.101 | {"form": "typeform", "answers": {"first": "arjun", "last": "nair", "mail": "arjun.n@example.com", "mobile": "98765 43210"}}} | {"full_name": "Arjun Nair", "email": "arjun.n@example.com", "phone_e164": "+919876543210", "source": "typeform"} |
| lfm2.5-vl-1.6b-extract | auto_dt_02 | 0 | OK | 0.0 | 0.704 | 2026-11-07"} | "2026-11-07" |
| lfm2.5-vl-1.6b-extract | infl_dt_01 | 0 | OK | 0.0 | 1.674 | {"Rates": "Reel - 45k \| Story (3 frames) - 12k \| Static post - 25k"} | {"rates": [{"deliverable": "reel", "price_inr": 45000}, {"deliverable": "story", "price_inr": 12000}, {"deliverable": "s |
| lfm2.5-vl-1.6b-extract | li_dt_01 | 0 | OK | 0.3333 | 0.779 | {"reactions": 1200} | {"reactions": 1200, "comments": 87, "reposts": 14} |
| lfm2.5-vl-1.6b-extract | trade_dt_01 | 0 | OK | 0.1429 | 1.622 | {"symbol": "reliance", "date": "03-10-2026", "row": 2841} | {"symbol": "RELIANCE", "date": "2026-10-03", "open": 2841.0, "high": 2868.5, "low": 2830.2, "close": 2855.9, "volume": 5 |
| lfm2.5-vl-1.6b-extract | auto_dec_02 | 0 | OK | 0.0 | 1.178 | {"decision": "escalate"} | {"decision": "auto_handle"} |
| lfm2.5-vl-1.6b-extract | career_dec_01 | 0 | OK | 0.0 | 1.387 | {"decision": "needs_more_info?"} | {"decision": "apply"} |
| lfm2.5-vl-1.6b-extract | career_dec_02 | 0 | OK | 0.0 | 1.279 | {"decision": "needs_more_info?"} | {"decision": "skip"} |
| lfm2.5-vl-1.6b-extract | infl_dec_01 | 0 | OK | 0.0 | 1.293 | {"decision": "no_fit"} | {"decision": "maybe"} |
| lfm2.5-vl-1.6b-extract | li_dec_02 | 0 | OK | 0.0 | 1.066 | {"decision": "flag"} | {"decision": "reply"} |
| lfm2.5-vl-1.6b-extract | prod_dec_01 | 0 | OK | 0.25 | 1.013 | {"decision": "p0"} | {"decision": "P1"} |
| lfm2.5-vl-1.6b-extract | trade_dec_01 | 0 | OK | 0.0 | 1.197 | {"decision": "take"} | {"decision": "skip"} |
| lfm2.5-vl-1.6b-extract | trade_dec_02 | 1 | OK | 0.0 | 1.258 | {"decision": 0} | {"decision": "take"} |
| lfm2.5-vl-1.6b-extract | auto_ext_02 | 0 | FORMAT_FAIL | 0.0 | 2.145 | {"sender_name": "Kiran Mehta", "due_date (ISO date or null): "2026-10-15", "amount_inr": 0} | {"sender_name": "Kiran Mehta", "intent": "invoice", "due_date": "2026-10-15", "amount_inr": 84000} |
| lfm2.5-vl-1.6b-extract | auto_ext_02 | 1 | OK | 0.0 | 2.563 | {"sender_name": "personal", "intent": "support", "due_date as YYYY-MM-DD or null": "null", "amount_inr as integer or null": 0} | {"sender_name": "Kiran Mehta", "intent": "invoice", "due_date": "2026-10-15", "amount_inr": 84000} |
| lfm2.5-vl-1.6b-extract | career_ext_02 | 0 | FORMAT_FAIL | 0.0 | 2.976 | {"Swiggy is hiring a Data Engineer in Hyderabad. Fully in-office role. Minimum 3 years with Spark and Airflow. Compensation as per industry standards.", "work_mode": "onsite", "min_years": 3, "salary_ | {"title": "Data Engineer", "company": "Swiggy", "location": "Hyderabad", "work_mode": "onsite", "min_years": 3, "salary_ |
| lfm2.5-vl-1.6b-extract | infl_ext_01 | 0 | FORMAT_FAIL | 0.0 | 3.176 | {"Rohan \| Strength coach, Pune \| 184K on Instagram \| Helping desk workers get strong \| Brand collabs: collab@rohanlifts.in", "niche": "strength coach", "follower_count (integer): 1840000, "contact_ema | {"niche": "fitness", "follower_count": 184000, "contact_email": "collab@rohanlifts.in", "location": "Pune"} |
| lfm2.5-vl-1.6b-extract | infl_ext_02 | 0 | FORMAT_FAIL | 0.0 | 4.92 | {"Money talk for 20-somethings. SIPs, taxes, first salary mistakes. 52.3K and growing. DM for collabs.", "Money talk for 20-somethings. SIPs, taxes, first salary mistakes. 52.3K and growing. DM for co | {"niche": "personal finance", "follower_count": 52300, "contact_email": null, "location": null} |
| lfm2.5-vl-1.6b-extract | li_ext_02 | 0 | OK | 0.3333 | 1.512 | {"has_cta": true, "hashtags": ["#productmanagement", "#careers"]} | {"has_cta": true, "cta_text": "Comment 'GUIDE' and I'll send it over", "hashtags": ["productmanagement", "careers"]} |
| lfm2.5-vl-1.6b-extract | trade_ext_01 | 0 | OK | 0.2 | 2.302 | {"ticker": "tatamotors", "side": "sell", "entry (number): 1, stop (number): 2, target (number): 3, risk (small): 1, trend day setup": true} | {"ticker": "TATAMOTORS", "side": "buy", "entry": 912.5, "stop": 896, "target": 948} |
| lfm2.5-vl-1.6b-extract | auto_html_01 | 0 | FORMAT_FAIL | 0.0 | 3.587 | {"table<tr><td><b>Order</b></td><td>ORD-77812</td></tr><tr><td><b>Total</b></td><td>&#8377; 2,499.00</td></tr><tr><td><b>Expected delivery</b></td><td>Thu, 8 Oct 2026</td></tr></table>"} | {"order_id": "ORD-77812", "total_inr": 2499, "delivery_date": "2026-10-08"} |
| lfm2.5-vl-1.6b-extract | career_html_01 | 0 | FORMAT_FAIL | 0.0 | 7.056 | {"<li class="jobs-search-results__list-item"><a class="job-card-list__title" href="/jobs/view/412">Data Engineer</a><span class="job-card-container__primary-description">Swiggy</span><li class="job-ca | {"title": "Data Engineer", "company": "Swiggy", "location": "Hyderabad, Telangana, India", "posted_days_ago": 3, "easy_a |
| lfm2.5-vl-1.6b-extract | code_html_01 | 0 | FORMAT_FAIL | 0.0 | 4.236 | {"div class="gh-header"><h1><bdi>AttributeError in sync.run when order is None</bdi> <span class="f1-light">#418</span></h1><span class="State State--open">Open</span><div class="labels"><a class="Iss | {"number": 418, "title": "AttributeError in sync.run when order is None", "state": "open", "labels": ["bug", "P1"]} |
| lfm2.5-vl-1.6b-extract | infl_html_01 | 0 | FORMAT_FAIL | 0.0 | 4.969 | {"header"><h2 class="x1lliihq">rohanlifts</h2><ul><li><span title="612">612</span> posts</li><li><a href="/rohanlifts/followers/"><span title="184K">184K</span> followers</a></li><li><span>412</span>  | {"username": "rohanlifts", "followers": 184000, "posts": 612} |
| lfm2.5-vl-1.6b-extract | li_html_01 | 2 | FORMAT_FAIL | 0.0 | 9.099 | {"div class="feed-shared-update-v2"><div class="update-components-actor"><span class="update-components-actor__name"><span aria-hidden="true">Neha Kulkarni</span></span><span class="update-components- | {"author": "Neha Kulkarni", "headline": "Head of Growth at Groww", "reactions": 1204, "comments": 87, "reposts": 14, "ag |
| lfm2.5-vl-1.6b-extract | li_html_01 | 1 | FORMAT_FAIL | 0.0 | 8.91 | {"div class="feed-shared-update-v2"><div class="update-components-actor"><span class="update-components-actor__name"><span aria-hidden="true">Neha Kulkarni</span></span><span class="update-components- | {"author": "Neha Kulkarni", "headline": "Head of Growth at Groww", "reactions": 1204, "comments": 87, "reposts": 14, "ag |
| lfm2.5-vl-1.6b-extract | li_html_01 | 0 | FORMAT_FAIL | 0.0 | 9.41 | {"div class="feed-shared-update-v2"><div class="update-components-actor"><span class="update-components-actor__name"><span aria-hidden="true">Neha Kulkarni</span></span><span class="update-components- | {"author": "Neha Kulkarni", "headline": "Head of Growth at Groww", "reactions": 1204, "comments": 87, "reposts": 14, "ag |
| lfm2.5-vl-1.6b-extract | li_html_02 | 0 | OK | 0.0 | 8.531 | {"div class="feed-shared-update-v2"><div class="update-components-actor"><span class="update-components-actor__name"><span aria-hidden="true">Neha Kulkarni</span></span><span class="update-components- | "87" |
| lfm2.5-vl-1.6b-extract | li_html_03 | 0 | OK | 0.0 | 8.62 | {"div class="feed-shared-update-v2"><div class="update-components-actor"><span class="update-components-actor__name"><span aria-hidden="true">Neha Kulkarni</span></span><span class="update-components- | "We cut onboarding drop-off from 38% to 29% in one quarter. The fix was not a redesign. It was removing one field. Threa |
| lfm2.5-vl-1.6b-extract | prod_html_01 | 0 | FORMAT_FAIL | 0.0 | 4.093 | {"div class="board"><div class="card"><h3>Scheduled report emails</h3><span class="votes">142</span></div><div class="card"><h3>Dark mode</h3><span class="votes">97</span></div><div class="card"><h3>F | {"requests": ["Scheduled report emails", "Dark mode", "Faster dashboard load"], "votes": [142, 97, 88]} |
| lfm2.5-vl-1.6b-extract | trade_html_01 | 0 | FORMAT_FAIL | 0.0 | 3.143 | {"div class="quote"><span class="sym">HDFCBANK</span><span class="ltp">1,642.30</span><span class="chg down">-70.15 (-4.10%)</span><div class="meta">Vol: 1,82,34,500</div></div>", "} | {"symbol": "HDFCBANK", "last": 1642.3, "change_pct": -4.1, "volume": 18234500} |
| lfm2.5-vl-1.6b-extract | if_bullets_01 | 0 | OK | 0.0 | 4.409 | - Data size is large and may cause memory issues", - data structure is not well organized", - data access patterns are complex", - data volume is high", - data volume is high", - data volume is high", | "" |
| lfm2.5-vl-1.6b-extract | if_code_only_01 | 0 | OK | 0.0 | 3.353 | ```python fenced block:", "fenced_block":"", "fenced_block_filled_block": "", "fenced_block_filled_block": "", "fenced_block_filled_block": "", "fenced_block_filled_block": "", "fenced_block_filled_bl | "" |
| lfm2.5-vl-1.6b-extract | if_csv_01 | 0 | OK | 0.0 | 1.185 | {"name": "Rohan", "followers": 184000} | "name,followers\nRohan,184000\nMeera,52300" |
| lfm2.5-vl-1.6b-extract | if_gwt_01 | 1 | OK | 0.0 | 8.052 | Given: I am scheduled to present a report at 10:00 AM on the 15th of this month. Then: I have already received the report via email and can now proceed with my presentation.", Then: Then: I have alrea | "" |
| lfm2.5-vl-1.6b-extract | if_gwt_01 | 2 | OK | 0.0 | 7.846 | Scheduled report emails are sent to the recipient's inbox or mailbox, with a delay of 1-3 days. They are formatted to match the recipient's email address and name, and are sent from the sender's email | "" |
| lfm2.5-vl-1.6b-extract | if_gwt_01 | 0 | OK | 0.0 | 5.331 | Sure! Here’s a user story for scheduled report emails in the same format:  Given <context> as <context> (e.g., "the project", "the team", "the product", "the system", "the organization", "the market", | "" |
| lfm2.5-vl-1.6b-extract | if_hashtags_01 | 0 | OK | 0.0 | 2.292 | career_switching_product_management: true, "career_switching_product_management": true, "career_switching_product_management": true, "career_switching_product_management": true} | "" |
| lfm2.5-vl-1.6b-extract | if_no_word_01 | 0 | OK | 0.0 | 1.638 | A product manager is responsible for defining, developing, and launching products by working closely with cross-functional teams to identify customer needs, design solutions, and manage timelines and  | "" |
| lfm2.5-vl-1.6b-extract | if_number_only_01 | 0 | OK | 0.0 | 0.586 | 10.5 | "37.00" |
| lfm2.5-vl-1.6b-extract | if_order_01 | 0 | OK | 0.0 | 1.378 | mango,beta,alpha,zeta", "zeta,alpha,beta,zeta"} | "alpha,beta,mango,zeta" |
| lfm2.5-vl-1.6b-extract | if_yes_no_01 | 0 | OK | 0.0 | 0.469 | no"} | "yes" |
| lfm2.5-vl-1.6b-extract | auto_long_01 | 0 | OK | 0.0 | 12.591 | 18th is a Sunday. Proposing Tuesday 20 October instead. 21 October works. | "2026-10-21" |
| lfm2.5-vl-1.6b-extract | career_long_01 | 1 | OK | 0.0 | 44.187 | {"section 1. Our engineering culture values ownership, written communication and small reversible changes. Teams run two-week cycles with a demo on alternate Fridays. We invest in onboarding, internal | "" |
| lfm2.5-vl-1.6b-extract | career_long_01 | 2 | OK | 0.0 | 43.725 | {"section 1. Our engineering culture values ownership, written communication and small reversible changes. Teams run two-week cycles with a demo on alternate Fridays. We invest in onboarding, internal | "" |
| lfm2.5-vl-1.6b-extract | career_long_01 | 0 | OK | 0.0 | 43.718 | {"section 1": "our engineering culture values ownership, written communication, small reversible changes. teams run two-week cycles with a demo on alternate fridays. we invest in onboarding, internal  | "" |
| lfm2.5-vl-1.6b-extract | career_long_02 | 0 | OK | 0.0 | 45.649 | {"section 1. Our engineering culture values ownership, written communication and small reversible changes. Teams run two-week cycles with a demo on alternate Fridays. We invest in onboarding, internal | "45" |
| lfm2.5-vl-1.6b-extract | code_long_01 | 0 | OK | 0.0 | 14.605 | {"10:00:00 api-gateway OK 200", "10:01:00 api-gateway OK 200", "10:02:00 api-gateway OK 200", "10:03:00 api-gateway OK 200", "10:04:00 api-gateway OK 200", "10:05:00 api-gateway OK 200", "10:06:00 api | "auth-service" |
| lfm2.5-vl-1.6b-extract | infl_long_01 | 0 | OK | 0.0 | 37.802 | {"section_1": true} | "90" |
| lfm2.5-vl-1.6b-extract | li_long_01 | 0 | OK | 0.0 | 8.719 | {"Comment 1": "sana", "Comment 2": "vikram", "Comment 3": "arjun", "Comment 4": "meera", "Comment 5": "dev", "Comment 6": "priya", "Comment 7": "ritu", "Comment 8": "kiran", "Comment 9": "ananya", "Co | "Ritu" |
| lfm2.5-vl-1.6b-extract | prod_long_01 | 0 | OK | 0.0 | 51.004 | {"section 1. Our engineering culture values ownership, written communication and small reversible changes. Teams run two-week cycles with a demo on alternate Fridays. We invest in onboarding, internal | "" |
| lfm2.5-vl-1.6b-extract | trade_long_01 | 0 | OK | 0.0 | 77.975 | {"section 1. Our engineering culture values ownership, written communication and small reversible changes. Teams run two-week cycles with a demo on alternate Fridays. We invest in onboarding, internal | "25" |
| lfm2.5-vl-1.6b-extract | auto_mini_01 | 0 | OK | 0.0 | 1.029 | kiron.m@nimbusstudio.in"} | "nimbusstudio.in" |
| lfm2.5-vl-1.6b-extract | career_mini_02 | 0 | OK | 0.0 | 0.73 | 3.5 | "9" |
| lfm2.5-vl-1.6b-extract | code_mini_01 | 0 | FORMAT_FAIL | 0.0 | 2.93 | The error occurs because `order` is not a list of items, but rather a dictionary with keys like `items`. The function name should be `sync_items_count()` instead of `sync.py`.  To fix this, you can us | "run" |
| lfm2.5-vl-1.6b-extract | infl_mini_01 | 0 | OK | 0.0 | 0.883 | {"engagement_rate": 4.5} | "4.35" |
| lfm2.5-vl-1.6b-extract | li_mini_02 | 2 | OK | 0.0 | 1.201 | an email subject for this news: "launching a free 5-day n8n email course on monday" | "" |
| lfm2.5-vl-1.6b-extract | li_mini_02 | 1 | OK | 0.0 | 0.896 | "Announcement: Free 5-Day n8n Email Course Launch" | "" |
| lfm2.5-vl-1.6b-extract | li_mini_02 | 0 | OK | 0.0 | 1.026 | Subject: Free 5-day n8n email course launch"} | "" |
| lfm2.5-vl-1.6b-extract | trade_mini_01 | 0 | OK | 0.0 | 9.175 | Infosys (INFY) is a company with a capital structure of 100% owned by the government of India. The capital structure is structured in such a way that the government of India holds 100% of the capital, | "INFY" |
| lfm2.5-vl-1.6b-extract | trade_mini_02 | 0 | OK | 0.0 | 0.786 | {"percentage_change": 1.6} | "2.54" |
| lfm2.5-vl-1.6b-extract | auto_ms_01 | 0 | OK | 0.0 | 1.53 | {"emails_per_day": 196, "minutes_per_day": 1176} | {"emails_per_day": 518, "minutes_per_day": 35} |
| lfm2.5-vl-1.6b-extract | career_ms_01 | 0 | OK | 0.0 | 1.388 | {"meets_requirement": false, "gap_years": 0} | {"meets": false, "gap_years": -1} |
| lfm2.5-vl-1.6b-extract | career_ms_02 | 0 | OK | 0.0 | 2.429 | {"A": "32 lpa fixed + 4 lpa bonus, bengaluru, rent 40k/month", "B": "30 lpa fixed, remote, rent 15k/month"} | {"better": "A", "difference_lakhs": 3.0} |
| lfm2.5-vl-1.6b-extract | code_ms_01 | 0 | FORMAT_FAIL | 0.0 | 9.943 | The function `run` is where the `None` originates, as it calls the `enrich` function and returns its result. The call chain is as follows:  1. `run(42)` → `enrich(load_order(42))` → `run(load_order(42 | "load_order" |
| lfm2.5-vl-1.6b-extract | infl_ms_01 | 0 | FORMAT_FAIL | 0.0 | 6.23 | To determine how many reels the brand can afford, we need to calculate the total cost per reel and then find out how many reels fit within the brand’s budget.  First, let's break down the creator char | "3" |
| lfm2.5-vl-1.6b-extract | li_ms_01 | 0 | FORMAT_FAIL | 0.0 | 2.415 | {"post_a": "1200", "rate_b": 9, "rate_b": 9, "engagement_rate = (reactions+comments+reposts)/impressions*100", "return": 9} | {"post": "B", "rate": 4.52} |
| lfm2.5-vl-1.6b-extract | prod_ms_01 | 0 | OK | 0.0 | 3.387 | {"trial_users_4200_per_month": 4200, "31% never make a second workflow": 0.31, "PRD aims to cut that to 22%": true, "Paid conversion is 18% for users with 2+ workflows and 3% for others": true, "How m | "57" |
| lfm2.5-vl-1.6b-extract | trade_ms_01 | 0 | OK | 0.0 | 1.25 | {"position_size": 100, "risk_reward_ratio": 1.2} | {"position_size": 200, "risk_reward": 2.4} |
| lfm2.5-vl-1.6b-extract | trade_ms_01 | 1 | OK | 0.0 | 1.416 | {"position_size": 50000, "risk_reward_ratio": 0.02} | {"position_size": 200, "risk_reward": 2.4} |
| lfm2.5-vl-1.6b-extract | trade_ms_01 | 2 | OK | 0.0 | 1.421 | {"position_sizing": "50000", "risk_reward": "0.02"} | {"position_size": 200, "risk_reward": 2.4} |
| lfm2.5-vl-1.6b-extract | trade_ms_02 | 0 | OK | 0.0 | 0.839 | The net profit is 60. | "4365" |
| lfm2.5-vl-1.6b-extract | trade_ms_03 | 0 | OK | 0.0 | 0.599 | No"} | "1493.91" |
| lfm2.5-vl-1.6b-extract | auto_tool_01 | 0 | FORMAT_FAIL | 0.0 | 3.922 | {"search_posts(query": "invoice", "find_creators(niche": "invoice", "send_email(to": "kiran@nimbusstudio.in", "get_quote(ticker": "invoice", "edit_file(path": "invoice", "Return JSON": true}} | {"tool": "send_email", "args": {"to": "kiran@nimbusstudio.in", "subject": "Invoice INV-2291 received"}} |
| lfm2.5-vl-1.6b-extract | auto_tool_02 | 0 | FORMAT_FAIL | 0.0 | 4.051 | {"search_posts(query": "n8n", "find_creators(niche": "n8n", "send_email(to": "n8n@n8n.com", "create_task(title": "N8n for N8n", "get_quote(ticker": "n8n", "edit_file(path": "n8n/edited.txt", "Return J | {"tool": "search_posts", "args": {"query": "n8n", "days": 30}} |
| lfm2.5-vl-1.6b-extract | career_tool_01 | 0 | FORMAT_FAIL | 0.0 | 3.952 | {"search_posts(query": "razerpay", "find_creators(niche": "razerpay", "send_email(to": "me", "create_task(title": "Follow up with Razorpay recruiter", "get_quote(ticker": "razerpay", "edit_file(path": | {"tool": "create_task", "args": {"due": "2026-10-12", "priority": "medium"}} |
| lfm2.5-vl-1.6b-extract | code_tool_01 | 0 | FORMAT_FAIL | 0.0 | 4.147 | {"search_posts(query": "sync", "find_creators(niche": "sync", "send_email(to": "sync@sync.com", "create_task(title": "Sync Posts", "get_quote(ticker": "sync", "edit_file(path": "sync", "Return JSON"} | {"tool": "edit_file", "args": {"path": "sync.py", "action": "modify"}} |
| lfm2.5-vl-1.6b-extract | infl_tool_01 | 2 | FORMAT_FAIL | 0.0 | 3.707 | {"search_posts(query": "fitness influencers", "find_creators(niche": "fitness", "send_email(to": "sender@domain.com", "create_task(title": "Fitness Influencer Outreach", "get_quote(ticker": "inbound", | {"tool": "find_creators", "args": {"niche": "fitness", "min_followers": 50000, "max_followers": 200000}} |
| lfm2.5-vl-1.6b-extract | infl_tool_01 | 0 | FORMAT_FAIL | 0.0 | 3.971 | {"search_posts(query": "fitness", "find_creators(niche": "fitness", "send_email(to": "sender@domain.com", "create_task(title": "Fitness Creator", "get_quote(ticker": "dollar sign", "edit_file(path": " | {"tool": "find_creators", "args": {"niche": "fitness", "min_followers": 50000, "max_followers": 200000}} |
| lfm2.5-vl-1.6b-extract | infl_tool_01 | 1 | FORMAT_FAIL | 0.0 | 3.543 | {"search_posts(query": "fitness", "find_creators(niche": "fitness", "send_email(to": "sender@domain.com", "create_task(title": "Fitness Post", "get_quote(ticker": "dollar sign", "edit_file(path": "pat | {"tool": "find_creators", "args": {"niche": "fitness", "min_followers": 50000, "max_followers": 200000}} |
| lfm2.5-vl-1.6b-extract | li_tool_01 | 0 | FORMAT_FAIL | 0.0 | 3.976 | {"search_posts(query": "ai agent", "find_creators(niche": "ai agent", "send_email(to": "sender@company.com", "create_task(title": "AI Agent Development", "get_quote(ticker": "aia", "edit_file(path": " | {"tool": "search_posts", "args": {"query": "AI agents", "days": 7}} |
| lfm2.5-vl-1.6b-extract | prod_tool_01 | 0 | FORMAT_FAIL | 0.0 | 3.827 | {"search_posts(query": "csv date export", "find_creators(niche": "data processing", "send_email(to": "admin@company.com", "create_task(title": "CSV date export bug fix", "get_quote(ticker": "usd", "ed | {"tool": "create_task", "args": {"due": "2026-10-10", "priority": "high"}} |
| lfm2.5-vl-1.6b-extract | trade_tool_01 | 0 | FORMAT_FAIL | 0.0 | 4.187 | {"search_posts(query": "infosys", "find_creators(niche": "infosys", "send_email(to": "sender@company.com", "create_task(title": "Infosys", "get_quote(ticker": "infosys", "edit_file(path": "path/to/fil | {"tool": "get_quote", "args": {"ticker": "INFY"}} |
| qwen2.5-coder:3b | li_cls_04 | 0 | OK | 0.0 | 1.373 | thought_leadership | "personal" |
| qwen2.5-coder:3b | if_gwt_01 | 1 | OK | 0.0 | 4.076 | Given: A user has set up a scheduled email report to be sent at 10 AM every day. When: The scheduled time arrives. Then: The report is automatically emailed to the specified recipients. | "" |
| qwen2.5-coder:3b | if_hashtags_01 | 0 | OK | 0.0 | 1.662 | career switch product management tips success | "" |
| qwen2.5-coder:3b | if_json_only_01 | 2 | FORMAT_FAIL | 0.0 | 2.636 | ```json {   "status": "ok",   "count": 3 } ``` | {"status": "ok", "count": 3} |
| qwen2.5-coder:3b | if_json_only_01 | 0 | FORMAT_FAIL | 0.0 | 2.699 | ```json {   "status": "ok",   "count": 3 } ``` | {"status": "ok", "count": 3} |
| qwen2.5-coder:3b | if_json_only_01 | 1 | FORMAT_FAIL | 0.0 | 2.495 | ```json {   "status": "ok",   "count": 3 } ``` | {"status": "ok", "count": 3} |
| qwen2.5-coder:3b | if_no_word_01 | 0 | OK | 0.0 | 3.221 | A product manager oversees the development and success of products, ensuring they meet user needs and business goals through strategic planning and execution. | "" |
| qwen2.5-coder:3b | if_yes_no_01 | 0 | OK | 0.0 | 1.421 | no | "yes" |
| qwen2.5-coder:3b | trade_long_01 | 0 | OK | 0.0 | 115.917 | 25% | "25" |
| qwen2.5-coder:3b | career_mini_02 | 0 | OK | 0.0 | 1.685 | 5 | "9" |
| qwen2.5-coder:3b | infl_mini_01 | 0 | FORMAT_FAIL | 0.0 | 16.771 | To compute the engagement rate:  \[ \text{Engagement Rate} = \left( \frac{\text{Likes} + \text{Comments}}{\text{Followers}} \right) \times 100 \]  Plugging in the given values:  \[ \text{Engagement Ra | "4.35" |
| qwen2.5-coder:3b | li_mini_01 | 0 | OK | 0.0 | 2.921 | "Explore the reasons behind N8N workflow failures and how to maintain them beyond 30 days." | "" |
| qwen2.5-coder:3b | li_mini_02 | 1 | OK | 0.0 | 2.441 | "Free 5-Day N8N Email Course Launches on Monday!" | "" |
| qwen2.5-coder:3b | li_mini_02 | 0 | OK | 0.0 | 3.051 | "Free 5-Day N8n Email Course Launches Tomorrow!" | "" |
| qwen2.5-coder:3b | prod_mini_01 | 0 | OK | 0.0 | 1.563 | P1 | "P0" |
| qwen2.5-coder:3b | trade_mini_02 | 0 | OK | 0.0 | 1.549 | 3.9% | "2.54" |
| qwen2.5-coder:3b | auto_ms_01 | 0 | OK | 0.0 | 3.822 | {   "emails_per_day": 252,   "minutes_per_day": 1800 } | {"emails_per_day": 518, "minutes_per_day": 35} |
| qwen2.5-coder:3b | career_ms_02 | 0 | OK | 0.0 | 3.747 | {   "better": "B",   "difference_lakhs": 2.0 } | {"better": "A", "difference_lakhs": 3.0} |
| qwen2.5-coder:3b | code_ms_01 | 0 | OK | 0.0 | 2.759 | run | "load_order" |
| qwen2.5-coder:3b | infl_ms_01 | 0 | FORMAT_FAIL | 0.0 | 28.016 | To determine how many reels the brand can afford, we need to calculate the total cost per reel including GST and then divide the total budget by this amount.  First, let's find the total cost per reel | "3" |
| qwen2.5-coder:3b | li_ms_01 | 0 | OK | 0.0 | 4.223 | {   "post": "Post A",   "rate": 34.86 } | {"post": "B", "rate": 4.52} |
| qwen2.5-coder:3b | prod_ms_01 | 0 | OK | 0.0 | 2.166 | 450 | "57" |
| qwen2.5-coder:3b | trade_ms_01 | 0 | OK | 0.0 | 3.403 | {   "position_size": 4,   "risk_reward": 2.8 } | {"position_size": 200, "risk_reward": 2.4} |
| qwen2.5-coder:3b | trade_ms_01 | 2 | OK | 0.0 | 4.007 | {   "position_size": 476,   "risk_reward": 1.1 } | {"position_size": 200, "risk_reward": 2.4} |
| qwen2.5-coder:3b | trade_ms_01 | 1 | OK | 0.0 | 3.421 | {   "position_size": 48,   "risk_reward": 1.12 } | {"position_size": 200, "risk_reward": 2.4} |
| qwen2.5-coder:3b | trade_ms_02 | 0 | OK | 0.0 | 2.01 | -1750 | "4365" |
| qwen2.5-coder:3b | trade_ms_03 | 0 | OK | 0.0 | 2.954 | 1567.20 | "1493.91" |
| qwen2.5-coder:3b | infl_sum_01 | 0 | OK | 0.0 | 5.31 | Consistency, Training, Nutrition | "" |
| qwen2.5:3b | code_cls_01 | 0 | OK | 0.0 | 2.08 | type_error | "null_reference" |
| qwen2.5:3b | li_cls_04 | 0 | OK | 0.0 | 2.124 | thought_leadership | "personal" |
| qwen2.5:3b | trade_cls_01 | 2 | FORMAT_FAIL | 0.0 | 5.117 | For this headline, the sentiment towards HDFC Bank is **bearish**. The reason for this judgment is that the company has lowered its loan growth guidance and share prices have subsequently dropped, ind | "bearish" |
| qwen2.5:3b | li_ext_01 | 0 | OK | 0.1667 | 4.522 | {   "companies": [],   "people": [     "Zomato",     "Blinkit",     "Deepinder Goyal"   ] } | {"companies": ["Zomato", "Blinkit"], "people": ["Deepinder Goyal"]} |
| qwen2.5:3b | prod_html_01 | 0 | OK | 0.0 | 8.327 | {   "requests": [     {       "title": "Scheduled report emails",       "votes": 142     },     {       "title": "Dark mode",       "votes": 97     },     {       "title": "Faster dashboard load",     | {"requests": ["Scheduled report emails", "Dark mode", "Faster dashboard load"], "votes": [142, 97, 88]} |
| qwen2.5:3b | if_csv_01 | 0 | OK | 0.0 | 3.124 | Rohan,184000\nMeera,52300 | "name,followers\nRohan,184000\nMeera,52300" |
| qwen2.5:3b | if_hashtags_01 | 0 | OK | 0.0 | 1.818 | career-switching product-management | "" |
| qwen2.5:3b | if_json_only_01 | 0 | FORMAT_FAIL | 0.0 | 4.098 | ```json {   "status": "ok",   "count": 3 } ``` | {"status": "ok", "count": 3} |
| qwen2.5:3b | if_order_01 | 0 | OK | 0.0 | 1.594 | alpha,beta,zeta,mango | "alpha,beta,mango,zeta" |
| qwen2.5:3b | if_yes_no_01 | 0 | OK | 0.0 | 1.027 | no | "yes" |
| qwen2.5:3b | auto_long_01 | 0 | OK | 0.0 | 37.63 | 20261021 | "2026-10-21" |
| qwen2.5:3b | code_long_01 | 0 | OK | 0.0 | 18.745 | billing-service | "auth-service" |
| qwen2.5:3b | code_mini_01 | 0 | OK | 0.0 | 2.045 | order.items.count() | "run" |
| qwen2.5:3b | infl_mini_01 | 0 | OK | 0.0 | 1.808 | 2.05 | "4.35" |
| qwen2.5:3b | li_mini_02 | 2 | OK | 0.0 | 2.098 | Free 5-Day n8n Email Course Launching Mon! | "" |
| qwen2.5:3b | li_mini_02 | 1 | OK | 0.0 | 2.276 | Free 5-Day n8n Email Course Launching Monday! | "" |
| qwen2.5:3b | prod_mini_01 | 0 | OK | 0.0 | 1.542 | P1 | "P0" |
| qwen2.5:3b | trade_mini_02 | 0 | OK | 0.0 | 1.496 | 3.22 | "2.54" |
| qwen2.5:3b | auto_ms_01 | 0 | OK | 0.0 | 3.637 | {     "emails_per_day": 372,     "minutes_per_day": 180 } | {"emails_per_day": 518, "minutes_per_day": 35} |
| qwen2.5:3b | career_ms_02 | 0 | OK | 0.0 | 3.785 | {   "better": "B",   "difference_lakhs": 25.0 } | {"better": "A", "difference_lakhs": 3.0} |
| qwen2.5:3b | infl_ms_01 | 0 | OK | 0.0 | 1.771 | 160 | "3" |
| qwen2.5:3b | li_ms_01 | 0 | OK | 0.0 | 4.279 | {   "post": "Post A",   "rate": "34.56" } | {"post": "B", "rate": 4.52} |
| qwen2.5:3b | prod_ms_01 | 0 | OK | 0.0 | 2.184 | 468 | "57" |
| qwen2.5:3b | trade_ms_01 | 2 | OK | 0.0 | 3.127 | {   "position_size": 500,   "risk_reward": 1.1 } | {"position_size": 200, "risk_reward": 2.4} |
| qwen2.5:3b | trade_ms_01 | 0 | OK | 0.0 | 3.48 | {   "position_size": 48,   "risk_reward": 1.3 } | {"position_size": 200, "risk_reward": 2.4} |
| qwen2.5:3b | trade_ms_01 | 1 | OK | 0.0 | 3.376 | {   "position_size": 500,   "risk_reward": 1.1 } | {"position_size": 200, "risk_reward": 2.4} |
| qwen2.5:3b | trade_ms_02 | 0 | OK | 0.0 | 1.953 | 72000 | "4365" |
| qwen2.5:3b | trade_ms_03 | 0 | OK | 0.0 | 1.735 | 1427.68 | "1493.91" |
| qwen2.5:3b | prod_sum_01 | 0 | OK | 0.4 | 4.262 | - 2 - 3 - 1 | "" |

## Reading the fail list

If 5 or more models fail the same test, suspect the test (gold answer or prompt) before the models. If one model fails across a category, it is the model. FORMAT_FAIL means the answer may be right but the shape was wrong, which still breaks a workflow.
