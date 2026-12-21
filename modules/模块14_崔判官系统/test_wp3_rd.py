import math
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from cui_sigma import quantile_hours, quantile_seconds  # noqa: E402
from track_b import rd, retention  # noqa: E402
from track_b.cas import MemoryCAS  # noqa: E402
from track_b.tree import TreeStore  # noqa: E402
from track_b.wp3_evidence import RedGreenRecorder, run_suite_and_write  # noqa: E402

RECORDER = RedGreenRecorder()

A_TRUE = 9.91
B_TRUE = 1.57e-3


def _rd_points():
    return [(d, A_TRUE / d + B_TRUE) for d in (1.0, 2.0, 4.0, 8.0, 24.0, 168.0)]


def _pareto_samples(n=500, x_m=1.0, alpha=1.5, seed=20261103):
    rng = random.Random(seed)
    return [x_m * (1.0 - rng.random()) ** (-1.0 / alpha) for _ in range(n)]


class TestRDFit(unittest.TestCase):
    def test_fit_recovers_condition_values(self):
        fit = rd.fit_RD(_rd_points())
        self.assertAlmostEqual(fit["a"], A_TRUE, places=6)
        self.assertAlmostEqual(fit["b"], B_TRUE, places=9)
        self.assertGreaterEqual(fit["r2"], 0.99)
        self.assertTrue(fit["r2_ok"])
        self.assertAlmostEqual(fit["d_star_hours"], A_TRUE / B_TRUE, places=3)

        def red():
            assert fit["r2"] < 0.5, "counterfactual: R(D) fit declared poor"

        def green():
            assert fit["r2"] >= 0.99
            assert fit["r2_ok"] is True
            assert fit["form"] == "R = a/D + b"

        rec = RECORDER.case("RD-FIT", red, green, "R(D)=a/D+b reproducible, R2>=0.99")
        self.assertTrue(rec["pair_ok"])

    def test_curve_reproducible(self):
        result = rd.curve(_rd_points(), [1.0, 4.0, 24.0, 90.0])
        self.assertEqual(len(result["samples"]), 4)
        for sample in result["samples"]:
            self.assertAlmostEqual(sample["R_fit"], A_TRUE / sample["D_hours"] + B_TRUE, places=6)


class TestNineNine(unittest.TestCase):
    def test_identity_is_not_a_fit(self):
        result = rd.nine_nine()
        self.assertTrue(result["ok"])
        self.assertAlmostEqual(result["rhs"], 9.912, places=3)
        self.assertFalse(result["is_fit"])

        def red():
            assert result["is_fit"] is True, "counterfactual: 9.9 must not be labelled a fit"

        def green():
            assert result["is_fit"] is False
            assert abs(result["rhs"] - 9.912) / 9.912 <= 1e-3

        rec = RECORDER.case("ID-99", red, green, "9.9 is a model identity, not a fit")
        self.assertTrue(rec["pair_ok"])


class TestSigma(unittest.TestCase):
    def test_p90_is_hours_not_seconds(self):
        p90_h = quantile_hours(0.90, 7.20, 1.90)
        p90_s = quantile_seconds(0.90, 7.20, 1.90)
        self.assertAlmostEqual(p90_h, 4.247, places=3)
        self.assertAlmostEqual(p90_s, 4.247 * 3600.0, delta=180.0)

        def red():
            assert p90_h == p90_s, "counterfactual: seconds treated as hours"

        def green():
            assert abs(p90_h - 4.247) < 0.05
            assert abs(p90_s - p90_h * 3600.0) < 180.0

        rec = RECORDER.case("SIGMA-P90-UNIT", red, green, "D unit pinned to hours")
        self.assertTrue(rec["pair_ok"])

    def test_body_lognormal_and_tail_pareto(self):
        mu, sigma = 7.20, 1.90
        body = rd.fit_body([math.exp(mu + sigma * _z(i, 200)) for i in range(200)])
        self.assertEqual(body["model"], "lognormal")
        self.assertAlmostEqual(body["mu_ln_s"], mu, delta=0.05)
        self.assertAlmostEqual(body["p90_hours"], 4.247, delta=0.2)
        tail = rd.fit_tail(_pareto_samples(), threshold=1.0)
        self.assertEqual(tail["model"], "pareto")
        self.assertAlmostEqual(tail["alpha"], 1.5, delta=0.15)

    def test_de_correction_is_conservative_and_reduces_false_escalation(self):
        upper = rd.de_correction(0.05, 1000, DE=5.0)
        self.assertGreaterEqual(upper["upper_corrected"], upper["upper_uncorrected"])
        self.assertEqual(upper["direction"], "upper_bound_widens_conservatively")
        rate = rd.de_false_escalation(p_true=0.05, n=1000, DE=5.0, n_sim=4000)
        self.assertLessEqual(rate["corrected"], 0.05)
        self.assertLess(rate["corrected"], rate["uncorrected"])

    def test_default_D_is_4h(self):
        chosen = rd.default_D()
        self.assertAlmostEqual(chosen["D_hours"], 4.0, places=6)
        self.assertAlmostEqual(rd.coverage(4.0), 0.8943, delta=0.005)


def _z(index: int, n: int) -> float:
    # Deterministic stratified standard-normal quantiles.
    from statistics import NormalDist

    return NormalDist().inv_cdf((index + 0.5) / n)


def _sa_final_root_evidence() -> dict:
    cas = MemoryCAS()
    tree = TreeStore(cas)
    root = None
    cps = []
    for i in range(4):
        root = tree.apply(
            root,
            [{"path": "w.txt", "kind": "change" if root else "add", "data": f"work-{i}".encode()}],
        )["root_oid"]
        cps.append({"seq": i + 1, "checkpoint_id": f"sa-{i}", "root_tree_oid": root, "created_ts": 1_700_000_000 + i, "five_timepoint": None})
    working = sum(int(cas.stat(oid)["size_stored"]) for oid in cas.all_oids()) + 8192
    return retention.sa(cps, tree, cas, working)


class TestRedGreen(unittest.TestCase):
    def test_zzz_all_pairs(self):
        RECORDER.assert_all_pairs()


if __name__ == "__main__":
    module_file = os.path.abspath(__file__)
    ok = run_suite_and_write(
        "rd",
        sys.modules[__name__],
        RECORDER,
        [
            module_file,
            os.path.abspath(os.path.join(os.path.dirname(module_file), "cui_contract.py")),
            os.path.abspath(os.path.join(os.path.dirname(module_file), "cui_sigma.py")),
            os.path.abspath(os.path.join(os.path.dirname(module_file), "track_b", "rd.py")),
        ],
        metrics=lambda: {
            "a": A_TRUE,
            "b": B_TRUE,
            "r2": rd.fit_RD(_rd_points())["r2"],
            "p90_hours": quantile_hours(0.90, 7.20, 1.90),
            "nine_nine_rhs": rd.nine_nine()["rhs"],
            "nine_nine_ok": rd.nine_nine()["ok"],
            "sa_final_root": _sa_final_root_evidence(),
        },
        undecidable=[
            "a and b are condition values from the engineering sample, not universal constants",
            "Pareto tail alpha here is a synthetic-recovery check, not the production disaster-alpha",
        ],
        notes="FC8: R(D)=a/D+b, 9.9 identity, lognormal body + Pareto tail, DE correction, D=4h coverage.",
    )
    sys.exit(0 if ok else 1)
