"""f43 robustness3 红先证（变因对照 / 消融，popper-sword 手法 7）。

对三处承重实现做最小消融（改回旧行为）→ 跑对应 vitest（期望红）→ 还原 → 再跑（期望绿）。
任何一步非预期即非零退出，证据由 stdout JSON 承载。经 test_entry_adapter.py 执行。
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time

CHERRY = r"D:\eureka_agent\cherry-studio-v1.9"

CASES = [
    {
        "id": "red_manager_kernel_fail_bridge_attempted",
        "file": os.path.join(CHERRY, "src/main/services/EurekaRuntimeManager.ts"),
        "old": "const dependencySteps: StepName[] = ['kernel', 'bridge']",
        "new": "const dependencySteps: StepName[] = ['kernel']",
        "tests": ["src/main/services/__tests__/EurekaRuntimeManager.test.ts"],
        "expect_red_hint": "bridge",
    },
    {
        "id": "red_owned_kernel_stop",
        "file": os.path.join(CHERRY, "src/main/services/KernelRuntimeProvider.ts"),
        "old": "    if (!this.ownsColdStart) return\n    this.ownsColdStart = false",
        "new": "    if (!this.ownsColdStart) return\n    this.ownsColdStart = false\n    return",
        "tests": ["src/main/services/__tests__/KernelRuntimeProvider.test.ts"],
        "expect_red_hint": "owned",
    },
    {
        "id": "red_mode_control_pending_gate",
        "file": os.path.join(CHERRY, "src/main/services/EurekaModeControlService.ts"),
        "old": "  if (deps.baseUrl) return true\n  try {",
        "new": "  return true\n  try {",
        "tests": ["src/main/services/__tests__/EurekaModeControlService.test.ts"],
        "expect_red_hint": "pending",
    },
]


def run_vitest(node: str, tests: list[str]) -> tuple[int, str]:
    cmd = [
        node,
        "node_modules/vitest/vitest.mjs",
        "run",
        "--project",
        "main",
        "--pool=threads",
        "--maxWorkers=1",
        "--minWorkers=1",
        *tests,
    ]
    env = dict(os.environ)
    env["NODE_OPTIONS"] = "--max-old-space-size=768"
    try:
        proc = subprocess.run(
            cmd,
            cwd=CHERRY,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=90,
            creationflags=0x08000000,
        )
        return proc.returncode, proc.stdout
    except subprocess.TimeoutExpired as exc:
        return 124, f"TIMEOUT {exc}"


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    node = shutil.which("node") or shutil.which("node.exe")
    if not node:
        print(json.dumps({"status": "BLOCKED", "reason": "node not found"}))
        return 2
    results = []
    for case in CASES:
        path = case["file"]
        original = None
        entry = {"id": case["id"]}
        try:
            with open(path, encoding="utf-8") as fh:
                original = fh.read()
            if case["old"] not in original:
                entry.update({"status": "BAD_PATCH_TARGET", "old_found": False})
                results.append(entry)
                continue
            patched = original.replace(case["old"], case["new"], 1)
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(patched)
            red_rc, red_out = run_vitest(node, case["tests"])
            entry["red_rc"] = red_rc
            entry["red_hint_seen"] = case["expect_red_hint"].lower() in red_out.lower()
            entry["red_tail"] = red_out[-700:]
        finally:
            if original is not None:
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write(original)
        green_rc, green_out = run_vitest(node, case["tests"])
        entry["green_rc"] = green_rc
        entry["green_tail"] = green_out[-400:]
        entry["status"] = (
            "PASS" if entry.get("red_rc", 0) != 0 and green_rc == 0 else "FAIL"
        )
        results.append(entry)
    ok = all(r.get("status") == "PASS" for r in results)
    print(json.dumps({"status": "PASS" if ok else "FAIL", "cases": results}, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
