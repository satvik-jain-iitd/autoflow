# AutoFlow Pillar Framework v1: Definitions

> **Version:** v1
> **Date:** 2026-12-07
> **Owner:** Satvik Jain
> **Status:** Pillar names locked. Definitions are a first draft, open for review (see section 6).
> **Framework:** Pillar → PBO (Primary Business Outcome) → PBUC (Primary Business Use Case) → TUC (Technical Use Case)

This document defines the five pillars so that every automation workflow belongs to exactly one of them. PBOs, PBUCs and the TUC sheet are built on these definitions.

**The five pillars:** Marketing · Sales · Support · Finance · Operations

---

## 1. Defined terms

These terms are industry-neutral. Read them with the local word in mind.

- **Business** means the client organisation that runs the workflow.
- **Audience** means any person or organisation the Business wants to reach who has not yet been individually identified in its records.
- **Lead** means an identified person or organisation that has not yet made a Commitment for the offer in question. An existing Customer is a Lead for any new offer.
- **Commitment** means the first of: a signed agreement, a confirmed booking, a placed order, or a first payment.
- **Customer** means anyone who has made a Commitment. It includes a patient, client, tenant, student, guest, member, subscriber or account.
- **Work Item** means the thing the Business has promised to deliver. It includes an order, job, project, case, matter, treatment, shipment, stay or engagement.
- **Financial Record** means any amount owed to or by any party, and any document needed to record, prove or report that amount.

---

## 2. The five pillars

### 2.1 Marketing

**Marketing** means every workflow whose purpose is to make the Audience aware of the Business and to cause members of the Audience to identify themselves. It acts on the Audience and on published material, and it communicates one-to-many. It begins before any contact exists and ends at the moment a person or organisation becomes a Lead. It includes, without limitation: planning, creating, repurposing, checking, approving, scheduling and publishing content in any format (text, image, audio, video) on any channel (social networks, blogs, newsletters, podcasts, video platforms, messaging broadcasts); brand voice and compliance checks on that content; search, listing and directory presence; paid campaign set-up, monitoring and reporting; monitoring of public mentions, comments and trends; awareness partnerships with creators, media and affiliates; promotion of events and webinars; audience list building and segmentation; and measurement of reach and engagement. It includes broadcast communication to existing Customers, such as a newsletter. It excludes any one-to-one communication with a named Lead (Sales) or with a Customer about that Customer's own Work Item (Support).

### 2.2 Sales

**Sales** means every workflow whose purpose is to turn a Lead into a Customer. It acts on the Lead record and communicates one-to-one. It begins when a Lead is identified, whether the Lead came to the Business (inbound) or the Business selected the Lead (outbound), and it ends at Commitment or when the Lead is disqualified or lost. It includes, without limitation: capture of enquiries from forms, chat, messaging apps, calls, email, marketplaces and advertisements; de-duplication and enrichment of Lead data; qualification, eligibility checks and scoring; assignment to an owner; drafting and sending of replies; booking of a first consultation, visit, demonstration or trial; preparation of quotes, estimates, proposals and agreements, and collection of signatures; follow-up and nurture sequences; recovery of abandoned carts and incomplete applications; outbound prospecting, including sourcing of target lists, outreach and reply tracking; upsell and cross-sell to existing Customers; and pipeline hygiene and reporting. It excludes the issue and collection of the invoice that follows Commitment (Finance) and everything done to deliver what was sold (Operations).

### 2.3 Support

**Support** means every workflow whose purpose is to answer, inform and keep a Customer. It acts on the Customer relationship and on Customer conversations. It begins at Commitment and continues for as long as the relationship exists, including after it lapses. It includes, without limitation: receiving, classifying, prioritising and routing questions, requests and complaints on any channel; answering from order, booking, case or knowledge-base data; status updates to the Customer; reminders, confirmations, rescheduling and cancellation of existing appointments and bookings; triage of return, refund, exchange and warranty requests; welcome and how-to communication; escalation to a person; collection of feedback, surveys, ratings and reviews; renewal, recall, re-order and re-engagement reminders; detection of churn risk and win-back of lapsed Customers; and service-level reporting. It excludes performing the work the Customer is asking about (Operations), moving or recording money, including the execution of a refund (Finance), and offering something new to buy (Sales).

### 2.4 Finance

**Finance** means every workflow whose purpose is to create, collect, check, record or report a Financial Record. It acts on Financial Records, whether they belong to the Business itself or to clients whose books, taxes or filings the Business prepares. It applies at any stage, and it applies regardless of which pillar triggered it. It includes, without limitation: invoices, payment links and receipts; follow-up of overdue receivables; matching of payments to invoices; capture, extraction, coding and approval of supplier bills and expenses; scheduling of payables; bank, ledger, marketplace and gateway reconciliation; execution and recording of refunds and credits; payroll calculation inputs, payslips and payout records; commissions and partner payouts; collection of financial documents from clients; preparation of tax and statutory returns and filings in any jurisdiction; tracking of filing, renewal and licence deadlines; budgets, cash-flow and management accounts; and the audit trail for all of the above. It excludes any autonomous movement of money without a named human approver, and it excludes non-financial compliance, such as safety, quality or supplier certification (Operations).

### 2.5 Operations

**Operations** means every workflow whose purpose is to deliver what the Business has promised and to keep the Business itself running. It acts on Work Items, resources, suppliers and the Business's own people. For a Work Item it begins at Commitment and ends at completed delivery. It includes, without limitation: order processing, fulfilment, shipping and tracking; stock levels, synchronisation and reorder alerts; purchasing, purchase orders, supplier communication and supplier documents; trade, customs and shipping documents; scheduling and dispatch of staff, rooms, vehicles and equipment; progress, deadline and task tracking for projects, cases and matters; collection of the inputs, forms and documents needed to perform the work; generation of non-financial documents; quality, safety and operational compliance checks; movement of data between the Business's systems; internal approvals; internal reporting and dashboards; access and account provisioning; and the full employment cycle, including job posting, candidate screening, interview scheduling, offers, onboarding, attendance and leave, training, reviews and offboarding. Any internal workflow that does not fall within Marketing, Sales, Support or Finance falls within Operations.

---

## 3. Core layer

The **Core** is not a pillar and is not sold on its own. It is the set of capabilities every pillar uses: the human approval step, error handling and alerts, execution logging, record matching and upsert, document parsing and extraction, AI classification and drafting, notifications, scheduled triggers and report assembly. A TUC that only provides one of these capabilities is scoped Core.

Every TUC carries one scope value:

| Scope | Meaning |
|---|---|
| Core | Used by every pillar |
| Pillar | Used by every persona within one pillar |
| Industry | Used by one persona only |

---

## 4. Classification rules

Apply these in order. Stop at the first rule that gives one answer.

1. **Money rule.** If the thing being created or changed is a Financial Record, the workflow is Finance.
2. **Stage rule.** If the workflow communicates with someone outside the Business, classify by who they are at that moment: Audience is Marketing, Lead is Sales, Customer is Support.
3. **Delivery rule.** If the communication with a Customer exists only to obtain something needed to perform the work, the workflow is Operations.
4. **Split rule.** If a workflow still crosses two pillars, split it at the handoff into two workflows. If it cannot be split, classify it by the record on which its success is measured.
5. **Residual rule.** Anything left is Operations.

---

## 5. Worked examples

| Workflow | Pillar | Rule |
|---|---|---|
| Turn a recorded call into LinkedIn drafts | Marketing | Stage |
| Monthly newsletter to existing customers | Marketing | One-to-many |
| Outbound list sourcing and first message | Sales | Stage: named Lead |
| Abandoned cart reminder | Sales | Stage: no Commitment yet |
| Offer a premium plan to a current customer | Sales | Customer is a Lead for a new offer |
| Reminder for a booked appointment | Support | Stage: booking is a Commitment |
| Request a review after delivery | Support | Stage |
| Refund request: check policy and route | Support | Stage |
| Refund: pay out and post the entry | Finance | Money |
| Invoice a new customer after signature | Finance | Money |
| Accounting firm chases a client for bank statements | Finance | Money: client's Financial Records |
| Payslip generation | Finance | Money |
| Leave request approval | Operations | Residual |
| Law firm collects case documents from a new client | Operations | Delivery |
| Extract data from a bill of lading | Operations | Trade and shipping documents |
| Store order pushed to shipping and stock updated | Operations | Work Item |
| Resume screening and interview scheduling | Operations | Employment cycle |

---

## 6. Open points

1. **Freight and customs.** `README.md` section 4 places this segment under the finance pillar. Under these definitions, shipping documents are Operations and only the commercial invoice value is Finance.
2. **Accounting and tax firms.** Collecting a client's financial documents is treated as Finance, although for that firm it is delivery work. This keeps all finance-document workflows in one place.
3. **Appointment reminders** sit in Support, not Sales, because a confirmed booking counts as a Commitment.
4. **Non-financial compliance** (safety, quality, data protection) sits in Operations. Tax, statutory and licence deadlines sit in Finance.
5. **Operations has not been counted yet.** It combines delivery, supply and people on an estimate. If the TUC sheet shows 8 to 10 or more workflows for people or for supply alone, that part can become its own pillar.

---

## 7. Relation to older documents

- `README.md` section 4 and the website describe three pillars (support and lead intake, social and content, finance). They have not been updated to this five-pillar framework.
- `industry_verticals/INDUSTRY_VERTICALS_MASTERPLAN.md` (2026-05-19) organises by 15 industries. Under this framework an industry is a persona that buys one or more pillars, not a pillar.
- Still to be written on top of this document: PBOs and PBUCs per pillar, the persona list, and the single TUC sheet.
