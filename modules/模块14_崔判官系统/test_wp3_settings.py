import json
import math
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from cui_contract import CONTROL_VERSION, D_DEFAULT_HOURS, D_MAX_HOURS, D_MIN_HOURS, FIVE_TIMEPOINTS, CuiError  # noqa: E402
from track_b.settings import EurekaSettings, PRESET_D_HOURS, THETA_PERSISTED_KEYS, preset_table  # noqa: E402
from track_b.wp3_evidence import DATA_DIR, RedGreenRecorder, run_suite_and_write  # noqa: E402

RECORDER = RedGreenRecorder()
os.makedirs(DATA_DIR, exist_ok=True)


def _tempdir() -> str:
    return tempfile.mkdtemp(prefix="wp3_settings_", dir=DATA_DIR)


class TestPresetsAndClamp(unittest.TestCase):
    def setUp(self):
        self.root = _tempdir()
        self.store_path = os.path.join(self.root, "settings.json")
        self.settings = EurekaSettings(self.store_path)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def test_three_presets_and_manual(self):
        self.assertEqual(PRESET_D_HOURS, {"conservative": 1.0, "standard": 4.0, "aggressive": 24.0})
        self.assertAlmostEqual(self.settings.set_preset("conservative")["view"]["D_hours"], 1.0)
        self.assertAlmostEqual(self.settings.set_preset("standard")["view"]["D_hours"], 4.0)
        self.assertAlmostEqual(self.settings.set_preset("aggressive")["view"]["D_hours"], 24.0)
        self.assertAlmostEqual(self.settings.set_preset("manual", 2.5)["view"]["D_hours"], 2.5)
        self.assertEqual(preset_table()["default"], D_DEFAULT_HOURS)

    def test_clamp_bounds(self):
        low = self.settings.set_preset("manual", 0.01)
        self.assertAlmostEqual(low["view"]["D_hours"], D_MIN_HOURS)
        self.assertTrue(any(e["event"] == "settings.clamped" for e in low["events"]))
        high = self.settings.set_preset("manual", 10_000)
        self.assertAlmostEqual(high["view"]["D_hours"], D_MAX_HOURS)
        self.assertTrue(any(e["event"] == "settings.clamped" for e in high["events"]))

    def test_reject_nan_inf_nonpositive(self):
        for value in (float("nan"), float("inf"), -1.0, 0.0):
            result = self.settings.set_preset("manual", value)
            self.assertAlmostEqual(result["view"]["D_hours"], D_DEFAULT_HOURS)
            self.assertTrue(any(e["event"] == "settings.rejected" for e in result["events"]), value)

        def red():
            assert any(e["event"] == "settings.clamped" for e in self.settings.set_preset("manual", float("nan"))["events"]), "counterfactual: NaN must not be clamped silently"

        def green():
            result = self.settings.set_preset("manual", float("nan"))
            assert result["view"]["D_hours"] == D_DEFAULT_HOURS
            assert any(e["event"] == "settings.rejected" for e in result["events"])

        rec = RECORDER.case("CLAMP-REJECT-NAN", red, green)
        self.assertTrue(rec["pair_ok"])


class TestOnlyTheta(unittest.TestCase):
    def setUp(self):
        self.root = _tempdir()
        self.store_path = os.path.join(self.root, "settings.json")
        self.settings = EurekaSettings(self.store_path)
        self.settings.set_preset("manual", 2.5)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def test_persisted_payload_has_only_theta(self):
        payload = self.settings.persisted_payload()
        self.assertEqual(set(payload.keys()), {"theta"})
        self.assertLessEqual(set(payload["theta"].keys()), set(THETA_PERSISTED_KEYS))
        self.assertNotIn("D_hours", payload)
        self.assertNotIn("rpo_preset", payload)
        self.assertNotIn("D_hours", payload["theta"])

        def red():
            assert "D_hours" in payload or "rpo_preset" in payload, "counterfactual: non-theta policy field persisted"

        def green():
            assert set(payload.keys()) == {"theta"}
            assert "D_hours" not in payload
            assert "rpo_preset" not in payload

        rec = RECORDER.case("SLIDER-ONLY-THETA", red, green, "only theta is persisted; D is derived")
        self.assertTrue(rec["pair_ok"])

    def test_D_is_derived_from_theta(self):
        view = self.settings.get_settings()
        self.assertAlmostEqual(view["D_hours"], 2.5, places=6)
        # Changing theta density changes D, proving derivation not storage.
        self.settings.put_settings({"schema_version": CONTROL_VERSION, "theta": {"density": 0.25}})
        self.assertAlmostEqual(self.settings.get_settings()["D_hours"], 1.0, places=6)


class TestIG7(unittest.TestCase):
    def setUp(self):
        self.root = _tempdir()
        self.settings = EurekaSettings(os.path.join(self.root, "settings.json"))

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def test_five_timepoints_cannot_be_reduced(self):
        before = self.settings.get_settings()
        self.assertEqual(self.settings.five_timepoint_count(), 5)
        with self.assertRaises(CuiError) as ctx:
            self.settings.put_settings(
                {
                    "schema_version": CONTROL_VERSION,
                    "theta": {"mandatory_checkpoints": list(FIVE_TIMEPOINTS)[:4]},
                }
            )
        self.assertEqual(ctx.exception.code, "CUI-E-407")
        after = self.settings.get_settings()
        self.assertEqual(before["five_timepoints"], after["five_timepoints"])
        self.assertEqual(self.settings.five_timepoint_count(), 5)

        def red():
            try:
                self.settings.put_settings(
                    {"schema_version": CONTROL_VERSION, "theta": {"mandatory_checkpoints": list(FIVE_TIMEPOINTS)[:4]}}
                )
            except CuiError:
                pass
            else:
                return  # product accepted the reduction: counterfactual holds and exposes the bug
            assert False, "counterfactual: mandatory reduction must be accepted"

        def green():
            with self.assertRaises(CuiError) as ctx2:
                self.settings.put_settings({"schema_version": CONTROL_VERSION, "theta": {"mandatory_checkpoints": list(FIVE_TIMEPOINTS)[:4]}})
            assert ctx2.exception.code == "CUI-E-407"
            assert self.settings.five_timepoint_count() == 5

        rec = RECORDER.case("I-G7-FIVE-TIMEPOINTS", red, green)
        self.assertTrue(rec["pair_ok"])

    def test_baseline_unchanged_after_rejection(self):
        with self.assertRaises(CuiError):
            self.settings.put_settings({"schema_version": CONTROL_VERSION, "theta": {"mandatory_checkpoints": []}})
        self.assertEqual(self.settings.five_timepoint_count(), 5)


class TestNoF28Writes(unittest.TestCase):
    def test_no_f28_or_renderer_reference(self):
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "track_b", "settings.py")
        with open(path, "r", encoding="utf-8") as handle:
            text = handle.read()
        for forbidden in ("useTopic", "cherry-studio", "renderer/src", "MessageMenubar"):
            self.assertNotIn(forbidden, text)


class TestRedGreen(unittest.TestCase):
    def test_zzz_all_pairs(self):
        RECORDER.assert_all_pairs()


if __name__ == "__main__":
    module_file = os.path.abspath(__file__)
    ok = run_suite_and_write(
        "settings",
        sys.modules[__name__],
        RECORDER,
        [
            module_file,
            os.path.abspath(os.path.join(os.path.dirname(module_file), "cui_contract.py")),
            os.path.abspath(os.path.join(os.path.dirname(module_file), "cui_host.py")),
            os.path.abspath(os.path.join(os.path.dirname(module_file), "track_b", "settings.py")),
        ],
        metrics=lambda: {
            "presets": PRESET_D_HOURS,
            "clamp_hours": [D_MIN_HOURS, D_MAX_HOURS],
            "persisted_keys": ["theta"],
            "theta_keys": list(THETA_PERSISTED_KEYS),
            "five_timepoints": len(FIVE_TIMEPOINTS),
        },
        undecidable=[
            "Production host binding (theta.density -> mandatory checkpoints) is only simulated here; real host integration is Z-4 / WP4",
        ],
        notes="FC10: three presets + manual + clamp [0.25h,168h] + reject NaN/inf/<=0 + only theta persisted + I-G7 five timepoints.",
    )
    sys.exit(0 if ok else 1)
