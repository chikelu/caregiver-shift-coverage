"""Checks for the scaffold — run with pytest or plain python3."""
from shift_coverage import (BASE_CALL_OFF, IntakeAgent, EventLog,
                            MatchingAgent, demo, run_scenario, sample_roster)


def test_matching_excludes_overlap_skill_and_hour_limit():
    log = EventLog()
    shift = IntakeAgent().run(BASE_CALL_OFF, log)
    names = [c.name for c in MatchingAgent().run(shift, sample_roster(), log)]
    assert names == ["Ada", "Eve", "Femi", "Grace"]  # ranked by distance
    text = log.render()
    assert "Excluded Ben: already scheduled" in text
    assert "Excluded Cleo: missing skill" in text
    assert "Excluded Dan:" in text and "weekly limit" in text


def test_rest_day_rule_excludes_closest():
    # Owner's rule: closest person who can cover, but not if they worked
    # the previous day — Hana (1.5 mi) is closest yet excluded.
    log = EventLog()
    shift = IntakeAgent().run(BASE_CALL_OFF, log)
    names = [c.name for c in MatchingAgent().run(shift, sample_roster(), log)]
    assert "Hana" not in names and names[0] == "Ada"
    assert "Excluded Hana: worked the previous day (rest-day rule)" in log.render()


def test_intake_asks_instead_of_guessing():
    log = EventLog()
    assert IntakeAgent().run({"caregiver_out": "Ms Phyll"}, log) is None
    assert "clarifying question" in log.render()


def test_outreach_stops_at_first_accept():
    out = run_scenario("t", BASE_CALL_OFF, sample_roster(),
                       {"Ada": "accept", "Eve": "accept"})
    assert "COVERED: Ada" in out and "Offering shift to Eve" not in out


def test_escalation_when_nobody_accepts():
    out = run_scenario("t", {**BASE_CALL_OFF, "hours_until_start": 1.5},
                       sample_roster(), {})
    assert "ESCALATE to owner" in out and "URGENT" in out


def test_demo_runs_all_three_scenarios():
    out = demo()
    for marker in ("1. Happy path", "2. Decline", "3. Escalation",
                   "COVERED: Ada", "COVERED: Grace", "ESCALATE"):
        assert marker in out


if __name__ == "__main__":
    for name, fn in sorted(list(globals().items())):
        if name.startswith("test_"):
            fn()
            print(f"PASS {name}")
