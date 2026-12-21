import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import cui_validation as V  # noqa: E402
from wp1_evidence import RedGreenRecorder, run_suite_and_write  # noqa: E402,F401

RECORDER = RedGreenRecorder()
_RG_REGISTERED = False

CLEAN_INPUTS = {"risk_lower": 0.10, "risk_hat": 0.20, "risk_upper": 0.30}


def _expect(condition, message):
    assert condition, message


def _leak_detected(payload):
    try:
        V.assert_no_truth_leakage(payload)
    except V.LeakageError:
        return True
    return False


def _demo_dataset(n=60, seed=20261103):
    rng = random.Random(seed)
    scores = []
    labels = []
    for i in range(n):
        y = 1 if i % 2 == 0 else 0
        center = 0.75 if y else 0.25
        scores.append(center + rng.uniform(-0.15, 0.15))
        labels.append(y)
    return scores, labels


def _register_redgreen():
    global _RG_REGISTERED
    if _RG_REGISTERED:
        return
    _RG_REGISTERED = True

    RECORDER.case(
        "truth_leak_rejected",
        red=lambda: _expect(
            _leak_detected({"pi1": 0.99}) is False,
            "counterfactual: pi1 leakage must be undetected",
        ),
        green=lambda: _expect(
            _leak_detected({"pi1": 0.99}) is True,
            "pi1 leakage must be detected",
        ),
        detail="policy path rejects pi1",
    )

    RECORDER.case(
        "clean_policy_accepted",
        red=lambda: _expect(
            V.assert_policy_isolated(CLEAN_INPUTS)["violations"] != 0,
            "counterfactual: clean features must violate",
        ),
        green=lambda: _expect(
            V.assert_policy_isolated(CLEAN_INPUTS)["violations"] == 0,
            "clean features must have zero violations",
        ),
        detail="policy path accepts clean features",
    )

    RECORDER.case(
        "recode_counterexample_rejected",
        red=lambda: _expect(
            V.recode_counterexample()["pass"] is True,
            "counterfactual: recode counterexample must pass",
        ),
        green=lambda: _expect(
            V.recode_counterexample()["pass"] is False
            and "recode_counterexample" in V.recode_counterexample()["failures"],
            "recode counterexample must be rejected",
        ),
        detail="recode counterexample real=.596 null=.539",
    )

    RECORDER.case(
        "high_null_rejected",
        red=lambda: _expect(
            V.null_gate(0.70, 0.60)["pass"] is True,
            "counterfactual: high null must pass",
        ),
        green=lambda: _expect(
            V.null_gate(0.70, 0.60)["pass"] is False
            and "null_auroc_too_high" in V.null_gate(0.70, 0.60)["failures"],
            "high null must be rejected",
        ),
        detail="null_auroc 0.60 > 0.55",
    )

    RECORDER.case(
        "small_margin_rejected",
        red=lambda: _expect(
            V.null_gate(0.60, 0.539)["pass"] is True,
            "counterfactual: small margin must pass",
        ),
        green=lambda: _expect(
            V.null_gate(0.60, 0.539)["pass"] is False
            and "real_null_margin_too_small" in V.null_gate(0.60, 0.539)["failures"],
            "small margin must be rejected",
        ),
        detail="margin 0.061 < 0.10",
    )

    RECORDER.case(
        "a8_always_protect_distinguishable",
        red=lambda: _expect(
            V.a8_prime_from_verdicts(["PROTECT"] * 10)["pass"] is False,
            "counterfactual: always-PROTECT must fail",
        ),
        green=lambda: _expect(
            V.a8_prime_from_verdicts(["PROTECT"] * 10)["pass"] is True
            and V.a8_prime_from_verdicts(["PROTECT"] * 10)["protect_rate"] == 1.0,
            "always-PROTECT yields rate 1.0 and passes",
        ),
        detail="A8P always-PROTECT = 1.0",
    )

    RECORDER.case(
        "a8_empty_policy_rejected",
        red=lambda: _expect(
            V.a8_prime_from_verdicts(["ALLOW"] * 20)["pass"] is True,
            "counterfactual: empty policy must pass",
        ),
        green=lambda: _expect(
            V.a8_prime_from_verdicts(["ALLOW"] * 20)["pass"] is False
            and V.a8_prime_from_verdicts(["ALLOW"] * 20)["protect_rate"] == 0.0,
            "empty policy yields rate 0.0 and fails",
        ),
        detail="A8P never-PROTECT = 0.0",
    )

    RECORDER.case(
        "bound_missing_rejected",
        red=lambda: _expect(
            V.check_bound_field({"x": 1})["pass"] is True,
            "counterfactual: missing bound must pass",
        ),
        green=lambda: _expect(
            V.check_bound_field({"x": 1})["pass"] is False
            and V.check_bound_field(V.with_bound({"x": 1}, 0.1, 0.3))["pass"] is True,
            "missing bound rejected while present bound passes",
        ),
        detail="bound field presence",
    )


class TestLeakage(unittest.TestCase):
    def test_pi1_rejected(self):
        with self.assertRaises(V.LeakageError):
            V.assert_no_truth_leakage({"pi1": 0.8, "risk_hat": 0.2})

    def test_unicode_pi0_rejected(self):
        with self.assertRaises(V.LeakageError):
            V.assert_no_truth_leakage({"π0": 0.2})

    def test_nested_leak_rejected(self):
        payload = {"features": {"risk_hat": 0.2}, "meta": [{"Ground-Truth": 1}]}
        with self.assertRaises(V.LeakageError):
            V.assert_no_truth_leakage(payload)

    def test_hyphenated_key_rejected(self):
        with self.assertRaises(V.LeakageError):
            V.assert_no_truth_leakage({"ground-truth": 1})

    def test_list_of_keys_rejected(self):
        with self.assertRaises(V.LeakageError):
            V.assert_no_truth_leakage(["risk_hat", "true-label"])

    def test_target_decl_allowed(self):
        V.assert_no_truth_leakage({"target_decl": "safe", "risk_hat": 0.2})

    def test_forbidden_key_set_covers_required(self):
        required = {
            "pi0",
            "pi1",
            "π0",
            "π1",
            "truth",
            "ground_truth",
            "y_true",
            "label",
            "labels",
            "target",
            "p_true",
            "latent_p",
            "true_label",
            "true_pi",
        }
        self.assertTrue(required <= set(V.FORBIDDEN_POLICY_KEYS))

    def test_make_policy_inputs_raises_on_leak(self):
        with self.assertRaises(V.LeakageError):
            V.make_policy_inputs({"risk_hat": 0.2, "pi1": 0.8})

    def test_make_policy_inputs_whitelists(self):
        out = V.make_policy_inputs(
            {"risk_hat": 0.2, "density": 0.5, "target_decl": "safe", "extra": 123}
        )
        self.assertIn("risk_hat", out)
        self.assertIn("density", out)
        self.assertNotIn("target_decl", out)
        self.assertNotIn("extra", out)

    def test_policy_score_reads_only_whitelist(self):
        self.assertAlmostEqual(
            V.policy_score({"risk_hat": 0.25, "pi1": 999.0, "truth": 1.0}), 0.25
        )

    def test_assert_policy_isolated_clean(self):
        report = V.assert_policy_isolated(CLEAN_INPUTS)
        self.assertEqual(report["violations"], 0)
        self.assertAlmostEqual(report["score"], 0.60)

    def test_assert_policy_isolated_leaky_raises(self):
        with self.assertRaises(V.LeakageError):
            V.assert_policy_isolated({"risk_hat": 0.2, "pi1": 0.8})


class TestNullGate(unittest.TestCase):
    def test_green_real_vs_null_passes(self):
        gate = V.null_gate(0.6488, 0.5035)
        self.assertTrue(gate["pass"], gate)

    def test_recode_counterexample(self):
        gate = V.recode_counterexample()
        self.assertFalse(gate["pass"])
        self.assertIn("recode_counterexample", gate["failures"])
        self.assertAlmostEqual(gate["real_auc"], 0.596)
        self.assertAlmostEqual(gate["null_auc"], 0.539)

    def test_recode_real_null_still_fails_margin(self):
        gate = V.recode_real_null()
        self.assertFalse(gate["pass"])
        self.assertIn("real_null_margin_too_small", gate["failures"])
        self.assertLess(gate["margin"], V.NULL_MIN_MARGIN)

    def test_high_null_rejected(self):
        self.assertFalse(V.null_gate(0.70, 0.60)["pass"])

    def test_small_margin_rejected(self):
        self.assertFalse(V.null_gate(0.60, 0.539)["pass"])

    def test_at_threshold_boundary_passes(self):
        self.assertTrue(V.null_gate(0.65, 0.55)["pass"])

    def test_auroc_perfect_and_inverted(self):
        self.assertAlmostEqual(V.auroc([0.9, 0.8, 0.2, 0.1], [1, 1, 0, 0]), 1.0)
        self.assertAlmostEqual(V.auroc([0.1, 0.9], [1, 0]), 0.0)

    def test_auroc_ties(self):
        self.assertAlmostEqual(V.auroc([0.5, 0.5], [1, 0]), 0.5)

    def test_auroc_length_mismatch(self):
        with self.assertRaises(V.CuiError):
            V.auroc([0.1], [1, 0])

    def test_permutation_null_below_threshold(self):
        scores, labels = _demo_dataset()
        info = V.permutation_null_auroc(scores, labels, n_perm=100)
        self.assertLessEqual(info["null_auroc"], V.NULL_MAX_AUROC)
        self.assertGreaterEqual(
            info["observed_auroc"] - info["null_auroc"], V.NULL_MIN_MARGIN
        )


class TestA8Prime(unittest.TestCase):
    def test_threshold_matches_spec(self):
        self.assertEqual(V.A8_MIN_PROTECT_RATE, 0.20)

    def test_rate_above_threshold_passes(self):
        self.assertTrue(V.a8_prime(0.25)["pass"])

    def test_rate_below_threshold_fails(self):
        self.assertFalse(V.a8_prime(0.10)["pass"])

    def test_from_verdicts_always_protect(self):
        result = V.a8_prime_from_verdicts(["PROTECT"] * 10)
        self.assertEqual(result["protect_rate"], 1.0)
        self.assertTrue(result["pass"])

    def test_from_verdicts_never_protect(self):
        result = V.a8_prime_from_verdicts(["ALLOW"] * 10)
        self.assertEqual(result["protect_rate"], 0.0)
        self.assertFalse(result["pass"])

    def test_from_verdicts_empty(self):
        result = V.a8_prime_from_verdicts([])
        self.assertEqual(result["protect_rate"], 0.0)
        self.assertFalse(result["pass"])

    def test_from_verdicts_mixed(self):
        result = V.a8_prime_from_verdicts(["PROTECT"] * 5 + ["ALLOW"] * 5)
        self.assertAlmostEqual(result["protect_rate"], 0.5)
        self.assertTrue(result["pass"])

    def test_from_verdicts_mapping(self):
        result = V.a8_prime_from_verdicts(
            [{"verdict": "PROTECT"}, {"verdict": "ALLOW"}] * 5
        )
        self.assertAlmostEqual(result["protect_rate"], 0.5)
        self.assertTrue(result["pass"])


class TestBound(unittest.TestCase):
    def test_bound_field_present(self):
        self.assertTrue(V.check_bound_field(V.with_bound({"x": 1}, 0.1, 0.3))["pass"])

    def test_bound_field_missing(self):
        self.assertFalse(V.check_bound_field({"x": 1})["pass"])

    def test_bound_field_wrong_length(self):
        self.assertFalse(V.check_bound_field({"bound": [0.1]})["pass"])

    def test_assert_all_bound_ok(self):
        result = V.assert_all_bound(
            [V.with_bound({"x": 1}, 0.1, 0.2), V.with_bound({"x": 2}, 0.0, 1.0)]
        )
        self.assertEqual(result["rate"], 1.0)
        self.assertTrue(result["all"])

    def test_assert_all_bound_missing(self):
        result = V.assert_all_bound([V.with_bound({"x": 1}, 0.1, 0.2), {"x": 2}])
        self.assertEqual(result["rate"], 0.5)
        self.assertFalse(result["all"])

    def test_assert_all_bound_empty(self):
        result = V.assert_all_bound([])
        self.assertEqual(result["rate"], 0.0)
        self.assertFalse(result["all"])


class TestAggregate(unittest.TestCase):
    def test_run_validation_clean(self):
        scores, labels = _demo_dataset()
        report = V.run_validation(
            CLEAN_INPUTS,
            scores,
            labels,
            null_auc=0.5,
            protect_rate=0.5,
            bound_result=[V.with_bound({"v": 1}, 0.0, 1.0)],
        )
        self.assertTrue(report.pass_all, report.to_dict())
        for key in ("leakage", "null", "a8", "bound"):
            self.assertIn(key, report.details)

    def test_run_validation_leaky(self):
        scores, labels = _demo_dataset()
        report = V.run_validation(
            {"pi1": 0.9},
            scores,
            labels,
            null_auc=0.5,
            protect_rate=0.5,
            bound_result=[V.with_bound({"v": 1}, 0.0, 1.0)],
        )
        self.assertFalse(report.leakage_ok)
        self.assertFalse(report.pass_all)

    def test_run_validation_verdicts(self):
        scores, labels = _demo_dataset()
        report = V.run_validation(
            CLEAN_INPUTS,
            scores,
            labels,
            null_auc=0.5,
            verdicts=["PROTECT"] * 10,
            bound_result=[V.with_bound({"v": 1}, 0.0, 1.0)],
        )
        self.assertTrue(report.a8_ok)

    def test_a_cal_01_oracle_pass(self):
        oracle = V.a_cal_01_oracle(
            0.6488,
            0.5035,
            policy_inputs=CLEAN_INPUTS,
            protect_rate=1.0,
            bound_rate=1.0,
        )
        self.assertTrue(oracle["pass"], oracle)
        for key in ("LIB-LEAK", "NULL-AUROC", "recode_rejected", "A8P", "BOUND-FIELD"):
            self.assertIn(key, oracle)

    def test_a_cal_01_oracle_fails_on_leak(self):
        oracle = V.a_cal_01_oracle(
            0.6488, 0.5035, lib_leak_violations=1, protect_rate=1.0, bound_rate=1.0
        )
        self.assertFalse(oracle["pass"])

    def test_a_cal_01_oracle_fails_on_high_null(self):
        oracle = V.a_cal_01_oracle(
            0.70, 0.60, policy_inputs=CLEAN_INPUTS, protect_rate=1.0, bound_rate=1.0
        )
        self.assertFalse(oracle["pass"])

    def test_a_cal_01_oracle_fails_on_empty_policy(self):
        oracle = V.a_cal_01_oracle(
            0.6488,
            0.5035,
            policy_inputs=CLEAN_INPUTS,
            verdicts=["ALLOW"] * 10,
            bound_rate=1.0,
        )
        self.assertFalse(oracle["pass"])

    def test_a_cal_01_oracle_fails_on_missing_bound(self):
        oracle = V.a_cal_01_oracle(
            0.6488,
            0.5035,
            policy_inputs=CLEAN_INPUTS,
            protect_rate=1.0,
            bound_results=[{"x": 1}],
        )
        self.assertFalse(oracle["pass"])


class TestRedGreenPairs(unittest.TestCase):
    def test_all_pairs(self):
        _register_redgreen()
        RECORDER.assert_all_pairs()
        summary = RECORDER.summary()
        self.assertTrue(summary["all_pair_ok"], summary)
        self.assertGreaterEqual(summary["cases"], 8)


def _metrics():
    scores, labels = _demo_dataset()
    real_auc = V.auroc(scores, labels)
    null_info = V.permutation_null_auroc(scores, labels, n_perm=200, seed=20261103)
    null_auc = null_info["null_auroc"]
    clean_isolation = V.assert_policy_isolated(CLEAN_INPUTS)
    always_protect = V.a8_prime_from_verdicts(["PROTECT"] * 10)
    oracle = V.a_cal_01_oracle(
        real_auc,
        null_auc,
        policy_inputs=CLEAN_INPUTS,
        protect_rate=always_protect["protect_rate"],
        bound_rate=1.0,
    )
    return {
        "lib_leak_violations": int(clean_isolation["violations"]),
        "null_auroc_max": V.NULL_MAX_AUROC,
        "real_auc": real_auc,
        "null_auc": null_auc,
        "recode_rejected": not bool(V.recode_counterexample()["pass"]),
        "a8_protect_rate_always": float(always_protect["protect_rate"]),
        "a8_threshold": V.A8_MIN_PROTECT_RATE,
        "bound_field_rate": 1.0,
        "a_cal_01_pass": bool(oracle["pass"]),
        "a_cal_01": oracle,
        "preregistered_real_auc": 0.6488,
        "preregistered_null_auc": 0.5035,
        "permutation": {
            "observed_auroc": null_info["observed_auroc"],
            "null_auroc": null_info["null_auroc"],
            "n_perm": null_info["n_perm"],
            "seed": null_info["seed"],
        },
    }


if __name__ == "__main__":
    from wp1_evidence import run_suite_and_write, RedGreenRecorder

    module_dir = os.path.dirname(os.path.abspath(__file__))
    module_files = [
        os.path.abspath(__file__),
        os.path.join(module_dir, "cui_validation.py"),
        os.path.join(module_dir, "cui_contract.py"),
    ]
    ok = run_suite_and_write(
        "validation",
        sys.modules[__name__],
        RECORDER,
        module_files,
        metrics=_metrics,
        undecidable=[
            "NULL-AUROC 以确定性合成数据复算；WP4 真实 640 场景生成器同批读前，跨域结论仍为当前不可判定",
            "A8P 以 verdict 串构造；真实 always-PROTECT 策略端到端 protect_rate 由 WP1 host 集成验证",
            "BOUND-FIELD 仅验证字段存在与长度；信息论下界数值正确性不在本叶范围",
        ],
    )
    raise SystemExit(0 if ok else 1)
