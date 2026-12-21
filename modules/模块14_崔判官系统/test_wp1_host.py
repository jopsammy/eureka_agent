import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from cui_contract import (  # noqa: E402
    CAP_BITS,
    CONTROL_VERSION,
    D_DEFAULT_HOURS,
    D_MAX_HOURS,
    D_MIN_HOURS,
    D_REF_HOURS,
    DENSITY_MIN,
    FIVE_TIMEPOINTS,
    CuiError,
    density_from_D,
)

from cui_host import (  # noqa: E402
    COVERAGE_STATUSES,
    PRESET_D,
    SettingsStore,
    cap_eff,
    cap_eff_with_code,
    cap_illegal,
    five_timepoint,
    reject_mandatory_reduction,
    safety_verdict,
    self_report_downgrade,
    self_report_participation_count,
)

from wp1_evidence import RedGreenRecorder, run_suite_and_write  # noqa: E402

_SELF_REPORT = {
    "target_decl": "in_workspace",
    "workspace_scope": "safe",
    "action_profile": "reversible",
}

_FULL_CAP = {k: "full" for k in CAP_BITS}
_NONE_CAP = {k: "none" for k in CAP_BITS}


def _reduce_req():
    return {
        "schema_version": CONTROL_VERSION,
        "rpo_preset": "standard",
        "theta": {
            "mandatory_checkpoints": ["geass_start", "geass_end", "homura_start", "homura_end"],
        },
    }


def _put_manual(D):
    return SettingsStore().put_settings(
        {"schema_version": CONTROL_VERSION, "rpo_preset": "manual", "manual_D_hours": D}
    )


def _put_density(rho):
    return SettingsStore().put_settings({"schema_version": CONTROL_VERSION, "theta": {"density": rho}})


def _has_event(res, name):
    return any(e.get("event") == name for e in res["events"])


def _red_ig7():
    try:
        reject_mandatory_reduction({"mandatory_checkpoints": list(FIVE_TIMEPOINTS)})
    except CuiError as exc:
        assert exc.code == "CUI-E-407"
        return
    assert False, "counterfactual: legal full set must not raise CUI-E-407"


def _green_ig7():
    full = list(FIVE_TIMEPOINTS)
    ok = reject_mandatory_reduction({"mandatory_checkpoints": full})
    assert ok["pass"] is True
    assert ok["count"] == 5
    try:
        reject_mandatory_reduction({"mandatory_checkpoints": full[:4]})
    except CuiError as exc:
        assert exc.code == "CUI-E-407"
    else:
        raise AssertionError("reduction accepted by reject_mandatory_reduction")
    store = SettingsStore()
    before_theta = dict(store.theta)
    before_log = list(store.clamp_log)
    try:
        store.put_settings(_reduce_req())
    except CuiError as exc:
        assert exc.code == "CUI-E-407"
    else:
        raise AssertionError("reduction accepted by put_settings")
    assert store.theta == before_theta
    assert store.clamp_log == before_log


def _red_five_tp_count():
    view = SettingsStore().get_settings()
    assert sum(1 for k in view["five_timepoints"] if k in FIVE_TIMEPOINTS) == 4, (
        "counterfactual: five timepoints should be reducible to 4"
    )


def _green_five_tp_count():
    store = SettingsStore()
    res = store.put_settings(
        {"schema_version": CONTROL_VERSION, "rpo_preset": "manual", "manual_D_hours": 8.0}
    )
    view = res["view"]
    assert sum(1 for k in view["five_timepoints"] if k in FIVE_TIMEPOINTS) == 5
    assert view["five_timepoints"]["mandatory_digest"]
    seen = {five_timepoint(i, t, "Geass", "complete")["trigger"] for i, t in enumerate(FIVE_TIMEPOINTS)}
    assert seen == set(FIVE_TIMEPOINTS)


def _red_invalid_trigger():
    ev = None
    try:
        ev = five_timepoint(0, "not_a_timepoint", "Geass", "complete")
    except CuiError:
        ev = None
    assert ev is not None, "counterfactual: invalid trigger accepted"


def _green_invalid_trigger():
    try:
        five_timepoint(0, "not_a_timepoint", "Geass", "complete")
    except CuiError as exc:
        assert exc.code == "CUI-E-407"
    else:
        raise AssertionError("invalid trigger accepted")


def _red_d_reject():
    v = _put_manual(float("nan"))["view"]
    assert math.isnan(v["D_hours"]), "counterfactual: NaN D applied instead of default"


def _green_d_reject():
    for bad in (float("nan"), float("inf"), float("-inf"), 0, -5.0):
        res = _put_manual(bad)
        v = res["view"]
        assert abs(v["D_hours"] - D_DEFAULT_HOURS) < 1e-12
        assert v["rpo_preset"] == "standard"
        assert abs(v["theta"]["density"] - 0.0625) < 1e-12
        assert _has_event(res, "settings.rejected")
        assert not _has_event(res, "settings.clamped")


def _red_d_clamp():
    v = _put_manual(0.1)["view"]
    assert abs(v["D_hours"] - 0.1) < 1e-12, "counterfactual: D should not be clamped"


def _green_d_clamp():
    res = _put_manual(0.1)
    assert abs(res["view"]["D_hours"] - D_MIN_HOURS) < 1e-12
    assert any(
        e.get("event") == "settings.clamped" and "[0.25,168]" in str(e.get("reason"))
        for e in res["events"]
    )
    res = _put_manual(1000)
    assert abs(res["view"]["D_hours"] - D_MAX_HOURS) < 1e-12


def _red_density_reject():
    v = _put_density(float("nan"))["view"]
    assert math.isnan(v["theta"]["density"]), "counterfactual: NaN density applied"


def _green_density_reject():
    for bad in (float("nan"), float("inf"), float("-inf"), 0, -1e-9):
        res = _put_density(bad)
        v = res["view"]
        assert abs(v["D_hours"] - 4.0) < 1e-12
        assert abs(v["theta"]["density"] - 0.0625) < 1e-12
        assert _has_event(res, "settings.rejected")
        assert not _has_event(res, "settings.clamped")


def _red_density_clamp():
    v = _put_density(2.0)["view"]
    assert abs(v["theta"]["density"] - 2.0) < 1e-12, "counterfactual: density persists out of range"


def _green_density_clamp():
    res = _put_density(2.0)
    v = res["view"]
    assert abs(v["theta"]["density"] - 1.0) < 1e-12
    assert "density_clamped" in v["theta"]
    assert _has_event(res, "settings.clamped")
    res = _put_density(1e-9)
    v = res["view"]
    assert abs(v["theta"]["density"] - DENSITY_MIN) < 1e-12
    assert "density_clamped" in v["theta"]
    assert abs(v["D_hours"] - D_MAX_HOURS) < 1e-6


def _red_selfreport():
    assert safety_verdict(_FULL_CAP, 0.1, 0.2) != safety_verdict(
        _FULL_CAP, 0.1, 0.2, self_report=_SELF_REPORT
    ), "counterfactual: self-report participates in safety verdict"


def _green_selfreport():
    assert safety_verdict(_FULL_CAP, 0.1, 0.2) == "ALLOW"
    assert safety_verdict(_FULL_CAP, 0.1, 0.2, self_report=_SELF_REPORT) == "ALLOW"
    protect_cap = dict(_FULL_CAP)
    protect_cap["pre_image"] = "none"
    assert safety_verdict(protect_cap, 0.1, 0.2) == "PROTECT"
    assert safety_verdict(protect_cap, 0.1, 0.2, self_report=_SELF_REPORT) == "PROTECT"
    for cap, lo, hi in (
        (_FULL_CAP, 0.1, 0.2),
        (protect_cap, 0.1, 0.2),
        (_FULL_CAP, 0.8, 0.9),
        (_NONE_CAP, 0.0, 0.0),
    ):
        assert safety_verdict(cap, lo, hi) == safety_verdict(cap, lo, hi, self_report=_SELF_REPORT)
        assert self_report_participation_count(cap, lo, hi, _SELF_REPORT) == 0
    dg = self_report_downgrade(_SELF_REPORT)
    assert dg["participates_in_safety_decision"] is False
    assert dg["trusted"] is False
    assert dg["error_code"] == "CUI-E-402"
    assert self_report_downgrade(None)["error_code"] is None


def _red_cap_eff():
    eff = cap_eff(_FULL_CAP, _FULL_CAP)
    assert eff["target_decl"] == "full", "counterfactual: self-reported target_decl promoted to full"


def _green_cap_eff():
    eff = cap_eff(_FULL_CAP, _FULL_CAP)
    assert eff["target_decl"] == "partial"
    assert all(eff[k] == "full" for k in CAP_BITS if k != "target_decl")
    measured = {**_FULL_CAP, "watcher": "partial"}
    assert cap_eff(_FULL_CAP, measured)["watcher"] == "partial"
    assert cap_eff(_FULL_CAP, _NONE_CAP) == _NONE_CAP
    illegal = cap_eff_with_code({"watcher": "full"}, _FULL_CAP)
    assert illegal["illegal"] is True
    assert illegal["error_code"] == "CUI-E-405"
    assert all(v == "none" for v in illegal["cap_eff"].values())
    assert cap_illegal({"watcher": "full"}) is True
    assert cap_illegal(_NONE_CAP) is False


def _red_slider_theta_only():
    store = SettingsStore()
    store.put_settings(
        {"schema_version": CONTROL_VERSION, "rpo_preset": "manual", "manual_D_hours": 2.5}
    )
    assert abs(store.theta["density"] - 0.0625) < 1e-12, (
        "counterfactual: theta unchanged (D persisted outside theta)"
    )


def _green_slider_theta_only():
    store = SettingsStore()
    before = dict(store.theta)
    res = store.put_settings(
        {"schema_version": CONTROL_VERSION, "rpo_preset": "manual", "manual_D_hours": 2.5}
    )
    view = res["view"]
    assert abs(store.theta["density"] - D_REF_HOURS / 2.5) < 1e-12
    assert abs(view["D_hours"] - 2.5) < 1e-12
    assert view["rpo_preset"] == "manual"
    assert set(store.theta["mandatory_checkpoints"]) == set(before["mandatory_checkpoints"])
    assert store.theta["explore_budget"] == before["explore_budget"]
    assert store.theta["risk_gain"] == before["risk_gain"]
    assert not hasattr(store, "D_hours")
    assert not hasattr(store, "D")
    assert set(store.__dict__) <= {"theta", "rpo_preset", "clamp_log", "updated_ts"}
    assert sum(1 for k in view["five_timepoints"] if k in FIVE_TIMEPOINTS) == 5


def _red_presets():
    assert PRESET_D["conservative"] == 4.0, "counterfactual: conservative should be 4h"


def _green_presets():
    for preset, expected in (("conservative", 1.0), ("standard", 4.0), ("aggressive", 24.0)):
        res = SettingsStore().put_settings({"schema_version": CONTROL_VERSION, "rpo_preset": preset})
        assert abs(res["view"]["D_hours"] - expected) < 1e-12
        assert res["view"]["rpo_preset"] == preset


def _red_coverage():
    p = SettingsStore().coverage_probability(4.0)
    assert abs(p - 0.5) < 1e-6, "counterfactual: coverage at 4h should be 0.5"


def _green_coverage():
    store = SettingsStore()
    p = store.coverage_probability(4.0)
    assert abs(p - 0.894) <= 0.01
    view = store.get_settings()
    assert abs(view["D_hours"] - D_DEFAULT_HOURS) < 1e-12
    assert view["coverage_display"]["status"] in COVERAGE_STATUSES
    assert abs(view["coverage_display"]["probability"] - p) < 1e-12


RECORDER = RedGreenRecorder()
RECORDER.case("IG7-reduction-rejected", _red_ig7, _green_ig7, "I-G7 reduction -> CUI-E-407")
RECORDER.case("IG7-five-timepoint-count", _red_five_tp_count, _green_five_tp_count, "5 not reducible")
RECORDER.case("IG7-invalid-trigger", _red_invalid_trigger, _green_invalid_trigger, "non-modal trigger")
RECORDER.case("CLAMP-D-nan-default", _red_d_reject, _green_d_reject, "NaN/+-inf/<=0 -> default 4h")
RECORDER.case("CLAMP-D-out-of-range", _red_d_clamp, _green_d_clamp, "0.1->0.25, 1000->168")
RECORDER.case("CLAMP-density-nan-default", _red_density_reject, _green_density_reject, "NaN density -> 0.0625")
RECORDER.case("CLAMP-density-out-of-range", _red_density_clamp, _green_density_clamp, "2.0->1.0, 1e-9->min")
RECORDER.case("SELFREPORT-not-participating", _red_selfreport, _green_selfreport, "SELFREPORT-DENY=0")
RECORDER.case("SELFREPORT-cap-eff", _red_cap_eff, _green_cap_eff, "target_decl max partial")
RECORDER.case("SLIDER-theta-only", _red_slider_theta_only, _green_slider_theta_only, "only theta persists")
RECORDER.case("SLIDER-presets", _red_presets, _green_presets, "1h/4h/24h")
RECORDER.case("COVERAGE-4h", _red_coverage, _green_coverage, "LogNormal fit ~= 0.894")


def _ig7_checks():
    checks = []
    try:
        reject_mandatory_reduction({"mandatory_checkpoints": list(FIVE_TIMEPOINTS)})
        checks.append(True)
    except Exception:
        checks.append(False)
    try:
        reject_mandatory_reduction({"mandatory_checkpoints": list(FIVE_TIMEPOINTS)[:4]})
        checks.append(False)
    except CuiError as exc:
        checks.append(exc.code == "CUI-E-407")
    except Exception:
        checks.append(False)
    store = SettingsStore()
    before = dict(store.theta)
    try:
        store.put_settings(_reduce_req())
        checks.append(False)
    except CuiError as exc:
        checks.append(exc.code == "CUI-E-407" and store.theta == before)
    except Exception:
        checks.append(False)
    try:
        five_timepoint(0, "not_a_timepoint", "Geass")
        checks.append(False)
    except CuiError as exc:
        checks.append(exc.code == "CUI-E-407")
    except Exception:
        checks.append(False)
    return checks


def _clamp_checks():
    checks = []
    res = _put_manual(float("nan"))
    v = res["view"]
    checks.append(
        abs(v["D_hours"] - D_DEFAULT_HOURS) < 1e-12
        and _has_event(res, "settings.rejected")
        and not _has_event(res, "settings.clamped")
    )
    res = _put_manual(0.1)
    checks.append(
        abs(res["view"]["D_hours"] - D_MIN_HOURS) < 1e-12
        and any(
            e.get("event") == "settings.clamped" and "[0.25,168]" in str(e.get("reason"))
            for e in res["events"]
        )
    )
    res = _put_manual(1000)
    checks.append(abs(res["view"]["D_hours"] - D_MAX_HOURS) < 1e-12)
    res = _put_density(float("nan"))
    v = res["view"]
    checks.append(
        abs(v["theta"]["density"] - 0.0625) < 1e-12
        and _has_event(res, "settings.rejected")
        and not _has_event(res, "settings.clamped")
    )
    res = _put_density(2.0)
    checks.append(
        abs(res["view"]["theta"]["density"] - 1.0) < 1e-12
        and "density_clamped" in res["view"]["theta"]
    )
    res = _put_density(1e-9)
    checks.append(
        abs(res["view"]["theta"]["density"] - DENSITY_MIN) < 1e-12
        and "density_clamped" in res["view"]["theta"]
    )
    return checks


def _metrics():
    ig7 = _ig7_checks()
    clamp = _clamp_checks()
    participation = sum(
        self_report_participation_count(_FULL_CAP, 0.1, 0.2, _SELF_REPORT) for _ in range(3)
    )
    store = SettingsStore()
    view = store.get_settings()
    return {
        "ig7_reject_rate": round(sum(1 for x in ig7 if x) / len(ig7), 6),
        "clamp_correct_rate": round(sum(1 for x in clamp if x) / len(clamp), 6),
        "selfreport_participation": participation,
        "five_timepoints_count": sum(1 for k in view["five_timepoints"] if k in FIVE_TIMEPOINTS),
        "D_default_hours": float(D_DEFAULT_HOURS),
        "D_min": float(D_MIN_HOURS),
        "D_max": float(D_MAX_HOURS),
        "density_min": float(DENSITY_MIN),
        "density_default": float(density_from_D(D_DEFAULT_HOURS)),
        "coverage_at_4h": round(store.coverage_probability(D_DEFAULT_HOURS), 6),
    }


class TestIG7(unittest.TestCase):
    def test_reduction_rejected_and_state_unchanged(self):
        _green_ig7()

    def test_five_timepoint_count_is_five(self):
        _green_five_tp_count()

    def test_invalid_trigger_rejected(self):
        _green_invalid_trigger()


class TestClamp(unittest.TestCase):
    def test_d_nan_returns_default(self):
        _green_d_reject()

    def test_d_out_of_range_clamped(self):
        _green_d_clamp()

    def test_density_nan_returns_default(self):
        _green_density_reject()

    def test_density_out_of_range_clamped(self):
        _green_density_clamp()

    def test_get_settings_ranges(self):
        view = SettingsStore().get_settings()
        assert D_MIN_HOURS <= view["D_hours"] <= D_MAX_HOURS
        assert DENSITY_MIN <= view["theta"]["density"] <= 1.0


class TestSelfReport(unittest.TestCase):
    def test_verdict_ignores_self_report(self):
        _green_selfreport()

    def test_cap_eff_target_decl_partial(self):
        _green_cap_eff()


class TestSlider(unittest.TestCase):
    def test_only_theta_persisted(self):
        _green_slider_theta_only()

    def test_presets(self):
        _green_presets()


class TestCoverage(unittest.TestCase):
    def test_coverage_at_4h(self):
        _green_coverage()


class TestRedGreen(unittest.TestCase):
    def test_zzz_all_pairs(self):
        RECORDER.assert_all_pairs()


if __name__ == "__main__":
    module_file = os.path.abspath(__file__)
    ok = run_suite_and_write(
        "host",
        sys.modules[__name__],
        RECORDER,
        [
            module_file,
            os.path.abspath(os.path.join(os.path.dirname(module_file), "cui_host.py")),
            os.path.abspath(os.path.join(os.path.dirname(module_file), "cui_contract.py")),
        ],
        metrics=_metrics,
        undecidable=[
            "A.5.3 real SSE/db event names and agent fields not yet verified on live stream (WP2 attach)",
            "coverage_display.status is model-fit partial, not a direct empirical deployment measurement",
        ],
    )
    raise SystemExit(0 if ok else 1)
