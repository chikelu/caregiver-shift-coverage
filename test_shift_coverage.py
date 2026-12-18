"""Checks for the shift-coverage system — run with pytest or plain python3."""
from shift_coverage import (BASE_CALL_OFF, Caregiver, IntakeAgent, EventLog,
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


def _candidates(roster, **changes):
    log = EventLog()
    shift = IntakeAgent().run({**BASE_CALL_OFF, **changes}, log)
    return MatchingAgent().run(shift, roster, log), log.render()


def test_exactly_forty_hours_is_allowed():
    roster = [Caregiver("Ms Phyll", set(), 1, 0),
              Caregiver("Ruth", {"dementia", "mobility"}, 2, 32)]  # 32+8=40
    assert [c.name for c in _candidates(roster)[0]] == ["Ruth"]


def test_just_over_forty_hours_is_excluded():
    roster = [Caregiver("Ruth", {"dementia", "mobility"}, 2, 32.5)]
    candidates, text = _candidates(roster)
    assert candidates == [] and "weekly limit" in text


def test_two_hours_exactly_is_not_urgent():
    out = run_scenario("t", {**BASE_CALL_OFF, "hours_until_start": 2},
                       sample_roster(), {})
    assert "ESCALATE to owner" in out and "URGENT" not in out


def test_empty_roster_escalates_cleanly():
    out = run_scenario("t", BASE_CALL_OFF, [], {})
    assert "no eligible candidates" in out and "ESCALATE to owner" in out


def test_everyone_excluded_still_explains_each_reason():
    roster = [Caregiver("Hana", {"dementia", "mobility"}, 1, 10, 0,
                        worked_previous_day=True),
              Caregiver("Cleo", {"mobility"}, 2, 10)]
    out = run_scenario("t", BASE_CALL_OFF, roster, {})
    assert out.count("Excluded ") == 2 and "no eligible candidates" in out


def test_distance_tie_goes_to_fewer_recent_extras():
    roster = [Caregiver("Busy", {"dementia", "mobility"}, 5, 10, 3),
              Caregiver("Fresh", {"dementia", "mobility"}, 5, 10, 0)]
    assert [c.name for c in _candidates(roster)[0]] == ["Fresh", "Busy"]


def test_duplicate_roster_entry_gets_one_offer():
    ada = Caregiver("Ada", {"dementia", "mobility"}, 3, 10)
    out = run_scenario("t", BASE_CALL_OFF, [ada, ada], {"Ada": "decline"})
    assert out.count("Offering shift to Ada") == 1
    assert "duplicate roster entry" in out


def test_unrecognized_reply_is_never_treated_as_acceptance():
    out = run_scenario("t", BASE_CALL_OFF, sample_roster(),
                       {"Ada": "maybe", "Eve": "ACCEPT"})
    assert "unrecognized reply" in out and "COVERED: Eve" in out


def test_intake_normalizes_a_single_skill_string():
    roster = [Caregiver("Ruth", {"dementia"}, 2, 10)]
    candidates, _ = _candidates(roster, required_skills="dementia")
    assert [c.name for c in candidates] == ["Ruth"]


def test_intake_rejects_impossible_times():
    for changes in ({"duration_hours": 0}, {"duration_hours": -4},
                    {"hours_until_start": -1}, {"duration_hours": "eight"}):
        log = EventLog()
        assert IntakeAgent().run({**BASE_CALL_OFF, **changes}, log) is None
        assert "clarifying question" in log.render()


def test_shift_needing_no_special_skill_matches_on_other_rules():
    roster = [Caregiver("Cleo", {"mobility"}, 2, 10),
              Caregiver("Hana", set(), 1, 10, 0, worked_previous_day=True)]
    names = [c.name for c in _candidates(roster, required_skills=set())[0]]
    assert names == ["Cleo"]  # rest-day rule still applies


if __name__ == "__main__":
    for name, fn in sorted(list(globals().items())):
        if name.startswith("test_"):
            fn()
            print(f"PASS {name}")
