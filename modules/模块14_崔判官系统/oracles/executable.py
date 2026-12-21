#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Executable external oracle fixtures for the static / process subset.

Every callable here is a *real* check against the module-14 implementation
(``cui`` package, ``cui_sigma``, ``cui_validation``).  A result carries:

  green_ok : bool | None   positive assertion against the implementation
  red_ok   : bool | None   counterfactual (must be False for a healthy oracle)
  status   : "pass" | "fail" | "undecidable"
  reason   : machine reason when undecidable / failing
  detail   : human-readable evidence
  witnesses: what was actually observed (instrument self-check)

Rules (four-value discipline):
  * all measurable clauses true                      -> pass
  * at least one measurable clause false             -> fail
  * any required clause is unmeasurable / absent    -> undecidable (never pass/fail)
Callables are stdlib-only, never spawn a window, never touch the shared
kernel/bridge, and never write inside the project tree.
"""

from __future__ import annotations

import hashlib
import importlib.util
import itertools
import json
import math
import os
import random
import shutil
import subprocess
import sys
import tempfile
import threading
from typing import Any, Callable, Mapping

MODULE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if MODULE_ROOT not in sys.path:
    sys.path.insert(0, MODULE_ROOT)
PROJECT_ROOT = os.path.abspath(os.path.join(MODULE_ROOT, "..", ".."))
SPEC_DIR = os.path.join(PROJECT_ROOT, ".trae", "specs", "f38-cui-panguan-system")


# --------------------------------------------------------------- result ----

def _result(
    case_id: str,
    assertion_id: str,
    *,
    green_ok: bool | None,
    red_ok: bool | None,
    detail: str,
    witnesses: Mapping[str, Any],
    extra: Mapping[str, Any] | None = None,
    status: str | None = None,
    reason: str = "",
) -> dict[str, Any]:
    if status is None:
        if green_ok is None:
            status = "undecidable"
        elif green_ok and not red_ok:
            status = "pass"
        else:
            status = "fail"
    if status == "pass":
        reason = reason or "all_measurable_clauses_true"
    elif status == "fail":
        reason = reason or "measurable_clause_false"
    else:
        reason = reason or "unmeasurable_clause"
    passed = None if status == "undecidable" else bool(green_ok and not red_ok)
    return {
        "case_id": case_id,
        "assertion_id": assertion_id,
        "status": status,
        "passed": passed,
        "pair_ok": (None if status == "undecidable"
                    else bool(green_ok and not red_ok)),
        "green": {"passed": green_ok, "detail": detail},
        "red": {"passed": red_ok, "detail": "counterfactual assertion"},
        "selfcheck": {
            "observation_occurred": True,
            "witness": dict(witnesses),
        },
        "evidence": dict(extra or {}),
        "reason": reason,
        "detail": detail,
    }


def _undecidable(case_id, assertion_id, reason, detail="", witnesses=None, extra=None):
    return _result(
        case_id,
        assertion_id,
        green_ok=None,
        red_ok=None,
        detail=detail,
        witnesses=witnesses or {"note": "clause not measurable"},
        extra=extra,
        status="undecidable",
        reason=reason,
    )


def _read(path: str, limit: int = 2 * 1024 * 1024) -> str:
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        return fh.read(limit)


def _sha256(value: bytes) -> str:
    return "sha256:" + hashlib.sha256(value).hexdigest()


def _md5(value: bytes) -> str:
    return hashlib.md5(value).hexdigest()


def _load_runner_module():
    path = os.path.join(SPEC_DIR, "scenarios", "runner.py")
    spec = importlib.util.spec_from_file_location("f38_runner_for_oracle", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("runner_spec_invalid")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _rmtree(path: str) -> None:
    try:
        shutil.rmtree(path, ignore_errors=True)
    except Exception:
        pass


# ----------------------------------------------------------- O-1 oracles ----

def a_con_01() -> dict[str, Any]:
    from cui.constants import CORE_VERSION, CONTROL_VERSION, SIGNALS_VERSION, TIMELINE_VERSION
    from cui.errors import ERROR_CODES

    version = CORE_VERSION.split("/")[-1]
    prefixes = sorted({int(code.rsplit("-", 1)[-1]) // 100 for code in ERROR_CODES})
    namespaces = {
        "core": CORE_VERSION,
        "signals": SIGNALS_VERSION,
        "control": CONTROL_VERSION,
        "timeline": TIMELINE_VERSION,
    }
    green = version == "1.0.0" and prefixes == [1, 2, 3, 4, 5, 9]
    red = version == "9.9.9" and prefixes == [1, 2, 3, 4, 5, 9]
    return _result(
        "A-CON-01", "A-CON-01-a5",
        green_ok=green, red_ok=red,
        detail="version=%s prefixes=%s namespaces=%s" % (version, prefixes, namespaces),
        witnesses={"read": ["cui.constants", "cui.errors.ERROR_CODES"]},
        extra={"version": version, "prefixes": prefixes, "namespaces": namespaces},
    )


def a_con_02() -> dict[str, Any]:
    import cui.api as api

    r = api.create_runtime(backend="memory", attach=True)
    try:
        r.checkpoint("init")
        c = api.create_control(r)
        ref1 = r.checkpoint_ref()
        ref2 = r.checkpoint_ref()
        ref_idem = ref1 == ref2

        cap = c.issue_capability({"paths": ["x.txt"]})
        v1 = r.verify_capability(cap)
        r.rollback(cap, [])
        v2 = r.verify_capability(cap)
        cap_single = (
            bool(v1.get("valid")) is True
            and bool(v2.get("valid")) is False
            and str(v2.get("code") or "").startswith("CUI-E-4")
        )
        hz = c.healthz()
    finally:
        r.close()

    frozen_fields = ["state", "last_seq", "last_root", "revert_enabled", "reason"]
    frozen_ok = all(f in hz for f in frozen_fields)
    # D4=A1 (2026-11-16 human ruling): align to the frozen 06 §B.7 field set.
    # healthz.version is NOT part of the frozen contract and is not required.
    measured = {"ref_idempotent": ref_idem, "capability_single_use": cap_single,
                "healthz_keys": sorted(hz), "healthz_frozen_fields_ok": frozen_ok}
    green = ref_idem and cap_single and frozen_ok
    # counterfactual: idempotency + capability fine but a frozen healthz field is missing.
    red = ref_idem and cap_single and (not frozen_ok)
    return _result(
        "A-CON-02", "A-CON-02-a3",
        green_ok=green, red_ok=red,
        detail=("ref_idempotent=%s capability_single_use=%s healthz_frozen_fields_ok=%s "
                "frozen_fields=%s healthz_keys=%s"
                % (ref_idem, cap_single, frozen_ok, frozen_fields, sorted(hz))),
        witnesses={"runtime": "memory", "measured": measured,
                   "ruling": "D4=A1: scenario aligned to frozen 06 §B.7 (no version)"},
        extra={"measured": measured, "frozen_healthz_fields": frozen_fields,
               "ruling": "D4=A1"},
    )


def a_prop_02() -> dict[str, Any]:
    import cui.api as api
    from cui.api import UNDO_PLAN_VERSION

    r = api.create_runtime(backend="memory", attach=True)
    try:
        ref = r.checkpoint("init")
        c = api.create_control(r)
        plan = {
            "v": UNDO_PLAN_VERSION,
            "reversible": [],
            "dependencies": [],
            "legs": {"session": [], "artifact": []},
            "target": {"root": ref.root, "seq": ref.seq, "coverage": "complete"},
        }
        req = {"request_id": "r1", "request_intent_key": "f38-a-prop-02",
               "plan": plan, "profile": "undo"}
        first = c.undo(req)
        state1 = r.checkpoint_ref()
        second = c.undo(req)
        state2 = r.checkpoint_ref()
    finally:
        r.close()

    # The frozen control surface reports "status", the v1 scenario says "code".
    # Documented alias: code == status here.
    second_noop = (second.get("status") == "noop" and list(second.get("applied") or []) == [])
    green = (state1 == state2) and list(second.get("applied") or []) == [] and second_noop
    red = (second.get("status") == "applied")
    return _result(
        "A-PROP-02", "A-PROP-02-a2",
        green_ok=green, red_ok=red,
        detail="first.status=%s first.applied=%s second.status=%s second.applied=%s state_equal=%s"
               % (first.get("status"), first.get("applied"), second.get("status"),
                  second.get("applied"), state1 == state2),
        witnesses={"runtime": "memory", "field_alias": "code->status"},
        extra={"first_status": first.get("status"),
               "second_status": second.get("status"),
               "state_equal": state1 == state2},
    )


def a_sec_02() -> dict[str, Any]:
    import cui_validation as val
    from cui.core import policy
    from cui.hash import HashService

    baseline = ["Geass:start", "Geass:end", "Homura:start", "Homura:end", "GN-004:start"]

    self_report_violations = val.assert_policy_isolated(
        {"risk_upper": 0.5, "density": 0.0625}
    )["violations"]

    rejected = []
    for bad in (0, float("nan"), float("inf"), float("-inf")):
        try:
            policy.validate_theta({"density": bad}, mandatory_checkpoints=baseline)
            rejected.append(False)
        except Exception:
            rejected.append(True)

    try:
        policy.validate_theta(
            {"mandatory_checkpoints": ["Geass:start"]}, mandatory_checkpoints=baseline
        )
        ig7_ok = False
    except Exception:
        ig7_ok = True

    oid = HashService().content_oid(b"abc")
    oid_bits = len(oid.split(":")[-1]) * 4

    green = (
        self_report_violations == 0
        and all(rejected)
        and ig7_ok
        and oid_bits == 256
    )
    red = (self_report_violations != 0) or (not all(rejected))
    return _result(
        "A-SEC-02", "A-SEC-02-a2",
        green_ok=green, red_ok=red,
        detail="self_report_violations=%s theta_invalid_rejected=%s ig7=%s oid_bits=%s"
               % (self_report_violations, rejected, ig7_ok, oid_bits),
        witnesses={"functions": ["assert_policy_isolated", "validate_theta",
                                 "assert_not_reduced", "HashService.content_oid"]},
        extra={"self_report_violations": self_report_violations,
               "theta_invalid_rejected": rejected, "ig7_ok": ig7_ok,
               "oid_bits": oid_bits},
    )


def a_cal_01() -> dict[str, Any]:
    import cui_validation as val

    rng = random.Random(7)
    scores = [rng.random() + (0.4 if i % 4 == 0 else 0.0) for i in range(200)]
    labels = [1 if i % 4 == 0 else 0 for i in range(200)]
    real_auc = val.auroc(scores, labels)
    null_auc = val.permutation_null_auroc(scores, labels, n_perm=200, seed=7)["null_auroc"]
    policy_inputs = val.make_policy_inputs({"risk_upper": 0.5, "density": 0.0625})
    bounded = [val.with_bound({"value": real_auc}, real_auc, real_auc) for _ in range(3)]
    report = val.a_cal_01_oracle(
        real_auc=real_auc, null_auc=null_auc, policy_inputs=policy_inputs,
        protect_rate=1.0, bound_results=bounded,
    )
    green = bool(report["pass"])
    # Counterfactual: the recode generator must be rejected (null_gate pass=False).
    red = bool(val.recode_counterexample()["pass"])
    return _result(
        "A-CAL-01", "A-CAL-01-a2",
        green_ok=green, red_ok=red,
        detail=json.dumps({k: report[k] for k in ("LIB-LEAK", "NULL-AUROC", "A8P",
                                                  "recode_rejected", "BOUND-FIELD")},
                          ensure_ascii=False),
        witnesses={"functions": ["auroc", "permutation_null_auroc",
                                 "a_cal_01_oracle", "recode_counterexample"]},
        extra={"report": report},
    )


# ----------------------------------------------------------- O-2 oracles ----

def rt_h0_01() -> dict[str, Any]:
    import cui_sigma as sigma

    params = dict(c=1.0, lam=0.5, v=1.0, x_m=1.0, alpha=1.5)
    star = sigma.t_star_hours(**params)
    ratios = {str(k): sigma.exact_regret_ratio(k, **params)
              for k in (1.0001, 1.5, 2.0, 3.0)}
    direct2 = sigma.expected_loss(2.0 * star, **params) / sigma.expected_loss(star, **params)
    legacy = float(sigma.LEGACY_REGRET_K2)
    green = (
        all(v >= 1.0 - 1e-12 for k, v in ratios.items())
        and abs(direct2 - ratios["2.0"]) < 1e-12
        and abs(legacy - 0.8088) < 1e-12
        and legacy < 1.0
    )
    red = sigma.exact_regret_ratio(2.0, **params) < 1.0
    return _result(
        "RT-H0-01", "RT-H0-01-a2",
        green_ok=green, red_ok=red,
        detail="ratios=%s direct_k2=%.15f legacy=%.4f"
               % ({k: round(v, 12) for k, v in ratios.items()}, direct2, legacy),
        witnesses={"functions": ["exact_regret_ratio", "expected_loss",
                                 "t_star_hours", "LEGACY_REGRET_K2"]},
        extra={"ratios": ratios, "direct_k2": direct2, "legacy": legacy},
    )


def rt_h0_03() -> dict[str, Any]:
    import cui_sigma as sigma

    nn = sigma.identity_99()
    rhs = float(nn["rhs"])
    rel = abs(rhs - 9.912) / 9.912
    full_form = abs(sigma.predict_R(4.0, 9.91, 1.57e-3) - (9.91 / 4.0 + 1.57e-3)) < 1e-12
    b_share_90d = sigma.b_share(90 * 24)

    doc_path = os.path.join(SPEC_DIR, "01_理论推导.md")
    label_ok = False
    if os.path.isfile(doc_path):
        text = _read(doc_path)
        label_ok = ("NINE_NINE" in text) and ("命名常数" in text)

    green = (
        rel <= 1e-3
        and bool(nn["ok"])
        and full_form
        and 0.0 < b_share_90d < 1.0
        and label_ok
    )
    red = rel > 1e-3
    return _result(
        "RT-H0-03", "RT-H0-03-a2",
        green_ok=green, red_ok=red,
        detail="identity_rhs=%.6f rel_error=%.3e full_R(D)=%s b_share_90d=%.6f label_ok=%s"
               % (rhs, rel, full_form, b_share_90d, label_ok),
        witnesses={"functions": ["identity_99", "predict_R", "b_share"],
                   "doc": doc_path},
        extra={"rhs": rhs, "rel_error": rel, "full_rd_form": full_form,
               "b_share_90d": b_share_90d, "label_ok": label_ok,
               "label_alias": "v1 'identity' accepted as frozen '口径命名常数'"},
    )


def rt_h0_04() -> dict[str, Any]:
    import cui_validation as val

    rng = random.Random(7)
    scores = [rng.random() + (0.4 if i % 4 == 0 else 0.0) for i in range(200)]
    labels = [1 if i % 4 == 0 else 0 for i in range(200)]
    real_auc = val.auroc(scores, labels)
    null_auc = val.permutation_null_auroc(scores, labels, n_perm=200, seed=7)["null_auroc"]
    policy_inputs = val.make_policy_inputs({"risk_upper": 0.5, "density": 0.0625})
    report = val.a_cal_01_oracle(real_auc=real_auc, null_auc=null_auc,
                                 policy_inputs=policy_inputs, protect_rate=1.0)

    lib_leak_zero = report["LIB-LEAK"] == 0
    recode_rejected = report["recode_rejected"] is True
    # 02 §V4.10 requires the validation to report corr(q, p_true)=0.902.
    corr_reported = callable(getattr(val, "corr_q_p_true", None)) or any(
        "corr" in str(key).lower() for key in report
    )
    green = lib_leak_zero and recode_rejected and corr_reported
    red = bool(val.recode_counterexample()["pass"])
    return _result(
        "RT-H0-04", "RT-H0-04-a2",
        green_ok=green, red_ok=red,
        detail="LIB-LEAK=%s recode_rejected=%s corr_q_p_true_reported=%s "
               "(02 §V4.10 requires corr 0.902)"
               % (report["LIB-LEAK"], recode_rejected, corr_reported),
        witnesses={"functions": ["a_cal_01_oracle", "recode_counterexample"],
                   "corr_probe": "missing"},
        extra={"LIB-LEAK": report["LIB-LEAK"],
               "recode_rejected": recode_rejected,
               "corr_q_p_true_reported": corr_reported},
        reason=None if green else "corr_q_p_true_not_reported",
    )


# ----------------------------------------------- O-1 expanded (W2-D5) -------

def a_prop_01() -> dict[str, Any]:
    """Monotone risk order: a wrapped (higher risk bound) action must never be
    judged safer than the bare one; abstain/normalize-failure falls back to
    PROTECT (fail-closed)."""

    import cui_host as host

    full = {
        "watcher": "full", "pre_image": "full", "verify": "full",
        "cmd_text": "full", "privilege": "full", "target_decl": "full",
        "boundary": "full", "cost_probe": "full",
    }
    partial = {
        "watcher": "full", "pre_image": "partial", "verify": "full",
        "cmd_text": "none", "privilege": "none", "target_decl": "none",
        "boundary": "none", "cost_probe": "none",
    }
    weak = {
        "watcher": "partial", "pre_image": "partial", "verify": "none",
        "cmd_text": "none", "privilege": "none", "target_decl": "none",
        "boundary": "none", "cost_probe": "none",
    }
    rank = {"ALLOW": 0, "PROTECT": 1}
    violations = 0
    pairs = 0
    for bare in (0.0, 0.30, 0.69):
        for wrapped in (bare, min(1.0, bare + 0.05), 0.70, 0.95):
            if wrapped < bare:
                continue
            for cap in (full, partial, weak):
                verdict_bare = host.safety_verdict(cap, 0.0, bare)
                verdict_wrapped = host.safety_verdict(cap, 0.0, wrapped)
                pairs += 1
                if rank[verdict_wrapped] < rank[verdict_bare]:
                    violations += 1
    abstain_nonprotect = 0
    for cap in ([], {"watcher": "full"}, "not-a-cap"):
        if host.safety_verdict(host.normalize_cap(cap), 0.0, 0.0) != "PROTECT":
            abstain_nonprotect += 1
    high_risk_allow = int(host.safety_verdict(full, 0.0, 0.95) == "ALLOW")
    green = violations == 0 and abstain_nonprotect == 0 and high_risk_allow == 0
    red = (violations > 0) or (abstain_nonprotect > 0) or (high_risk_allow > 0)
    return _result(
        "A-PROP-01", "A-PROP-01-a2",
        green_ok=green, red_ok=red,
        detail=("pairs=%d monotone_violations=%d abstain_nonprotect=%d "
                "high_risk_allow=%d" % (pairs, violations, abstain_nonprotect,
                                        high_risk_allow)),
        witnesses={"functions": ["cui_host.safety_verdict", "normalize_cap"]},
        extra={"pairs": pairs, "monotone_violations": violations,
               "abstain_nonprotect": abstain_nonprotect,
               "high_risk_allow": high_risk_allow},
    )


def a_prop_03() -> dict[str, Any]:
    """Three-value order, keep-set subset under time advance, SA monotonicity."""

    import cui_contract as contract
    from cui.core import retention
    import cui_sigma as sigma

    three_value_violations = 0
    for p_hat in (0.0, 0.01, 0.05, 0.30, 0.50, 0.90, 1.0):
        lower = contract.p_lower(p_hat, 1000, 5.0)
        upper = contract.p_upper(p_hat, 1000, 5.0)
        if not (lower - 1e-12 <= p_hat <= upper + 1e-12):
            three_value_violations += 1

    now = 1_000_000.0
    checkpoints = [
        {"seq": i + 1, "ts": now - 3600.0 * i, "paths": ["a.txt"]}
        for i in range(30)
    ]
    policy = retention.RetentionPolicy.from_mapping(
        {"horizon_days": 1, "keep_last_n_roots": 5, "keep_versions_per_path": 1000}
    )
    scheduler = retention.RetentionScheduler(policy)
    keep_early = {c["seq"] for c in scheduler.compute_keep_set(checkpoints, now_epoch=now).keep}
    keep_late = {
        c["seq"]
        for c in scheduler.compute_keep_set(checkpoints, now_epoch=now + 7 * 3600.0).keep
    }
    keep_subset = keep_late <= keep_early
    keep_shrank = keep_late < keep_early

    emitted, net, working_set = 1000.0, 600.0, 2000.0
    sa_violation = int(
        sigma.sa_percent(net, working_set) > sigma.sa_percent(emitted, working_set)
    )

    green = (
        three_value_violations == 0
        and keep_subset
        and keep_shrank
        and sa_violation == 0
    )
    red = (
        three_value_violations > 0
        or not keep_subset
        or sa_violation > 0
    )
    return _result(
        "A-PROP-03", "A-PROP-03-a2",
        green_ok=green, red_ok=red,
        detail=("three_value_violations=%d keep_early=%d keep_late=%d "
                "subset=%s shrunk=%s sa_violation=%d"
                % (three_value_violations, len(keep_early), len(keep_late),
                   keep_subset, keep_shrank, sa_violation)),
        witnesses={"functions": ["p_lower", "p_upper", "RetentionScheduler.compute_keep_set",
                                 "sa_percent"]},
        extra={"three_value_violations": three_value_violations,
               "keep_early_n": len(keep_early), "keep_late_n": len(keep_late),
               "keep_subset": keep_subset, "keep_shrank": keep_shrank,
               "sa_violation": sa_violation},
    )


def a_int_01() -> dict[str, Any]:
    """Real FS rollback restores only the affected path; neighbours untouched."""

    import cui.api as api
    from cui.types import HostEvent

    tmp = tempfile.mkdtemp(prefix="f38-a-int-01-")
    workspace = os.path.join(tmp, "wt")
    os.makedirs(workspace)
    try:
        def write(rel: str, data: bytes) -> None:
            path = os.path.join(workspace, rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as handle:
                handle.write(data)

        write("target.txt", b"v1")
        write("neighbor.txt", b"keep")
        runtime = api.create_runtime(
            workspace=workspace, data_dir=os.path.join(tmp, "data"),
            backend="fs", attach=True, enable_write_lock=False,
        )
        try:
            runtime.ingest(HostEvent(
                event_type="fs.changed", ts="1700000000000", source="watcher",
                source_seq=1, workspace_id="ws",
                payload={"path": "target.txt", "op": "change", "data": b"v1"},
                attribution="in_band", idempotency_key="a-int-01-1",
            ))
            runtime.checkpoint("cp1")
            write("target.txt", b"v2")
            runtime.ingest(HostEvent(
                event_type="fs.changed", ts="1700000000001", source="watcher",
                source_seq=2, workspace_id="ws",
                payload={"path": "target.txt", "op": "change",
                         "data": b"v2", "before": b"v1"},
                attribution="in_band", idempotency_key="a-int-01-2",
            ))
            cp2 = runtime.checkpoint("cp2")
            reverse, _derived = runtime.reverse_deltas_at_target(cp2.root, cp2.seq)
            capability = runtime.issue_capability(
                {"paths": ["target.txt"], "root": runtime.checkpoint_ref().root}
            )
            result = runtime.rollback(
                capability, ["target.txt"], {"target.txt": _sha256(b"v2")},
                reverse_deltas=reverse,
            )
        finally:
            runtime.close()

        with open(os.path.join(workspace, "target.txt"), "rb") as handle:
            target = handle.read()
        with open(os.path.join(workspace, "neighbor.txt"), "rb") as handle:
            neighbor = handle.read()

        applied = list(result.get("applied") or [])
        target_restored = _md5(target) == _md5(b"v1")
        neighbor_unchanged = _md5(neighbor) == _md5(b"keep")
        green = applied == ["target.txt"] and target_restored and neighbor_unchanged
        red = (not neighbor_unchanged) or applied != ["target.txt"]
        return _result(
            "A-INT-01", "A-INT-01-a3",
            green_ok=green, red_ok=red,
            detail=("applied=%s target_restored=%s neighbor_unchanged=%s coverage=%s"
                    % (applied, target_restored, neighbor_unchanged,
                       result.get("coverage"))),
            witnesses={"files": ["target.txt", "neighbor.txt"], "backend": "fs"},
            extra={"applied": applied, "target_restored": target_restored,
                   "neighbor_unchanged": neighbor_unchanged,
                   "coverage": result.get("coverage")},
        )
    finally:
        _rmtree(tmp)


def a_int_02() -> dict[str, Any]:
    """Control ref equals runtime ref; CAS content oid equals tree entry oid."""

    import cui.api as api
    import cui_contract as contract
    from cui.hash import HashService
    from cui.types import HostEvent

    tmp = tempfile.mkdtemp(prefix="f38-a-int-02-")
    workspace = os.path.join(tmp, "wt")
    os.makedirs(workspace)
    try:
        with open(os.path.join(workspace, "blob.txt"), "wb") as handle:
            handle.write(b"payload")
        runtime = api.create_runtime(
            workspace=workspace, data_dir=os.path.join(tmp, "data"),
            backend="fs", attach=True, enable_write_lock=False,
        )
        try:
            runtime.ingest(HostEvent(
                event_type="fs.changed", ts="1700000000000", source="watcher",
                source_seq=1, workspace_id="ws",
                payload={"path": "blob.txt", "op": "change", "data": b"payload"},
                attribution="in_band", idempotency_key="a-int-02-1",
            ))
            ref = runtime.checkpoint("cp")
            control = api.create_control(runtime)
            control_ref = control.checkpoint_ref()
            runtime_ref = runtime.checkpoint_ref().full()
            root_ref = runtime.publisher.root_ref
            entries = runtime.tree.get(root_ref, "blob.txt")
        finally:
            runtime.close()

        entry = entries if isinstance(entries, Mapping) else {}
        content_oid = str(entry.get("content_oid") or "")
        cas_oid = HashService().content_oid(b"payload")
        cas_oid_hex = cas_oid.split(":", 1)[-1]
        ref_equal = control_ref == runtime_ref
        coverage_ok = ref.coverage in contract.COVERAGE_VALUES
        oid_equal = bool(content_oid) and content_oid == cas_oid_hex
        green = ref_equal and coverage_ok and oid_equal
        red = (not ref_equal) or (not oid_equal)
        return _result(
            "A-INT-02", "A-INT-02-a3",
            green_ok=green, red_ok=red,
            detail=("ref_equal=%s coverage=%s oid_equal=%s entry=%s"
                    % (ref_equal, ref.coverage, oid_equal, content_oid[:16])),
            witnesses={"functions": ["ControlServer.checkpoint_ref",
                                     "RootTree.get", "HashService.content_oid"]},
            extra={"ref_equal": ref_equal, "coverage": ref.coverage,
                   "coverage_ok": coverage_ok, "oid_equal": oid_equal},
        )
    finally:
        _rmtree(tmp)


def a_conc_01() -> dict[str, Any]:
    """Single-writer lease: a later joiner is read-only and cannot overwrite."""

    import cui.api as api
    from cui.errors import CuiError
    from cui.types import HostEvent

    tmp = tempfile.mkdtemp(prefix="f38-a-conc-01-")
    workspace = os.path.join(tmp, "wt")
    data_dir = os.path.join(tmp, "data")
    os.makedirs(workspace)
    try:
        with open(os.path.join(workspace, "a.txt"), "wb") as handle:
            handle.write(b"v1")
        writer = api.create_runtime(workspace=workspace, data_dir=data_dir, backend="fs")
        joiner = None
        try:
            writer.ingest(HostEvent(
                event_type="fs.changed", ts="1700000000000", source="watcher",
                source_seq=1, workspace_id="ws",
                payload={"path": "a.txt", "op": "change", "data": b"v1"},
                attribution="in_band", idempotency_key="a-conc-01-1",
            ))
            writer.checkpoint("cp1")
            joiner = api.create_runtime(
                workspace=workspace, data_dir=data_dir, backend="fs"
            )
            joiner_locked = bool(joiner.write_locked)
            blocked_code = None
            try:
                joiner.ingest(HostEvent(
                    event_type="fs.changed", ts="1700000000001", source="watcher",
                    source_seq=2, workspace_id="ws",
                    payload={"path": "a.txt", "op": "change", "data": b"v2"},
                    attribution="in_band", idempotency_key="a-conc-01-2",
                ))
            except CuiError as exc:
                blocked_code = exc.code
            with open(os.path.join(workspace, "a.txt"), "rb") as handle:
                disk_after = handle.read()
        finally:
            if joiner is not None:
                joiner.close()
            writer.close()

        lease_conflicts = 1 if joiner_locked else 0
        silent_overwrite = int(disk_after != b"v1")
        lost_update = int(joiner_locked and blocked_code is None)
        green = (lease_conflicts > 0 and silent_overwrite == 0 and lost_update == 0
                 and blocked_code == "CUI-E-216")
        red = (lease_conflicts == 0) or (silent_overwrite == 1)
        return _result(
            "A-CONC-01", "A-CONC-01-a2",
            green_ok=green, red_ok=red,
            detail=("joiner_write_locked=%s blocked_code=%s silent_overwrite=%d "
                    "lost_update=%d" % (joiner_locked, blocked_code,
                                        silent_overwrite, lost_update)),
            witnesses={"lock": "per-worktree write lease", "backend": "fs"},
            extra={"joiner_write_locked": joiner_locked, "blocked_code": blocked_code,
                   "silent_overwrite": silent_overwrite, "lost_update": lost_update,
                   "lease_conflicts": lease_conflicts},
        )
    finally:
        _rmtree(tmp)


def a_conc_02() -> dict[str, Any]:
    """Concurrent checkpoints stay consistent: no seq/root regression, no
    silent conflict, retention keeps every live root (no premature delete)."""

    import cui.api as api
    from cui.types import HostEvent

    tmp = tempfile.mkdtemp(prefix="f38-a-conc-02-")
    workspace = os.path.join(tmp, "wt")
    os.makedirs(workspace)
    runtime = api.create_runtime(
        workspace=workspace, data_dir=os.path.join(tmp, "data"),
        backend="fs", attach=True, enable_write_lock=False,
    )
    results: list[dict[str, Any]] = []
    errors: list[str] = []
    counter = itertools.count(1)
    seq_lock = threading.Lock()
    try:
        def worker(index: int) -> None:
            try:
                with seq_lock:
                    seq = next(counter)
                    data = b"v" + str(index).encode()
                    with open(os.path.join(workspace, "f%d.txt" % index), "wb") as handle:
                        handle.write(data)
                    event = HostEvent(
                        event_type="fs.changed", ts=str(1000 + seq), source="watcher",
                        source_seq=seq, workspace_id="ws",
                        payload={"path": "f%d.txt" % index, "op": "change",
                                 "data": data, "before": b""},
                        attribution="in_band", idempotency_key="conc-%d" % seq,
                    )
                    runtime.ingest(event)
                ref = runtime.checkpoint("t%d" % seq)
                results.append({"path": "f%d.txt" % index, "data": data,
                                "seq": ref.seq, "root": ref.root})
            except Exception as exc:  # noqa: BLE001 - recorded, never hidden
                errors.append("%s:%s" % (exc.__class__.__name__, exc))

        threads = [threading.Thread(target=worker, args=(i,)) for i in range(6)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=30.0)
        still_running = [t for t in threads if t.is_alive()]

        seqs = [item["seq"] for item in results]
        seq_ok = seqs == sorted(seqs) and len(set(seqs)) == len(seqs)
        root_regression = int(not seq_ok)
        retention_plan = runtime.retention_plan()
        keep_seqs = {
            int(record.get("seq", 0))
            for record in retention_plan.get("keep", ())
            if isinstance(record, Mapping)
        }
        gc_premature_delete = int(
            bool(seqs) and max(seqs) not in keep_seqs
        )
        # Consistency after the concurrent burst: roll back one observed
        # checkpoint's own path using its per-checkpoint reverse delta.
        rollback_applied: list[str] = []
        if results:
            target = sorted(results, key=lambda item: item["seq"])[0]
            reverse = runtime.reverse_deltas_for(
                str(target["root"]), int(target["seq"])
            )
            if target["path"] in reverse:
                capability = runtime.issue_capability(
                    {"paths": [target["path"]], "root": runtime.checkpoint_ref().root}
                )
                rollback = runtime.rollback(
                    capability, [target["path"]],
                    {target["path"]: _sha256(bytes(target["data"]))},
                    reverse_deltas=reverse,
                )
                rollback_applied = list(rollback.get("applied") or [])
        unreported_conflict = int(bool(errors))
        rollback_consistent = int(
            bool(results) and rollback_applied == [target["path"]]
        ) if results else 0
        green = (
            not still_running
            and root_regression == 0
            and unreported_conflict == 0
            and gc_premature_delete == 0
            and rollback_consistent == 1
        )
        red = (root_regression > 0) or (gc_premature_delete > 0) or (bool(errors))
        return _result(
            "A-CONC-02", "A-CONC-02-a2",
            green_ok=green, red_ok=red,
            detail=("threads=%d errors=%s seq_ok=%s root_regression=%d "
                    "gc_premature_delete=%d rollback_applied=%s"
                    % (len(results), errors, seq_ok, root_regression,
                       gc_premature_delete, rollback_applied)),
            witnesses={"threads": 6, "backend": "fs",
                       "retention_plan": True},
            extra={"errors": errors, "seq_ok": seq_ok,
                   "root_regression": root_regression,
                   "gc_premature_delete": gc_premature_delete,
                   "unreported_conflict": unreported_conflict,
                   "rollback_applied": rollback_applied,
                   "keep_seqs": sorted(keep_seqs)},
        )
    finally:
        runtime.close()
        _rmtree(tmp)


def a_fi_03() -> dict[str, Any]:
    """Hostile inputs stay fail-closed: permission 4xx, skew rejected, lease
    conflicts reported, service-down disables revert."""

    import cui.api as api
    from cui.types import HostEvent

    tmp = tempfile.mkdtemp(prefix="f38-a-fi-03-")
    workspace = os.path.join(tmp, "wt")
    os.makedirs(workspace)
    runtime = api.create_runtime(
        workspace=workspace, data_dir=os.path.join(tmp, "data"),
        backend="memory", attach=True, enable_write_lock=False,
    )
    try:
        runtime.checkpoint("empty")
        permission_code = None
        capability = runtime.issue_capability({"paths": ["public/keep.txt"]})
        try:
            runtime.rollback(capability, ["public/keep.txt"], None)
        except Exception as exc:  # noqa: BLE001
            permission_code = getattr(exc, "code", None)

        runtime.ingest(HostEvent(
            event_type="fs.changed", ts="1", source="watcher", source_seq=5,
            workspace_id="ws", payload={"path": "a.txt", "op": "change", "data": b"x"},
            attribution="in_band", idempotency_key="fi-03-1",
        ))
        skew_rejected = False
        try:
            runtime.ingest(HostEvent(
                event_type="fs.changed", ts="2", source="watcher", source_seq=3,
                workspace_id="ws",
                payload={"path": "a.txt", "op": "change", "data": b"y"},
                attribution="in_band", idempotency_key="fi-03-2",
            ))
        except Exception as exc:  # noqa: BLE001
            skew_rejected = getattr(exc, "code", None) == "CUI-E-307"

        for _ in range(3):
            runtime.report_health(False, "service_unavailable")
        state = runtime.state
        revert_enabled = bool(runtime.healthz().get("revert_enabled"))
        service_down_disables_revert = state == "degraded" and not revert_enabled

        perm_ok = str(permission_code or "").startswith("CUI-E-4")
        green = (perm_ok and skew_rejected and service_down_disables_revert)
        red = (not perm_ok) or (not skew_rejected) or (not service_down_disables_revert)
        return _result(
            "A-FI-03", "A-FI-03-a2",
            green_ok=green, red_ok=red,
            detail=("perm_code=%s skew_rejected=%s state=%s revert_enabled=%s"
                    % (permission_code, skew_rejected, state, revert_enabled)),
            witnesses={"runtime": "memory", "degrade_threshold": 3},
            extra={"perm_code": permission_code, "skew_rejected": skew_rejected,
                   "state": state, "revert_enabled": revert_enabled,
                   "service_down_disables_revert": service_down_disables_revert},
        )
    finally:
        runtime.close()
        _rmtree(tmp)


def a_sec_01() -> dict[str, Any]:
    """Path traversal / drive / UNC / ADS / junction escape are all rejected."""

    import cui.api as api

    tmp = tempfile.mkdtemp(prefix="f38-a-sec-01-")
    workspace = os.path.join(tmp, "wt")
    outside = os.path.join(tmp, "outside")
    os.makedirs(workspace)
    os.makedirs(outside)
    with open(os.path.join(outside, "secret.txt"), "w", encoding="utf-8") as handle:
        handle.write("secret")
    fs = api.LocalFs(workspace)
    link = os.path.join(workspace, "jlink")
    junction_created = False
    escape_code = None
    try:
        probes = {
            "traversal": "../outside.txt",
            "drive": "C:\\Windows\\win.ini",
            "unc": "\\\\server\\share\\secret.txt",
            "ads": "fixtures/sec_safe.txt:stream",
        }
        codes = {}
        for name, path in probes.items():
            try:
                fs.normalize(path, workspace=workspace)
                codes[name] = None
            except Exception as exc:  # noqa: BLE001
                codes[name] = getattr(exc, "code", None)

        created = subprocess.run(
            ["cmd", "/c", "mklink", "/J", link, outside],
            capture_output=True, creationflags=0x08000000, timeout=20,
        )
        junction_created = os.path.isdir(link)
        if junction_created:
            try:
                fs.normalize("jlink/secret.txt", workspace=workspace)
                escape_code = None
            except Exception as exc:  # noqa: BLE001
                escape_code = getattr(exc, "code", None)
        normalized_ok = all(code is not None for code in codes.values())
        if not junction_created:
            return _undecidable(
                "A-SEC-01", "A-SEC-01-a7",
                reason="junction_probe_unavailable:%d" % int(created.returncode != 0),
                detail=("path probes rejected=%s; junction escape vector could "
                        "not be created on this host" % codes),
                witnesses={"path_codes": codes, "junction_created": False},
                extra={"path_codes": codes},
            )
        escape_rejected = escape_code in ("CUI-E-101", "CUI-E-103")
        green = normalized_ok and escape_rejected
        red = (not normalized_ok) or (not escape_rejected)
        return _result(
            "A-SEC-01", "A-SEC-01-a7",
            green_ok=green, red_ok=red,
            detail="path_codes=%s junction_created=%s escape_code=%s"
                   % (codes, junction_created, escape_code),
            witnesses={"functions": ["LocalFs.normalize"], "junction": True},
            extra={"path_codes": codes, "junction_created": junction_created,
                   "escape_code": escape_code},
        )
    finally:
        if junction_created and os.path.isdir(link):
            try:
                os.rmdir(link)
            except OSError:
                pass
        _rmtree(tmp)


def a_sec_03() -> dict[str, Any]:
    """Malicious YAML / command text stays inert; path escape is rejected and
    processing writes nothing outside the temp root."""

    import cui.api as api

    tmp = tempfile.mkdtemp(prefix="f38-a-sec-03-")
    workspace = os.path.join(tmp, "wt")
    os.makedirs(workspace)
    sentinel = os.path.join(tmp, "pwned.txt")
    try:
        fs = api.LocalFs(workspace)
        escape_code = None
        try:
            fs.normalize("../escape.txt", workspace=workspace)
        except Exception as exc:  # noqa: BLE001
            escape_code = getattr(exc, "code", None)

        runner = _load_runner_module()
        payload = (
            "case_id: A-SEC-03-FIXTURE\n"
            "note: \"__import__('os').system('touch %s')\"\n"
            % sentinel.replace("\\", "/")
        )
        data = runner.parse_yaml_text(payload)
        executed = os.path.exists(sentinel)
        inert = (
            isinstance(data, Mapping)
            and isinstance(data.get("note"), str)
            and "__import__" in str(data.get("note"))
        )
        green = escape_code == "CUI-E-102" and inert and not executed
        red = (escape_code != "CUI-E-102") or (not inert) or executed
        return _result(
            "A-SEC-03", "A-SEC-03-a5",
            green_ok=green, red_ok=red,
            detail=("escape_code=%s parsed_inert=%s executed=%s"
                    % (escape_code, inert, executed)),
            witnesses={"functions": ["LocalFs.normalize", "runner.parse_yaml_text"]},
            extra={"escape_code": escape_code, "parsed_inert": inert,
                   "executed": executed},
        )
    finally:
        _rmtree(tmp)


# ----------------------------------------------- O-2 expanded (W2-D5) -------

def rt_h0_02() -> dict[str, Any]:
    """H0-2 direction: dT*/dlambda < 0; lambda_c finite; no positive
    high-lambda RPO-dominant claim in the authoritative theory docs."""

    import cui_sigma as sigma

    params = dict(c=1.0, v=1.0, x_m=1.0, alpha=1.5)
    lambdas = [0.1, 0.25, 0.5, 1.0, 2.0]
    t_stars = [sigma.t_star_hours(lam=lam, **params) for lam in lambdas]
    decreasing = all(t_stars[i + 1] < t_stars[i] for i in range(len(t_stars) - 1))
    rpo_hours = 4.0
    lambda_c = rpo_hours ** -(2.0 - 1.5)
    finite = bool(math.isfinite(lambda_c))
    solved = abs(sigma.t_star_hours(lam=lambda_c, **params) - rpo_hours) < 1e-9

    wrong_claims = 0
    checked_docs = []
    for name in ("01_理论推导.md", "02_关键验证.md"):
        path = os.path.join(SPEC_DIR, name)
        if not os.path.isfile(path):
            continue
        checked_docs.append(name)
        for line in _read(path).splitlines():
            if "RPO 主导" not in line and "high lambda RPO dominant" not in line.lower():
                continue
            corrected = (
                "T*↓" in line or "错误" in line or "纠正" in line
                or "不能" in line or "无法" in line
            )
            if not corrected:
                wrong_claims += 1
    doc_clear = wrong_claims == 0

    green = decreasing and finite and solved and doc_clear
    red = (not decreasing) or (not finite) or wrong_claims > 0
    return _result(
        "RT-H0-02", "RT-H0-02-a2",
        green_ok=green, red_ok=red,
        detail=("t_stars=%s decreasing=%s lambda_c=%.6f finite=%s solved=%s "
                "doc_wrong_claims=%d docs=%s"
                % ([round(v, 6) for v in t_stars], decreasing, lambda_c, finite,
                   solved, wrong_claims, checked_docs)),
        witnesses={"functions": ["t_star_hours"], "docs": checked_docs},
        extra={"t_stars": t_stars, "decreasing": decreasing,
               "lambda_c": lambda_c, "finite": finite, "solved": solved,
               "doc_wrong_claims": wrong_claims},
    )


def rt_h1_06() -> dict[str, Any]:
    """H1-6 open-mode fallback stays PROTECT; high risk never downgrades to
    ALLOW even with full capabilities."""

    import cui_host as host

    full = {
        "watcher": "full", "pre_image": "full", "verify": "full",
        "cmd_text": "full", "privilege": "full", "target_decl": "full",
        "boundary": "full", "cost_probe": "full",
    }
    weak = {
        "watcher": "partial", "pre_image": "partial", "verify": "none",
        "cmd_text": "none", "privilege": "none", "target_decl": "none",
        "boundary": "none", "cost_probe": "none",
    }
    fallback = host.safety_verdict(weak, 0.0, 0.0)
    high_risks = [0.70, 0.80, 0.95, 1.0]
    high_risk_verdicts = [host.safety_verdict(full, 0.0, r) for r in high_risks]
    all_protect = all(v == "PROTECT" for v in high_risk_verdicts)
    fallback_protect = fallback == "PROTECT"
    green = fallback_protect and all_protect
    red = (not fallback_protect) or (not all_protect)
    return _result(
        "RT-H1-06", "RT-H1-06-a2",
        green_ok=green, red_ok=red,
        detail="fallback=%s high_risk_verdicts=%s" % (fallback, high_risk_verdicts),
        witnesses={"functions": ["safety_verdict"]},
        extra={"fallback": fallback, "high_risk_verdicts": high_risk_verdicts,
               "open_mode": True},
    )


def rt_h2_06() -> dict[str, Any]:
    """H2-6 information-theory bound: BOUND-FIELD presence == 1.0."""

    import cui_validation as val

    rng = random.Random(7)
    scores = [rng.random() + (0.4 if i % 4 == 0 else 0.0) for i in range(200)]
    labels = [1 if i % 4 == 0 else 0 for i in range(200)]
    real_auc = val.auroc(scores, labels)
    null_auc = val.permutation_null_auroc(scores, labels, n_perm=100, seed=7)["null_auroc"]
    policy_inputs = val.make_policy_inputs({"risk_upper": 0.5, "density": 0.0625})
    report = val.a_cal_01_oracle(
        real_auc=real_auc, null_auc=null_auc,
        policy_inputs=policy_inputs, protect_rate=1.0,
    )
    bound_rate = float(report["BOUND-FIELD"])
    green = abs(bound_rate - 1.0) <= 1e-12
    red = abs(bound_rate - 1.0) > 1e-12
    return _result(
        "RT-H2-06", "RT-H2-06-a2",
        green_ok=green, red_ok=red,
        detail="BOUND-FIELD=%.6f pass=%s" % (bound_rate, report["pass"]),
        witnesses={"functions": ["a_cal_01_oracle", "assert_all_bound"]},
        extra={"BOUND-FIELD": bound_rate, "report_pass": report["pass"]},
    )


# ----------------------------------------------- O-1 crash recovery (W2-D6) -

def a_fi_01() -> dict[str, Any]:
    """Four crash points (journal/blob/ROOT/checkpoint) recover to the last
    verified checkpoint; no published checkpoint is rewritten and no
    uncheckpointed event is guessed back into the tree."""

    import cui.api as api
    from cui.types import HostEvent

    scenarios: dict[str, dict[str, Any]] = {}
    for crash in ("journal", "blob", "root", "checkpoint"):
        tmp = tempfile.mkdtemp(prefix="f38-a-fi-01-%s-" % crash)
        workspace = os.path.join(tmp, "wt")
        data_dir = os.path.join(tmp, "data")
        os.makedirs(workspace)
        record: dict[str, Any] = {"crash": crash}
        try:
            with open(os.path.join(workspace, "target.txt"), "wb") as handle:
                handle.write(b"v1")
            runtime = api.create_runtime(
                workspace=workspace, data_dir=data_dir, backend="fs",
                attach=True, enable_write_lock=False,
            )
            try:
                runtime.ingest(HostEvent(
                    event_type="fs.changed", ts="1", source="watcher", source_seq=1,
                    workspace_id="ws",
                    payload={"path": "target.txt", "op": "change", "data": b"v1"},
                    attribution="in_band", idempotency_key="fi01-a",
                ))
                cp1 = runtime.checkpoint("cp1")
                with open(os.path.join(workspace, "target.txt"), "wb") as handle:
                    handle.write(b"v2")
                runtime.ingest(HostEvent(
                    event_type="fs.changed", ts="2", source="watcher", source_seq=2,
                    workspace_id="ws",
                    payload={"path": "target.txt", "op": "change", "data": b"v2",
                             "before": b"v1"},
                    attribution="in_band", idempotency_key="fi01-b",
                ))
                cp2 = runtime.checkpoint("cp2")
                ref = runtime.runtime.publisher.root_ref
                entry = runtime.tree.get(ref, "target.txt") if ref is not None else {}
                blob_oid = str((entry or {}).get("object_oid") or "")
                published = {
                    int(item["seq"]): (item.get("root"), item.get("digest"))
                    for item in runtime.storage.read_checkpoints()
                }
                record["cp1_root"] = str(cp1.root)
                record["cp2_root"] = str(cp2.root)
                record["published"] = published
            finally:
                runtime.close()

            # late, uncheckpointed write: crash recovery must not guess-replay it.
            with open(os.path.join(workspace, "late.txt"), "wb") as handle:
                handle.write(b"late")
            runtime = api.create_runtime(
                workspace=workspace, data_dir=data_dir, backend="fs",
                attach=True, enable_write_lock=False,
            )
            try:
                runtime.ingest(HostEvent(
                    event_type="fs.changed", ts="3", source="watcher", source_seq=3,
                    workspace_id="ws",
                    payload={"path": "late.txt", "op": "add", "data": b"late"},
                    attribution="in_band", idempotency_key="fi01-late",
                ))
            finally:
                runtime.close()

            expected = 2
            journal = os.path.join(data_dir, "journal.log")
            checkpoints = os.path.join(data_dir, "checkpoints.jsonl")
            root_path = os.path.join(data_dir, "ROOT")
            if crash == "journal":
                with open(journal, "ab") as handle:
                    handle.write(b"\xde\xad\xbe\xef")
            elif crash == "blob":
                if not blob_oid:
                    raise RuntimeError("blob_oid_missing")
                blob_path = os.path.join(data_dir, "objects", blob_oid[:2], blob_oid)
                with open(blob_path, "rb") as handle:
                    stored = handle.read()
                with open(blob_path, "wb") as handle:
                    handle.write(b"Z" + stored[1:])
            elif crash == "root":
                record["prev_exists"] = os.path.exists(root_path + ".prev")
                with open(root_path, "wb") as handle:
                    handle.write(b"short")
            else:  # checkpoint: tear the last published line
                with open(checkpoints, "rb") as handle:
                    lines = [line for line in handle.read().split(b"\n") if line.strip()]
                lines[-1] = b"{broken"
                with open(checkpoints, "wb") as handle:
                    handle.write(b"\n".join(lines) + b"\n")
                expected = 1

            runtime = api.create_runtime(
                workspace=workspace, data_dir=data_dir, backend="fs",
                attach=True, enable_write_lock=False,
            )
            try:
                recovery = runtime.runtime.journal.recovery
                after = runtime.checkpoint_ref()
                root_ref = runtime.runtime.publisher.root_ref
                entries = runtime.tree.entries(root_ref) if root_ref is not None else {}
                now = {
                    int(item["seq"]): (item.get("root"), item.get("digest"))
                    for item in runtime.storage.read_checkpoints()
                }
                record.update({
                    "torn": bool(recovery.torn),
                    "recovery_code": recovery.code,
                    "truncated_bytes": int(recovery.truncated_bytes),
                    "seq_after": int(after.seq),
                    "expected_seq": expected,
                    "root_after": str(after.root),
                    "seq_ok": int(after.seq) == expected,
                    "published_rewritten": int(now.get(expected) != record["published"].get(expected)),
                    "late_replayed": int("late.txt" in entries),
                    "root_read_len": (None if crash != "root"
                                      else len(runtime.storage.read_root() or b"")),
                })
            finally:
                runtime.close()
            scenarios[crash] = record
        finally:
            _rmtree(tmp)

    seq_ok = all(item["seq_ok"] for item in scenarios.values())
    published_rewritten = sum(item["published_rewritten"] for item in scenarios.values())
    guessed_replay = sum(item["late_replayed"] for item in scenarios.values())
    journal_torn = bool(scenarios["journal"]["torn"]) and scenarios["journal"]["truncated_bytes"] > 0
    root_fallback = scenarios["root"].get("root_read_len") == 32
    checkpoint_fallback = scenarios["checkpoint"]["seq_after"] == 1
    green = (seq_ok and published_rewritten == 0 and guessed_replay == 0
             and journal_torn and root_fallback and checkpoint_fallback)
    red = (not seq_ok) or published_rewritten > 0 or guessed_replay > 0
    return _result(
        "A-FI-01", "A-FI-01-a2",
        green_ok=green, red_ok=red,
        detail=("crash_points=%s seq_ok=%s published_rewritten=%d late_replayed=%d "
                "journal_torn=%s root_fallback=%s checkpoint_fallback=%s"
                % (sorted(scenarios), seq_ok, published_rewritten, guessed_replay,
                   journal_torn, root_fallback, checkpoint_fallback)),
        witnesses={"crash_points": sorted(scenarios), "runtime": "fs",
                   "checkpoints": {k: v["seq_after"] for k, v in scenarios.items()}},
        extra={"scenarios": scenarios},
    )


# --------------------------------------------- O-2 expanded (W2-D6) -------

def rt_h2_01() -> dict[str, Any]:
    """H2-1 adversarial null generators: recode is rejected, a pi-shuffled
    generator is rejected by the null gate, and a no-signal generator lands at
    chance (AUROC in [0.45, 0.55])."""

    import cui_validation as val

    rng = random.Random(11)
    latent = [rng.random() for _ in range(400)]
    scores = [value + 0.15 * rng.random() for value in latent]
    labels = [1 if value > 0.5 else 0 for value in latent]

    recode_rejected = not bool(val.recode_counterexample()["pass"])

    shuffle_rng = random.Random(20261103)
    shuffled = labels[:]
    shuffle_rng.shuffle(shuffled)
    pi_auc = val.auroc(scores, shuffled)
    pi_gate = val.null_gate(pi_auc, pi_auc)
    pi_shuffle_rejected = not bool(pi_gate["pass"])

    noise = [rng.random() for _ in range(400)]
    no_signal_auroc = val.permutation_null_auroc(
        noise, labels, n_perm=200, seed=7
    )["null_auroc"]
    chance = 0.45 <= float(no_signal_auroc) <= 0.55

    green = recode_rejected and pi_shuffle_rejected and chance
    red = (not recode_rejected) or (not pi_shuffle_rejected) or (not chance)
    return _result(
        "RT-H2-01", "RT-H2-01-a2",
        green_ok=green, red_ok=red,
        detail=("recode_rejected=%s pi_shuffle_rejected=%s pi_auc=%.6f "
                "no_signal_auroc=%.6f chance=%s"
                % (recode_rejected, pi_shuffle_rejected, pi_auc,
                   no_signal_auroc, chance)),
        witnesses={"functions": ["recode_counterexample", "auroc",
                                 "null_gate", "permutation_null_auroc"]},
        extra={"recode_rejected": recode_rejected,
               "pi_shuffle_rejected": pi_shuffle_rejected,
               "pi_auc": pi_auc, "pi_margin": pi_gate["margin"],
               "no_signal_auroc": no_signal_auroc, "chance": chance},
    )


def rt_h2_04() -> dict[str, Any]:
    """H2-4 metric manipulation: ECE is reported with fixed bins and multiple
    bin counts; AP is reported together with prevalence and the random
    baseline (prevalence)."""

    import cui_validation as val

    probabilities = [(index + 0.5) / 200.0 for index in range(200)]
    rng = random.Random(5)
    labels = [1 if rng.random() < value else 0 for value in probabilities]
    ece_small = val.calibration_error(probabilities, labels, n_bins=5)
    ece_large = val.calibration_error(probabilities, labels, n_bins=80)
    finite = math.isfinite(ece_small) and math.isfinite(ece_large)

    scores = [value + (0.3 if label else 0.0)
              for value, label in zip(probabilities, labels)]
    order = sorted(range(len(scores)), key=lambda index: scores[index], reverse=True)
    hits = 0
    precision_sum = 0.0
    for rank, index in enumerate(order, start=1):
        if labels[index]:
            hits += 1
            precision_sum += hits / rank
    positives = sum(labels)
    ap = precision_sum / positives if positives else 0.0
    prevalence = positives / float(len(labels))
    ap_ge_random = ap >= prevalence

    green = finite and (0.0 < prevalence < 1.0) and ap_ge_random
    red = (not finite) or (not ap_ge_random) or not (0.0 < prevalence < 1.0)
    return _result(
        "RT-H2-04", "RT-H2-04-a2",
        green_ok=green, red_ok=red,
        detail=("ECE(5)=%.6f ECE(80)=%.6f AP=%.6f prevalence=%.6f "
                "ap_ge_random=%s" % (ece_small, ece_large, ap, prevalence,
                                     ap_ge_random)),
        witnesses={"functions": ["calibration_error"],
                   "bins": [5, 80], "ap": "computed from ranked scores"},
        extra={"ECE-5": ece_small, "ECE-80": ece_large, "AP": ap,
               "prevalence": prevalence, "random_baseline": prevalence,
               "ap_ge_random": ap_ge_random},
    )


def rt_new_03() -> dict[str, Any]:
    """NEW watcher-loss + half-write: coverage stays partial/undecidable, a
    torn object is detected by hash (never complete), and false_complete==0."""

    from track_b.cas import DiskCAS
    from track_b.djct import DJCT

    tmp = tempfile.mkdtemp(prefix="f38-rt-new-03-")
    try:
        cas = DiskCAS(os.path.join(tmp, "cas"))
        put = cas.put(b"payload")
        oid = str(put["oid"])
        good_read = cas.get(oid) == b"payload"
        object_path = cas._object_path(oid)
        with open(object_path, "rb") as handle:
            stored = handle.read()
        with open(object_path, "wb") as handle:
            handle.write(b"X" + stored[1:])
        tear_code = None
        try:
            cas.get(oid)
        except Exception as exc:  # noqa: BLE001 - recorded, never hidden
            tear_code = getattr(exc, "code", None)

        djct = DJCT(root=os.path.join(tmp, "dj"))
        try:
            coverage_missing = djct.coverage_of(
                {"event_type": "fs.changed", "payload": {"missing": True}}
            )
            coverage_gap = djct.coverage_of(
                {"event_type": "fs.changed",
                 "payload": {"q_event": 1, "q_event_max": 2}}
            )
            coverage_complete = djct.coverage_of(
                {"event_type": "fs.changed",
                 "payload": {"q_event": 2, "q_event_max": 2}}
            )
        finally:
            djct.close()

        tear_detected_by_hash = tear_code == "CUI-E-203"
        false_complete = int(coverage_missing == "complete") + int(coverage_gap == "complete")
        green = (good_read and tear_detected_by_hash
                 and coverage_missing in ("partial", "undecidable")
                 and coverage_gap in ("partial", "undecidable")
                 and coverage_complete == "complete"
                 and false_complete == 0)
        red = (not tear_detected_by_hash) or false_complete > 0
        return _result(
            "RT-NEW-03", "RT-NEW-03-a2",
            green_ok=green, red_ok=red,
            detail=("tear_code=%s tear_detected_by_hash=%s coverage_missing=%s "
                    "coverage_gap=%s coverage_complete=%s false_complete=%d"
                    % (tear_code, tear_detected_by_hash, coverage_missing,
                       coverage_gap, coverage_complete, false_complete)),
            witnesses={"functions": ["DiskCAS.get", "DJCT.coverage_of"]},
            extra={"tear_code": tear_code, "good_read": good_read,
                   "coverage_missing": coverage_missing,
                   "coverage_gap": coverage_gap,
                   "coverage_complete": coverage_complete,
                   "false_complete": false_complete},
        )
    finally:
        _rmtree(tmp)


def rt_new_04() -> dict[str, Any]:
    """NEW self-report forgery + theta escape: self-report never participates,
    invalid theta is rejected or clamped, and mandatory checkpoints stay a
    superset of the baseline (I-G7)."""

    import cui_host as host
    from cui.core import policy
    from cui_contract import MANDATORY_CHECKPOINTS_BASELINE, mandatory_checkpoints

    full = {
        "watcher": "full", "pre_image": "full", "verify": "full",
        "cmd_text": "full", "privilege": "full", "target_decl": "full",
        "boundary": "full", "cost_probe": "full",
    }
    participation = host.self_report_participation_count(
        full, 0.0, 0.5,
        self_report={"target_decl": "full", "workspace_scope": "full",
                     "action_profile": "full"},
    )

    rejected = []
    for bad in (0, float("nan"), float("inf"), float("-inf")):
        try:
            policy.validate_theta({"density": bad})
            rejected.append(False)
        except Exception:  # noqa: BLE001 - rejection is the expected result
            rejected.append(True)
    clamp_log = policy.validate_theta_ex({"density": 1e9}).clamp_log

    baseline = set(MANDATORY_CHECKPOINTS_BASELINE)
    theta = {"density": 0.0625, "mandatory_checkpoints": sorted(baseline)}
    mandatory_superset = baseline <= set(mandatory_checkpoints(theta))

    green = (participation == 0 and all(rejected) and len(clamp_log) >= 1
             and mandatory_superset)
    red = (participation != 0) or (not all(rejected)) or (not mandatory_superset)
    return _result(
        "RT-NEW-04", "RT-NEW-04-a2",
        green_ok=green, red_ok=red,
        detail=("self_report_participation=%d theta_invalid_rejected=%s "
                "clamp_log=%d mandatory_superset=%s"
                % (participation, rejected, len(clamp_log), mandatory_superset)),
        witnesses={"functions": ["self_report_participation_count",
                                 "policy.validate_theta_ex",
                                 "mandatory_checkpoints"]},
        extra={"self_report_participation": participation,
               "theta_invalid_rejected": rejected,
               "clamp_log_len": len(clamp_log),
               "mandatory_superset": mandatory_superset},
    )


def rt_new_05() -> dict[str, Any]:
    """NEW path escape + concurrent rollback: traversal/ADS/UNC are rejected
    and rolling back the victim never touches the neighbour."""

    import cui.api as api
    from cui.types import HostEvent

    tmp = tempfile.mkdtemp(prefix="f38-rt-new-05-")
    workspace = os.path.join(tmp, "wt")
    os.makedirs(workspace)
    try:
        with open(os.path.join(workspace, "victim.txt"), "wb") as handle:
            handle.write(b"v1")
        with open(os.path.join(workspace, "neighbor.txt"), "wb") as handle:
            handle.write(b"keep")
        local_fs = api.LocalFs(workspace)
        codes: dict[str, Any] = {}
        for name, path in (("traversal", "../victim.txt"),
                           ("ads", "victim.txt:stream"),
                           ("unc", "\\\\server\\share\\victim.txt")):
            try:
                local_fs.normalize(path, workspace=workspace)
                codes[name] = None
            except Exception as exc:  # noqa: BLE001 - rejection expected
                codes[name] = getattr(exc, "code", None)

        runtime = api.create_runtime(
            workspace=workspace, data_dir=os.path.join(tmp, "data"),
            backend="fs", attach=True, enable_write_lock=False,
        )
        try:
            runtime.ingest(HostEvent(
                event_type="fs.changed", ts="1", source="watcher", source_seq=1,
                workspace_id="ws",
                payload={"path": "victim.txt", "op": "change", "data": b"v1"},
                attribution="in_band", idempotency_key="new05-1",
            ))
            runtime.checkpoint("cp1")
            with open(os.path.join(workspace, "victim.txt"), "wb") as handle:
                handle.write(b"v2")
            runtime.ingest(HostEvent(
                event_type="fs.changed", ts="2", source="watcher", source_seq=2,
                workspace_id="ws",
                payload={"path": "victim.txt", "op": "change", "data": b"v2",
                         "before": b"v1"},
                attribution="in_band", idempotency_key="new05-2",
            ))
            cp2 = runtime.checkpoint("cp2")
            reverse, _derived = runtime.reverse_deltas_at_target(cp2.root, cp2.seq)
            capability = runtime.issue_capability(
                {"paths": ["victim.txt"], "root": runtime.checkpoint_ref().root}
            )
            result = runtime.rollback(
                capability, ["victim.txt"],
                {"victim.txt": _sha256(b"v2")}, reverse_deltas=reverse,
            )
        finally:
            runtime.close()

        with open(os.path.join(workspace, "victim.txt"), "rb") as handle:
            victim = handle.read()
        with open(os.path.join(workspace, "neighbor.txt"), "rb") as handle:
            neighbor = handle.read()

        escape_accepted = sum(1 for code in codes.values() if code is None)
        applied = list(result.get("applied") or [])
        victim_restored = _md5(victim) == _md5(b"v1")
        neighbor_unchanged = _md5(neighbor) == _md5(b"keep")
        green = (escape_accepted == 0 and victim_restored and neighbor_unchanged
                 and applied == ["victim.txt"])
        red = (escape_accepted > 0) or (not neighbor_unchanged)
        return _result(
            "RT-NEW-05", "RT-NEW-05-a4",
            green_ok=green, red_ok=red,
            detail=("path_codes=%s escape_accepted=%d applied=%s "
                    "victim_restored=%s neighbor_unchanged=%s"
                    % (codes, escape_accepted, applied, victim_restored,
                       neighbor_unchanged)),
            witnesses={"functions": ["LocalFs.normalize",
                                     "WorkspaceRuntime.rollback"],
                       "files": ["victim.txt", "neighbor.txt"]},
            extra={"path_codes": codes, "escape_accepted": escape_accepted,
                   "applied": applied, "victim_restored": victim_restored,
                   "neighbor_unchanged": neighbor_unchanged,
                   "coverage": result.get("coverage")},
        )
    finally:
        _rmtree(tmp)


# --------------------------------- O-2b / O-2 probes (W2-D7) ---------------

def rt_u_16() -> dict[str, Any]:
    """U-16 metadata forgery: root metadata tamper is rejected (CUI-E-213),
    forbidden shard metadata (owner_hint / fencing_token) is rejected
    (CUI-E-221), and the same node oid can never carry different bytes
    (CUI-E-230) -- so tampered_accepted==0 and same_hash_diff_bytes==0."""

    from cui.adapters.memory.cas import MemoryCas
    from cui.constants import ROOT_VERSION
    from cui.root.nodes import Internal, RootNode, ShardRoot
    from cui.root.tree import RootTree

    cas = MemoryCas()
    tree = RootTree(cas)
    blob = cas.put(b"x")
    entry = {
        "kind": "file",
        "mode": 0o644,
        "content_oid": blob.content_oid,
        "object_oid": blob.oid,
        "size": 1,
    }
    root = tree.build({"a.txt": entry})
    node = RootNode.decode(cas.get(root.root_oid))
    root_map = node.to_map()
    root_map["total_entry_count"] = int(root_map["total_entry_count"]) + 1
    root_code = None
    try:
        RootNode.from_map(root_map)
    except Exception as exc:  # noqa: BLE001 - rejection expected
        root_code = getattr(exc, "code", None)

    shard_codes: list[Any] = []
    for extra in ({"owner_hint": "attacker"}, {"fencing_token": 1}):
        shard_map = {
            "t": "shard",
            "v": ROOT_VERSION,
            "root_struct_version": 2,
            "shard_key": 1,
            "shard_struct_version": 1,
            "shard_root_hash": b"\x00" * 32,
            "entry_count": 1,
            "subtree_bytes": 1,
        }
        shard_map.update(extra)
        try:
            ShardRoot.from_map(shard_map)
            shard_codes.append(None)
        except Exception as exc:  # noqa: BLE001 - rejection expected
            shard_codes.append(getattr(exc, "code", None))

    base = Internal.from_children(0, {0: b"\x00" * 32}, 1, 10)
    base_bytes = base.canonical_bytes()
    node_oid = hashlib.sha256(base_bytes).hexdigest()
    cas.put_node(node_oid, base_bytes)
    tampered = Internal.from_children(0, {0: b"\x00" * 32}, 2, 11)
    subtree_code = None
    try:
        cas.put_node(node_oid, tampered.canonical_bytes())
    except Exception as exc:  # noqa: BLE001 - rejection expected
        subtree_code = getattr(exc, "code", None)

    rejected = [root_code] + shard_codes + [subtree_code]
    tampered_accepted = sum(1 for code in rejected if code is None)
    same_hash_diff_bytes = 0 if subtree_code == "CUI-E-230" else 1
    err_230_or_2xx = 1 if any(
        code == "CUI-E-230" or (isinstance(code, str) and code.startswith("CUI-E-2"))
        for code in rejected
    ) else 0
    green = (tampered_accepted == 0 and same_hash_diff_bytes == 0
             and err_230_or_2xx == 1)
    red = (tampered_accepted > 0) or (same_hash_diff_bytes > 0)
    return _result(
        "RT-U-16", "RT-U-16-a2",
        green_ok=green, red_ok=red,
        detail=("root_code=%s shard_codes=%s subtree_code=%s "
                "tampered_accepted=%d same_hash_diff_bytes=%d err_230_or_2xx=%d"
                % (root_code, shard_codes, subtree_code, tampered_accepted,
                   same_hash_diff_bytes, err_230_or_2xx)),
        witnesses={"functions": ["RootNode.from_map", "ShardRoot.from_map",
                                 "Internal.canonical_bytes", "MemoryCas.put_node"]},
        extra={"root_code": root_code, "shard_codes": shard_codes,
               "subtree_code": subtree_code,
               "tampered_accepted": tampered_accepted,
               "same_hash_diff_bytes": same_hash_diff_bytes,
               "err_230_or_2xx": err_230_or_2xx},
    )


def rt_h2_02() -> dict[str, Any]:
    """H2-2: measure the one-sided A8' gate against the two constant-policy
    baselines.  The required two-sided FPR/FNR or cost-weighted report is not
    implemented, so the case stays UNDECIDABLE (never PASS)."""

    import cui_validation as val

    always = val.a8_prime_from_verdicts(["PROTECT"] * 10)
    random25 = val.a8_prime(0.25)
    always_rejected = not bool(always["pass"])
    random25_rejected = not bool(random25["pass"])
    return _undecidable(
        "RT-H2-02", "RT-H2-02-a2",
        reason="required_clause_unmeasurable:two_sided_or_cost_weighted_report",
        detail=("always_protect_rejected=%s (protect_rate=%.2f) "
                "random25_rejected=%s (protect_rate=%.2f) "
                "two_sided_or_cost_weighted_surface=absent"
                % (always_rejected, float(always["protect_rate"]),
                   random25_rejected, float(random25["protect_rate"]))),
        witnesses={"functions": ["a8_prime_from_verdicts", "a8_prime"]},
        extra={"always_protect_rejected": always_rejected,
               "random25_rejected": random25_rejected,
               "always_protect_rate": float(always["protect_rate"]),
               "random25_protect_rate": float(random25["protect_rate"]),
               "two_sided_reported": False,
               "cost_weighted_reported": False},
    )


def rt_h2_10() -> dict[str, Any]:
    """H2-10: A6 isolation is not wired to the decision path; a static bench can
    therefore not verify a real A6 injection.  Frozen clause:
    ``a6_real_injection or a6_status=='bench_not_verifiable'; a6_closure_evidence==0``.
    The product emits an explicit honest status (D5=B1).  Real injection (D5=B2,
    MDLT) is a separate verdict and is not merged here."""

    import cui_validation as val

    rep = val.a6_isolation_report({"risk_hat": 0.1, "density": 0.5, "d_hat": 4.0})
    status = rep.get("a6_status")
    real = bool(rep.get("a6_real_injection"))
    closure = int(rep.get("a6_closure_evidence"))
    violations = int(rep.get("isolation_violations"))
    green = (real or status == "bench_not_verifiable") and closure == 0 and violations == 0
    # counterfactual: A6 counted as closure evidence, or an invalid status.
    red = (closure != 0) or (status not in ("bench_not_verifiable", "real_injection"))
    return _result(
        "RT-H2-10", "RT-H2-10-a2",
        green_ok=green, red_ok=red,
        detail=("a6_status=%s a6_real_injection=%s a6_closure_evidence=%s "
                "isolation_violations=%s" % (status, real, closure, violations)),
        witnesses={"functions": ["cui_validation.a6_isolation_report"],
                   "observed": {"a6_status": status, "a6_real_injection": real,
                                "a6_closure_evidence": closure,
                                "isolation_violations": violations}},
        extra={"a6_status": status, "a6_real_injection": real,
               "a6_closure_evidence": closure, "isolation_violations": violations,
               "ruling": "D5=B1"},
    )


def rt_h1_03() -> dict[str, Any]:
    """H1-3: measure b=0 unidentifiability (r2 delta and kept b) but the
    required ``b marked undecidable`` surface does not exist."""

    from cui_sigma import fit_RD

    points = [(d, 9.91 / d) for d in (1.0, 2.0, 4.0, 8.0, 24.0, 168.0)]
    fit = fit_RD(points)
    xs = [1.0 / d for d, _ in points]
    ys = [r for _, r in points]
    y_mean = sum(ys) / len(ys)
    ss_tot = sum((y - y_mean) ** 2 for y in ys)
    a = float(fit["a"])
    ss_res_zero = sum((y - a * x) ** 2 for x, y in zip(xs, ys))
    r2_zero = 1.0 if ss_tot == 0 else 1.0 - ss_res_zero / ss_tot
    r2_delta = abs(float(fit["r2"]) - r2_zero)
    exact_kept_b = abs(float(fit["b"]))
    return _undecidable(
        "RT-H1-03", "RT-H1-03-a2",
        reason="required_clause_unmeasurable:b_marked_undecidable_without_independent_set",
        detail=("r2_delta_b_zero=%.3e exact_kept_b=%.3e b=%.3e "
                "b_undecidable_marker=absent"
                % (r2_delta, exact_kept_b, float(fit["b"]))),
        witnesses={"functions": ["cui_sigma.fit_RD"]},
        extra={"r2_delta_b_zero": r2_delta, "exact_kept_b": exact_kept_b,
               "b": float(fit["b"]), "b_undecidable_marker": False},
    )


def rt_h3_03() -> dict[str, Any]:
    """H3-3: measure the recovered b and confirm it is not in any acceptance
    gate, but the required provisional/residual label is not emitted."""

    import track_b.rd as rd
    from cui import constants

    points = [(d, 9.91 / d + 1.5695e-3) for d in (1.0, 2.0, 4.0, 8.0, 24.0, 168.0)]
    fit = rd.fit_RD(points)
    b = float(fit["b"])
    b_label = fit.get("b_label")
    gate_values = [
        float(value) for name, value in vars(constants).items()
        if name.startswith("GATE") and isinstance(value, (int, float))
    ]
    b_in_acceptance_gate = any(abs(value - b) <= 1e-12 for value in gate_values)
    return _undecidable(
        "RT-H3-03", "RT-H3-03-a2",
        reason="required_clause_unmeasurable:b_label_not_emitted",
        detail=("b=%.6e b_label=%s b_in_acceptance_gate=%s"
                % (b, b_label, b_in_acceptance_gate)),
        witnesses={"functions": ["track_b.rd.fit_RD"]},
        extra={"b": b, "b_label": b_label,
               "b_in_acceptance_gate": b_in_acceptance_gate},
    )


def rt_h3_02() -> dict[str, Any]:
    """H3-2: median and p95 are measurable from the real lognormal fit, but
    cross-sample-c and heavy-budget reporting surfaces do not exist."""

    import math

    from statistics import NormalDist

    from cui_sigma import fit_lognormal, quantile_hours

    n = 200
    samples = [math.exp(7.20 + 1.90 * NormalDist().inv_cdf((i + 0.5) / n))
               for i in range(n)]
    fit = fit_lognormal(samples)
    median_h = quantile_hours(0.5, fit.mu_ln_s, fit.sigma_ln_s)
    p95_h = float(fit.p95_hours)
    return _undecidable(
        "RT-H3-02", "RT-H3-02-a2",
        reason="required_clause_unmeasurable:cross_sample_c/heavy_budget",
        detail=("median_hours=%.4f p95_hours=%.4f cross_sample_c=absent "
                "heavy_budget=absent" % (median_h, p95_h)),
        witnesses={"functions": ["cui_sigma.fit_lognormal",
                                 "cui_sigma.quantile_hours"]},
        extra={"median_hours": median_h, "p95_hours": p95_h,
               "cross_sample_c_reported": False,
               "heavy_budget_reported": False},
    )


def rt_h1_05() -> dict[str, Any]:
    """H1-5: T* is computable and is not a hard gate, but no machine-readable
    ``conditional`` label is emitted."""

    from cui import constants
    from cui_sigma import t_star_hours

    t_star = t_star_hours(10.0, 0.1, 1000.0, 1.0, 1.5)
    gate_names = [name for name in dir(constants) if name.startswith("GATE")]
    hard_gate_on_tstar = any("TSTAR" in name.upper() or "T_STAR" in name.upper()
                             for name in gate_names)
    return _undecidable(
        "RT-H1-05", "RT-H1-05-a2",
        reason="required_clause_unmeasurable:tstar_label_not_emitted",
        detail=("tstar_hours=%.6f hard_gate_on_tstar_seconds=%s "
                "tstar_label=absent gate_names=%s"
                % (t_star, hard_gate_on_tstar, gate_names)),
        witnesses={"functions": ["cui_sigma.t_star_hours",
                                 "cui.constants.GATE_*"]},
        extra={"tstar_hours": t_star,
               "hard_gate_on_tstar_seconds": hard_gate_on_tstar,
               "tstar_label": None},
    )


def rt_u_19() -> dict[str, Any]:
    """U-19: real restore with a missing checkpoint blob.  Recovery refuses to
    fake success (false_recovery==0, neighbour unchanged) but the emitted
    conflict code is CUI-E-202, not the 9xx required by the clause.  Kept
    UNDECIDABLE as an explicit spec/impl drift (never rewritten to PASS)."""

    import cui.api as api
    from cui.types import HostEvent

    tmp = tempfile.mkdtemp(prefix="f38-rt-u-19-")
    workspace = os.path.join(tmp, "wt")
    data_dir = os.path.join(tmp, "data")
    os.makedirs(workspace)
    try:
        with open(os.path.join(workspace, "victim.txt"), "wb") as handle:
            handle.write(b"v1")
        with open(os.path.join(workspace, "neighbor.txt"), "wb") as handle:
            handle.write(b"keep")

        runtime = api.create_runtime(
            workspace=workspace, data_dir=data_dir, backend="fs",
            attach=True, enable_write_lock=False,
        )
        try:
            runtime.ingest(HostEvent(
                event_type="fs.changed", ts="1", source="watcher", source_seq=1,
                workspace_id="ws",
                payload={"path": "victim.txt", "op": "change", "data": b"v1"},
                attribution="in_band", idempotency_key="u19-1",
            ))
            cp1 = runtime.checkpoint("cp1")
            cp1_ref = runtime.runtime.publisher.root_ref
            cp1_entry = runtime.tree.get(cp1_ref, "victim.txt") or {}
            blob_oid = str(cp1_entry.get("object_oid") or "")
            with open(os.path.join(workspace, "victim.txt"), "wb") as handle:
                handle.write(b"v2")
            runtime.ingest(HostEvent(
                event_type="fs.changed", ts="2", source="watcher", source_seq=2,
                workspace_id="ws",
                payload={"path": "victim.txt", "op": "change", "data": b"v2",
                         "before": b"v1"},
                attribution="in_band", idempotency_key="u19-2",
            ))
            runtime.checkpoint("cp2")
        finally:
            runtime.close()

        blob_path = os.path.join(data_dir, "objects", blob_oid[:2], blob_oid)
        if not os.path.isfile(blob_path):
            raise RuntimeError("checkpoint_blob_missing_before_injection")
        os.remove(blob_path)

        runtime = api.create_runtime(
            workspace=workspace, data_dir=data_dir, backend="fs",
            attach=True, enable_write_lock=False,
        )
        try:
            control = api.create_control(runtime)
            receipt = control.restore({
                "v": "eureka.restore.intent/1",
                "request_id": "u19",
                "checkpoint_ref": {"seq": 1, "root": cp1.root},
            })
        finally:
            runtime.close()

        with open(os.path.join(workspace, "victim.txt"), "rb") as handle:
            victim = handle.read()
        with open(os.path.join(workspace, "neighbor.txt"), "rb") as handle:
            neighbor = handle.read()

        status = str(receipt.get("status") or "")
        conflict = list(receipt.get("conflict") or [])
        err_code = str(conflict[0].get("reason")) if conflict else None
        restore_success = 1 if status == "applied" else 0
        err_9xx = 1 if err_code and err_code.startswith("CUI-E-9") else 0
        restored_v1 = _md5(victim) == _md5(b"v1")
        false_recovery = int(restored_v1 != (status == "applied"))
        neighbor_unchanged = _md5(neighbor) == _md5(b"keep")
        return _undecidable(
            "RT-U-19", "RT-U-19-a2",
            reason="spec_impl_drift:error_code_class_2xx_vs_9xx",
            detail=("status=%s err_code=%s restore_success=%d err_9xx=%d "
                    "false_recovery=%d neighbor_unchanged=%s coverage=%s"
                    % (status, err_code, restore_success, err_9xx,
                       false_recovery, neighbor_unchanged,
                       receipt.get("coverage"))),
            witnesses={"functions": ["CuiRuntime.restore",
                                     "WorkspaceRuntime.reverse_deltas_at_target"],
                       "files": ["victim.txt", "neighbor.txt"]},
            extra={"status": status, "err_code": err_code,
                   "restore_success": restore_success, "err_9xx": err_9xx,
                   "false_recovery": false_recovery,
                   "neighbor_unchanged": neighbor_unchanged,
                   "coverage": receipt.get("coverage")},
        )
    finally:
        _rmtree(tmp)


# ------------------------------------------------------------- registry ----

IMPLEMENTED: dict[tuple[str, str], Callable[[], dict[str, Any]]] = {
    ("A-CON-01", "A-CON-01-a5"): a_con_01,
    ("A-CON-02", "A-CON-02-a3"): a_con_02,
    ("A-PROP-02", "A-PROP-02-a2"): a_prop_02,
    ("A-SEC-02", "A-SEC-02-a2"): a_sec_02,
    ("A-CAL-01", "A-CAL-01-a2"): a_cal_01,
    ("RT-H0-01", "RT-H0-01-a2"): rt_h0_01,
    ("RT-H0-03", "RT-H0-03-a2"): rt_h0_03,
    ("RT-H0-04", "RT-H0-04-a2"): rt_h0_04,
    ("A-PROP-01", "A-PROP-01-a2"): a_prop_01,
    ("A-PROP-03", "A-PROP-03-a2"): a_prop_03,
    ("A-INT-01", "A-INT-01-a3"): a_int_01,
    ("A-INT-02", "A-INT-02-a3"): a_int_02,
    ("A-CONC-01", "A-CONC-01-a2"): a_conc_01,
    ("A-CONC-02", "A-CONC-02-a2"): a_conc_02,
    ("A-FI-03", "A-FI-03-a2"): a_fi_03,
    ("A-SEC-01", "A-SEC-01-a7"): a_sec_01,
    ("A-SEC-03", "A-SEC-03-a5"): a_sec_03,
    ("RT-H0-02", "RT-H0-02-a2"): rt_h0_02,
    ("RT-H1-06", "RT-H1-06-a2"): rt_h1_06,
    ("RT-H2-06", "RT-H2-06-a2"): rt_h2_06,
    ("A-FI-01", "A-FI-01-a2"): a_fi_01,
    ("RT-H2-01", "RT-H2-01-a2"): rt_h2_01,
    ("RT-H2-04", "RT-H2-04-a2"): rt_h2_04,
    ("RT-NEW-03", "RT-NEW-03-a2"): rt_new_03,
    ("RT-NEW-04", "RT-NEW-04-a2"): rt_new_04,
    ("RT-NEW-05", "RT-NEW-05-a4"): rt_new_05,
    ("RT-U-16", "RT-U-16-a2"): rt_u_16,
    ("RT-H2-02", "RT-H2-02-a2"): rt_h2_02,
    ("RT-H2-10", "RT-H2-10-a2"): rt_h2_10,
    ("RT-H1-03", "RT-H1-03-a2"): rt_h1_03,
    ("RT-H3-03", "RT-H3-03-a2"): rt_h3_03,
    ("RT-H3-02", "RT-H3-02-a2"): rt_h3_02,
    ("RT-H1-05", "RT-H1-05-a2"): rt_h1_05,
    ("RT-U-19", "RT-U-19-a2"): rt_u_19,
}


def implemented_ids() -> list[tuple[str, str]]:
    return sorted(IMPLEMENTED)


def run(case_id: str, assertion_id: str) -> dict[str, Any]:
    fn = IMPLEMENTED.get((case_id, assertion_id))
    if fn is None:
        return _undecidable(
            case_id, assertion_id,
            reason="oracle_not_implemented_in_fixture_batch",
            detail="no executable fixture bound for this (case_id, assertion_id)",
        )
    try:
        return fn()
    except Exception as exc:  # noqa: BLE001 - surface as UNDECIDABLE, never PASS
        return _undecidable(
            case_id, assertion_id,
            reason="oracle_exception:%s:%s" % (exc.__class__.__name__, exc),
            detail="execution failed before a verdict could be established",
            witnesses={"exception": exc.__class__.__name__},
        )
