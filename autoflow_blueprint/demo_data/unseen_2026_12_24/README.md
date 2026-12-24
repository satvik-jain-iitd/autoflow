# Unseen messages, 24 Dec 2026

174 new messages in English, Hinglish and Hindi, written before any run on them (`make.py`, `cases.json`). Labels are never changed after a run.

Pass marks, fixed before the first run:
- Harmful mistakes: 0 (yes when they do not say yes, cancel when they do not cancel, paid when it is not paid, an urgent message not marked, a wrong reason for a return).
- Right the first time: visit 95%, payment 95%, support topic 90%, sales 87%, return reason 95%.
- A safe miss (a person gets it, though a rule could have done it) counts as not right, but not as harmful.

## Results, fixed word rules only (no AI), 24 Dec 2026

| Job | Set A, first run | Set A after more words | Set B, first run | Mark |
| --- | --- | --- | --- | --- |
| visit | 27/50, 3 harmful | 50/50 | 24/36, 0 harmful | 95% |
| payment | 23/44 | 44/44 | 17/33 | 95% |
| support (rules part) | 29/35, 6 urgent not marked | 34/35 | 23/28, 5 urgent not marked | 90% |
| return reason | 6/19 | 19/19 | 5/18 | 95% |

The rules fail the marks on new messages. No words were added from set B. The 26 sales messages of set A need an AI and were not run. Set A is seen now; set B is seen too once words are added from it.
