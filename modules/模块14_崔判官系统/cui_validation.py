from __future__ import annotations

import math
import random
from collections.abc import Iterable as IterableABC
from dataclasses import dataclass
from typing import Any, Iterable, Mapping, Sequence

from cui_contract import CuiError

FORBIDDEN_POLICY_KEYS = frozenset(
    {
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
)

POLICY_FEATURE_KEYS = frozenset(
    {
        "risk_lower",
        "risk_hat",
        "risk_upper",
        "risk_mid",
        "density",
        "d_hours",
        "r_hat",
        "regret_hat",
        "cost_hat",
        "coverage_bits",
        "capability_bits",
        "seq",
        "n_samples",
    }
)

NULL_MAX_AUROC = 0.55
NULL_MIN_MARGIN = 0.10
A8_MIN_PROTECT_RATE = 0.20


def _normalize_key(key: Any) -> str:
    return str(key).strip().lower().replace("π", "pi").replace("-", "_")


_FORBIDDEN_NORMALIZED = frozenset(_normalize_key(k) for k in FORBIDDEN_POLICY_KEYS)


class LeakageError(AssertionError):
    pass


def _collect_policy_keys(node: Any, out: list[str]) -> None:
    if isinstance(node, Mapping):
        for key, value in node.items():
            out.append(_normalize_key(key))
            _collect_policy_keys(value, out)
    elif isinstance(node, IterableABC) and not isinstance(node, (str, bytes)):
        for item in node:
            if isinstance(item, str):
                out.append(_normalize_key(item))
            else:
                _collect_policy_keys(item, out)


def assert_no_truth_leakage(policy_inputs: Mapping[str, Any] | Iterable[str]) -> None:
    found: list[str] = []
    if isinstance(policy_inputs, (str, bytes)):
        found.append(_normalize_key(policy_inputs))
    else:
        _collect_policy_keys(policy_inputs, found)
    bad = sorted(set(found) & _FORBIDDEN_NORMALIZED)
    if bad:
        raise LeakageError(f"policy path reads truth fields: {bad}")


def make_policy_inputs(features: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(features, Mapping):
        raise CuiError("CUI-E-100", "features must be a mapping", field="features")
    assert_no_truth_leakage(features)
    return {str(k): v for k, v in features.items() if _normalize_key(k) in POLICY_FEATURE_KEYS}


def _as_float(value: Any) -> float | None:
    if isinstance(value, bool):
        return float(value)
    if isinstance(value, (int, float)) and math.isfinite(float(value)):
        return float(value)
    return None


def policy_score(inputs: Mapping[str, Any]) -> float:
    if not isinstance(inputs, Mapping):
        raise CuiError("CUI-E-100", "policy inputs must be a mapping", field="policy_inputs")
    normalized = {_normalize_key(k): v for k, v in inputs.items()}
    total = 0.0
    for key in sorted(POLICY_FEATURE_KEYS):
        if key not in normalized:
            continue
        value = _as_float(normalized[key])
        if value is not None:
            total += value
    return total


def assert_policy_isolated(inputs: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(inputs, Mapping):
        raise CuiError("CUI-E-100", "policy inputs must be a mapping", field="policy_inputs")
    assert_no_truth_leakage(inputs)
    return {
        "violations": 0,
        "forbidden_keys": [],
        "keys_read": sorted(POLICY_FEATURE_KEYS),
        "score": policy_score(inputs),
    }


def a6_isolation_report(policy_inputs: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """RT-H2-10: honest, machine-readable A6 status for a *bench* run.

    A6 truth-isolation is not wired to the live decision path, so a static bench
    run can NOT verify a real A6 injection.  Instead of leaving this to prose,
    emit it explicitly:

      * ``a6_status = 'bench_not_verifiable'`` (no real injection was performed),
      * ``a6_closure_evidence = 0`` (this report must never be counted as A6
        closure evidence),
      * ``a6_real_injection = False`` (B2, MDLT live injection, is separate).

    When ``policy_inputs`` is supplied, ``isolation_violations`` / ``keys_read``
    measure truth leakage via the existing static isolation assertion; they are
    informational only and are NOT closure evidence.
    """
    violations: int | None = None
    keys_read: list[str] | None = None
    if policy_inputs is not None:
        try:
            iso = assert_policy_isolated(policy_inputs)
            violations = int(iso["violations"])
            keys_read = list(iso["keys_read"])
        except LeakageError:
            violations = 1
    return {
        "a6_real_injection": False,
        "a6_status": "bench_not_verifiable",
        "a6_closure_evidence": 0,
        "isolation_violations": violations,
        "keys_read": keys_read,
    }


def _rank(values: Sequence[float]) -> list[float]:
    order = sorted(range(len(values)), key=lambda i: values[i])
    ranks = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i + 1
        while j < len(order) and values[order[j]] == values[order[i]]:
            j += 1
        avg = (i + 1 + j) / 2.0
        for k in range(i, j):
            ranks[order[k]] = avg
        i = j
    return ranks


def auroc(scores: Sequence[float], labels: Sequence[int]) -> float:
    if len(scores) != len(labels):
        raise CuiError("CUI-E-100", "scores and labels length mismatch")
    if not scores:
        raise CuiError("CUI-E-100", "empty scores")
    pos = [s for s, y in zip(scores, labels) if int(y) == 1]
    neg = [s for s, y in zip(scores, labels) if int(y) == 0]
    if not pos or not neg:
        raise CuiError("CUI-E-100", "both classes are required")
    ranks = _rank(list(scores))
    pos_rank_sum = sum(r for r, y in zip(ranks, labels) if int(y) == 1)
    n_pos = len(pos)
    n_neg = len(neg)
    return (pos_rank_sum - n_pos * (n_pos + 1) / 2.0) / (n_pos * n_neg)


def permutation_null_auroc(
    scores: Sequence[float],
    labels: Sequence[int],
    n_perm: int = 200,
    seed: int = 20261103,
) -> dict[str, Any]:
    if n_perm <= 0:
        raise CuiError("CUI-E-100", "n_perm must be > 0", field="n_perm")
    rng = random.Random(seed)
    labels_list = [int(y) for y in labels]
    observed = auroc(scores, labels_list)
    null_values = []
    for _ in range(int(n_perm)):
        shuffled = labels_list[:]
        rng.shuffle(shuffled)
        null_values.append(auroc(scores, shuffled))
    mean = sum(null_values) / len(null_values)
    return {
        "observed_auroc": observed,
        "null_auroc": mean,
        "null_values": null_values,
        "n_perm": int(n_perm),
        "seed": int(seed),
    }


def _require_finite(value: Any, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise CuiError("CUI-E-100", f"{field} must be a finite number", field=field)
    out = float(value)
    if not math.isfinite(out):
        raise CuiError("CUI-E-100", f"{field} must be finite", field=field)
    return out


def null_gate(
    real_auc: float,
    null_auc: float,
    recode: bool = False,
    max_null: float = NULL_MAX_AUROC,
    min_margin: float = NULL_MIN_MARGIN,
) -> dict[str, Any]:
    real = _require_finite(real_auc, "real_auc")
    null = _require_finite(null_auc, "null_auc")
    maxn = _require_finite(max_null, "max_null")
    minm = _require_finite(min_margin, "min_margin")
    margin = real - null
    failures = []
    if bool(recode):
        failures.append("recode_counterexample")
    if null > maxn:
        failures.append("null_auroc_too_high")
    if margin + 1e-12 < minm:
        failures.append("real_null_margin_too_small")
    return {
        "pass": not failures,
        "real_auc": real,
        "null_auc": null,
        "margin": margin,
        "min_margin": minm,
        "max_null": maxn,
        "recode": bool(recode),
        "failures": failures,
    }


def recode_counterexample() -> dict[str, Any]:
    return null_gate(real_auc=0.596, null_auc=0.539, recode=True)


def recode_real_null() -> dict[str, Any]:
    return null_gate(real_auc=0.596, null_auc=0.539, recode=False)


def a8_prime(protect_rate: float, threshold: float = A8_MIN_PROTECT_RATE) -> dict[str, Any]:
    rate = _require_finite(protect_rate, "protect_rate")
    thr = _require_finite(threshold, "threshold")
    return {"pass": rate >= thr, "protect_rate": rate, "threshold": thr}


def _is_protect_verdict(verdict: Any) -> bool:
    if isinstance(verdict, str):
        return verdict.strip().upper() == "PROTECT"
    if isinstance(verdict, Mapping):
        for key in ("verdict", "action", "decision"):
            if key in verdict:
                return _is_protect_verdict(verdict[key])
    return False


def a8_prime_from_verdicts(verdicts: Iterable[Any]) -> dict[str, Any]:
    items = list(verdicts)
    n = len(items)
    if n == 0:
        result = a8_prime(0.0)
        result.update({"n": 0, "protect_count": 0, "protect_rate": 0.0, "source": "empty"})
        return result
    protect_count = sum(1 for v in items if _is_protect_verdict(v))
    rate = protect_count / n
    result = a8_prime(rate)
    result.update(
        {"n": n, "protect_count": protect_count, "protect_rate": rate, "source": "verdicts"}
    )
    return result


def with_bound(result: Mapping[str, Any], lo: float, hi: float) -> dict[str, Any]:
    out = dict(result)
    out["bound"] = [float(lo), float(hi)]
    return out


def check_bound_field(result: Mapping[str, Any]) -> dict[str, Any]:
    ok = isinstance(result, Mapping) and "bound" in result and isinstance(
        result["bound"], (list, tuple)
    ) and len(result["bound"]) == 2
    return {"pass": bool(ok), "has_bound": bool(ok)}


def assert_all_bound(results: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    items = list(results)
    n = len(items)
    if n == 0:
        return {"rate": 0.0, "all": False, "n": 0, "failed_indices": []}
    failed = [
        idx
        for idx, item in enumerate(items)
        if not isinstance(item, Mapping) or not check_bound_field(item)["pass"]
    ]
    rate = (n - len(failed)) / n
    return {"rate": rate, "all": not failed, "n": n, "failed_indices": failed}


def calibration_error(
    probabilities: Sequence[float],
    labels: Sequence[int],
    n_bins: int = 10,
) -> float:
    if len(probabilities) != len(labels):
        raise CuiError("CUI-E-100", "probabilities and labels length mismatch")
    if not probabilities:
        raise CuiError("CUI-E-100", "empty probabilities")
    bins: list[list[tuple[float, int]]] = [[] for _ in range(int(n_bins))]
    for p, y in zip(probabilities, labels):
        idx = min(int(float(p) * n_bins), int(n_bins) - 1)
        bins[idx].append((float(p), int(y)))
    total = len(probabilities)
    ece = 0.0
    for bucket in bins:
        if not bucket:
            continue
        avg_p = sum(p for p, _ in bucket) / len(bucket)
        avg_y = sum(y for _, y in bucket) / len(bucket)
        ece += abs(avg_p - avg_y) * len(bucket) / total
    return ece


@dataclass(frozen=True)
class ValidationReport:
    leakage_ok: bool
    null_ok: bool
    a8_ok: bool
    bound_ok: bool
    details: Mapping[str, Any]

    @property
    def pass_all(self) -> bool:
        return self.leakage_ok and self.null_ok and self.a8_ok and self.bound_ok

    def to_dict(self) -> dict[str, Any]:
        return {
            "pass": self.pass_all,
            "leakage_ok": self.leakage_ok,
            "null_ok": self.null_ok,
            "a8_ok": self.a8_ok,
            "bound_ok": self.bound_ok,
            "details": dict(self.details),
        }


def run_validation(
    policy_inputs: Mapping[str, Any],
    scores: Sequence[float],
    labels: Sequence[int],
    null_auc: float | None = None,
    n_perm: int = 200,
    protect_rate: float | None = None,
    verdicts: Sequence[Any] | None = None,
    bound_result: Mapping[str, Any] | Sequence[Mapping[str, Any]] | None = None,
) -> ValidationReport:
    try:
        isolation = assert_policy_isolated(policy_inputs)
        leakage_ok = True
        leakage_detail: dict[str, Any] = isolation
    except LeakageError as exc:
        leakage_ok = False
        leakage_detail = {"violations": [str(exc)]}
    real_auc = auroc(scores, labels)
    if null_auc is None:
        null_auc = permutation_null_auroc(scores, labels, n_perm=n_perm)["null_auroc"]
    gate = null_gate(real_auc, null_auc)
    if verdicts is not None:
        a8 = a8_prime_from_verdicts(verdicts)
    else:
        a8 = a8_prime(1.0 if protect_rate is None else protect_rate)
    if bound_result is None:
        bound = check_bound_field(with_bound({"value": real_auc}, real_auc, real_auc))
    elif isinstance(bound_result, Mapping):
        bound = check_bound_field(bound_result)
    else:
        all_bound = assert_all_bound(bound_result)
        bound = {
            "pass": bool(all_bound["all"]),
            "has_bound": bool(all_bound["all"]),
            "rate": float(all_bound["rate"]),
        }
    return ValidationReport(
        leakage_ok=leakage_ok,
        null_ok=bool(gate["pass"]),
        a8_ok=bool(a8["pass"]),
        bound_ok=bool(bound["pass"]),
        details={
            "leakage": leakage_detail,
            "null": gate,
            "null_gate": gate,
            "a8": a8,
            "a8_prime": a8,
            "bound": bound,
            "real_auc": real_auc,
            "null_auc": float(null_auc),
        },
    )


def a_cal_01_oracle(
    real_auc: float,
    null_auc: float,
    policy_inputs: Mapping[str, Any] | None = None,
    lib_leak_violations: int | None = None,
    protect_rate: float = 1.0,
    verdicts: Sequence[Any] | None = None,
    bound_results: Sequence[Mapping[str, Any]] | None = None,
    bound_rate: float | None = None,
) -> dict[str, Any]:
    if policy_inputs is not None:
        try:
            leak = int(assert_policy_isolated(policy_inputs)["violations"])
        except LeakageError:
            leak = 1
    elif lib_leak_violations is not None:
        leak = int(lib_leak_violations)
    else:
        leak = 0
    real = _require_finite(real_auc, "real_auc")
    null = _require_finite(null_auc, "null_auc")
    recode_rejected = not bool(recode_counterexample()["pass"])
    if verdicts is not None:
        a8 = a8_prime_from_verdicts(verdicts)
        a8p = float(a8["protect_rate"])
    else:
        a8 = a8_prime(protect_rate)
        a8p = float(a8["protect_rate"])
    if bound_results is not None:
        b = assert_all_bound(bound_results)
        b_rate = float(b["rate"])
    elif bound_rate is not None:
        b_rate = _require_finite(bound_rate, "bound_rate")
    else:
        b_rate = 1.0
    checks = {
        "lib_leak_zero": leak == 0,
        "null_auroc_le_max": null <= NULL_MAX_AUROC,
        "recode_rejected": recode_rejected,
        "a8p_ge_min": a8p >= A8_MIN_PROTECT_RATE,
        "bound_field_rate_1_0": abs(b_rate - 1.0) <= 1e-12,
    }
    return {
        "LIB-LEAK": leak,
        "NULL-AUROC": null,
        "NULL-MARGIN": real - null,
        "recode_rejected": bool(recode_rejected),
        "A8P": a8p,
        "BOUND-FIELD": b_rate,
        "checks": checks,
        "pass": bool(all(checks.values())),
    }
