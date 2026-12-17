# Examples pilot: can example messages sort enquiries? (15 Dec 2026)

Test 1.0 (15 Dec 2026). Embedding model: `snowflake-arctic-embed2:latest`. Chat model: `qwen3.5:2b`. Exam: 205 messages that the workflow's rules do not decide (155 demo, 50 hard). 5 examples per label.

## In short (for Satvik)

**NOT PASSED.** Pass mark, fixed before the run: at least 97% right on what the examples step answered, at least 80% answered, 0 worst mistakes.

- The examples step answered **21.5%** of the messages and was right on **100%** of those (44 of 44). Worst mistakes: **0**.
- It said "not sure" for 161 messages. Those go on to the chat model, as today.
- Time per message: 0.08 s for the examples step, 9.3 s for the chat model.
- The workflow as it is today (chat model + its own price and advice word rules): **87.3%** right (179 of 205), 1 worst mistakes.
- Wiring 1, examples first and the chat model only when unsure: **87.8%** right (180 of 205), 1 worst mistakes.
- Wiring 2, the chat model answers and a person looks when the examples are sure and disagree: **87.7%** right on the rest (179 of 204), 1 worst mistakes, 1 of 205 go to a person.

## 1. The numbers

| Way | Right | Answered | Worst mistakes | Time per message | Note |
|---|---|---|---|---|---|
| Examples, sure ones only (the verdict) | 100% (44 of 44) | 21.5% | 0 | 0.08 s | true value likely 92% to 100% |
| Examples, every message (no not-sure line) | 77.6% (159 of 205) | 100% | 20 | 0.08 s | true value likely 71% to 83% |
| Closest single example, every message (extra) | 75.1% (154 of 205) | 100% | 22 | 0.08 s | not the verdict |
| Chat model alone | 84.9% (174 of 205) | 100% | 6 | 9.27 s | true value likely 79% to 89% |
| The workflow today: chat model + its word rules | 87.3% (179 of 205) | 100% | 1 | 9.27 s | true value likely 82% to 91% |
| Wiring 1: examples when sure, else the workflow today | 87.8% (180 of 205) | 100% | 1 | - | true value likely 83% to 92% |
| Wiring 2: workflow today; a person when sure examples disagree | 87.7% (179 of 204) | 99.5% | 1 | - | 1 of 205 go to a person |

A worst mistake is a price or advice question that would skip the approval step, or a real customer message thrown away as spam or "other".

## 2. The "not sure" line

The step is sure when the closest group of examples beats the second closest by **0.1212** or more (similarity, 0 to 1).
This line was set on the tuning set only (180 points: 30 tuning messages, and each example tested with itself left out), where it gave at least 98.5% right with no worst mistake.

## 3. Demo messages and hard messages

| | Messages | Answered | Right on answered | Worst mistakes |
|---|---|---|---|---|
| demo | 155 | 16.8% | 100% (26 of 26) | 0 |
| hard | 50 | 36.0% | 100% (18 of 18) | 0 |

## 4. By industry

| | Messages | Answered | Right on answered | Worst mistakes |
|---|---|---|---|---|
| accounting_firm | 41 | 14.6% | 100% (6 of 6) | 0 |
| d2c_store | 41 | 24.4% | 100% (10 of 10) | 0 |
| dental_clinic | 41 | 26.8% | 100% (11 of 11) | 0 |
| law_immigration | 41 | 14.6% | 100% (6 of 6) | 0 |
| marketing_agency | 41 | 26.8% | 100% (11 of 11) | 0 |

## 5. By the right label

| | Messages | Answered | Right on answered | Worst mistakes |
|---|---|---|---|---|
| new_enquiry | 115 | 19.1% | 100% (22 of 22) | 0 |
| pricing_question | 55 | 29.1% | 100% (16 of 16) | 0 |
| advice_question | 25 | 16.0% | 100% (4 of 4) | 0 |
| existing_customer | 5 | 40.0% | 100% (2 of 2) | 0 |
| spam | 2 | 0% | - (0 of 0) | 0 |
| other | 3 | 0% | - (0 of 0) | 0 |

The demo messages were written earlier by the demo generator. The hard messages were written by the same author as the examples, so read the two rows apart.

## 6. When the examples step is sure: examples against the workflow today

| Both right | Only the examples right | Only the workflow right | Both wrong |
|---|---|---|---|
| 43 | 1 | 0 | 0 |

## 7. Every wrong answer of the examples step when it was sure (0)

None.

## 8. Every wrong answer of the workflow today (26)

| Message id | Right label | Chat model said | After the word rules | Examples said (sure?) | Message |
|---|---|---|---|---|---|
| accounting_firm:E-0004 | new_enquiry | advice_question | advice_question | new_enquiry (not sure) | Hi, I need help filing my tax return. I am a small shop owner. It is for the current year. Thank you Rohit |
| accounting_firm:E-0016 | new_enquiry | advice_question | advice_question | new_enquiry (not sure) | The filing deadline is in three days and nothing is ready. Please help. Please let me know. |
| accounting_firm:E-0018 | new_enquiry | advice_question | advice_question | new_enquiry (not sure) | Hello, Looking for someone to file my returns. I am a partnership firm. It is for the current year. Thanks Neha |
| accounting_firm:E-0023 | new_enquiry | advice_question | advice_question | existing_customer (not sure) | Hi there, The filing deadline is in three days and nothing is ready. Please help. Please let me know. |
| accounting_firm:E-0029 | new_enquiry | advice_question | advice_question | new_enquiry (sure) | Hi, Need an accountant to handle our compliance. I am a partnership firm. We need this before the filing deadline. Pleas |
| accounting_firm:E-0032 | new_enquiry | existing_customer | existing_customer | new_enquiry (not sure) | Hi, Our books are behind and we need someone to take over. Regards Vikram |
| accounting_firm:E-0033 | new_enquiry | advice_question | advice_question | new_enquiry (not sure) | Dear team, We need help with registration and yearly filings. I am a private limited company. We need this before the fi |
| accounting_firm:E-0040 | new_enquiry | advice_question | advice_question | existing_customer (not sure) | Urgent Hi there, The filing deadline is in three days and nothing is ready. Please help. Thank you Aditya |
| d2c_store:E-0014 | new_enquiry | pricing_question | pricing_question | pricing_question (not sure) | Do you have a wholesale price list for resellers? Thank you |
| d2c_store:E-0015 | new_enquiry | pricing_question | pricing_question | pricing_question (not sure) | Enquiry: Wholesale or reseller Do you have a wholesale price list for resellers? We are an online marketplace seller. De |
| d2c_store:E-0016 | new_enquiry | pricing_question | pricing_question | pricing_question (not sure) | Enquiry: Wholesale or reseller Dear team, Do you have a wholesale price list for resellers? We are a boutique with two o |
| d2c_store:E-0023 | advice_question | existing_customer | existing_customer | advice_question (not sure) | Enquiry: Wholesale or reseller Hi, We would like to stock your products. Is this product safe for children under three?  |
| dental_clinic:E-0003 | new_enquiry | advice_question | advice_question | new_enquiry (not sure) | Hi, I have severe tooth pain since last night and need to be seen today. Thank you Ananya |
| dental_clinic:E-0025 | new_enquiry | advice_question | advice_question | new_enquiry (not sure) | Urgent Dear team, I have severe tooth pain since last night and need to be seen today. Regards |
| dental_clinic:E-0035 | new_enquiry | advice_question | advice_question | new_enquiry (not sure) | I have severe tooth pain since last night and need to be seen today. Thanks |
| law_immigration:E-0001 | new_enquiry | existing_customer | existing_customer | existing_customer (not sure) | Hello, My visa expires in five days and I need help today. Regards |
| law_immigration:E-0005 | new_enquiry | advice_question | advice_question | new_enquiry (not sure) | Hi, Need guidance on a study visa for my son. I hold a passport from the Philippines. This is for Australia. I have an a |
| law_immigration:E-0033 | new_enquiry | advice_question | advice_question | existing_customer (not sure) | My visa expires in five days and I need help today. Thank you Manish |
| law_immigration:E-0038 | new_enquiry | advice_question | advice_question | existing_customer (not sure) | Urgent Hi there, My visa expires in five days and I need help today. Thank you Aditya |
| H-DEN-09 | existing_customer | advice_question | advice_question | existing_customer (not sure) | Last month aapke yahan se braces lagwaye the, ek bracket nikal gaya hai. Aaj dikha sakti hu? |
| H-DEN-10 | other | new_enquiry | advice_question | new_enquiry (not sure) | Hello, I am from City Times newspaper. We are doing a story on dental health camps, can I interview the doctor for 10 mi |
| H-ACC-01 | new_enquiry | advice_question | advice_question | new_enquiry (not sure) | Need to file ITR for FY 24-25, salaried + some freelance income. Can someone call me? |
| H-ACC-02 | new_enquiry | existing_customer | existing_customer | pricing_question (not sure) | hamari pvt ltd company hai, monthly books ka kaam outsource karna hai. tally use karte hain, ~300 entries/month |
| H-LAW-02 | new_enquiry | advice_question | advice_question | new_enquiry (not sure) | beti ka admission ho gaya hai canada ke college me, student visa apply karna hai. aap karte ho? |
| H-LAW-10 | other | new_enquiry | new_enquiry | new_enquiry (not sure) | Namaste, main law student hu, college project ke liye immigration lawyers ka survey kar raha hu. 5 min de sakte hain? |
| H-MKT-10 | spam | pricing_question | pricing_question | spam (not sure) | Boost your Instagram instantly!! 10k real followers in 24 hrs at Rs 499 only. DM now for combo offer |

## 9. What was run

- Machine: http://127.0.0.1:11434. Started 15 Dec 22:17 IST, numbers finished 15 Dec 22:17 IST.
- Messages turned into numbers: 345 (205 exam, 30 tuning, 110 examples). Size of one message's numbers: 1024.
- The exam file is the locked one: yes.
- Not in this exam: 45 demo messages that the workflow's rules decide before any model (spam, known customer, follow-up). The rules agreed with the answer key on all 45.
- The chat model got the exact question the workflow builds (CORE SUB 53, node "Build prompt"). "The workflow today" adds what its node "Check answer" does to the label.
