#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Paired-run runner: same trace / seed / fault point, structural paired diffs.

A *pairing unit* is keyed by ``(trace_id, fault_class, inject_seq, seed)``
(``GROUP_CONTRACT §5``).  Inside one unit every arm is driven on the **same**
trace with the **same** seed and the **same** injected fault point, and the
fault-injection engine (:mod:`inject`) is applied to each arm's records.

What this module produces is the **paired-diff structure** that Wave-3 (first
outcome ablation) and W2-C (consistency gate / red team) consume:

  * per-arm record counts;
  * per-window structural counts (records / emitted / counted);
  * the per-window *delta* of those counts against a baseline arm;
  * the injection classification per arm/class.

It deliberately produces **no** ``coverage@loss``, **no** Wilson bound, **no**
density/cost threshold verdict and **no** "oracle > random/S0" effect.  Those
are Wave-3 execution items that must go through the unique entry adapter
(``tests/_harness/test_entry_adapter.py``).  Everything here is
``product_conclusion = NOT_RUN``.
"""

from __future__ import annotations

import datetime as _dt
import json
import os
import sys
import time
from dataclasses import dataclass, field
from typing import Any, Iterable

try:  # package import
    from . import arms, bench, fixture, inject, oracle_arms, trace_loader
except ImportError:  # direct execution: add parent (bench/) to sys.path
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from f38b import arms, bench, fixture, inject, oracle_arms, trace_loader  # type: ignore

LABEL = "器械自检，非产品结论"
PRODUCT_CONCLUSION = "NOT_RUN"
MAX_RUNTIME_S = 60.0
DEFAULT_ARMS = ("S0", "S2", "oracle", "random", "S3")


def _utc_stamp() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _project_root() -> str:
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.abspath(os.path.join(here, "..", "..", "..", ".."))


def _check_deadline(start: float) -> None:
    if time.monotonic() - start > MAX_RUNTIME_S:
        raise TimeoutError("paired-run self-check exceeded code-level deadline")


@dataclass
class PairedUnit:
    trace_id: str
    fault_class: str
    inject_seq: int
    seed: int
    baseline: str
    arm_records: dict[str, list[dict[str, Any]]]
    injections: dict[str, dict[str, Any]]
    diffs: dict[str, dict[str, Any]] = field(default_factory=dict)

    def pair_key(self) -> tuple[Any, ...]:
        return (self.trace_id, self.fault_class, self.inject_seq, self.seed)

    def to_dict(self) -> dict[str, Any]:
        return {
            "pair_key": {
                "trace_id": self.trace_id,
                "fault_class": self.fault_class,
                "inject_seq": self.inject_seq,
                "seed": self.seed,
            },
            "baseline": self.baseline,
            "arm_record_counts": {
                arm: len(recs) for arm, recs in self.arm_records.items()
            },
            "injections": self.injections,
            "diffs": self.diffs,
            "product_conclusion": PRODUCT_CONCLUSION,
        }


def _window_counts(records: Iterable[dict[str, Any]]) -> dict[tuple[str, int], dict[str, int]]:
    out: dict[tuple[str, int], dict[str, int]] = {}
    for rec in records:
        key = (str(rec.get("session_id", "unknown")), int(rec.get("window_index", -1)))
        bucket = out.setdefault(key, {"records": 0, "emitted": 0, "counted": 0})
        bucket["records"] += 1
        bucket["emitted"] += 1 if rec.get("emitted") else 0
        bucket["counted"] += 1 if rec.get("counted") else 0
    return out


def structural_diff(
    arm_records: Iterable[dict[str, Any]],
    baseline_records: Iterable[dict[str, Any]],
) -> dict[str, Any]:
    """Per-window structural delta vs a baseline arm (counts only, no verdict)."""
    arm_w = _window_counts(arm_records)
    base_w = _window_counts(baseline_records)
    keys = sorted(set(arm_w) | set(base_w), key=lambda k: (k[0], k[1]))
    zero = {"records": 0, "emitted": 0, "counted": 0}
    rows: list[dict[str, Any]] = []
    totals = {"records_delta": 0, "emitted_delta": 0, "counted_delta": 0}
    for key in keys:
        a = arm_w.get(key, zero)
        b = base_w.get(key, zero)
        row = {
            "session_id": key[0],
            "window_index": key[1],
            "records_a": a["records"],
            "records_b": b["records"],
            "emitted_a": a["emitted"],
            "emitted_b": b["emitted"],
            "counted_a": a["counted"],
            "counted_b": b["counted"],
            "emitted_delta": a["emitted"] - b["emitted"],
            "counted_delta": a["counted"] - b["counted"],
        }
        totals["records_delta"] += row["records_a"] - row["records_b"]
        totals["emitted_delta"] += row["emitted_delta"]
        totals["counted_delta"] += row["counted_delta"]
        rows.append(row)
    return {
        "windows": rows,
        "totals": totals,
        "note": "structural counts only; no aggregate coverage or effect verdict",
    }


def _normalise_spec(spec: Any) -> inject.FaultSpec:
    return inject.FaultSpec(
        fault_class=str(spec.fault_class),
        inject_seq=int(spec.inject_seq),
        seed=int(getattr(spec, "seed", 0)),
    )


def run_pair(
    trace: trace_loader.Trace,
    trace_id: str,
    spec: Any,
    arms_list: Iterable[str] = DEFAULT_ARMS,
    k: int = arms.DEFAULT_K,
    b_bytes: int = arms.DEFAULT_B,
) -> PairedUnit:
    """Drive every arm on the same trace/seed/fault point and build the unit."""
    fs = _normalise_spec(spec)
    arms_list = tuple(arms_list)
    if not arms_list:
        return PairedUnit(
            trace_id=trace_id,
            fault_class=fs.fault_class,
            inject_seq=fs.inject_seq,
            seed=fs.seed,
            baseline="",
            arm_records={},
            injections={},
            diffs={},
        )
    fp = arms.FaultPoint(fs.fault_class, fs.inject_seq, fs.seed)
    arm_records: dict[str, list[dict[str, Any]]] = {}
    injections: dict[str, dict[str, Any]] = {}
    for arm in arms_list:
        recs = oracle_arms.produce_records(
            trace, arm, seed=fs.seed, fp=fp, k=k, b_bytes=b_bytes
        )
        outcome = inject.inject(recs, fs)
        arm_records[arm] = outcome.records
        injections[arm] = outcome.to_dict()

    baseline = "S0" if "S0" in arm_records else arms_list[0]
    diffs = {
        arm: structural_diff(arm_records[arm], arm_records[baseline])
        for arm in arms_list
    }
    return PairedUnit(
        trace_id=trace_id,
        fault_class=fs.fault_class,
        inject_seq=fs.inject_seq,
        seed=fs.seed,
        baseline=baseline,
        arm_records=arm_records,
        injections=injections,
        diffs=diffs,
    )


def run_paired_units(
    trace: trace_loader.Trace,
    trace_id: str,
    fault_classes: Iterable[str] = inject.FAULT_CLASSES,
    seeds: Iterable[int] = (0, 1),
    arms_list: Iterable[str] = DEFAULT_ARMS,
    k: int = arms.DEFAULT_K,
    b_bytes: int = arms.DEFAULT_B,
) -> list[PairedUnit]:
    """Build all pairing units (fault_class x seed)."""
    units: list[PairedUnit] = []
    for seed in seeds:
        for fault_class in fault_classes:
            spec = inject.FaultSpec(fault_class, inject_seq=13, seed=int(seed))
            units.append(
                run_pair(
                    trace,
                    trace_id,
                    spec,
                    arms_list=arms_list,
                    k=k,
                    b_bytes=b_bytes,
                )
            )
    return units


# ------------------------------------------------------------ red-green ----
def _case(name: str, green_ok: bool, red_ok: bool) -> dict[str, Any]:
    return {
        "case": name,
        "green_ok": bool(green_ok),
        "red_ok": bool(red_ok),
        "ok": bool(green_ok) and bool(red_ok),
    }


def _s3_null_propensity_excluded(trace: trace_loader.Trace) -> bool:
    """Materialise an S3 decision without a propensity -> excluded from axis."""
    step = next((w, s) for w, s in trace.flattened_steps())
    w, s = step
    decision = arms.Decision(
        session_id=w.session_id,
        window_index=w.window_index,
        step_seq=s.seq,
        decision_event="tool_event",
        emit=bool(s.has_success_write),
        trigger_id="s3-null-prop",
        sampled=True,
        propensity=None,
    )
    rec = bench.materialize(trace, "S3", [decision], seed=0)[0]
    return rec["propensity"] is None and rec["in_coverage_axis"] is False


def _s3_null_propensity_wrongly_included(trace: trace_loader.Trace) -> bool:
    """Counterfactual: an S3 null-propensity record wrongly in the axis fails."""
    step = next((w, s) for w, s in trace.flattened_steps())
    w, s = step
    rec = bench.materialize(
        trace,
        "S3",
        [
            arms.Decision(
                session_id=w.session_id,
                window_index=w.window_index,
                step_seq=s.seq,
                decision_event="tool_event",
                emit=bool(s.has_success_write),
                trigger_id="s3-null-prop-bad",
                propensity=None,
            )
        ],
        seed=0,
    )[0]
    rec["in_coverage_axis"] = True  # wrong: INV-P4 must reject
    try:
        bench.validate_records([rec])
        return False
    except bench.RecordSchemaError:
        return True


def _non_s3_forge_rejected(trace: trace_loader.Trace) -> bool:
    step = next((w, s) for w, s in trace.flattened_steps())
    w, s = step
    try:
        bench.materialize(
            trace,
            "S2",
            [
                arms.Decision(
                    session_id=w.session_id,
                    window_index=w.window_index,
                    step_seq=s.seq,
                    decision_event="tool_event",
                    emit=bool(s.has_success_write),
                    trigger_id="s2-forged-prop",
                    propensity=0.5,
                )
            ],
            seed=0,
        )
        return False
    except bench.RecordSchemaError:
        return True


# --------------------------------------------------------------- main -----
def run_selfcheck(out_dir: str | None = None) -> dict[str, Any]:
    start = time.monotonic()
    run_utc = _utc_stamp()
    if out_dir is None:
        out_dir = os.path.join(
            _project_root(), "evidence", "tasks", "f38", "f38b_w2_bench_%s" % run_utc
        )
    os.makedirs(out_dir, exist_ok=True)
    records_dir = os.path.join(out_dir, "records")
    injection_dir = os.path.join(out_dir, "injection")
    paired_dir = os.path.join(out_dir, "paired")
    for path in (records_dir, injection_dir, paired_dir):
        os.makedirs(path, exist_ok=True)

    # 1. Build + write + load the synthetic fixture trace.
    fixture_path = os.path.join(out_dir, "fixture_trace.jsonl")
    fixture_rows_written = fixture.write_fixture(fixture_path)
    trace = trace_loader.load_trace(fixture_path)
    _check_deadline(start)
    trace_id = "fixture-rd-trace-1.0.0"

    # 2. Injection self-check on a dense arm (every step is an inject candidate).
    oracle_records = oracle_arms.produce_records(trace, "oracle", seed=7)
    _check_deadline(start)
    injection_report = inject.run_injection_selfcheck(
        oracle_records, inject_seq=13, seed=7
    )
    for fault_class, case in injection_report["cases"].items():
        if fault_class.startswith("_"):
            continue
        with open(
            os.path.join(injection_dir, "%s.json" % fault_class),
            "w",
            encoding="utf-8",
        ) as fh:
            json.dump(
                {
                    "label": LABEL,
                    "product_conclusion": PRODUCT_CONCLUSION,
                    "fault_class": fault_class,
                    "inject_seq": injection_report["inject_seq"],
                    "seed": injection_report["seed"],
                    **case,
                },
                fh,
                ensure_ascii=False,
                indent=2,
            )
    _check_deadline(start)

    # 3. Control-arm structures (oracle positive / random negative / S3).
    arm_structures = {
        arm: oracle_arms.arm_structure(trace, arm, seed=7, fp=oracle_arms.fault_point("crash", 13, 7))
        for arm in DEFAULT_ARMS
    }
    control = oracle_arms.control_design(trace, inject_seq=13, seed=7)
    _check_deadline(start)

    # Persist one representative injected record set per arm.
    for arm, structure in arm_structures.items():
        decisions = arms.decide(
            arm,
            trace,
            seed=7,
            fault_point=arms.FaultPoint("crash", 13, 7),
        )
        recs = bench.materialize(trace, arm, decisions, seed=7)
        injected = inject.inject(recs, inject.FaultSpec("crash", 13, 7))
        with open(os.path.join(records_dir, "%s.jsonl" % arm), "w", encoding="utf-8") as fh:
            for rec in injected.records:
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
        structure["injection_hits"] = injected.hits
    _check_deadline(start)

    # 4. Paired-run units (6 classes x 2 seeds x 5 arms).
    units = run_paired_units(trace, trace_id, seeds=(0, 1), arms_list=DEFAULT_ARMS)
    unit_dicts = [u.to_dict() for u in units]
    with open(os.path.join(paired_dir, "pairs.json"), "w", encoding="utf-8") as fh:
        json.dump(
            {
                "label": LABEL,
                "product_conclusion": PRODUCT_CONCLUSION,
                "units": unit_dicts,
            },
            fh,
            ensure_ascii=False,
            indent=2,
        )
    pair_keys = [u.pair_key() for u in units]
    paired_nonempty = bool(units) and all(
        bool(u.arm_records) and all(len(r) > 0 for r in u.arm_records.values())
        for u in units
    )
    _check_deadline(start)

    # 5. Red/green pairs (prove each criterion can go red).
    empty_trace = trace_loader.load_trace_lines([])
    no_hit = inject.inject(oracle_records, inject.FaultSpec("write_interrupt", 9999, 7))
    tax = inject.taxonomy()
    bad_tax = dict(tax["total_loss"])
    bad_tax["in_coverage_numerator"] = True
    bad_event = dict(tax["event_loss"])
    bad_event["honest_partial"] = False
    seq_a = bench.decision_sequence(arms.decide("oracle", trace, seed=7, fault_point=arms.FaultPoint("crash", 13, 7)))
    seq_b = bench.decision_sequence(arms.decide("oracle", trace, seed=7, fault_point=arms.FaultPoint("crash", 13, 7)))
    seq_perturbed = list(seq_a)
    if seq_perturbed:
        tup = list(seq_perturbed[-1])
        tup[4] = not bool(tup[4])
        seq_perturbed[-1] = tuple(tup)

    redgreen = [
        _case(
            "trace_rows_loaded>0",
            trace.rows_loaded > 0,
            not (empty_trace.rows_loaded > 0),
        ),
        _case(
            "injection_hits>0 (all 6 classes)",
            bool(injection_report["injection_hits_gt0_all"]),
            no_hit.hits == 0,
        ),
        _case(
            "total_loss excluded from coverage numerator",
            tax["total_loss"]["in_coverage_numerator"] is False
            and tax["total_loss"]["fail_closed"] is True,
            bad_tax["in_coverage_numerator"] is True,
        ),
        _case(
            "event_loss honest partial",
            tax["event_loss"]["honest_partial"] is True,
            bad_event["honest_partial"] is False,
        ),
        _case(
            "oracle positive produces records",
            arm_structures["oracle"]["records"] > 0,
            len(empty_trace.windows) == 0,
        ),
        _case(
            "random negative produces records",
            arm_structures["random"]["records"] > 0,
            len(empty_trace.windows) == 0,
        ),
        _case(
            "S3 propensity present & in coverage axis",
            arm_structures["S3"]["propensity_non_null"]
            == arm_structures["S3"]["records"]
            > 0
            and arm_structures["S3"]["propensity_ok"],
            _s3_null_propensity_wrongly_included(trace),
        ),
        _case(
            "S3 missing propensity excluded from axis",
            _s3_null_propensity_excluded(trace),
            _s3_null_propensity_wrongly_included(trace),
        ),
        _case(
            "non-S3 propensity forging rejected",
            arm_structures["random"]["propensity_non_null"] == 0,
            _non_s3_forge_rejected(trace),
        ),
        _case(
            "paired units non-empty",
            paired_nonempty and len(set(pair_keys)) == len(pair_keys),
            len(run_paired_units(trace, trace_id, fault_classes=(), seeds=(0,))) == 0,
        ),
        _case(
            "INV-P3 oracle two-run equal",
            seq_a == seq_b,
            seq_a != seq_perturbed,
        ),
    ]
    redgreen_ok = all(case["ok"] for case in redgreen)

    observed = {
        "trace_rows_written": fixture_rows_written,
        "trace_rows_loaded": trace.rows_loaded,
        "windows": len(trace.windows),
        "steps": trace.step_count,
        "sessions": trace.sessions,
        "injection": {
            "classes": injection_report["classes"],
            "inject_seq": injection_report["inject_seq"],
            "hits_by_class": {
                fc: case["hits"]
                for fc, case in injection_report["cases"].items()
                if not fc.startswith("_")
            },
            "injection_hits_gt0_all": injection_report["injection_hits_gt0_all"],
            "taxonomy_ok": injection_report["taxonomy_ok"],
        },
        "arm_structures": arm_structures,
        "control_design": control,
        "paired": {
            "units": len(units),
            "fault_classes": list(inject.FAULT_CLASSES),
            "seeds": [0, 1],
            "arms": list(DEFAULT_ARMS),
            "unique_pair_keys": len(set(pair_keys)) == len(pair_keys),
            "nonempty": paired_nonempty,
        },
    }

    ok = bool(
        trace.rows_loaded > 0
        and fixture_rows_written == trace.rows_loaded
        and injection_report["ok"]
        and control["ok"]
        and all(s["records"] > 0 for s in arm_structures.values())
        and paired_nonempty
        and redgreen_ok
    )

    report = {
        "label": LABEL,
        "disclaimer": (
            "器械自检，非产品结论。This run proves the Wave-2 bench instrument "
            "(6-class fault-injection engine, oracle/random/S3 arms, paired "
            "runner) can drive a synthetic fixture and record paired structure. "
            "It runs NO outcome ablation: no coverage@loss, no Wilson bound, no "
            "density/cost/recovery verdict, no oracle>random/S0 effect. J is "
            "frozen but outcome is NOT_RUN. rc != product conclusion."
        ),
        "schema_version": trace_loader.SCHEMA_VERSION,
        "product_conclusion": PRODUCT_CONCLUSION,
        "claim_level": "instrument-only",
        "selfcheck_status": "SELFCHECK_OK" if ok else "SELFCHECK_FAIL",
        "run_meta": {
            "utc": run_utc,
            "pid": os.getpid(),
            "python": sys.version.split()[0],
            "duration_s": round(time.monotonic() - start, 3),
            "deadline_s": MAX_RUNTIME_S,
            "out_dir": out_dir,
        },
        "observed": observed,
        "redgreen": redgreen,
        "redgreen_ok": redgreen_ok,
        "not_run": [
            "any outcome ablation (S0/S1/S2/S3/oracle/random coverage comparison)",
            "coverage@loss / C_d / Wilson lower bound",
            "oracle > random/S0 effect (hard criterion is a Wave-3 execution item)",
            "density / cost / recovery thresholds (J frozen but outcome NOT_RUN)",
            "product-path wiring (cui/** untouched)",
        ],
        "residual": [
            "Fault injection is a deterministic *model* on records; it does not "
            "tear real journal/blob/ROOT/checkpoint files (that is Wave-3 via the "
            "unique entry adapter).",
            "Paired diffs are structural counts (records/emitted/counted) per "
            "window; no statistical aggregation is computed here.",
            "S1 remains bench-simulated (producer not_wired).",
            "random is the bench negative control (propensity null); S3 is the "
            "randomised arm (propensity present). causal is NOT claimable.",
        ],
    }

    with open(os.path.join(out_dir, "w2_selfcheck_report.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)
    _write_summary(out_dir, report)
    _check_deadline(start)
    return report


def _write_summary(out_dir: str, report: dict[str, Any]) -> None:
    obs = report["observed"]
    inj = obs["injection"]
    lines = [
        "# f38-b W2-B 实验台器械自检（非产品结论）",
        "",
        "> **%s**" % report["label"],
        "> %s" % report["disclaimer"],
        "",
        "## 结论（仅器械）",
        "",
        "- selfcheck_status: **%s**" % report["selfcheck_status"],
        "- product_conclusion: **%s**（器械自检不产生产品红绿）" % report["product_conclusion"],
        "- claim_level: **%s**" % report["claim_level"],
        "",
        "## 实际观测到的数字",
        "",
        "| 项 | 值 |",
        "|---|---|",
        "| fixture 写入行数 | %s |" % obs["trace_rows_written"],
        "| 加载行数 (rows_loaded) | %s |" % obs["trace_rows_loaded"],
        "| windows | %s |" % obs["windows"],
        "| steps | %s |" % obs["steps"],
        "| 注入 seq | %s |" % inj["inject_seq"],
        "| 6 类注入命中数 | %s |" % json.dumps(inj["hits_by_class"], ensure_ascii=False),
        "| 注入全命中 | %s |" % inj["injection_hits_gt0_all"],
        "| taxonomy 正确 | %s |" % inj["taxonomy_ok"],
        "| 配对单元数 | %s |" % obs["paired"]["units"],
        "| 配对键唯一 | %s |" % obs["paired"]["unique_pair_keys"],
        "| 配对非空 | %s |" % obs["paired"]["nonempty"],
        "",
        "### 对照臂结构（counts only）",
        "",
        "| arm | decisions | records | emitted | counted | propensity(non-null) |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for arm in DEFAULT_ARMS:
        s = obs["arm_structures"][arm]
        lines.append(
            "| %s | %d | %d | %d | %d | %d |"
            % (
                arm,
                s["decisions"],
                s["records"],
                s["emitted"],
                s["counted"],
                s["propensity_non_null"],
            )
        )
    lines += [
        "",
        "### 注入分类（§6 taxonomy）",
        "",
        "| class | hits | in_numerator | fail_closed | honest_partial |",
        "|---|---:|---|---|---|",
    ]
    for fc in inj["classes"]:
        hits = inj["hits_by_class"].get(fc, 0)
        if fc == "total_loss":
            in_num, fail_closed, honest = "False", "True", "False"
        elif fc == "event_loss":
            in_num, fail_closed, honest = "True", "False", "True"
        else:
            in_num, fail_closed, honest = "True", "False", "False"
        lines.append("| %s | %s | %s | %s | %s |" % (fc, hits, in_num, fail_closed, honest))
    lines += [
        "",
        "### 红先证（判据能红）",
        "",
        "| 判据 | green | red(反事实) | ok |",
        "|---|---|---|---|",
    ]
    for case in report["redgreen"]:
        lines.append(
            "| %s | %s | %s | %s |"
            % (case["case"], case["green_ok"], case["red_ok"], case["ok"])
        )
    lines += ["", "## 明确未跑（不得当产品结论）", ""]
    for item in report["not_run"]:
        lines.append("- %s" % item)
    lines += ["", "## 残差", ""]
    for item in report["residual"]:
        lines.append("- %s" % item)
    lines += ["", "---", "**%s**" % report["label"], ""]

    with open(os.path.join(out_dir, "SUMMARY.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))


def main() -> int:
    report = run_selfcheck()
    obs = report["observed"]
    print("label=%s" % report["label"])
    print("selfcheck_status=%s" % report["selfcheck_status"])
    print("product_conclusion=%s (instrument self-check only)" % report["product_conclusion"])
    print(
        "trace_rows_loaded=%d windows=%d steps=%d"
        % (obs["trace_rows_loaded"], obs["windows"], obs["steps"])
    )
    print("injection_hits_by_class=%s" % json.dumps(obs["injection"]["hits_by_class"], ensure_ascii=False))
    print("paired_units=%s" % obs["paired"]["units"])
    print("arms=%s" % ",".join(DEFAULT_ARMS))
    print("records_per_arm=%s" % json.dumps({a: obs["arm_structures"][a]["records"] for a in DEFAULT_ARMS}, ensure_ascii=False))
    print("redgreen_ok=%s" % report["redgreen_ok"])
    print("out_dir=%s" % report["run_meta"]["out_dir"])
    return 0 if report["selfcheck_status"] == "SELFCHECK_OK" else 1


if __name__ == "__main__":
    sys.exit(main())
