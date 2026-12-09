# System Design Summary

**Client:** __________  **System:** __________ (for example SAL-1 Enquiry Desk)  **Version:** 1  **Date:** __________

This page says exactly what we will build, so you can approve it before we start. Please read it and reply "Approved" or tell us what to change.

## 1. The problem we are solving

In your words: "______________________________________________"

How often: ______  What it costs today: ______ (your estimate)

## 2. What the system will do

| Step | What happens | Who is involved |
|---|---|---|
| 1 | A new enquiry arrives by ______ | Nobody |
| 2 | It is recorded against the person, without duplicates | Nobody |
| 3 | The system works out what they want and what details are missing | Nobody |
| 4 | It writes a reply in your tone | Nobody |
| 5 | Anything about price or advice waits for approval | ______ approves |
| 6 | The reply is sent and the right person is alerted | ______ is alerted |
| 7 | A daily summary shows enquiries, replies and waiting approvals | ______ reads it |

## 3. What it will not do (version 1)

- It never states prices, discounts, medical, legal or tax advice without approval.
- It does not reply to existing customers' service questions; it passes them to ______.
- It does not use ______ (channels left for later).

## 4. Tools it connects to

| Tool | What for | Access needed | Who gives it |
|---|---|---|---|
| Website form or n8n form | New enquiries | Form link on your website | |
| Email inbox ______ | Replies (and enquiries by email) | An app password | |
| Telegram / Slack / email | Team alerts and approvals | A group or channel | |
| Records: ______ | Lead list | Access to the sheet, table or CRM | |

## 5. Rules you set

| Rule | Your choice |
|---|---|
| Simple thank-you replies go out without approval | ☐ Yes ☐ No, approve everything at first |
| Who approves | |
| Working hours | |
| Words or topics never to use | |
| Reply tone (examples of a reply you like) | |

## 6. How we will test it

We replay at least 40 made-up enquiries written for your business, including price questions, urgent messages, repeats and spam. It must reach: right label 9 out of 10 times, right action 19 out of 20 times, and **no** price or advice reply sent without approval. You then test it yourself with the Testing Checklist.

## 7. Success after 30 days

| Measure | Today | Target |
|---|---|---|
| | | |
| | | |

## 8. Timeline and price

| Item | Detail |
|---|---|
| Build | ______ |
| Your testing | ______ |
| Go-live | ______ |
| Price | Build fee ______ + running costs (AI usage, hosting) paid directly |

**Approved by:** __________  **Date:** __________
