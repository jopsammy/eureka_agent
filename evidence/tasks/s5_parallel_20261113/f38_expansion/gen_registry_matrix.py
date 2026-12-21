#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""E1 / S5-PARALLEL: independent registry re-derivation for f38 (static only).

Read-only over:
  .trae/specs/f38-cui-panguan-system/scenarios/oracles/registry.py (registry 正本)
  modules/模块14_崔判官系统/evidence/oracle/**  (fixtures + _probes)

Writes (to --out-dir):
  registry_matrix.json  84 rows: phase/fixture_ready/verdict/evidence|probe/missing_clauses
  probe_digest.json     compact digest of every _probes/*.json (for expandable analysis)

No live / no dev / no CDP / no 550k / no product-code write.
Code-level walls: whole deadline 90s, step deadline 30s, stall via PROGRESS heartbeat.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
import time

import e1_classify

START = time.monotonic()
WHOLE_DEADLINE_S = 90.0
STEP_DEADLINE_S = 30.0

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
REGISTRY_PATH = os.path.join(
    PROJECT_ROOT, ".trae", "specs", "f38-cui-panguan-system", "scenarios", "oracles", "registry.py")
DEFAULT_EVIDENCE = os.path.join(
    PROJECT_ROOT, "modules", "模块14_崔判官系统", "evidence", "oracle")


def _progress(tag: str, **kw) -> None:
    path = os.environ.get("TEST_WALL_PROGRESS_FILE")
    line = "PROGRESS " + json.dumps(
        dict({"tag": tag, "elapsed_s": round(time.monotonic() - START, 3)}, **kw),
        ensure_ascii=False)
    if path:
        try:
            with open(path, "a", encoding="utf-8") as fh:
                fh.write(line + "\n")
                fh.flush()
        except OSError:
            pass
    print(line, flush=True)


def _check_wall(step_label: str, step_start: float) -> None:
    now = time.monotonic()
    if now - START > WHOLE_DEADLINE_S:
        raise RuntimeError("STALL/whole_deadline_exceeded at %s (%.1fs)" % (step_label, now - START))
    if now - step_start > STEP_DEADLINE_S:
        raise RuntimeError("STALL/step_deadline_exceeded at %s (%.1fs)" % (step_label, now - step_start))


def _load_registry_module(path: str):
    spec = importlib.util.spec_from_file_location("f38_registry_e1", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("registry_spec_invalid:%s" % path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _load_probes(evidence_root: str) -> dict:
    out = {}
    pdir = os.path.join(evidence_root, "_probes")
    if not os.path.isdir(pdir):
        return out
    for name in sorted(os.listdir(pdir)):
        if not name.endswith(".json"):
            continue
        p = os.path.join(pdir, name)
        with open(p, "r", encoding="utf-8") as fh:
            obj = json.load(fh)
        cid = obj.get("case_id") or name[:-5]
        sc = obj.get("selfcheck") or {}
        wit = sc.get("witness") or {}
        out[cid] = {
            "case_id": cid,
            "assertion_id": obj.get("assertion_id"),
            "path": p,
            "status": obj.get("status"),
            "reason": obj.get("reason"),
            "missing_clauses": obj.get("missing_clauses") or [],
            "oracle_clauses": obj.get("oracle_clauses") or [],
            "clause_status": obj.get("clause_status") or obj.get("clause_eval") or {},
            "detail": obj.get("detail"),
            "observation_occurred": bool(sc.get("observation_occurred")),
            "witness_functions": wit.get("functions") or [],
            "witness_counts": wit.get("counts") or {},
            "instrument_ok": wit.get("instrument_ok"),
            "probe_only": obj.get("probe_only"),
        }
    return out


def _class_counts(rows) -> dict:
    out = {}
    for r in rows:
        k = r.get("unlock_condition_class")
        if k:
            out[k] = out.get(k, 0) + 1
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--evidence-root", default=DEFAULT_EVIDENCE)
    args = ap.parse_args(argv)
    out_dir = os.path.abspath(args.out_dir)
    os.makedirs(out_dir, exist_ok=True)
    ev_root = os.path.abspath(args.evidence_root)

    t0 = time.monotonic()
    _progress("load_registry")
    mod = _load_registry_module(REGISTRY_PATH)
    reg = mod.load_registry(evidence_root=ev_root)
    validate = reg.validate()
    _check_wall("load_registry", t0)

    t0 = time.monotonic()
    probes = _load_probes(ev_root)
    _check_wall("load_probes", t0)

    rows = []
    counts = {}
    phase_ready = {}
    problems = []
    for i, e in enumerate(reg.entries()):
        t0 = time.monotonic()
        case = {"case_id": e["case_id"]}
        assertion = {"id": e["assertion_id"], "check": "external"}
        res = reg.evaluate(case, assertion, {"evidence_dir": ev_root})
        status = res.get("status")
        counts[status] = counts.get(status, 0) + 1
        ready, fpath = reg.fixture_ready(e)
        probe = probes.get(e["case_id"])
        phase_ready.setdefault(e["phase"], {"fixture_ready": 0, "total": 0})
        phase_ready[e["phase"]]["total"] += 1
        if ready:
            phase_ready[e["phase"]]["fixture_ready"] += 1
        unlock = "ready" if ready else e1_classify.class_of(e["case_id"], e["phase"])
        if not ready and unlock is None:
            problems.append("unclassified_unlock:%s" % e["case_id"])
        rows.append({
            "case_id": e["case_id"],
            "assertion_id": e["assertion_id"],
            "phase": e["phase"],
            "kind": e["kind"],
            "fixture_ready": bool(ready),
            "verdict": status,
            "reason": res.get("reason", ""),
            "pair_ok": res.get("pair_ok"),
            "evidence_path": fpath if ready else None,
            "probe_path": (probe or {}).get("path"),
            "missing_clauses": (probe or {}).get("missing_clauses", []),
            "unlock_condition_class": unlock,
            "probe_status": (probe or {}).get("status"),
            "probe_observation_occurred": (probe or {}).get("observation_occurred"),
            "green_passed": (res.get("green") or {}).get("passed"),
            "red_passed": (res.get("red") or {}).get("passed"),
            "selfcheck": res.get("selfcheck") or {},
        })
        if i % 10 == 0:
            _progress("evaluated", done=i + 1, total=len(reg.entries()))
        _check_wall("evaluate:%s" % e["case_id"], t0)

    fixture_ready = sum(1 for r in rows if r["fixture_ready"])
    probe_rows = [r for r in rows if not r["fixture_ready"] and r["probe_path"]]
    matrix = {
        "generated_by": "test_reports/s5_parallel_20261113/f38_expansion/gen_registry_matrix.py",
        "lab_role": "E1 (S5-PARALLEL) independent re-derivation; upstream numbers are claims, not baselines",
        "registry_path": REGISTRY_PATH,
        "evidence_root": ev_root,
        "registry_version": getattr(mod, "REGISTRY_VERSION", None),
        "validate": validate,
        "total": len(rows),
        "by_phase": validate.get("phases"),
        "phase_fixture_ready": phase_ready,
        "fixture_ready": fixture_ready,
        "probe_count": len(probe_rows),
        "verdict_counts": counts,
        "unlock_class_counts": _class_counts(rows),
        "problems": problems,
        "live_kind_total": sum(1 for r in rows if r["kind"] == "live"),
        "rows": rows,
    }
    with open(os.path.join(out_dir, "registry_matrix.json"), "w", encoding="utf-8") as fh:
        json.dump(matrix, fh, ensure_ascii=False, indent=2)

    with open(os.path.join(out_dir, "probe_digest.json"), "w", encoding="utf-8") as fh:
        json.dump({"probe_count": len(probes), "probes": probes}, fh, ensure_ascii=False, indent=2)

    summary = {
        "total": len(rows),
        "by_phase": validate.get("phases"),
        "fixture_ready": fixture_ready,
        "probe_count": len(probe_rows),
        "verdict_counts": counts,
        "phase_fixture_ready": phase_ready,
        "rt_h0_04": next((r for r in rows if r["case_id"] == "RT-H0-04"), None),
        "elapsed_s": round(time.monotonic() - START, 3),
    }
    _progress("done", fixture_ready=fixture_ready, probe_count=len(probe_rows))
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if not problems else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:  # noqa: BLE001 - surface as non-zero, never a product verdict
        print(json.dumps({"error": "%s:%s" % (exc.__class__.__name__, exc)}, ensure_ascii=False))
        sys.exit(1)
