# Caregiver Shift-Coverage Multi-Agent System

When a caregiver calls out, the owner must quickly find someone who is qualified, rested, available, and close enough to cover the shift. This system uses four agents that pass one shared Shift record and append every decision to an audit log:

1. **Intake Agent** — validates the call-off, asks instead of guessing a missing field, and flags shifts starting in under 2 hours as urgent.
2. **Matching Agent** — applies hard exclusions, each logged with its reason: worked the previous day (rest-day rule), already scheduled, missing a required skill, or would exceed 40 hours that week. Survivors are ranked closest first, then by fairness (fewest recent extra shifts).
3. **Outreach Agent** — offers the shift one person at a time, tracks accept / decline / timeout, and stops at the first accept so a shift is never double-booked.
4. **Escalation Agent** — confirms cover, or escalates to the owner with practical options and the full decision log.

The core rule comes from running a real caregiver operation: **closest person who can cover, but never someone who worked the previous day.** The closest *rested* and qualified caregiver wins.

## Try it live

**https://chikelu.github.io/caregiver-shift-coverage/** — run the three
demo scenarios or enter your own call-out. The page is one self-contained
`index.html` with no dependencies, and its JavaScript was verified against
the Python logic case for case, decision log included.

## Run it locally

- Demo (3 scenarios): `python3 shift_coverage.py`
- Tests (17 checks): `python3 test_shift_coverage.py`
- Rule-compliance sweep (500 random rosters): `python3 eval_sweep.py`

Plain Python, no dependencies.

## The three demo scenarios

1. **Happy path** — the primary caregiver calls out; the closest person is excluded by the rest-day rule, and the closest rested, qualified caregiver accepts.
2. **Decline + timeout, then accept** — outreach works through the ranked list one person at a time until someone accepts.
3. **Urgent escalation** — a night shift starting in 1.5 hours with no takers escalates to the owner, flagged urgent, with everything that was tried.

`demo-output.txt` is a saved transcript of all three. `workflow-diagram-slide.png` shows the agent workflow.

## Boundaries

Outreach replies are simulated on purpose. The capstone proves the workflow safely before anything is connected to real staff, messaging APIs, or a production schedule. The roster uses realistic operating patterns, and the system stores no client health information, addresses, or identification numbers.

## What's next

- A live web interface so a scheduler can enter a call-out and see the ranked list
- Real SMS/WhatsApp outreach with owner approval
- Calendar sync and fairness learning from actual acceptance history
