# Milestone 03 — Harden It: Evaluation Report

## Caregiver Shift-Coverage Multi-Agent System

**Student:** Godson Chikelu  
**Repository:** https://github.com/chikelu/caregiver-shift-coverage  
**Evaluated:** December 18, 2026

## Summary

I hardened the system against bad input, boundary values, and failure paths, then evaluated it three ways: 17 automated tests, a seeded sweep of 500 random rosters, and the three end-to-end demo scenarios. Every test passes. Across the sweep, the Matching Agent produced **zero rule violations** and explained **2,440 of 2,440 exclusions**. The intake-to-shortlist path averaged about **0.02 milliseconds** over 1,000 runs, so speed is not a constraint at this scale.

The most important result isn't that the happy path works. It's that the system fails responsibly: incomplete or impossible call-outs produce a clarifying question instead of a guess, unclear replies never count as consent to work, and an uncovered shift escalates to the owner with the full decision log rather than crashing or going quiet.

## What I hardened

Reviewing the code for failure modes found four gaps, and I fixed each one before evaluating:

1. **Intake now validates values, not just presence.** A zero or negative shift duration, a shift that starts in the past, or a duration that isn't a number now triggers a clarifying question. Before this change, impossible values flowed straight into matching.
2. **Skills are normalised.** A single skill sent as a string, such as "dementia", previously risked being compared character by character or crashing against a list. Intake now converts strings and collections into a clean set.
3. **Duplicate roster rows can't produce duplicate offers.** Matching keeps the first entry for a name and logs any duplicate it skips.
4. **An unclear reply is never acceptance.** Outreach normalises reply casing, and anything it doesn't recognise, such as "maybe", is logged and treated as a timeout. Only an explicit accept covers a shift.

## Evaluation method

### 1. Automated tests (17)

`python3 test_shift_coverage.py` runs with no dependencies. The original six tests cover the core rules and scenarios. I added eleven edge-case tests:

| Area | Cases checked |
|---|---|
| Hour boundary | Exactly 40 hours is allowed; 40.5 is excluded with the reason logged |
| Urgency boundary | A shift starting in exactly 2 hours escalates without the urgent flag; under 2 hours is urgent |
| Empty and exhausted rosters | No roster at all, and everyone excluded, both escalate cleanly with reasons |
| Ranking fairness | A distance tie goes to the caregiver with fewer recent extra shifts |
| Duplicates | A duplicated roster entry receives exactly one offer |
| Reply handling | "maybe" never covers a shift; "ACCEPT" in capitals still works |
| Intake robustness | Single-skill strings, impossible times, and non-numeric durations |
| No special skill required | Matching falls back to the other rules, and the rest-day rule still applies |

### 2. Randomized rule-compliance sweep

Hand-written tests only check cases I thought of, so `eval_sweep.py` generates 500 random rosters of up to 12 caregivers, varying skills, distance, weekly hours (including boundary values), overlaps, and previous-day work. The seed is fixed, so anyone can reproduce the run. For every roster, the sweep checks each recommended caregiver against all four hard rules, verifies the ranking order, and counts whether each exclusion appears in the event log.

### 3. End-to-end scenarios and timing

The demo still runs the happy path, decline-and-timeout-then-accept, and urgent escalation from call-out to final outcome. I also timed intake plus matching over 1,000 runs.

## Results against the Milestone 01 success metrics

| Success metric from the scope | Result |
|---|---|
| 100% of tested recommendations obey the rest-day, overlap, skill, and 40-hour rules | **Met.** 0 violations across 500 random rosters and all 17 tests |
| 100% of exclusions have a specific logged reason | **Met.** 2,440 of 2,440 exclusions explained in the sweep |
| Outreach stops after the first acceptance | **Met.** Covered by tests, including duplicate-entry and unclear-reply cases |
| All three scenarios run end to end | **Met.** Happy path, decline/timeout then accept, and urgent escalation all complete |
| Ranked shortlist in under five seconds | **Met with wide margin.** About 0.02 ms on average over 1,000 runs |
| Missing information asks; uncovered urgent shifts escalate | **Met.** Missing, unreadable, and impossible values all ask; under-2-hour failures escalate as urgent |

## Guardrails that remain deliberate

- **No real outreach yet.** Replies are simulated, so the workflow is proven before it can message real staff or change a live schedule.
- **The owner stays in charge.** The system ranks, explains, and escalates. It doesn't make the final staffing decision on its own.
- **Minimal data.** The workflow needs names or initials, approximate distance, skills, and hours. It doesn't store client health information, addresses, or identification numbers.
- **Explainability over cleverness.** Hard rules come before distance, and the log shows why every person was asked or skipped.

## Known limitations

This evaluation proves rule compliance and safe failure, not real-world time savings. The roster uses realistic patterns rather than live scheduling data, distances are supplied rather than calculated from addresses, and availability is only as good as the roster the owner maintains. The system also handles one call-out at a time; two simultaneous call-outs competing for the same caregiver would need a shared lock or queue before production use. Finally, simulated replies can't capture real response times, so timeout lengths will need tuning with actual staff.

## Conclusion

The core is hardened and the evidence is reproducible from the repository: `python3 test_shift_coverage.py` for the 17 tests, `python3 eval_sweep.py` for the 500-roster sweep, and `python3 shift_coverage.py` for the three scenarios. The next milestone is deployment, where a real user can try the workflow through a live link instead of a terminal.
