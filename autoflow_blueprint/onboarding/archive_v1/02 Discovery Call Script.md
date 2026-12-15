# Discovery Call Script (45 minutes)

**Client:** __________  **People on the call:** __________  **Date:** __________  **AutoFlow lead:** __________

**Goal of the call:** find the one problem that costs this business the most, agree how we would know it is solved, and book the next step. Do not demo everything. Show only what matches their pain.

## 0. Before the call (5 minutes)

- Read their Pre-Discovery Questionnaire. Circle the top pain.
- Generate a demo dataset for their industry: `python3 demo_data/generate_demo_dataset.py generate --industry <industry> --business-name "<their name>" --city <city> --out demo_data/<client>`.
- Open the matching demo (usually SAL-1 Enquiry Desk). Dry run on.

## 1. Open (3 minutes)

Say: "Thank you for the time. I would like to understand how your business runs today, find the one thing that costs you the most time or money, and show you one example. At the end we agree a next step only if it makes sense. Is that okay?"

## 2. Their business in their words (7 minutes)

| Question | Their answer |
|---|---|
| Walk me through what happens from the moment someone first hears about you to the moment they pay. | |
| Where does it get stuck or slow? | |
| Who does that work today? How many hours a week? | |
| What happens when that person is on leave or busy? | |

## 3. Find the biggest pain (10 minutes)

Go through only the pillars that came up. For each pain, ask the three questions in the last columns.

| Pillar | Ask | Notes | How often? | What does it cost when it goes wrong? | How do you know today? |
|---|---|---|---|---|---|
| Sales | "When an enquiry comes in at 9 pm on a Saturday, what happens?" | | | | |
| Sales | "How many leads went quiet last month without a follow-up?" | | | | |
| Support | "How many messages a day are status questions?" | | | | |
| Support | "How many appointments are missed in a month?" | | | | |
| Finance | "How many clients do you chase for documents each month?" | | | | |
| Finance | "How much money is overdue right now?" | | | | |
| Operations | "How long from yes to work started?" | | | | |
| Marketing | "When did you last post? What stopped you?" | | | | |

**Pick the top one with the client.** Say it back: "So the biggest problem is ______, it happens ______ times a ______, and it costs about ______. Is that right?"

## 4. Show one example (10 minutes)

Show the system that matches the top pain, on their industry's demo data. For enquiries (SAL-1):

1. Submit the form as a new customer. Point at the reply arriving within seconds and the team alert.
2. Submit "How much does it cost?". Point at the draft waiting for approval. Approve it.
3. Send a follow-up from the same person. Point at "no duplicate lead" and the urgent flag.
4. Send a spam message. Point at "nothing disturbs the team".

Ask: "What would you change about this for your business?" Write every answer down; it goes into the BRW.

## 5. Agree how success is measured (5 minutes)

| Measure | Today (their estimate) | Target after 30 days |
|---|---|---|
| e.g. Time to first reply | | |
| e.g. Enquiries with no reply | | |
| e.g. Hours a week on this task | | |

## 6. Practical facts (3 minutes)

- Which tools hold the data? (inbox, form, sheet, CRM, accounting)
- Who can give us access? Who approves replies?
- Anything we must never say or send?

## 7. Close (2 minutes)

Say: "Next, I will send a one-page design of exactly what we would build, and the access we need. When you reply 'Approved', we start. The first version runs in test mode, so nothing goes to your customers until you say so."

**Next step agreed:** ______________________  **Date:** __________
