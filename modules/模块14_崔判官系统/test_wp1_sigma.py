import math
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from wp1_evidence import RedGreenRecorder, run_suite_and_write  # noqa: E402

import cui_sigma as S  # noqa: E402

RECORDER = RedGreenRecorder()

MODULE_DIR = os.path.dirname(os.path.abspath(__file__))
SIGMA_PATH = os.path.join(MODULE_DIR, "cui_sigma.py")
CONTRACT_PATH = os.path.join(MODULE_DIR, "cui_contract.py")

SEED_LN = 20261103
SEED_PARETO = 20261104
SEED_DE = 20261105

A_SYNTH = 9.91
B_SYNTH = 1.57e-3

REG_PARAMS = {"c": 1.0, "lam": 1.0, "v": 1.0, "x_m": 0.5, "alpha": 1.2}
DIR_PARAMS = {"c": 1.0, "v": 1.0, "x_m": 0.01, "alpha": 1.5}

UNDECIDABLE = [
    "real-workload sigma/DE are conditional values; WP1 recomputes on synthetic samples only and does not extrapolate",
    "GPD shape xi is not implemented (tail is Pareto/Hill point estimate without interval)",
    "DE uncorrected escalation rate under the specified Wald p_lower(z=1.96) is ~0.129, not the 18.55% annotation; the annotation matches a null/score-variance variant, so it is not reproduced here and not fitted",
]


def _lognormal_sample(n=5000, mu=7.20, sigma=1.90, seed=SEED_LN):
    rng = random.Random(seed)
    return [math.exp(mu + sigma * rng.gauss(0.0, 1.0)) for _ in range(n)]


def _pareto_sample(n=4000, x_m=1.0, alpha=1.6, seed=SEED_PARETO):
    rng = random.Random(seed)
    out = []
    for _ in range(n):
        u = 1.0 - rng.random()
        out.append(x_m * u ** (-1.0 / alpha))
    return out


def _rd_points():
    return [(d, A_SYNTH / d + B_SYNTH) for d in (1.0, 2.0, 4.0, 8.0, 16.0, 32.0, 64.0, 128.0)]


def _t_star_dir(lam):
    return S.t_star_hours(c=DIR_PARAMS["c"], lam=lam, v=DIR_PARAMS["v"], x_m=DIR_PARAMS["x_m"], alpha=DIR_PARAMS["alpha"])


def _red_regret():
    assert S.exact_regret_ratio(2.0, **REG_PARAMS) < 1.0


def _green_regret():
    assert S.exact_regret_ratio(2.0, **REG_PARAMS) > 1.0


def _red_direction():
    assert _t_star_dir(1e4) > _t_star_dir(1e3)


def _green_direction():
    assert _t_star_dir(1e4) < _t_star_dir(1e3)


def _red_identity():
    assert abs(S.identity_99()["rhs"] - 10.0) < 1e-9


def _green_identity():
    assert abs(S.identity_99()["rhs"] - 9.912) <= 1e-3 * 9.912


def _red_dexp():
    assert S.four_D(8.0, 1.0)["D_exp"] == S.four_D(8.0, 1.0)["D_gap"]


def _green_dexp():
    assert S.four_D(8.0, 1.0)["D_exp"] == 4.0


def _red_rd_fit():
    assert abs(S.fit_RD(_rd_points())["a"] - 100.0) < 1e-2


def _green_rd_fit():
    assert abs(S.fit_RD(_rd_points())["a"] - 9.91) < 1e-2


def _red_rd_large_D():
    a, b = A_SYNTH, B_SYNTH
    assert abs(S.predict_R(2160.0, a, b) - S.predict_R(168.0, a, b)) < 1e-12, (
        "counterfactual: R(D) must clamp D to [0.25,168]"
    )


def _green_rd_large_D():
    a, b = A_SYNTH, B_SYNTH
    assert S.predict_R(2160.0, a, b) < S.predict_R(168.0, a, b)
    pts = [(d, a / d + b) for d in (10.0, 50.0, 100.0, 1000.0, 5000.0)]
    fit = S.fit_RD(pts)
    assert abs(fit["a"] - a) < 1e-2
    assert abs(fit["b"] - b) < 1e-2
    assert abs(fit["d_star_hours"] - a / b) < 1e-6


def _red_p90():
    assert abs(S.quantile_hours(0.90, 7.20, 1.90) - 15310.0) < 1.0


def _green_p90():
    assert abs(S.quantile_hours(0.90, 7.20, 1.90) - 4.247) < 0.05


def _red_de():
    assert S.de_false_escalation_rate(n_sim=20000, seed=SEED_DE)["corrected"] > 0.05


def _green_de():
    assert S.de_false_escalation_rate(n_sim=20000, seed=SEED_DE)["corrected"] <= 0.05


def _red_tail():
    S.assert_tail_not_normal("normal")


def _green_tail():
    S.assert_tail_not_normal("pareto")


class TestH01Regret(unittest.TestCase):
    def test_expected_loss_branches(self):
        below = S.expected_loss(0.4, 1.0, 1.0, 0.5, 1.2, 1.0)
        self.assertAlmostEqual(below, 1.0 / 0.4 + 1.0 * 0.4, places=12)
        T, x_m, alpha, lam, v, c = 2.0, 0.5, 1.2, 1.0, 1.0, 1.0
        e_min = x_m * (alpha - (x_m / T) ** (alpha - 1.0)) / (alpha - 1.0)
        self.assertAlmostEqual(S.expected_loss(T, lam, v, x_m, alpha, c), c / T + lam * v * e_min, places=12)

    def test_t_star_matches_formula(self):
        expected = (REG_PARAMS["c"] / (REG_PARAMS["lam"] * REG_PARAMS["v"] * REG_PARAMS["x_m"] ** REG_PARAMS["alpha"])) ** (
            1.0 / (2.0 - REG_PARAMS["alpha"])
        )
        self.assertAlmostEqual(S.t_star_hours(**REG_PARAMS), expected, places=12)

    def test_identity_regret_is_one(self):
        self.assertAlmostEqual(S.exact_regret_ratio(1.0, **REG_PARAMS), 1.0, delta=1e-9)

    def test_regret_above_one_and_not_legacy(self):
        for k in (1.5, 2.0, 5.0, 10.0):
            self.assertGreaterEqual(S.exact_regret_ratio(k, **REG_PARAMS), 1.0)
        ratio2 = S.exact_regret_ratio(2.0, **REG_PARAMS)
        self.assertGreater(ratio2, 1.0)
        self.assertNotEqual(round(ratio2, 4), S.LEGACY_REGRET_K2)

    def test_redgreen_regret(self):
        rec = RECORDER.case("H0-1/exact-regret", _red_regret, _green_regret, "ratio(2) must be > 1")
        self.assertTrue(rec["pair_ok"], rec)


class TestH02Direction(unittest.TestCase):
    def test_high_lambda_is_risk_driven(self):
        out = S.rpo_driver(1e3, 24.0, **DIR_PARAMS)
        self.assertEqual(out["driver"], "risk")

    def test_low_lambda_tight_rpo_is_rpo_driven(self):
        out = S.rpo_driver(1e2, 24.0, **DIR_PARAMS)
        self.assertEqual(out["driver"], "rpo")

    def test_t_star_strictly_decreasing_in_lambda(self):
        lam = 1e3
        star = _t_star_dir(lam)
        prev = star
        for _ in range(5):
            lam *= 10.0
            cur = _t_star_dir(lam)
            self.assertLess(cur, prev)
            prev = cur

    def test_redgreen_direction(self):
        rec = RECORDER.case("H0-2/direction", _red_direction, _green_direction, "T*(10lambda) must drop")
        self.assertTrue(rec["pair_ok"], rec)


class TestIdentityAndRD(unittest.TestCase):
    def test_identity_99(self):
        out = S.identity_99()
        self.assertTrue(out["ok"], out)
        self.assertLessEqual(abs(out["rhs"] - 9.912) / 9.912, 1e-3)

    def test_b_share(self):
        self.assertAlmostEqual(S.b_share(2160.0), 0.255, delta=0.005)
        self.assertAlmostEqual(S.b_share(1080.0), 0.146, delta=0.005)

    def test_fit_RD_recovers_parameters(self):
        fit = S.fit_RD(_rd_points())
        self.assertLess(abs(fit["a"] - A_SYNTH), 1e-2)
        self.assertLess(abs(fit["b"] - B_SYNTH), 1e-2)
        self.assertGreaterEqual(fit["r2"], 0.99)
        self.assertLess(abs(fit["d_star_hours"] - 6313.0) / 6313.0, 0.05)

    def test_predict_R_consistent(self):
        for d in (1.0, 4.0, 128.0):
            self.assertAlmostEqual(S.predict_R(d, A_SYNTH, B_SYNTH), A_SYNTH / d + B_SYNTH, places=12)

    def test_redgreen_identity(self):
        rec = RECORDER.case("9.9/identity", _red_identity, _green_identity, "rhs == 9.912")
        self.assertTrue(rec["pair_ok"], rec)

    def test_redgreen_rd_fit(self):
        rec = RECORDER.case("R(D)/fit", _red_rd_fit, _green_rd_fit, "a recovered as 9.91")
        self.assertTrue(rec["pair_ok"], rec)


class TestFourD(unittest.TestCase):
    def test_four_units_in_hours(self):
        out = S.four_D(8.0, 1.0, q=0.90, mu_ln_s=7.20, sigma_ln_s=1.90)
        self.assertEqual(out["unit"], "hours")
        self.assertEqual(out["D_gap"], 8.0)
        self.assertEqual(out["D_exp"], 4.0)
        self.assertEqual(out["D_rpo"], 1.0)
        self.assertAlmostEqual(out["D_q"], S.quantile_hours(0.90, 7.20, 1.90), places=12)

    def test_seconds_versus_hours_factor(self):
        hours = S.quantile_hours(0.90, 7.20, 1.90)
        seconds = S.quantile_seconds(0.90, 7.20, 1.90)
        self.assertAlmostEqual(seconds / hours, 3600.0, delta=1e-6)

    def test_redgreen_dexp(self):
        rec = RECORDER.case("D/D_exp=gap/2", _red_dexp, _green_dexp, "D_exp is gap/2 not gap")
        self.assertTrue(rec["pair_ok"], rec)


class TestSigma(unittest.TestCase):
    def test_fit_lognormal(self):
        fit = S.fit_lognormal(_lognormal_sample())
        self.assertAlmostEqual(fit.mu_ln_s, 7.20, delta=0.15)
        self.assertAlmostEqual(fit.sigma_ln_s, 1.90, delta=0.10)
        self.assertEqual(fit.n, 5000)
        self.assertGreater(fit.p95_hours, fit.p90_hours)

    def test_quantile_units(self):
        p90 = S.quantile_hours(0.90, 7.20, 1.90)
        self.assertLess(abs(p90 - 4.247), 0.05)
        self.assertLess(abs(p90 - 4.27), 0.05)
        seconds = S.quantile_seconds(0.90, 7.20, 1.90)
        self.assertLess(abs(seconds - 4.27 * 3600), 180)
        self.assertGreater(S.quantile_hours(0.95, 7.20, 1.90), p90)

    def test_default_D_is_capped(self):
        chosen = S.choose_default_D()
        self.assertAlmostEqual(chosen["D_hours"], 4.0, delta=1e-9)
        self.assertAlmostEqual(chosen["D_empirical_hours"], 4.247, delta=0.05)

    def test_coverage_at_4h(self):
        self.assertAlmostEqual(S.coverage_probability(4.0, 7.20, 1.90), 0.894, delta=0.01)

    def test_redgreen_p90_unit(self):
        rec = RECORDER.case("H0/p90-unit", _red_p90, _green_p90, "p90_hours is 4.247 not 15310")
        self.assertTrue(rec["pair_ok"], rec)


class TestTail(unittest.TestCase):
    def test_fit_tail_pareto(self):
        out = S.fit_tail_pareto(_pareto_sample())
        self.assertEqual(out["model"], "pareto")
        self.assertGreater(out["alpha"], 1.0)
        self.assertLess(out["alpha"], 2.0)
        self.assertGreaterEqual(out["n_tail"], S.MIN_TAIL)

    def test_small_tail_is_undecidable(self):
        with self.assertRaises(Exception) as ctx:
            S.fit_tail_pareto([1.0, 2.0, 3.0])
        self.assertEqual(getattr(ctx.exception, "code", None), "CUI-E-901")

    def test_redgreen_tail_not_normal(self):
        rec = RECORDER.case("tail/not-normal", _red_tail, _green_tail, "normal tail must be rejected")
        self.assertTrue(rec["pair_ok"], rec)


class TestDE(unittest.TestCase):
    def test_false_escalation_rate_corrected(self):
        out = S.de_false_escalation_rate(n_sim=20000, seed=SEED_DE)
        self.assertLessEqual(out["corrected"], 0.05)
        self.assertGreater(out["uncorrected"], out["corrected"])
        self.assertGreaterEqual(out["uncorrected"], 0.10)
        self.assertLessEqual(out["uncorrected"], 0.25)
        self.assertEqual(out["n_sim"], 20000)

    def test_de_corrected_upper(self):
        out = S.de_corrected_upper(0.08, 1000, DE=5.0)
        self.assertGreaterEqual(out["upper_corrected"], out["upper_uncorrected"])
        self.assertLessEqual(out["inflated"], 0.0)

    def test_redgreen_de(self):
        rec = RECORDER.case("DE/corrected-escalation", _red_de, _green_de, "DE-corrected rate <= 0.05")
        self.assertTrue(rec["pair_ok"], rec)


class TestZZRedGreenAudit(unittest.TestCase):
    def test_all_pairs_ok(self):
        RECORDER.assert_all_pairs()
        self.assertGreaterEqual(RECORDER.summary()["cases"], 8)


class TestRDNoClamp(unittest.TestCase):
    def test_redgreen_rd_large_D(self):
        rec = RECORDER.case(
            "R(D)/no-clamp-large-D",
            _red_rd_large_D,
            _green_rd_large_D,
            "R(D) must not clamp D to the slider range",
        )
        self.assertTrue(rec["pair_ok"], rec)


def _metrics():
    reg = S.exact_regret_ratio(2.0, **REG_PARAMS)
    fit = S.fit_lognormal(_lognormal_sample())
    rd = S.fit_RD(_rd_points())
    de = S.de_false_escalation_rate(n_sim=20000, seed=SEED_DE)
    tail = S.fit_tail_pareto(_pareto_sample())
    chosen = S.choose_default_D()
    return {
        "t_star_hours": _t_star_dir(1e3),
        "exact_regret_k2": reg,
        "identity_99_rhs": S.identity_99()["rhs"],
        "rd_a": rd["a"],
        "rd_b": rd["b"],
        "rd_r2": rd["r2"],
        "d_star_hours": rd["d_star_hours"],
        "b_share_90d": S.b_share(2160.0),
        "b_share_dexp": S.b_share(1080.0),
        "p90_hours": S.quantile_hours(0.90, 7.20, 1.90),
        "p95_hours": S.quantile_hours(0.95, 7.20, 1.90),
        "D_default_hours": chosen["D_hours"],
        "coverage_at_4h": S.coverage_probability(4.0, 7.20, 1.90),
        "de_uncorrected": de["uncorrected"],
        "de_corrected": de["corrected"],
        "tail_model": tail["model"],
        "tail_alpha": tail["alpha"],
        "lognormal_fit_mu": fit.mu_ln_s,
        "lognormal_fit_sigma": fit.sigma_ln_s,
    }


if __name__ == "__main__":
    ok = run_suite_and_write(
        "sigma",
        sys.modules[__name__],
        RECORDER,
        [os.path.abspath(__file__), SIGMA_PATH, CONTRACT_PATH],
        metrics=_metrics,
        undecidable=UNDECIDABLE,
    )
    raise SystemExit(0 if ok else 1)
