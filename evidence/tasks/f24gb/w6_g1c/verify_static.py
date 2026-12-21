# -*- coding: utf-8 -*-
"""W6-G1c: static verification for the 11-case offset migration.

Runs NO live probe, NO CDP, NO kernel/bridge call, NO injection. It only:
  1. py_compile the migration harness modules,
  2. exercise the offset profile parameter parser + fail-closed gates,
  3. dry-run (static) all 11 cases at offset 47 and 45,
  4. prove the legacy evidence write surface is untouched,
  5. record everything under test_reports/f24gb/w6_g1c/static_verify/**.

Code-level time walls: per subprocess <= 30s, whole run <= 120s (static).
"""
from __future__ import annotations

import hashlib
import json
import os
import py_compile
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = r"D:\eureka_agent"
PY = sys.executable
CREATE_NO_WINDOW = 0x08000000

LEGACY_FILE = os.path.join(
    ROOT, ".trae", "documents", "f13-infra-sweep", "evidence", "B6",
    "case40_chat_jump", "r1_entry_scan.json")
LEGACY_ROOT = os.path.join(ROOT, ".trae", "documents", "f13-infra-sweep", "evidence")

WHOLE_DEADLINE_S = 120.0
PER_CALL_TIMEOUT_S = 30.0


def _md5(path):
    try:
        with open(path, "rb") as fh:
            return hashlib.md5(fh.read()).hexdigest().upper()
    except OSError:
        return None


def _legacy_snapshot():
    n = 0
    newest = 0.0
    if os.path.isdir(LEGACY_ROOT):
        for dirpath, _dirs, files in os.walk(LEGACY_ROOT):
            for name in files:
                n += 1
                try:
                    newest = max(newest, os.path.getmtime(os.path.join(dirpath, name)))
                except OSError:
                    pass
    return {"file_count": n, "newest_mtime": newest, "md5_case40": _md5(LEGACY_FILE)}


def _run(args, env_extra=None, drop_offset_env=True, timeout=PER_CALL_TIMEOUT_S):
    env = dict(os.environ)
    if drop_offset_env:
        env.pop("EUREKA_SPECTRUM_OFFSET", None)
    if env_extra:
        env.update(env_extra)
    cmd = [PY, "-X", "utf8"] + args
    t0 = time.monotonic()
    try:
        p = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True,
                           timeout=timeout, creationflags=CREATE_NO_WINDOW)
        out = p.stdout.decode("utf-8", "replace")
        err = p.stderr.decode("utf-8", "replace")
        rc = p.returncode
    except subprocess.TimeoutExpired as exc:
        rc = "TIMEOUT"
        out = (exc.stdout or b"").decode("utf-8", "replace") if isinstance(exc.stdout, bytes) else str(exc.stdout or "")
        err = "timeout after %ss" % timeout
    return {"cmd": cmd, "rc": rc, "elapsed_s": round(time.monotonic() - t0, 2),
            "stdout": out, "stderr": err}


def _last_json(text):
    raw = (text or "").strip()
    if not raw:
        return None
    try:
        return json.loads(raw)
    except ValueError:
        pass
    for line in reversed(raw.splitlines()):
        line = line.strip()
        if line.startswith("{"):
            try:
                return json.loads(line)
            except ValueError:
                continue
    return None


def _find_run_dir(root):
    cands = []
    if os.path.isfile(os.path.join(root, "summary.json")):
        return root
    for name in os.listdir(root) if os.path.isdir(root) else []:
        p = os.path.join(root, name)
        if os.path.isdir(p) and name.startswith("offset_") and os.path.isfile(os.path.join(p, "summary.json")):
            cands.append((os.path.getmtime(os.path.join(p, "summary.json")), p))
    cands.sort(reverse=True)
    return cands[0][1] if cands else None


def _load_summary(out_dir):
    run_dir = _find_run_dir(out_dir)
    if not run_dir:
        return None
    with open(os.path.join(run_dir, "summary.json"), "r", encoding="utf-8") as fh:
        return json.load(fh)


def main():
    started = time.monotonic()
    stamp = time.strftime("%Y%m%dT%H%M%S")
    base = os.path.join(HERE, "static_verify", stamp)
    os.makedirs(base, exist_ok=True)

    legacy_before = _legacy_snapshot()
    results = []

    def record(name, ok, detail):
        results.append({"name": name, "ok": bool(ok), "detail": detail})
        print("[%s] %s" % ("OK" if ok else "BAD", name), flush=True)

    # 0) harness self-compile
    compile_ok = {}
    for mod in ("offset_profile.py", "case_specs.py", "run_case_offset.py", "verify_static.py"):
        path = os.path.join(HERE, mod)
        cfile = os.path.join(base, "_pyc", mod.replace(".py", ".pyc"))
        os.makedirs(os.path.dirname(cfile), exist_ok=True)
        try:
            py_compile.compile(path, cfile=cfile, doraise=True)
            compile_ok[mod] = True
        except py_compile.PyCompileError as exc:
            compile_ok[mod] = str(exc)[:300]
    record("S0_harness_py_compile", all(v is True for v in compile_ok.values()), compile_ok)

    # 1) profile parameter parser: default refuse (shared kernel/bridge need readonly)
    r = _run(["test_reports/f24gb/w6_g1c/offset_profile.py", "--offset", "47", "--json"])
    j = _last_json(r["stdout"]) or {}
    record("S1_default_refuse_shared", r["rc"] == 1 and any(
        "4096" in v for v in j.get("violations", [])), {"rc": r["rc"], "json": j})

    # 2) explicit read-only attach -> allowed
    r = _run(["test_reports/f24gb/w6_g1c/offset_profile.py", "--offset", "47",
              "--readonly-attach", "--json"])
    j = _last_json(r["stdout"]) or {}
    record("S2_readonly_attach_allowed", r["rc"] == 0 and not j.get("violations"),
           {"rc": r["rc"], "json": j})

    # 3) missing params -> refuse (no offset, no env)
    r = _run(["test_reports/f24gb/w6_g1c/offset_profile.py", "--json"])
    j = _last_json(r["stdout"]) or {}
    record("S3_missing_params_refused", r["rc"] == 2 and j.get("code") == "MISSING_PARAMS",
           {"rc": r["rc"], "json": j})

    # 4) explicit baseline CDP 9333 -> refuse
    r = _run(["test_reports/f24gb/w6_g1c/offset_profile.py", "--offset", "47",
              "--cdp", "9333", "--readonly-attach", "--json"])
    j = _last_json(r["stdout"]) or {}
    record("S4_baseline_cdp_refused", r["rc"] == 1 and "baseline_cdp_9333" in j.get("violations", []),
           {"rc": r["rc"], "json": j})

    # 5) legacy evidence outdir -> refuse
    legacy_out = os.path.join(LEGACY_ROOT, "_w6g1c_should_not_exist")
    r = _run(["test_reports/f24gb/w6_g1c/offset_profile.py", "--offset", "47",
              "--outdir", legacy_out, "--readonly-attach", "--json"])
    j = _last_json(r["stdout"]) or {}
    record("S5_legacy_outdir_refused", r["rc"] == 1 and "legacy_write_refused" in j.get("violations", []),
           {"rc": r["rc"], "json": j})

    # 6) dry-run all 11 @ offset 47 (readonly) -> wiring 11, gated 2 (mdlt bridge, e2e dual)
    ev47 = os.path.join(base, "dryrun_47")
    r = _run(["test_reports/f24gb/w6_g1c/run_case_offset.py", "--all", "--offset", "47",
              "--readonly-attach", "--wall", "120", "--evidence-root", ev47])
    j = _last_json(r["stdout"]) or {}
    s = _load_summary(ev47) or {}
    c = s.get("counts", {})
    record("S6_dryrun_all_47", c.get("wiring_ok") == 11 and c.get("gated") == 2
           and c.get("total") == 11 and s.get("mode") == "dry_run_static",
           {"rc": r["rc"], "counts": c, "summary_mode": s.get("mode")})

    # 7) dry-run all 11 @ offset 45 (readonly)
    ev45 = os.path.join(base, "dryrun_45")
    r = _run(["test_reports/f24gb/w6_g1c/run_case_offset.py", "--all", "--offset", "45",
              "--readonly-attach", "--wall", "120", "--evidence-root", ev45])
    s = _load_summary(ev45) or {}
    c = s.get("counts", {})
    record("S7_dryrun_all_45", c.get("wiring_ok") == 11 and c.get("gated") == 2
           and c.get("total") == 11, {"rc": r["rc"], "counts": c})

    # 8) dry-run all without readonly -> every case gated
    ev_nor = os.path.join(base, "dryrun_47_no_readonly")
    r = _run(["test_reports/f24gb/w6_g1c/run_case_offset.py", "--all", "--offset", "47",
              "--wall", "120", "--evidence-root", ev_nor])
    s = _load_summary(ev_nor) or {}
    c = s.get("counts", {})
    record("S8_no_readonly_all_gated", c.get("wiring_ok") == 11 and c.get("gated") == 11,
           {"rc": r["rc"], "counts": c})

    # 9) bridge-write gate: mdlt gated by default; allowed only with explicit flag
    ev_b = os.path.join(base, "mdlt_bridge_gate")
    r1 = _run(["test_reports/f24gb/w6_g1c/run_case_offset.py", "--target", "B02-V11",
               "--offset", "47", "--readonly-attach", "--evidence-root", ev_b])
    s1 = _load_summary(ev_b) or {}
    gated_default = (s1.get("counts", {}) or {}).get("gated") == 1
    ev_b2 = os.path.join(base, "mdlt_bridge_allowed")
    r2 = _run(["test_reports/f24gb/w6_g1c/run_case_offset.py", "--target", "B02-V11",
               "--offset", "47", "--readonly-attach", "--allow-shared-bridge-write",
               "--evidence-root", ev_b2])
    s2 = _load_summary(ev_b2) or {}
    gated_allowed = (s2.get("counts", {}) or {}).get("gated") == 0
    record("S9_shared_bridge_write_gate", gated_default and gated_allowed,
           {"default_gated": gated_default, "allowed_gated": gated_allowed,
            "default_counts": s1.get("counts"), "allowed_counts": s2.get("counts")})

    # 10) e2e (B04-F09) is refused even with every flag (dual instance / kill)
    ev_e2e = os.path.join(base, "e2e_dual_instance")
    r = _run(["test_reports/f24gb/w6_g1c/run_case_offset.py", "--target", "B04-F09",
              "--offset", "47", "--readonly-attach", "--allow-shared-bridge-write",
              "--evidence-root", ev_e2e])
    s = _load_summary(ev_e2e) or {}
    cases = s.get("cases", [])
    viol = cases[0].get("violations", []) if cases else []
    record("S10_dual_instance_refused",
           any("dual_instance" in v for v in viol) and any("second_instance_kill" in v for v in viol),
           {"violations": viol})

    # 11) legacy MD5 + tree unchanged, and no new legacy files
    legacy_after = _legacy_snapshot()
    record("S11_legacy_write_surface_unchanged",
           legacy_before.get("md5_case40") == legacy_after.get("md5_case40")
           and legacy_before.get("file_count") == legacy_after.get("file_count")
           and not os.path.exists(legacy_out),
           {"before": legacy_before, "after": legacy_after,
            "legacy_out_created": os.path.exists(legacy_out)})

    # 12) evidence isolation: all written paths under test_reports/f24gb/w6_g1c
    outside = []
    for dirpath, _dirs, files in os.walk(base):
        for name in files:
            p = os.path.abspath(os.path.join(dirpath, name))
            if not p.lower().startswith(os.path.abspath(HERE).lower()):
                outside.append(p)
    record("S12_evidence_domain_isolated", not outside, {"outside": outside[:20]})

    elapsed = round(time.monotonic() - started, 2)
    summary = {
        "schema": "f24gb.w6_g1c.static_verify.v1",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "elapsed_s": elapsed,
        "wall_limit_s": WHOLE_DEADLINE_S,
        "no_live": True,
        "note": "STATIC ONLY: no CDP/kernel/bridge/injection; not a case PASS",
        "results": results,
        "passed": sum(1 for r in results if r["ok"]),
        "total": len(results),
        "legacy_before": legacy_before,
        "legacy_after": legacy_after,
    }
    with open(os.path.join(base, "summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"base": base, "passed": summary["passed"], "total": summary["total"],
                      "elapsed_s": elapsed, "all_ok": summary["passed"] == summary["total"]},
                     ensure_ascii=False))
    return 0 if summary["passed"] == summary["total"] else 1


if __name__ == "__main__":
    sys.exit(main())
