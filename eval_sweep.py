"""Randomized rule-compliance sweep for the Matching Agent.

Generates 500 random rosters (seeded, so the run is reproducible) and
checks every recommended caregiver against the four hard rules, the
ranking order, and whether each exclusion was explained in the log.
Also times the intake-to-shortlist path.

Run: python3 eval_sweep.py
"""
import random
import time

from shift_coverage import (BASE_CALL_OFF, Caregiver, EventLog, IntakeAgent,
                            MatchingAgent, sample_roster)

random.seed(7)
SKILLS = ["dementia", "mobility", "meds"]
violations = cases = exclusions = explained = 0

for _ in range(500):
    roster = [
        Caregiver(f"C{i}",
                  set(random.sample(SKILLS, random.randint(0, 3))),
                  round(random.uniform(0.5, 20), 1),
                  random.choice([0, 8, 16, 24, 32, 32.5, 36, 40]),
                  random.randint(0, 4),
                  scheduled_during_shift=random.random() < .2,
                  worked_previous_day=random.random() < .3)
        for i in range(random.randint(0, 12))
    ]
    log = EventLog()
    shift = IntakeAgent().run(
        {**BASE_CALL_OFF, "caregiver_out": "Out",
         "required_skills": set(random.sample(SKILLS, random.randint(0, 2)))},
        log)
    candidates = MatchingAgent().run(shift, roster, log)
    cases += 1
    for c in candidates:
        if (c.worked_previous_day or c.scheduled_during_shift
                or not shift.required_skills <= c.skills
                or c.weekly_hours + shift.duration_hours > 40):
            violations += 1
    if candidates != sorted(candidates,
                            key=lambda p: (p.distance_miles,
                                           p.recent_extra_shifts)):
        violations += 1
    exclusions += len(roster) - len(candidates)
    explained += log.render().count("Excluded ")

print(f"sweep: {cases} random rosters, {violations} rule violations, "
      f"{explained}/{exclusions} exclusions explained")

start = time.perf_counter()
for _ in range(1000):
    log = EventLog()
    shift = IntakeAgent().run(BASE_CALL_OFF, log)
    MatchingAgent().run(shift, sample_roster(), log)
print(f"shortlist avg {(time.perf_counter() - start) / 1000 * 1000:.3f} ms "
      "over 1000 runs")
