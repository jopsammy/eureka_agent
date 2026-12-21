#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Instrument self-check runner for the f38-b bench skeleton.

WHAT THIS IS
------------
An **instrument self-check** (器械自检): it proves "the observation actually
happened" on a synthetic fixture trace --

  * the loader actually loaded rows (rows_loaded > 0),
  * every arm was actually dispatched and produced decisions,
  * every materialised record carries all GROUP_CONTRACT §4 fields,
  * deterministic arms satisfy INV-P3 (two-run decision sequences equal),
  * the structural invariant counted <=> persisted and verified holds.

WHAT THIS IS NOT
----------------
It runs **no outcome ablation**.  It computes no coverage@loss, no density
verdict, no "oracle > random/S0" effect, no strategy-effectiveness claim.
``J`` is not frozen (waiting on H2), so no threshold / "九成" / "覆盖率" verdict
is produced.  Every artefact carries the label "器械自检，非产品结论".

Direct execution is acceptable for an instrument self-check but the artefacts are
**non-formal evidence** (rc != product conclusion).  Formal execution would go
through ``tests/_harness/test_entry_adapter.py``.

Time wall: code-level deadline (bounded loops, no long sleep), single run well
within the <=5min / RSS<=1GB resource guard.
"""

from __future__ import annotations

import datetime as _dt
import json
import os
import sys
import time
from typing import Any

try:  # package import when run via -m / test harness
    from . import arms, bench, fixture, trace_loader
except ImportError:  # direct execution: add parent (bench/) to sys.path
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from f38b import arms, bench, fixture, trace_loader  # type: ignore

LABEL = "器械自检，非产品结论"
MAX_RUNTIME_S = 60.0
SELFCHECK_DEADLINE_MSG = "instrument self-check exceeded code-level deadline"


def _utc_stamp() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _project_root() -> str:
    # .../<root>/modules/模块14_崔判官系统/bench/f38b/selfcheck.py -> <root>
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.abspath(os.path.join(here, "..", "..", "..", ".."))


def _check_deadline(start: float) -> None:
    if time.monotonic() - start > MAX_RUNTIME_S:
        raise TimeoutError(SELFCHECK_DEADLINE_MSG)


# ------------------------------------------------------------- checks ----
def _rows_ok(trace: trace_loader.Trace) -> bool:
    return trace.rows_loaded > 0


def _fields_ok(records: list[dict[str, Any]]) -> bool:
    try:
        bench.validate_records(records)
        return True
    except bench.RecordSchemaError:
        return False


def _invp3_equal(seq_a: list[tuple[Any, ...]], seq_b: list[tuple[Any, ...]]) -> bool:
    return seq_a == seq_b


def _counted_ok(records: list[dict[str, Any]]) -> bool:
    for rec in records:
        if bool(rec["counted"]) != (bool(rec["persisted"]) and bool(rec["verified"])):
            return False
    return True


def _rg_case(name: str, green_ok: bool, red_ok: bool) -> dict[str, Any]:
    case_ok = bool(green_ok) and bool(red_ok)
    return {"case": name, "green_ok": bool(green_ok), "red_ok": bool(red_ok),
            "ok": case_ok}


# --------------------------------------------------------------- main ----
def run_selfcheck(out_dir: str | None = None) -> dict[str, Any]:
    start = time.monotonic()
    run_utc = _utc_stamp()
    if out_dir is None:
        out_dir = os.path.join(
            _project_root(), "evidence", "tasks", "f38",
            "f38b_w1_bench_selfcheck_%s" % run_utc,
        )
    os.makedirs(out_dir, exist_ok=True)
    records_dir = os.path.join(out_dir, "records")
    os.makedirs(records_dir, exist_ok=True)

    # 1. Build + write + load the synthetic fixture trace.
    fixture_path = os.path.join(out_dir, "fixture_trace.jsonl")
    fixture_rows_written = fixture.write_fixture(fixture_path)
    trace = trace_loader.load_trace(fixture_path)
    _check_deadline(start)

    # 2. Neutralise a reviewer's fear that the loader silently skipped lines.
    rows_loaded = trace.rows_loaded

    # 3. Drive every arm twice (INV-P3), materialise + validate records.
    fault = arms.FaultPoint(fault_class="crash", inject_seq=13, seed=42)
    k = 3
    b_bytes = 4096
    arm_params = {
        "seed": fault.seed,
        "fault_point": fault,
        "k": k,
        "b_bytes": b_bytes,
    }

    records_per_arm: dict[str, int] = {}
    invp3: dict[str, bool] = {}
    fields_ok_per_arm: dict[str, bool] = {}
    counted_ok_per_arm: dict[str, bool] = {}
    all_records: list[dict[str, Any]] = []
    coverage_values: set[str] = set()

    for arm in arms.ARMS:
        d_a = arms.decide(arm, trace, **arm_params)
        d_b = arms.decide(arm, trace, **arm_params)
        seq_a = bench.decision_sequence(d_a)
        seq_b = bench.decision_sequence(d_b)
        invp3[arm] = _invp3_equal(seq_a, seq_b)
        recs = bench.materialize(trace, arm, d_a)
        fields_ok_per_arm[arm] = _fields_ok(recs)
        counted_ok_per_arm[arm] = _counted_ok(recs)
        records_per_arm[arm] = len(recs)
        for rec in recs:
            coverage_values.add(rec["coverage"])
        all_records.extend(recs)
        # persist per-arm records as evidence (instrument-selfcheck only)
        with open(os.path.join(records_dir, "%s.jsonl" % arm), "w",
                  encoding="utf-8") as fh:
            for rec in recs:
                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
        _check_deadline(start)

    # 4. Red/green pairs (prove each check can actually go red).
    empty_trace = trace_loader.load_trace_lines([])
    mutated_first = dict(all_records[0])
    mutated_first.pop("trigger_id", None)
    # Two genuine runs (green) vs one perturbed run (red).
    seq_run1 = bench.decision_sequence(arms.decide("S2", trace, **arm_params))
    seq_run2 = bench.decision_sequence(arms.decide("S2", trace, **arm_params))
    seq_perturbed = list(seq_run1)
    if seq_perturbed:
        tup = list(seq_perturbed[-1])
        tup[4] = not bool(tup[4])  # flip emit -> must break equality
        seq_perturbed[-1] = tuple(tup)
    counted_bad = [dict(all_records[0])]
    counted_bad[0]["counted"] = True
    counted_bad[0]["persisted"] = False

    redgreen = [
        _rg_case("rows_loaded>0", _rows_ok(trace), not _rows_ok(empty_trace)),
        _rg_case("§4_fields_complete", _fields_ok(all_records),
                 not _fields_ok([mutated_first])),
        _rg_case("INV-P3_two_run_equal", _invp3_equal(seq_run1, seq_run2),
                 not _invp3_equal(seq_run1, seq_perturbed)),
        _rg_case("counted<=>persisted^verified", _counted_ok(all_records),
                 not _counted_ok(counted_bad)),
    ]
    redgreen_ok = all(case["ok"] for case in redgreen)

    observed = {
        "trace_rows_written": fixture_rows_written,
        "trace_rows_loaded": rows_loaded,
        "windows": len(trace.windows),
        "steps": trace.step_count,
        "sessions": trace.sessions,
        "arms_run": list(arms.ARMS),
        "records_per_arm": records_per_arm,
        "total_records": len(all_records),
        "required_fields_present_all": all(fields_ok_per_arm.values()),
        "required_fields": list(bench.REQUIRED_FIELDS),
        "invp3_two_run_equal": invp3,
        "counted_invariant_ok_all": all(counted_ok_per_arm.values()),
        "coverage_values_seen": sorted(coverage_values),
        "fault_point": {
            "fault_class": fault.fault_class,
            "inject_seq": fault.inject_seq,
            "seed": fault.seed,
        },
        "params": {"k": k, "b_bytes": b_bytes},
    }

    # Instrument verdicts: only about the machinery, never a product conclusion.
    machinery_ok = (
        rows_loaded > 0
        and fixture_rows_written == rows_loaded
        and all(v > 0 for v in records_per_arm.values())
        and all(fields_ok_per_arm.values())
        and all(counted_ok_per_arm.values())
        and all(invp3.values())
        and redgreen_ok
    )
    selfcheck_status = "SELFCHECK_OK" if machinery_ok else "SELFCHECK_FAIL"

    report = {
        "label": LABEL,
        "disclaimer": (
            "器械自检，非产品结论。This run only proves the bench instrument "
            "can load a trace, dispatch arms, and emit §4-complete records on a "
            "synthetic fixture. It runs NO outcome ablation and produces NO "
            "product red/green, no coverage@loss, no density/effect verdict. "
            "rc != product conclusion. J is not frozen (pending H2)."
        ),
        "schema_version": trace_loader.SCHEMA_VERSION,
        "selfcheck_status": selfcheck_status,
        "product_conclusion": "NOT_RUN",
        "claim_level": "instrument-only",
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
            "any outcome ablation (S0/S1/S2/oracle/random coverage comparison)",
            "coverage@loss / C_d / Wilson lower bound",
            "oracle > random/S0 effect (hard criterion is a phase-3 execution item)",
            "6-class fault injection outcomes (crash/write_interrupt/"
            "storage_window/silent_corruption/event_loss/total_loss)",
            "density / cost thresholds (J not frozen, H2 pending)",
            "product-path wiring (cui/core untouched)",
        ],
        "residual": [
            "Fault injection is DESIGN-ONLY here; the injection engine and the "
            "6-class must-protect outcomes are phase-3 execution items.",
            "S1 is bench-simulated (producer not_wired); the real five-timepoint "
            "mapping is a Wave-2 wiring item.",
            "persisted/verified are wired structurally to emitted in this "
            "skeleton; crash/corruption divergence is not exercised.",
            "S3 randomised arm is not built (R0 randomisation off; propensity "
            "must stay null).",
            "Any formal execution must go through "
            "tests/_harness/test_entry_adapter.py.",
        ],
        "ledger": {
            "S0": "one window_close decision per window",
            "S1": "one fixed-point decision per window (bench-simulated)",
            "S2": "every k tool events / every B bytes",
            "oracle": "idealised full density (every step) + pre-fault safe point",
            "random": "same density as S2, seeded uniform sample",
        },
    }

    with open(os.path.join(out_dir, "selfcheck_report.json"), "w",
              encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)

    _write_summary(out_dir, report)
    _check_deadline(start)
    return report


def _write_summary(out_dir: str, report: dict[str, Any]) -> None:
    obs = report["observed"]
    lines = [
        "# f38-b W1-B 实验台器械自检（非产品结论）",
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
        "| sessions | %s |" % ", ".join(obs["sessions"]),
        "| arms 实际分派 | %s |" % ", ".join(obs["arms_run"]),
        "| 记录总数 | %s |" % obs["total_records"],
        "| §4 必备字段齐备 | %s |" % obs["required_fields_present_all"],
        "| counted<=>persisted^verified | %s |" % obs["counted_invariant_ok_all"],
        "| 观测到的 coverage 值 | %s |" % ", ".join(obs["coverage_values_seen"]),
        "",
        "### 每臂记录数",
        "",
        "| arm | records | INV-P3 两跑相等 |",
        "|---|---:|---|",
    ]
    for arm in obs["arms_run"]:
        lines.append(
            "| %s | %d | %s |"
            % (arm, obs["records_per_arm"][arm], obs["invp3_two_run_equal"][arm])
        )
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
    lines += [
        "",
        "## 明确未跑（不得当产品结论）",
        "",
    ]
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
    print("trace_rows_loaded=%d windows=%d steps=%d" %
          (obs["trace_rows_loaded"], obs["windows"], obs["steps"]))
    print("arms_run=%s" % ",".join(obs["arms_run"]))
    print("records_per_arm=%s" % json.dumps(obs["records_per_arm"], ensure_ascii=False))
    print("required_fields_present_all=%s" % obs["required_fields_present_all"])
    print("invp3_two_run_equal=%s" % json.dumps(obs["invp3_two_run_equal"], ensure_ascii=False))
    print("out_dir=%s" % report["run_meta"]["out_dir"])
    return 0 if report["selfcheck_status"] == "SELFCHECK_OK" else 1


if __name__ == "__main__":
    sys.exit(main())
