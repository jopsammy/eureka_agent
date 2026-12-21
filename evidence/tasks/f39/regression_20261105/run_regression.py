# -*- coding: utf-8 -*-
"""f39/f28-I4/f34-G5 mechanical regression runner (channel A).

- Runs a named group of cases with per-case timeout.
- Records rc / wall clock / summary counts / free-memory before-after.
- Writes one raw log per case plus results JSON.

No writes outside test_reports/f39/regression_20261105/.
No dev, no shared kernel/bridge restart, no git.
"""
from __future__ import annotations

import argparse
import ctypes
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(r"D:\eureka_agent")
OUT = ROOT / "test_reports" / "f39" / "regression_20261105"
CHERRY = ROOT / "cherry-studio-v1.9"
M12 = ROOT / "modules" / "模块12_集群树可视化"
M3 = ROOT / "modules" / "模块3_控制面闸门"
M0 = ROOT / "modules" / "模块0_核适配层"

NODE = "node"
PY = sys.executable

ANSI = re.compile(r"\x1b\[[0-9;]*m")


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


def avail_mb() -> int:
    st = MEMORYSTATUSEX()
    st.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st))
    return int(st.ullAvailPhys / (1024 * 1024))


def strip_ansi(s: str) -> str:
    return ANSI.sub("", s)


def parse_counts(text: str) -> dict:
    t = strip_ansi(text)
    out: dict = {}
    # vitest summary
    for key in ("Test Files", "Tests"):
        matches = re.findall(rf"^\s*{key}\s+(.+)$", t, flags=re.MULTILINE)
        if matches:
            out[key] = matches[-1].strip()
    # pytest summary (last "N passed" style line)
    py = re.findall(r"^=*\s*([0-9]+ (?:passed|failed|error|errors|skipped|xfailed|deselected)[^\n]*)", t, flags=re.MULTILINE)
    if py:
        out["pytest"] = py[-1].strip()
    # W0 / geass style
    m = re.search(r"TOTAL\s+(\d+)\s*\|\s*FAILED\s+(\d+)\s*\|\s*ALL_OK=(\w+)", t)
    if m:
        out["w0"] = f"TOTAL {m.group(1)} | FAILED {m.group(2)} | ALL_OK={m.group(3)}"
    m = re.search(r"RESULT:\s*(PASS|FAIL)", t)
    if m:
        out["result"] = m.group(1)
    # unittest
    m = re.search(r"^Ran (\d+) tests? in [\d.]+s", t, flags=re.MULTILINE)
    if m:
        out["unittest_ran"] = m.group(1)
    m = re.search(r"^(OK|FAILED)([^\n]*)", t, flags=re.MULTILINE)
    if m:
        out["unittest"] = (m.group(1) + m.group(2)).strip()
    return out


CASE_SEP = "=" * 72


def build_cases() -> dict:
    vitest = [NODE, "node_modules/vitest/vitest.mjs", "run"]
    tsgo = [NODE, "node_modules/@typescript/native-preview/bin/tsgo.js"]

    k_main_files = [
        "src/main/services/agents/services/__tests__/EurekaAgentService.rootTerminal.test.ts",
        "src/main/services/agents/services/__tests__/EurekaAgentService.m13AbortTerminal.test.ts",
        "src/main/services/agents/services/__tests__/EurekaAgentService.timing.test.ts",
        "src/main/services/agents/services/__tests__/EurekaAgentService.terminalFrame.test.ts",
        "src/main/services/agents/services/__tests__/EurekaAgentService.w2BusyPush.test.ts",
        "src/main/services/agents/services/__tests__/EurekaAgentService.b8Coalesce.test.ts",
        "src/main/services/agents/services/__tests__/EurekaAgentService.w1PreflightDedup.test.ts",
        "src/main/services/agents/services/__tests__/EurekaAgentService.f39W2Pure.test.ts",
        "src/renderer/src/services/subagent/__tests__/subagentState.test.ts",
        "src/renderer/src/services/subagent/__tests__/terminalFacts.r8e4.test.ts",
    ]

    f34_main_files = [
        "src/main/services/agents/services/__tests__/F34EMainActionServer.test.ts",
        "src/main/services/agents/services/channels/__tests__/sessionStreamIpc.arbitration.test.ts",
        "src/main/services/agents/services/__tests__/preloadActorForward.test.ts",
    ]

    f28_files = [
        "src/renderer/src/hooks/__tests__/useMessageOperations.f28.test.ts",
        "src/renderer/src/hooks/__tests__/useTopicState.f28.test.ts",
        "src/renderer/src/pages/home/Messages/__tests__/messageMenubar.f28.test.ts",
        "src/renderer/src/pages/home/Tabs/components/__tests__/topics.f28.test.ts",
    ]

    undo_files = [
        "test_undo_semantics_boundary.py",
        "test_undo_semantics_compiler.py",
        "test_undo_semantics_contract.py",
        "test_undo_semantics_mapping.py",
        "test_undo_semantics_orchestrator.py",
        "test_undo_semantics_p0_repair.py",
        "test_undo_semantics_p2b.py",
        "test_undo_semantics_receipt.py",
        "test_undo_semantics_residue.py",
        "test_undo_semantics_transport.py",
    ]

    return {
        "module12": [
            dict(name="m12-typecheck", cwd=M12, argv=[NODE, "node_modules/typescript/bin/tsc", "--noEmit"], timeout=300),
            dict(name="m12-build", cwd=M12, argv=[NODE, "node_modules/vite/bin/vite.js", "build"], timeout=300),
            dict(name="m12-vitest-full", cwd=M12, argv=[NODE, "node_modules/vitest/vitest.mjs", "run"], timeout=420),
        ],
        "cherry-typecheck": [
            dict(name="cherry-typecheck-web", cwd=CHERRY, argv=tsgo + ["--noEmit", "-p", "tsconfig.web.json", "--composite", "false"], timeout=420),
            dict(name="cherry-typecheck-node", cwd=CHERRY, argv=tsgo + ["--noEmit", "-p", "tsconfig.node.json", "--composite", "false"], timeout=420),
        ],
        "cherry-vitest-main": [
            dict(name="cherry-k-main", cwd=CHERRY, argv=vitest + ["--project", "main"] + k_main_files, timeout=300),
            dict(name="cherry-f34-main", cwd=CHERRY, argv=vitest + ["--project", "main"] + f34_main_files, timeout=300),
            dict(name="cherry-knownred-f27ClusterActions", cwd=CHERRY, argv=vitest + ["--project", "main", "src/main/services/agents/services/__tests__/EurekaAgentService.f27ClusterActions.test.ts"], timeout=300),
        ],
        "cherry-vitest-renderer": [
            dict(name="cherry-f28-renderer", cwd=CHERRY, argv=vitest + ["--project", "renderer"] + f28_files, timeout=300),
            dict(name="cherry-f39-w2-renderer", cwd=CHERRY, argv=vitest + ["--project", "renderer", "src/renderer/src/services/subagent/__tests__/subagentState.test.ts", "src/renderer/src/services/subagent/__tests__/terminalFacts.r8e4.test.ts"], timeout=300),
            dict(name="cherry-k-r5label-hover", cwd=CHERRY, argv=vitest + ["--project", "renderer", "src/renderer/src/pages/agents/components/__tests__/R5LabelHoverAudit.r2d.test.tsx"], timeout=300),
            dict(name="cherry-k-r2termination-browser", cwd=CHERRY, argv=vitest + ["--project", "renderer-browser", "src/renderer/src/pages/agents/components/__tests__/R2TerminationAtomic.r2.test.tsx"], timeout=420),
            dict(name="cherry-k-clustertreeactions-browser", cwd=CHERRY, argv=vitest + ["--project", "renderer-browser", "src/renderer/src/pages/agents/components/__tests__/ClusterTreeActions.f27f.test.tsx"], timeout=420),
        ],
        "cherry-extra": [
            dict(name="cherry-extra-clusterActionsContract", cwd=CHERRY, argv=vitest + ["--project", "main", "src/main/services/agents/services/channels/__tests__/clusterActionsContract.test.ts"], timeout=300),
            dict(name="cherry-k-r5label-browser-wrapped", cwd=CHERRY, argv=vitest + ["--config", str(ROOT / "test_reports/f27/r5/r2d/vitest.r2d.config.ts"), "--project", "renderer-browser", "src/renderer/src/pages/agents/components/__tests__/R5LabelHoverAudit.r2d.test.tsx"], timeout=420),
        ],
        "module3": [
            dict(name="m3-capability", cwd=M3, argv=[PY, "-m", "pytest", "-q", "test_capability_semantics.py", "test_capability_semantics_projection.py", "test_capability_keys.py"], timeout=300),
            dict(name="m3-undo", cwd=M3, argv=[PY, "-m", "pytest", "-q"] + undo_files, timeout=300),
        ],
        "module0": [
            dict(name="m0-f28-consumer", cwd=M0, argv=[PY, "-m", "pytest", "-q", "test_f28_capability_semantics_consumer.py"], timeout=300),
            dict(name="m0-f34-limits", cwd=M0, argv=[PY, "-m", "pytest", "-q", "test_f34_subagent_limits_timeouts.py"], timeout=300),
            dict(name="m0-u0-http-bridge", cwd=M0, argv=[PY, "test_u0_http_bridge.py"], timeout=300),
            dict(name="m0-u0", cwd=M0, argv=[PY, "test_u0.py"], timeout=300),
        ],
        "f39-evidence": [
            dict(name="w0-validate-schemas", cwd=ROOT, argv=[PY, "test_reports/f39/w0/validate_schemas.py"], timeout=120),
            dict(name="w0-root2-reverify", cwd=ROOT, argv=[PY, "test_reports/f39/w0/root2/reverify_root2_draft.py"], timeout=120),
            dict(name="w0-root2-oneof", cwd=ROOT, argv=[PY, "test_reports/f39/w0/root2/check_oneof.py"], timeout=120),
            dict(name="w0-invariants", cwd=ROOT, argv=[PY, "test_reports/f39/w0/check_invariants.py"], timeout=120),
            dict(name="w0-activity", cwd=ROOT, argv=[PY, "test_reports/f39/w0/check_activity_oracle.py"], timeout=120),
            dict(name="w0-truthiness", cwd=ROOT, argv=[PY, "test_reports/f39/w0/check_abort_truthiness.py"], timeout=120),
            dict(name="w0-semantic", cwd=ROOT, argv=[PY, "test_reports/f39/w0/check_semantic_invariants.py"], timeout=120),
            dict(name="w0-diff-vs-public", cwd=ROOT, argv=[PY, "test_reports/f39/w0/diff_vs_public.py"], timeout=120),
            dict(name="graph-all", cwd=ROOT, argv=[PY, "test_reports/f39/graph/check_independent_set.py", "--all"], timeout=120),
            dict(name="graph-order", cwd=ROOT, argv=[PY, "test_reports/f39/graph/check_independent_set.py", "--check-order"], timeout=120),
            dict(name="graph-P0-recheck", cwd=ROOT, argv=[PY, "test_reports/f39/graph/check_independent_set.py", "--set", "WP1,WP2"], timeout=120),
        ],
        "geass": [
            dict(name="geass-validate-landing", cwd=ROOT, argv=[PY, "test_reports/f39/geass_landing_20261105/validate_landing.py"], timeout=180),
        ],
    }


def run_case(c: dict) -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env.setdefault("PYTHONIOENCODING", "utf-8")
    env["NO_COLOR"] = "1"
    env["FORCE_COLOR"] = "0"
    env["CI"] = "1"
    t0 = time.time()
    before = avail_mb()
    timed_out = False
    try:
        p = subprocess.run(
            c["argv"],
            cwd=str(c["cwd"]),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=c["timeout"],
        )
        rc = p.returncode
        stdout, stderr = p.stdout, p.stderr
    except subprocess.TimeoutExpired as e:
        timed_out = True
        rc = "TIMEOUT"
        stdout = (e.stdout or "") if isinstance(e.stdout, str) else (e.stdout or b"").decode("utf-8", "replace")
        stderr = (e.stderr or "") if isinstance(e.stderr, str) else (e.stderr or b"").decode("utf-8", "replace")
    dur = round(time.time() - t0, 2)
    after = avail_mb()
    log_path = OUT / f"{c['name']}.log"
    with log_path.open("w", encoding="utf-8", errors="replace") as fh:
        fh.write(f"CMD: {' '.join(c['argv'])}\n")
        fh.write(f"CWD: {c['cwd']}\n")
        fh.write(f"RC: {rc}\n")
        fh.write(f"DURATION_S: {dur}\n")
        fh.write(f"AVAIL_MB_BEFORE: {before}\nAVAIL_MB_AFTER: {after}\n")
        fh.write("\n----- STDOUT -----\n")
        fh.write(stdout or "")
        fh.write("\n----- STDERR -----\n")
        fh.write(stderr or "")
    combined = (stdout or "") + "\n" + (stderr or "")
    counts = parse_counts(combined)
    rec = dict(
        name=c["name"],
        cwd=str(c["cwd"]),
        cmd=" ".join(c["argv"]),
        rc=rc,
        timeout=timed_out,
        duration_s=dur,
        counts=counts,
        avail_before=before,
        avail_after=after,
        log=str(log_path.relative_to(ROOT)),
    )
    tail = strip_ansi("\n".join((stdout or "").strip().splitlines()[-4:]))
    rec["tail"] = tail
    return rec


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    ap = argparse.ArgumentParser()
    ap.add_argument("group")
    ap.add_argument("--keep-results", action="store_true")
    args = ap.parse_args()
    groups = build_cases()
    if args.group not in groups:
        print(f"unknown group: {args.group}; have {list(groups)}")
        return 2

    started = datetime.now().isoformat(timespec="seconds")
    results = []
    print(f"GROUP {args.group} start {started} avail={avail_mb()}MB")
    for c in groups[args.group]:
        rec = run_case(c)
        results.append(rec)
        print(f"[{rec['name']}] rc={rec['rc']} dur={rec['duration_s']}s counts={rec['counts']} avail={rec['avail_after']}MB")
        if rec["tail"]:
            print("   tail: " + rec["tail"].replace("\n", " | "))
        sys.stdout.flush()

    res_path = OUT / f"results_{args.group}.json"
    with res_path.open("w", encoding="utf-8") as fh:
        json.dump(dict(group=args.group, started=started, finished=datetime.now().isoformat(timespec="seconds"), results=results), fh, ensure_ascii=False, indent=2)
    print(f"RESULTS -> {res_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
