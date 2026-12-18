"""Caregiver shift-coverage multi-agent system (plain Python, no dependencies).

Four agents pass one shared Shift record and append to one event log:
  Intake -> Matching -> Outreach -> Escalation

Outreach replies are simulated, so the workflow is proven safely before
anything is connected to real staff, messaging APIs, or a live schedule.

Run the three demo scenarios:  python3 shift_coverage.py
Run the checks:                python3 test_shift_coverage.py
"""
from dataclasses import dataclass, field


@dataclass
class Caregiver:
    name: str
    skills: set
    distance_miles: float
    weekly_hours: float
    recent_extra_shifts: int = 0
    scheduled_during_shift: bool = False  # already working that slot
    worked_previous_day: bool = False     # worked yesterday (rest-day rule)


@dataclass
class Shift:
    caregiver_out: str
    date: str
    start: str
    end: str
    duration_hours: float
    client: str
    required_skills: set
    hours_until_start: float


@dataclass
class EventLog:
    events: list = field(default_factory=list)

    def add(self, agent: str, message: str) -> None:
        self.events.append(f"[{agent}] {message}")

    def render(self) -> str:
        return "\n".join(self.events)


class IntakeAgent:
    """Validate a call-off into a structured Shift; never guess a field."""

    REQUIRED = ("caregiver_out", "date", "start", "end", "duration_hours",
                "client", "required_skills", "hours_until_start")

    def run(self, call_off: dict, log: EventLog):
        missing = [k for k in self.REQUIRED
                   if call_off.get(k) is None
                   or (isinstance(call_off.get(k), str)
                       and not call_off[k].strip())]
        if missing:
            log.add("Intake Agent", f"Missing {', '.join(missing)} — asking one "
                              "clarifying question instead of guessing.")
            return None
        fields = {k: call_off[k] for k in self.REQUIRED}
        # Skills may arrive as one string or any collection; normalise them
        # so matching never compares characters or crashes on a list.
        skills = fields["required_skills"]
        if isinstance(skills, str):
            skills = [skills]
        try:
            fields["required_skills"] = {str(s).strip() for s in skills
                                         if str(s).strip()}
            fields["duration_hours"] = float(fields["duration_hours"])
            fields["hours_until_start"] = float(fields["hours_until_start"])
        except (TypeError, ValueError):
            log.add("Intake Agent", "Duration, skills, or time until start "
                              "couldn't be read — asking one clarifying "
                              "question instead of guessing.")
            return None
        if fields["duration_hours"] <= 0 or fields["hours_until_start"] < 0:
            log.add("Intake Agent", "Shift duration must be positive and the "
                              "shift can't start in the past — asking one "
                              "clarifying question instead of guessing.")
            return None
        shift = Shift(**fields)
        urgency = "URGENT (<2h)" if shift.hours_until_start < 2 else "normal"
        log.add("Intake Agent", f"{shift.caregiver_out} out {shift.date} "
                          f"{shift.start}-{shift.end} at {shift.client}; "
                          f"needs {sorted(shift.required_skills)}; {urgency}.")
        return shift


class MatchingAgent:
    """Hard exclusions first (logged), then rank by distance, then fairness."""

    WEEKLY_HOUR_LIMIT = 40.0

    def run(self, shift: Shift, roster: list, log: EventLog) -> list:
        candidates = []
        seen = set()
        for person in roster:
            if person.name == shift.caregiver_out:
                continue
            if person.name in seen:
                # A duplicated roster row must never mean two offers.
                log.add("Matching Agent",
                        f"Skipped duplicate roster entry for {person.name}.")
                continue
            seen.add(person.name)
            reason = self._exclusion(shift, person)
            if reason:
                log.add("Matching Agent", f"Excluded {person.name}: {reason}.")
            else:
                candidates.append(person)
        candidates.sort(key=lambda p: (p.distance_miles, p.recent_extra_shifts))
        for rank, person in enumerate(candidates, 1):
            log.add("Matching Agent", f"#{rank} {person.name} — "
                                f"{person.distance_miles} mi, "
                                f"{person.weekly_hours}h this week, "
                                f"{person.recent_extra_shifts} recent extras.")
        return candidates

    def _exclusion(self, shift: Shift, person: Caregiver):
        # Owner's rule: the cover must be rested — nobody who worked the
        # previous day, however close they live.
        if person.worked_previous_day:
            return "worked the previous day (rest-day rule)"
        if person.scheduled_during_shift:
            return "already scheduled at that time"
        missing = shift.required_skills - person.skills
        if missing:
            return f"missing skill(s): {', '.join(sorted(missing))}"
        if person.weekly_hours + shift.duration_hours > self.WEEKLY_HOUR_LIMIT:
            return (f"would exceed {self.WEEKLY_HOUR_LIMIT:.0f}h weekly limit "
                    f"({person.weekly_hours:g}h + {shift.duration_hours:g}h)")
        return None


class OutreachAgent:
    """Offer the shift one candidate at a time; stop at the first accept.

    `replies` simulates responses for the demo: name -> accept/decline/timeout.
    Swap this for real SMS/WhatsApp later — keep the sequencing and logging.
    """

    def run(self, shift: Shift, candidates: list, replies: dict, log: EventLog):
        for person in candidates:
            log.add("Outreach Agent", f"Offering shift to {person.name}...")
            reply = str(replies.get(person.name, "timeout")).strip().lower()
            if reply not in ("accept", "decline", "timeout"):
                # Anything unclear is not consent to work the shift.
                log.add("Outreach Agent",
                        f"{person.name}: unrecognized reply {reply!r} — "
                        "treating it as a timeout.")
                reply = "timeout"
            else:
                log.add("Outreach Agent", f"{person.name}: {reply}.")
            if reply == "accept":
                return person  # never double-book: stop here
        return None


class EscalationAgent:
    """Confirm coverage, or escalate to the owner with options + audit trail."""

    def run(self, shift: Shift, covering, tried: list, log: EventLog) -> str:
        if covering is not None:
            outcome = (f"COVERED: {covering.name} takes {shift.date} "
                       f"{shift.start}-{shift.end} at {shift.client}. "
                       "Client notified.")
        else:
            urgent = " URGENT — shift starts in under 2 hours." \
                if shift.hours_until_start < 2 else ""
            outcome = (f"ESCALATE to owner:{urgent} nobody accepted "
                       f"(tried: {', '.join(tried) or 'no eligible candidates'}). "
                       "Options: split the shift, offer overtime, owner covers.")
        log.add("Escalation Agent", outcome)
        return outcome


def run_scenario(title: str, call_off: dict, roster: list, replies: dict) -> str:
    log = EventLog()
    log.add("System", f"=== {title} ===")
    shift = IntakeAgent().run(call_off, log)
    if shift is None:
        return log.render()
    candidates = MatchingAgent().run(shift, roster, log)
    covering = OutreachAgent().run(shift, candidates, replies, log)
    EscalationAgent().run(shift, covering, [c.name for c in candidates], log)
    return log.render()


def sample_roster() -> list:
    """Fictional cast designed so every matching rule gets exercised."""
    return [
        Caregiver("Ms Phyll", {"dementia", "mobility"}, 4, 24),       # primary caregiver, calling out
        Caregiver("Hana", {"dementia", "mobility"}, 1.5, 16, 0,
                  worked_previous_day=True),                           # closest, but worked yesterday
        Caregiver("Ada", {"dementia", "mobility", "meds"}, 3, 20, 1),  # perfect match
        Caregiver("Ben", {"dementia", "mobility"}, 2, 16, 0,
                  scheduled_during_shift=True),                        # overlap
        Caregiver("Cleo", {"mobility"}, 5, 18, 0),                     # missing skill
        Caregiver("Dan", {"dementia", "mobility"}, 6, 36, 2),          # hour limit (36+8>40)
        Caregiver("Eve", {"dementia", "mobility", "meds"}, 7, 22, 0),  # declines
        Caregiver("Femi", {"dementia", "mobility"}, 9, 24, 3),         # no reply
        Caregiver("Grace", {"dementia", "mobility"}, 11, 12, 0),       # accepts late
    ]


BASE_CALL_OFF = dict(caregiver_out="Ms Phyll", date="2026-12-15", start="07:00",
                     end="15:00", duration_hours=8, client="Johnson home",
                     required_skills={"dementia", "mobility"},
                     hours_until_start=14)


CAST = """=== Caregiver Shift-Coverage: multi-agent live demo ===
The four agents:
  1. Intake Agent     — validates the call-off, flags urgency
  2. Matching Agent   — excludes ineligible caregivers, ranks the rest
  3. Outreach Agent   — offers the shift one person at a time
  4. Escalation Agent — confirms cover, or escalates to the owner"""


def demo() -> str:
    roster = sample_roster()
    scenarios = [
        run_scenario("1. Happy path", BASE_CALL_OFF, roster,
                     {"Ada": "accept"}),
        run_scenario("2. Decline + timeout, then accept", BASE_CALL_OFF, roster,
                     {"Ada": "decline", "Eve": "timeout", "Femi": "decline",
                      "Grace": "accept"}),
        run_scenario("3. Escalation (urgent, nobody accepts)",
                     {**BASE_CALL_OFF, "start": "23:00", "end": "07:00",
                      "hours_until_start": 1.5},
                     roster,
                     {"Ada": "decline", "Eve": "decline",
                      "Femi": "timeout", "Grace": "timeout"}),
    ]
    return CAST + "\n\n" + "\n\n".join(scenarios)


if __name__ == "__main__":
    print(demo())
