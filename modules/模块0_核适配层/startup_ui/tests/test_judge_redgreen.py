"""Red-first / green proof for the truth criteria J1-J7.

For every criterion we assert it can go RED on a deliberate defect fixture and
GREEN on a clean stream.  A criterion that cannot fail is void.
"""

import pytest

from startup_ui import mock_events, verify

GREEN_SCENARIOS = ("ok", "fail", "degraded")

RED_EXPECT = {
    "gap": "J1",
    "fake_phase": "J1",
    "dead_port": "J3",
    "no_renderer": "J4",
    "silent_fail": "J5",
    "degraded_disguised": "J6",
}


@pytest.mark.parametrize("scenario", GREEN_SCENARIOS)
def test_green_streams_pass(scenario):
    report = verify.judge(mock_events.build(scenario), scenario=scenario, dead_ports={65534})
    assert report.overall == "PASS", report.as_dict()
    assert all(c.status == "PASS" for c in report.criteria), report.as_dict()


@pytest.mark.parametrize("scenario,criterion", sorted(RED_EXPECT.items()))
def test_red_fixtures_fail_their_criterion(scenario, criterion):
    report = verify.judge(mock_events.build(scenario), scenario=scenario, dead_ports={65534})
    assert report.overall == "FAIL", report.as_dict()
    assert report.by_id(criterion).status == "FAIL", report.as_dict()


def test_fake_phase_also_fails_no_fake_progress():
    report = verify.judge(mock_events.build("fake_phase"), scenario="fake_phase")
    assert report.by_id("J7").status == "FAIL"


def test_each_criterion_has_a_red_case():
    red_ids = set()
    for scenario in RED_EXPECT:
        report = verify.judge(mock_events.build(scenario), scenario=scenario, dead_ports={65534})
        red_ids.update(c.id for c in report.criteria if c.status == "FAIL")
    # J2 is co-failed by structural defects; J7 by fake_phase.
    assert {"J1", "J2", "J3", "J4", "J5", "J6", "J7"}.issubset(red_ids)


def test_dead_port_probe_callback_red():
    calls = []

    def dead_probe(port: int) -> bool:
        calls.append(port)
        return False

    report = verify.judge(
        mock_events.build("ok"), scenario="ok", probe=dead_probe
    )
    # ok fixture claims health 200 on kernel/bridge ports -> probe must be called
    assert calls, "probe was never invoked; observation did not happen"
    assert report.by_id("J3").status == "FAIL"


def test_judge_lines_smoke():
    import json

    lines = [json.dumps(e) for e in mock_events.build("ok")]
    report = verify.judge_lines(lines, scenario="ok")
    assert report.overall == "PASS"
