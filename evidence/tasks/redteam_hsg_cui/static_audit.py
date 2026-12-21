# -*- coding: utf-8 -*-
"""Static audit for scenarios 2, 7, 9, 10 (+ snapshot hashes).

This is a source-code audit; runtime behaviour for POSIX cannot be exercised on
this Windows host (scenario 9 -> static finding + runtime UNDECIDABLE).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

FILES = [
    "modules/模块0_核适配层/u0_aux_guardian.py",
    "modules/模块0_核适配层/u0_cui_standalone.py",
    "modules/模块0_核适配层/u0_hsg_standalone.py",
    "modules/模块0_核适配层/u0_parent_watchdog.py",
    "modules/模块0_核适配层/u0_cui_producer.py",
    "modules/模块0_核适配层/u0_bridge_standalone.py",
    "modules/模块14_崔判官系统/cui/producer.py",
    "modules/模块14_崔判官系统/cui/f1/concurrency/b4/process_learner.py",
    "modules/模块14_崔判官系统/cui/f1/concurrency/b4/learner_process.py",
    "start_dev.py",
    "cherry-studio-v1.9/src/main/services/EurekaAuxServices.ts",
    "cherry-studio-v1.9/scripts/before-pack.js",
    "modules/模块13_Homura-s-gun锚点契约/ui/serve.py",
]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def read(path):
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        return fh.read()


def line_of(text, needle, start=0):
    idx = text.find(needle, start)
    if idx < 0:
        return None
    return text[:idx].count("\n") + 1


def main() -> int:
    snap = {}
    texts = {}
    for rel in FILES:
        abs_path = os.path.join(C.ROOT, rel.replace("/", os.sep))
        if os.path.exists(abs_path):
            snap[rel] = sha256(abs_path)
            texts[rel] = read(abs_path)
        else:
            snap[rel] = "MISSING"

    aux = texts.get("modules/模块0_核适配层/u0_aux_guardian.py", "")
    cui = texts.get("modules/模块0_核适配层/u0_cui_standalone.py", "")
    start = texts.get("start_dev.py", "")
    bpack = texts.get("cherry-studio-v1.9/scripts/before-pack.js", "")
    auxsvc = texts.get(
        "cherry-studio-v1.9/src/main/services/EurekaAuxServices.ts", "")

    findings = {}

    # ---------------- Scenario 2: spawn -> Job assign race ----------------
    findings["S2_spawn_assign"] = {
        "suspend_gate_line": line_of(
            aux, "suspend = (self._job is not None and os.name == \"nt\")"),
        "spawn_line": line_of(aux, "proc = self._call_spawn(parent_pid, suspend)"),
        "bind_line": line_of(aux, "bound = self._bind_job(pid)"),
        "resume_line": line_of(aux, "self.resume_fn(pid)"),
        "parent_pid_line": line_of(
            aux, "parent_pid = self.pid if self.parent_pid_flag else None"),
        "cui_parent_flag": "--parent-pid" in cui,
        "cui_passes_parent_pid": "parent_pid" in cui,
        "note": (
            "Current snapshot uses CREATE_SUSPENDED spawn -> AssignProcessToJobObject "
            "-> resume, which removes the original spawn/assign race when a Job is "
            "available and the spawner honours `suspended`. If bind/resume fails it "
            "hard-kills and respawns non-suspended with the parent-pid watchdog as "
            "fallback. Residual: a fake/legacy spawner that ignores `suspended` falls "
            "back to a running process, so the race window returns."),
        "verdict": "SAFE (suspended spawn) with parent-pid fallback",
    }

    # ---------------- Scenario 7: guardian killed in restart window ----------------
    findings["S7_guard_kill_restart_window"] = {
        "on_ward_death_line": line_of(aux, "def _on_ward_death"),
        "reap_line": line_of(aux, "self.reap_fn(int(target))"),
        "terminate_pid_alive_early_return": line_of(
            aux, "if not self.pid_alive_fn(target):"),
        "note": (
            "The current `_terminate_ward` calls `reap_fn` BEFORE the dead-pid early "
            "return, and `_on_ward_death` invokes it synchronously on detection, so "
            "the old learner is reaped before a restart is scheduled. Residual: if "
            "the guardian itself is killed before it polls the ward death, the reap "
            "never runs; with no Job Object the learner is then orphaned (see S8)."),
        "verdict": "SAFE while guardian alive (reap fixed); residual = S8 guardian death",
    }

    # ---------------- Scenario 9: POSIX ----------------
    posix_detached = ("_DETACHED_FLAGS" in aux) and ("os.name == \"nt\" else 0" in aux)
    has_setsid = ("setsid" in aux) or ("start_new_session" in aux)
    findings["S9_non_windows"] = {
        "detached_flags_zero_on_posix": posix_detached,
        "uses_setsid_or_start_new_session": has_setsid,
        "job_returns_none_on_posix": "if os.name != \"nt\":\n        return None" in aux,
        "stop_pid_sigterm_not_tree": "os.kill(pid, signal.SIGTERM)" in texts.get(
            "modules/模块0_核适配层/kernel_guardian.py", ""),
        "note": (
            "On POSIX creationflags are 0 and the launcher does not call setsid / "
            "start_new_session, so the 'detached' guard stays in the launcher's "
            "process group and can receive SIGHUP. Job Object is unavailable -> "
            "parent-pid fallback (ward yes, grandchild no). Runtime not exercised here."),
        "verdict": "VULNERABLE (static: not truly detached); runtime UNDECIDABLE on this host",
    }

    # ---------------- Scenario 10: packaged ----------------
    runtime_modules = []
    m = re.search(r"const RUNTIME_MODULES = \[(.*?)\]", bpack, re.S)
    if m:
        runtime_modules = re.findall(r"'([^']+)'", m.group(1))
    findings["S10_packaged"] = {
        "before_pack_includes_module0": "模块0_核适配层" in runtime_modules,
        "before_pack_includes_module13": "模块13_Homura-s-gun锚点契约" in runtime_modules,
        "assert_bundle_checks_guardians": (
            "u0_aux_guardian" in bpack or "u0_cui_standalone" in bpack
            or "u0_hsg_standalone" in bpack),
        "packaged_cui_datadir": (
            "path.join(getUserDataDir(), 'eureka', 'cui')" in auxsvc),
        "bridge_standalone_defaults_cui_datadir": (
            "EUREKA_CUI_DATA_DIR" in texts.get(
                "modules/模块0_核适配层/u0_bridge_standalone.py", "")),
        "note": (
            "Guardian files ride along because the whole module dirs are copied, but "
            "assertRuntimeBundle does not explicitly verify them. In packaged mode the "
            "CUI guardian is given --data-dir <userData>/eureka/cui while the bridge "
            "standalone defaults EUREKA_CUI_DATA_DIR to the bundled modules dir; this "
            "is the F44-E residual noted in EurekaAuxServices.ts."),
        "verdict": "VULNERABLE (packaged CUI data-dir not same source); inclusion OK",
    }

    # ---------------- Residuals confirmed dynamically / by reasoning ----------------
    findings["RESIDUALS"] = {
        "S5_lease_refresh_cadence": {
            "refresh_every_default": 12,
            "note": (
                "poll_once refreshes the legacy lease port only every "
                "`lease_refresh_every` (12) ticks, while the kernel is declared dead "
                "after `miss_threshold` (3) consecutive misses. At the default 5s poll "
                "that is 60s vs 15s, so a real port move still triggers a false "
                "kernel_dead and kills a healthy ward. Confirmed by repro_5."),
            "verdict": "VULNERABLE (cadence mismatch)",
        },
        "S8_guardian_death_no_job": {
            "note": (
                "With Job Object unavailable, guardian death kills the ward via the "
                "ward-side parent-pid watchdog (os._exit) but NOT the B4 learner "
                "grandchild: os._exit bypasses multiprocessing atexit, and reap only "
                "runs while the guardian is alive. Confirmed by repro_8 + repro_1b."),
            "verdict": "VULNERABLE",
        },
        "owned_ward_pid_reuse": {
            "note": (
                "`_terminate_ward` only identity-checks ADOPTED wards. For a self-spawned "
                "ward, if its PID is reused between exit and the next poll, "
                "`_on_ward_death` can reap/kill the reused process (pid_alive true). "
                "Narrow window (<= poll_interval) but real. Not dynamically reproduced."),
            "verdict": "VULNERABLE (static, narrow)",
        },
        "guard_identity_fail_open": {
            "note": (
                "`looks_like_guard` returns True when the cmdline cannot be read "
                "(fail-open), so a reused guard PID with unreadable cmdline can still be "
                "killed by `--stop`; `looks_like_ward` is fail-closed (opposite). "
                "Asymmetric."),
            "verdict": "residual (low)",
        },
        "psutil_dependency": {
            "note": (
                "reap_orphan_children / get_process_cmdline / resume depend on psutil. "
                "It is present in the F702 embed payload but is NOT declared in "
                "modules/模块0_核适配层/requirements.txt. A deployment built from a "
                "different payload would silently lose reap + identity (fail-closed -> "
                "false kernel death; reap -> orphan learner)."),
            "verdict": "residual (packaging/ops)",
        },
    }

    out = {"snapshot_sha256": snap, "findings": findings}
    C.write_json(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "raw_static_audit.json"), out)
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
