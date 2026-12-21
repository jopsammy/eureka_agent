"""f43 robustness4 红先证（变因对照 / 消融，popper-sword 手法 7）。

对三处承重实现做最小消融（改回旧行为）→ 跑 vitest（期望红）→ 还原 → 再跑（期望绿）。
- A 陈旧死 pid sidecar 同口：去掉 alive 判定 → 误报 bridge_pid_mismatch（红）。
- B 活且健康 sidecar attach：短路 attach 分支 → 假就绪不得 attach（红）。
- C pid 活但 healthz 坏：去掉「活则不 spawn」守卫 → 会 spawn 第二桥（红）。
任何一步非预期即非零退出，证据由 stdout JSON 承载。经 test_entry_adapter.py 执行。
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys

CHERRY = r"D:\eureka_agent\cherry-studio-v1.9"
PROVIDER = os.path.join(CHERRY, "src/main/services/BridgeRuntimeProvider.ts")
TEST = "src/main/services/__tests__/BridgeRuntimeProvider.test.ts"

CASES = [
    {
        "id": "red_stale_dead_pid_same_port",
        "file": PROVIDER,
        "old": "    const sidecarPid = afterPort === port && afterPid !== null && afterPidAlive ? afterPid : null",
        "new": "    const sidecarPid = afterPort === port && afterPid !== null ? afterPid : null",
        "expect_red_hint": "bridge_pid_mismatch",
    },
    {
        "id": "red_healthy_sidecar_attach",
        "file": PROVIDER,
        "old": "      const health = await this.checkHealth(base, expectedPid)\n      if (health.ok) {",
        "new": "      const health = await this.checkHealth(base, expectedPid)\n      if (false && health.ok) {",
        "expect_red_hint": "bridge_unhealthy",
    },
    {
        "id": "red_live_unhealthy_refuse_spawn",
        "file": PROVIDER,
        "old": "      if (expectedPid !== undefined && this.isPidAlive(expectedPid)) {",
        "new": "      if (false) {",
        "expect_red_hint": "spawn",
    },
]


def run_vitest(node: str) -> tuple[int, str]:
    cmd = [
        node,
        "node_modules/vitest/vitest.mjs",
        "run",
        "--project",
        "main",
        "--pool=threads",
        "--maxWorkers=1",
        "--minWorkers=1",
        TEST,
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
    node = (
        shutil.which("node")
        or shutil.which("node.exe")
        or r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe"
    )
    if not node or not os.path.exists(node):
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
            red_rc, red_out = run_vitest(node)
            entry["red_rc"] = red_rc
            entry["red_hint_seen"] = case["expect_red_hint"].lower() in red_out.lower()
            entry["red_tail"] = red_out[-600:]
        finally:
            if original is not None:
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write(original)
        green_rc, green_out = run_vitest(node)
        entry["green_rc"] = green_rc
        entry["green_tail"] = green_out[-300:]
        entry["status"] = "PASS" if entry.get("red_rc", 0) != 0 and green_rc == 0 else "FAIL"
        results.append(entry)
    ok = all(r.get("status") == "PASS" for r in results)
    print(json.dumps({"status": "PASS" if ok else "FAIL", "cases": results}, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
