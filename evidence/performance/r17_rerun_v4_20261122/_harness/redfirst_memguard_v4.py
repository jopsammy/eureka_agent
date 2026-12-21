# -*- coding: utf-8 -*-
"""R17-RERUN-V4 leaf N21-V13 -- red-first for the restart-memory gate (offline).

Proves, without touching the stack:
  1. pre-case floor 6144MB is a hard gate (never enters a case below it);
  2. a controlled restart at avail < 7200MB is SKIPPED (restart_skipped_low_mem),
     not forced on top of a memory peak;
  3. the bounded wait terminates (10s x <=12, no unbounded loop);
  4. the frozen VALID predicate / v4_common.py are NOT changed by this edit.

RED is run against the pre-edit backup (backup_memguard_v13/*.orig) where none of
the gate functions or the skip path exist. GREEN is run against the fixed runner.

Output: _harness/redfirst_memguard_v4.json  (RED/GREEN + per-check evidence)
"""
from __future__ import annotations

import ast
import hashlib
import importlib.util
import json
import os
import sys
import tempfile

HARNESS = os.path.abspath(os.path.dirname(__file__))
ORIG = os.path.join(HARNESS, "backup_memguard_v13", "run_r17_root_n21_v4.py.orig")
FIXED = os.path.join(HARNESS, "run_r17_root_n21_v4.py")
V4_COMMON = os.path.join(HARNESS, "v4_common.py")
BASELINE = os.path.join(HARNESS, "backup_memguard_v13", "baseline_hashes.json")
OUT = os.path.join(HARNESS, "redfirst_memguard_v4.json")

# v4_common.py frozen at the V12 hand-off; the memguard must not touch it.
V4_COMMON_SHA256 = "79FD532A21B8557E397E84F7C486A986667FCEC900A7B6BE02B636F316225D1C"
V4_COMMON_SHA256_PRE_EDIT_RUNNER = (
    "000B764E008D73573233C36A6B1E1BD1FD04EE23F29AA793647E61902F333A0A")


def _sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def _load(path, name):
    import importlib.machinery
    loader = importlib.machinery.SourceFileLoader(name, path)
    spec = importlib.util.spec_from_loader(name, loader)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    loader.exec_module(mod)
    return mod


class FakeClock:
    def __init__(self, step_s):
        self.t = 1000.0
        self.step_s = step_s
        self.sleeps = []

    def now(self):
        return self.t

    def sleep(self, s):
        self.sleeps.append(s)
        self.t += s + self.step_s  # include a small scheduling delta


def _check(name, fn):
    try:
        detail = fn()
        return {"check": name, "ok": True, "detail": detail}
    except AssertionError as exc:
        return {"check": name, "ok": False, "error": "AssertionError: %s" % exc}
    except Exception as exc:  # noqa: BLE001
        return {"check": name, "ok": False,
                "error": "%s: %s" % (type(exc).__name__, str(exc)[:300])}


def run_checks(path, tag):
    src = open(path, "r", encoding="utf-8", errors="replace").read()
    M = _load(path, "runner_memguard_%s" % tag)
    tmp = tempfile.mkdtemp(prefix="memguard_%s_" % tag)
    M.SEG_EVIDENCE_ROOT = os.path.join(tmp, "_segments")
    M.RESOURCE_TIMELINE_PATH = os.path.join(tmp, "resource-V13.jsonl")
    results = []

    # 0) the runner file parses (ast) and the module imports
    def _ast():
        ast.parse(src)
        return {"ast_parse": True, "module_imported": True}

    results.append(_check("ast_parse+import", _ast))

    # 1) pre-case floor 6144: never enters a case below it (gate is hard)
    def _pre_case_never_enters():
        assert hasattr(M, "case_mem_gate"), "case_mem_gate missing"
        c = FakeClock(0.0)
        gate = M.case_mem_gate(sampler=lambda: 6000.0, sleeper=c.sleep, clock=c.now)
        assert gate["ok"] is False, "gate passed below 6144MB"
        assert gate["floor_mb"] == 6144, gate["floor_mb"]
        ot = FakeClock(0.0)
        ok = M.case_mem_gate(sampler=lambda: 6500.0, sleeper=ot.sleep, clock=ot.now)
        assert ok["ok"] is True and ok["waited_ms"] == 0, ok
        # structural integration: run_batch must call case_mem_gate on low avail
        assert "if avail < AVAIL_FLOOR_MB:" in src
        assert "gate = case_mem_gate()" in src
        assert 'BLOCKED(resource_pressure)' in src
        return {"low_ok": gate["ok"], "low_waited_ms": gate["waited_ms"],
                "high_ok": ok["ok"]}

    results.append(_check("pre_case_floor_6144_hard", _pre_case_never_enters))

    # 2) restart below 7200 -> SKIP (never force a new process onto the peak)
    def _restart_skips():
        assert hasattr(M, "ensure_ready_or_restart_memgated"), \
            "ensure_ready_or_restart_memgated missing"
        calls = {"restart": 0, "cdp": 0}
        M.readiness = lambda: {"ok": False, "checks": {"x": False}, "detail": {}}
        M.restart_mem_gate = lambda **kw: {"ok": False, "avail_mb": 6800.0,
                                           "floor_mb": 7200, "waited_ms": 120000.0,
                                           "polls_n": 13}

        def _boom(*a, **k):
            calls["restart"] += 1
            raise AssertionError("restart_instance must NOT run when the gate skips")

        M.restart_instance = _boom

        def _cdp(**kw):
            calls["cdp"] += 1
            return {"ok": True}
        M.cdp_gate = _cdp
        rec = M.ensure_ready_or_restart_memgated(2, "unit", force_restart=True)
        assert rec.get("restart_skipped_low_mem") is True, rec
        assert calls["restart"] == 0, "restart_instance was called"
        assert rec.get("trigger") == "restart_skipped_low_mem"
        assert rec.get("ok") is True and rec.get("cdp_ok") is True
        # CDP also down -> must be a batch blocker downstream
        M.cdp_gate = lambda **kw: {"ok": False}
        rec2 = M.ensure_ready_or_restart_memgated(3, "unit", force_restart=True)
        assert rec2.get("restart_skipped_low_mem") is True
        assert rec2.get("ok") is False and rec2.get("cdp_ok") is False
        assert "restart_skipped_cdp_down" in src
        return {"skip_rec_ok": rec.get("ok"), "restart_calls": calls["restart"],
                "cdp_down_blocks_source": True}

    results.append(_check("restart_skips_below_7200", _restart_skips))

    # 3) bounded wait terminates (10s x <= 12; never unbounded)
    def _bounded_wait():
        assert hasattr(M, "wait_avail"), "wait_avail missing"
        assert M.AVAIL_WAIT_INTERVAL_S == 10 and M.AVAIL_WAIT_MAX_S == 120
        c = FakeClock(0.0)
        t0 = c.t
        gate = M.wait_avail(7500, stage="unit", sampler=lambda: 1000.0,
                            sleeper=c.sleep, clock=c.now, interval_s=10, max_wait_s=120)
        assert gate["ok"] is False
        assert gate["polls_n"] <= 13, gate["polls_n"]
        assert c.t - t0 <= 130.0, c.t - t0
        assert len(c.sleeps) <= 12, c.sleeps
        return {"polls_n": gate["polls_n"], "elapsed_s": round(c.t - t0, 1),
                "sleeps_n": len(c.sleeps)}

    results.append(_check("bounded_wait_terminates", _bounded_wait))

    # 4) frozen VALID predicate / v4_common.py untouched
    def _valid_untouched():
        cur_v4 = _sha(V4_COMMON)
        assert cur_v4 == V4_COMMON_SHA256, "v4_common.py changed"
        assert M.TARGET_VALID == 21 and M.WALL_BUDGET_S == 3600
        assert 'V4.validate_sample(sample, "root")' in src, "validate delegation lost"
        assert 'dom_click_used is False' in src, "valid definition text lost"
        return {"v4_common_sha256": cur_v4, "target_valid": M.TARGET_VALID,
                "wall_budget_s": M.WALL_BUDGET_S}

    results.append(_check("valid_predicate_unchanged", _valid_untouched))

    return {"module": os.path.basename(path), "runner_sha256": _sha(path),
            "runner_sha256_expected_prefix": V4_COMMON_SHA256_PRE_EDIT_RUNNER[:8],
            "checks": results, "ok": all(r["ok"] for r in results)}


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    red = run_checks(ORIG, "orig")
    green = run_checks(FIXED, "fixed")
    # RED is proven when the pre-edit runner fails the memguard checks (and the
    # frozen-valid check still passes, i.e. the harness itself is sound).
    red_proven = (not red["ok"]
                  and any(not c["ok"] for c in red["checks"] if c["check"] !=
                          "valid_predicate_unchanged")
                  and all(c["ok"] for c in red["checks"]
                          if c["check"] == "valid_predicate_unchanged")
                  and all(c["ok"] for c in red["checks"]
                          if c["check"] == "ast_parse+import"))
    payload = {
        "case": "r17_memguard_v4_redfirst",
        "purpose": ("pre-case 6144MB hard gate; restart <7200MB skip not force; bounded "
                    "wait; valid predicate untouched"),
        "RED": red, "GREEN": green,
        "RED_PROVEN": bool(red_proven),
        "GREEN_OK": bool(green["ok"]),
        "verdict": "PASS" if (red_proven and green["ok"]) else "FAIL",
        "recompute": ("python "
                      "test_reports/r17_rerun_v4_20261122/_harness/redfirst_memguard_v4.py"),
    }
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"verdict": payload["verdict"],
                      "RED_PROVEN": payload["RED_PROVEN"],
                      "GREEN_OK": payload["GREEN_OK"],
                      "red_failed": [c["check"] for c in red["checks"] if not c["ok"]],
                      "green_failed": [c["check"] for c in green["checks"]
                                       if not c["ok"]],
                      "out": OUT}, ensure_ascii=True))
    return 0 if payload["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
