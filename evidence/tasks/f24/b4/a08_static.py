# -*- coding: utf-8 -*-
"""f24 B4 / A-08 static slice runner (L0-L2, no dev/kernel/bridge start).

Discipline:
  - per-shard subprocess timeout=300s (AGENTS 4.16 v32)
  - creationflags=0x08000000 (no visible window)
  - avail >= 6144MB before every shard, hard stop below
  - only writes test_reports/f24/b4/**
  - never starts/stops dev / kernel / bridge
Selected shards (safe static/in-process):
  L0: all 7 subcommands (4 shards)
  L1: a-1,a-3,a-5,a-6,a-7,a-8,b-1,c-1,d-1,e-1,f-1,f-2,f-3 (skip a-2/a-4 live-kernel
      side-effect shards, skip g renderer-browser 81 files -> Live window)
  L2: a-2,b-1,c-2,d-1 (a-1/a-3 live-kernel side-effect skipped; c-1 aliases L0-a)
"""
from __future__ import annotations

import ctypes
import datetime
import json
import os
import re
import subprocess
import sys
import time

ROOT = r"D:\eureka_agent"
OUT = os.path.join(ROOT, "test_reports", "f24", "b4")
LOGS = os.path.join(OUT, "logs")
PY = sys.executable
PNPM = r"C:\Users\jopsa\AppData\Roaming\npm\node_global\pnpm.cmd"
CHERRY = os.path.join(ROOT, "cherry-studio-v1.9")
M0 = "modules/模块0_核适配层"
M1 = "modules/模块1_治理事件日志"
M2 = "modules/模块2_状态投影引擎"
M3 = "modules/模块3_控制面闸门"
M4 = "modules/模块4_契约与校验器"
M5 = "modules/模块5_独立评测调度"
M6 = "modules/模块6_人机信号网关"
M8 = "modules/模块8_IDE协同面"
M9 = "modules/模块9_IDE监视宿主"
M10 = "modules/模块10_黑盒真相感知"

NO_WINDOW = 0x08000000 if os.name == "nt" else 0
DEADLINE_S = 300


def avail_mb() -> int:
    class MEMORYSTATUSEX(ctypes.Structure):
        _fields_ = [
            ("dwLength", ctypes.c_ulong),
            ("dwMemoryLoad", ctypes.c_ulong),
            ("ullTotalPhys", ctypes.c_ulonglong),
            ("ullAvailPhys", ctypes.c_ulonglong),
            ("ullTotalPageFile", ctypes.c_ulonglong),
            ("ullAvailPageFile", ctypes.c_ulonglong),
            ("ullTotalVirtual", ctypes.c_ulonglong),
            ("ullAvailVirtual", ctypes.c_ulonglong),
            ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
        ]

    st = MEMORYSTATUSEX()
    st.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st))
    return int(st.ullAvailPhys / (1024 * 1024))


def py_pytest(targets, cwd=ROOT):
    return [PY, "-X", "utf8", "-m", "pytest", *targets], cwd


def pnpm_vitest(args, cwd):
    return ["cmd.exe", "/c", PNPM, "vitest", *args], cwd


def pnpm_exec_vitest(args, cwd):
    return ["cmd.exe", "/c", PNPM, "exec", "vitest", *args], cwd


SHARDS = [
    # id, layer, label, cmd, cwd, alias
    ("L0-a", "L0", "contract suite", *py_pytest(["tests/contract"])),
    ("L0-b", "L0", "agent name consistency", *py_pytest(["tests/test_agent_name_consistency.py"])),
    ("L0-c-1", "L0", "m9 depDag", *pnpm_exec_vitest(["run", "src/shared/__tests__/depDag.assert.test.ts"], os.path.join(ROOT, M9))),
    ("L0-c-2", "L0", "m10 depDag", *pnpm_exec_vitest(["run", "src/shared/__tests__/depDag.assert.test.ts"], os.path.join(ROOT, M10))),
    ("L0-d-1", "L0", "py guards x6", *py_pytest([
        "tests/test_bridge_guardian.py", "tests/test_bridge_supervisor.py",
        "tests/test_r93_guardian_strict_bind.py", "tests/test_start_dev_r9b_sidecar.py",
        "tests/test_start_dev_r95.py", "tests/test_start_dev_live_kernel_port.py"])),
    ("L0-d-2", "L0", "m9 asserts", *pnpm_exec_vitest([
        "run", "src/host/__tests__/entryLineCount.assert.test.ts",
        "src/host/__tests__/frameOutlet.assert.test.ts"], os.path.join(ROOT, M9))),
    ("L0-d-3", "L0", "cherry mock guard", *pnpm_vitest([
        "run", "--project", "main", "src/main/__tests__/transitiveElectronMockGuard.test.ts"], CHERRY)),

    ("L1-a-1", "L1", "modules batch1", *py_pytest([
        f"{M0}/test_u0.py", f"{M0}/test_u0_identity_passthrough.py",
        f"{M0}/test_u0_task_subagent_synthesizer.py", f"{M0}/test_u0_gov_recall_routes.py",
        f"{M0}/test_u0_p4_process_state.py", f"{M0}/test_u0_subagent_batch.py",
        f"{M0}/test_u0_subagent_signal.py", f"{M0}/test_u0_subagent_spawn_budget.py",
        f"{M0}/test_u0_subagent_spec.py", f"{M0}/test_u0_subagent_state.py",
        f"{M0}/test_e22_consumer_advisory.py", f"{M0}/test_u0_blackbox.py",
        f"{M0}/test_u0_kernel_reanchor.py"])),
    ("L1-a-3", "L1", "modules batch3", *py_pytest([
        f"{M0}/test_u0_bridge_standalone.py", f"{M0}/test_u0_connection_pool_limits.py",
        f"{M0}/test_u0_governance_consumer.py", f"{M0}/test_u0_governance_submission.py"])),
    ("L1-a-5", "L1", "modules batch5 timing", *py_pytest([f"{M0}/test_u0_timing.py"])),
    ("L1-a-6", "L1", "modules batch6 module1+2", *py_pytest([
        f"{M1}/test_u1.py", f"{M2}/test_u2.py", f"{M2}/test_u2_b2.py",
        f"{M2}/test_u2_b3b5.py", f"{M2}/test_u2_b8b7.py", f"{M2}/test_u2_write_before_decision.py"])),
    ("L1-a-7", "L1", "modules batch7 module3", *py_pytest(["."], os.path.join(ROOT, M3))),
    ("L1-a-8", "L1", "modules batch8 module4+5+6", *py_pytest([
        f"{M4}/test_u4.py", f"{M5}/test_gn004_config.py", f"{M5}/test_gn004_permissions.py",
        f"{M5}/test_s3b_e2e.py", f"{M5}/test_u5.py", f"{M6}/test_u6.py"])),
    ("L1-b-1", "L1", "m8 all", *pnpm_exec_vitest(["run"], os.path.join(ROOT, M8))),
    ("L1-c-1", "L1", "m9 all", *pnpm_exec_vitest(["run"], os.path.join(ROOT, M9))),
    ("L1-d-1", "L1", "m10 all", *pnpm_exec_vitest(["run"], os.path.join(ROOT, M10))),
    ("L1-e-1", "L1", "cherry main all", *pnpm_vitest(["run", "--project", "main", "--silent"], CHERRY)),
    ("L1-f-1", "L1", "cherry scripts", *pnpm_vitest(["run", "--project", "scripts", "--silent"], CHERRY)),
    ("L1-f-2", "L1", "cherry aiCore", *pnpm_vitest(["run", "--project", "aiCore", "--silent"], CHERRY)),
    ("L1-f-3", "L1", "cherry shared", *pnpm_vitest(["run", "--project", "shared", "--silent"], CHERRY)),

    ("L2-a-2", "L2", "bridge endpoints group a-2", *py_pytest([
        f"{M0}/test_u0_bridge_standalone.py", f"{M0}/test_u0_connection_pool_limits.py",
        f"{M0}/test_u0_governance_consumer.py", f"{M0}/test_u0_governance_submission.py"])),
    ("L2-b-1", "L2", "U6 signal schema", *py_pytest([
        f"{M6}/test_u6.py", f"{M3}/test_e22_advisory_routing.py",
        f"{M0}/test_e22_consumer_advisory.py"])),
    ("L2-c-2", "L2", "m9+m10 contract projections", *pnpm_exec_vitest([
        "run", "src/shared/__tests__/protocol.contract.test.ts"], os.path.join(ROOT, M9))),
    ("L2-d-1", "L2", "consumer schema pinned (cherry main x4)", *pnpm_vitest([
        "run", "--project", "main",
        "src/main/services/agents/services/__tests__/SessionService.test.ts",
        "src/main/apiServer/routes/agents/__tests__/sessions.test.ts",
        "src/main/services/idepanel/__tests__/idePanelIpc.test.ts",
        "src/main/services/agents/services/channels/__tests__/sessionStreamIpc.r17d5.test.ts",
        "--silent"], CHERRY)),
]

ALIASES = {
    "L2-c-1": "L0-a",
    "L2-a-4": "L1-a-5",
    "L2-c-2b": "L2-c-2",
}

# second command for L2-c-2 (m10 registry projection) executed after main shard
EXTRA = {
    "L2-c-2": dict(
        kind="m10_registry",
        cmd=["cmd.exe", "/c", PNPM, "exec", "vitest", "run", "src/shared/__tests__/registry.contract.test.ts"],
        cwd=os.path.join(ROOT, M10),
    )
}


def parse_counts(text: str) -> dict:
    out = {}
    m = re.search(r"collected (\d+) item", text)
    if m:
        out["collected"] = int(m.group(1))
    m = re.search(r"(\d+) passed", text)
    if m:
        out["passed"] = int(m.group(1))
    m = re.search(r"(\d+) failed", text)
    if m:
        out["failed"] = int(m.group(1))
    m = re.search(r"(\d+) skipped", text)
    if m:
        out["skipped"] = int(m.group(1))
    m = re.search(r"Test Files\s+(\d+) passed", text)
    if m:
        out["test_files_passed"] = int(m.group(1))
    m = re.search(r"Test Files\s+.*?(\d+) failed", text)
    if m:
        out["test_files_failed"] = int(m.group(1))
    m = re.search(r"Tests\s+(\d+) passed", text)
    if m:
        out["tests_passed"] = int(m.group(1))
    m = re.search(r"Tests\s+.*?(\d+) failed", text)
    if m:
        out["tests_failed"] = int(m.group(1))
    return out


def run_one(shard_id, layer, label, cmd, cwd, timeout=DEADLINE_S):
    tag = len([r for r in RESULTS if r["id"].startswith(shard_id)])
    suffix = "" if tag == 0 else f".{tag+1}"
    log_path = os.path.join(LOGS, f"{shard_id}{suffix}.txt")
    started = datetime.datetime.now().isoformat(timespec="seconds")
    a0 = avail_mb()
    if a0 < 6144:
        rec = dict(id=shard_id, layer=layer, label=label, cmd=cmd, cwd=cwd,
                   started=started, status="aborted_resource_gate", avail_mb=a0)
        RESULTS.append(rec)
        return rec
    t0 = time.time()
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, timeout=timeout,
                           creationflags=NO_WINDOW)
        rc = p.returncode
        raw = (p.stdout or b"") + b"\n[stderr]\n" + (p.stderr or b"")
        status = "completed" if rc == 0 else f"rc={rc}"
    except subprocess.TimeoutExpired as e:
        rc = None
        raw = (e.stdout or b"") + b"\n[stderr]\n" + (e.stderr or b"") + f"\n[TIMEOUT >{timeout}s]".encode()
        status = "timeout"
    elapsed = round(time.time() - t0, 2)
    text = raw.decode("utf-8", errors="replace")
    with open(log_path, "w", encoding="utf-8") as f:
        f.write(f"### id={shard_id}\n### cmd={' '.join(cmd)}\n### cwd={cwd}\n")
        f.write(f"### started={started} elapsed={elapsed}s rc={rc} status={status}\n")
        f.write(f"### avail_mb={a0} -> {avail_mb()}\n### ---- output ----\n{text}\n")
    rec = dict(id=shard_id, layer=layer, label=label, cmd=cmd, cwd=cwd, rc=rc,
               status=status, elapsed_s=elapsed, avail_mb_before=a0,
               avail_mb_after=avail_mb(), log=os.path.relpath(log_path, ROOT),
               counts=parse_counts(text))
    RESULTS.append(rec)
    print(f"[{shard_id}] rc={rc} elapsed={elapsed}s counts={rec['counts']}", flush=True)
    return rec


def main():
    os.makedirs(LOGS, exist_ok=True)
    started = datetime.datetime.now().isoformat(timespec="seconds")
    globals()["RESULTS"] = []
    only = set(sys.argv[1:]) if len(sys.argv) > 1 else None
    for shard in SHARDS:
        if only and shard[0] not in only:
            continue
        sid, layer, label, cmd, cwd = shard
        run_one(sid, layer, label, cmd, cwd)
        if sid in EXTRA:
            e = EXTRA[sid]
            run_one(sid, layer, label + " [m10]", e["cmd"], e["cwd"])
    out = dict(
        schema="f24.b4.a08_static/1",
        run_id=datetime.datetime.now().strftime("%Y%m%dT%H%M%S+0800"),
        started=started,
        finished=datetime.datetime.now().isoformat(timespec="seconds"),
        discipline=dict(timeout_s=DEADLINE_S, no_window=True, resource_gate_mb=6144,
                        started_dev_kernel_bridge=False),
        aliases=ALIASES,
        skipped=dict(
            L1_g="renderer-browser 81 files (~866s aggregate) -> Live window full A-08",
            L1_a_2="live shared kernel side effect (reanchor http re-send) -> Live/clean window",
            L1_a_4="live shared kernel side effect (reanchor + session creation) -> Live/clean window",
            L2_a_1="same as L1-a-2 (live shared kernel) -> Live/clean window",
            L2_a_3="same as L1-a-4 (live shared kernel, creates session) -> Live/clean window",
        ),
        results=RESULTS,
    )
    with open(os.path.join(OUT, "a08_static_results.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"\nwrote {os.path.join(OUT, 'a08_static_results.json')} ({len(RESULTS)} records)", flush=True)


if __name__ == "__main__":
    RESULTS = []
    main()
