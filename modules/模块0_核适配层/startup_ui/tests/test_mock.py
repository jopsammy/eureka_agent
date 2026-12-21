from startup_ui import mock_events
from startup_ui.events import EventStream


def test_mock_is_explicitly_labelled():
    events = mock_events.build("ok")
    run_start = events[0]
    assert run_start["run"]["producer_kind"] == "mock"
    assert run_start["detail"].startswith("[MOCK]")


def test_mock_ok_has_no_structural_anomaly():
    stream = EventStream()
    for ev in mock_events.build("ok"):
        assert stream.feed_obj(ev) is not None
    assert stream.anomalies == []


def test_mock_scenarios_present():
    for scenario in mock_events.SCENARIOS:
        events = mock_events.build(scenario)
        assert events, scenario
        assert events[0]["phase_id"] == "run"


def test_unknown_scenario_raises():
    import pytest

    with pytest.raises(ValueError):
        mock_events.build("nope")
