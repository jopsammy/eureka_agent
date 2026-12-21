#!/usr/bin/env python3
"""HARD-4 (J4) evidence-dir uniqueness: green + counterfactual red, on FINAL bytes.

No dev instance and no adapter subprocess are required: it (a) reads the final
`--self-test` run's S22/S23 evidence, and (b) exercises the same code path
in-process (`check_evidence_dir_policy`, `main`) with bytecode writing disabled.

Usage:
  python test_reports/f41/adapter/verify_hard4_unique.py --mode green [--self-test-dir DIR]
  python test_reports/f41/adapter/verify_hard4_unique.py --mode red   [--self-test-dir DIR]
Exit: 0 = expectations met, 1 = failed, 2 = input error.
"""
from __future__ import annotations

import argparse
import contextlib
import importlib.util
import io
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ADAPTER = HERE.parents[1] / "_harness" / "test_entry_adapter.py"
SELF_TEST_ROOT = HERE.parents[1] / "f40_test_adapter" / "self_test"


def load_adapter():
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location("f41_adapter_under_test", str(ADAPTER))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def newest_self_test_dir(explicit=None):
    if explicit:
        return Path(explicit)
    if not SELF_TEST_ROOT.exists():
        return None
    dirs = [d for d in SELF_TEST_ROOT.iterdir() if d.is_dir() and (d / "summary.json").exists()]
    if not dirs:
        return None
    return max(dirs, key=lambda d: d.stat().st_mtime)


def read_summary(base):
    with open(base / "summary.json", "r", encoding="utf-8") as fh:
        return json.load(fh)


def scenario(summary, sid):
    for item in summary.get("scenarios") or []:
        if item.get("id") == sid:
            return item
    return None


def probe_nonunique_main(adapter):
    base = tempfile.mkdtemp(prefix="f41hard4_")
    try:
        ev = Path(base) / "evidence"
        ev.mkdir(parents=True)
        sentinel = ev / "sentinel.txt"
        sentinel.write_text("keep-me", encoding="utf-8")
        before = sorted(p.name for p in ev.iterdir())
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = adapter.main([
                "--script", sys.executable, "--script-arg", "-c", "--script-arg", "print(1)",
                "--evidence-dir", str(ev),
            ])
        after = sorted(p.name for p in ev.iterdir())
        return {
            "rc": rc,
            "before": before,
            "after": after,
            "sentinel": sentinel.read_text(encoding="utf-8"),
            "marker": "ADAPTER_PREFLIGHT_BLOCKED=" in out.getvalue(),
            "reason": "evidence_dir_not_unique" in err.getvalue(),
        }
    finally:
        shutil.rmtree(base, ignore_errors=True)


def gather(adapter, base):
    summary = read_summary(base)
    s22 = scenario(summary, "S22")
    s23 = scenario(summary, "S23")
    pure = {}
    tmp = tempfile.mkdtemp(prefix="f41hard4pure_")
    try:
        missing = Path(tmp) / "missing"
        empty = Path(tmp) / "empty"
        empty.mkdir()
        nonempty = Path(tmp) / "nonempty"
        nonempty.mkdir()
        (nonempty / "x.txt").write_text("keep", encoding="utf-8")
        pure["missing"] = adapter.check_evidence_dir_policy(missing)
        pure["empty"] = adapter.check_evidence_dir_policy(empty)
        pure["nonempty"] = adapter.check_evidence_dir_policy(nonempty)
        pure["escape"] = adapter.check_evidence_dir_policy(nonempty, True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return {"summary": summary, "s22": s22, "s23": s23, "pure": pure, "main": probe_nonunique_main(adapter)}


def run_green(adapter, base):
    data = gather(adapter, base)
    s22, s23, pure, main = data["s22"], data["s23"], data["pure"], data["main"]
    s22_dir = base / "S22_evidence_not_unique" / "evidence"
    checks = []

    def check(name, ok, detail):
        print("CHECK %s %s %s" % (name, "PASS" if ok else "FAIL", json.dumps(detail, ensure_ascii=False)[:300]))
        checks.append(bool(ok))

    check("H4.S22.rc2", bool(s22) and s22["detail"].get("rc") == 2, {"detail": (s22 or {}).get("detail", {})})
    check("H4.S22.sentinel_only",
          s22_dir.is_dir() and sorted(p.name for p in s22_dir.iterdir()) == ["sentinel.txt"]
          and not (s22_dir / "summary.json").exists() and not (s22_dir / "adapter.log").exists(),
          {"entries": sorted(p.name for p in s22_dir.iterdir()) if s22_dir.is_dir() else None})
    check("H4.S23.first_use",
          bool(s23) and s23["detail"].get("rc") == 0 and s23["detail"].get("status") == "PASS"
          and (s23["detail"].get("policy") or {}).get("first_use") is True
          and (s23["detail"].get("policy") or {}).get("allow_existing_evidence_dir") is False
          and (s23["detail"].get("summary_policy") or {}).get("first_use") is True,
          {"s23": (s23 or {}).get("detail", {})})
    check("H4.pure.missing_allowed", pure["missing"]["allowed"] is True and pure["missing"]["first_use"] is True, pure["missing"])
    check("H4.pure.empty_allowed", pure["empty"]["allowed"] is True and pure["empty"]["empty"] is True, pure["empty"])
    check("H4.pure.nonempty_blocked",
          pure["nonempty"]["allowed"] is False and pure["nonempty"]["reason"] == "evidence_dir_not_unique",
          pure["nonempty"])
    check("H4.pure.escape_allowed",
          pure["escape"]["allowed"] is True and pure["escape"]["allow_existing_evidence_dir"] is True,
          pure["escape"])
    check("H4.main.zero_write",
          main["rc"] == 2 and main["before"] == main["after"] == ["sentinel.txt"]
          and main["sentinel"] == "keep-me" and main["marker"] and main["reason"], main)

    print("GREEN_UNIQUE_TOTAL_CHECKS=%d FAILED=%d" % (len(checks), sum(1 for c in checks if not c)))
    print("GREEN: ALL PASS" if all(checks) else "GREEN: FAIL")
    return 0 if all(checks) else 1


def run_red(adapter, base):
    data = gather(adapter, base)
    s22, s23, pure, main = data["s22"], data["s23"], data["pure"], data["main"]
    confirmed = 0
    counterfactuals = [
        ("R1_S22_rc_zero", lambda: (s22 or {}).get("detail", {}).get("rc") == 0),
        ("R2_S23_first_use_false", lambda: (s23 or {}).get("detail", {}).get("policy", {}).get("first_use") is False),
        ("R3_nonempty_allowed", lambda: pure["nonempty"]["allowed"] is True),
        ("R4_main_zero", lambda: main["rc"] == 0),
        ("R5_sentinel_overwritten", lambda: main["sentinel"] != "keep-me"),
    ]
    for name, pred in counterfactuals:
        try:
            assert pred(), "counterfactual held: %s" % name
            print("RED %s NOT CONFIRMED (counterfactual unexpectedly true)" % name)
            continue
        except AssertionError as exc:
            confirmed += 1
            print("RED %s CONFIRMED (AssertionError: %s)" % (name, exc))
    total = len(counterfactuals)
    print("RED_UNIQUE_CONFIRMED=%d/%d" % (confirmed, total))
    print("RED: ALL CONFIRMED" if confirmed == total else "RED: NOT ALL CONFIRMED")
    return 0 if confirmed == total else 1


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("green", "red"), required=True)
    parser.add_argument("--self-test-dir", default=None)
    args = parser.parse_args(argv)
    base = newest_self_test_dir(args.self_test_dir)
    if base is None or not (base / "summary.json").exists():
        print("INPUT ERROR: no self-test dir with summary.json (pass --self-test-dir)")
        return 2
    print("SELF_TEST_DIR=%s" % base)
    adapter = load_adapter()
    print("ADAPTER=%s" % ADAPTER)
    if args.mode == "green":
        return run_green(adapter, base)
    return run_red(adapter, base)


if __name__ == "__main__":
    sys.exit(main())
