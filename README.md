# KYC review queue

A worked example of how I screen new accounts: check each applicant against a watchlist, compare the application with the ID, look for cash deposits kept just under the reporting line, and decide **escalate, hold or clear**, with a reason anyone can read.

It backs up this line from my resume (Member Service Representative, United Nations Federal Credit Union):

> Verified identity and documentation under OFAC and anti-money-laundering requirements, and escalated high-risk accounts for review.

**All data here is synthetic.** The 200 applicants, their transactions and the watchlist are made up by a seeded script. Nothing comes from any employer, and the counts below describe this practice set, not past work results.

## Results

| Decision | Count | What happens next |
|---|---|---|
| Escalate: sanctions review | 6 | Name is a close match to a watchlist entry. Compliance confirms or clears it before the account opens. |
| Escalate: fraud / BSA team | 5 | 3 or more cash deposits between $9,000 and $9,999 inside 7 days. |
| Hold: request documents | 8 | The ID doesn't match the application (date of birth, state) or has expired. |
| Clear | 181 | No issues found. |

The script planted 19 problems in the data. The review finds all 19 and flags nothing else; a test checks this on every change.

**Open these first:**
- [kyc_review_queue.xlsx](kyc_review_queue.xlsx): the working file. *Review Queue* has one row per applicant with the reason and decision (escalations in red, holds in yellow); *Summary* counts them with formulas.
- [escalation_summary.md](escalation_summary.md): the hand-off note for the compliance and fraud teams.

## The checks

**1. Watchlist (OFAC-style) screening.** Real applications rarely match a list letter for letter: names get typed with a missing letter, a different spelling or the words in another order. Each name is compared with every watchlist entry, ignoring capitals, hyphens and word order. A score of 88% or higher goes to a sanctions review. Here the closest innocent applicant scores 59%, and every planted variant scores 93% or more.

**2. Document check.** The name, date of birth and state on the ID must match the application, and the ID must not be expired on the review date. Each mismatch is listed in the reason, so the member can be asked for exactly the right document.

**3. Structuring.** Cash deposits of $10,000 or more are reported automatically, so someone avoiding that report makes several deposits just under it. Three or more deposits between $9,000 and $9,999 within 7 days are flagged for the fraud / BSA team. Large deposits over the line are not flagged by this rule, because they are already reported.

When an applicant trips more than one check, the most serious decision wins: sanctions, then fraud, then documents.

## How to run

```bash
pip install -r requirements.txt
make all        # makes the data, builds the workbook and summary, runs the tests
```

Files: `generate_data.py` (synthetic data), `screen.py` (the three checks), `build_workbook.py` (workbook and summary), `tests/` (6 tests). GitHub Actions runs the tests on every push.
