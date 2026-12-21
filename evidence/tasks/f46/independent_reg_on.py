"""f46 P5e 独立复核 · 回归 on 组（f46 新测试在 on 下全绿）。

自写命令：不设 EUREKA_SYSTEM_HINT 于父环境（用例自行控制 on/off），跑 4 个 f46 套件，
断言全绿。
"""

from __future__ import annotations

import re

import independent_common as C

FILES = (
    "test_system_env_hint.py",
    "test_prompt_assembly_system_hint.py",
    "test_execution_system_hint.py",
    "test_server_system_hint.py",
)


def main():
    C.bootstrap()
    run = C.run_pytest(FILES, {"EUREKA_SYSTEM_HINT": None}, 95.0, "reg_on")
    summary = run.get("summary", "")
    if run["timed_out"]:
        raise RuntimeError("on 回归 pytest 超时（deadline 95s）")
    if run["rc"] != 0:
        raise C.VerificationError("on 回归 rc=%s summary=%r stderr=%s"
                                  % (run["rc"], summary, run["stderr_tail"]))
    if "failed" in summary or "error" in summary.lower():
        raise C.VerificationError("on 回归非全绿 summary=%r" % summary)
    if "passed" not in summary:
        raise C.VerificationError("on 回归无 passed 摘要: %r" % summary)
    match = re.search(r"(\d+) passed", summary)
    passed = int(match.group(1)) if match else None
    if not passed:
        raise C.VerificationError("on 回归 passed 数为 0: %r" % summary)
    return {
        "files": list(FILES),
        "rc": run["rc"],
        "summary": summary,
        "passed": passed,
        "cmd": run["cmd"],
        "stdout_path": run["stdout_path"],
    }


if __name__ == "__main__":
    raise SystemExit(C.run_gate(main, "reg_on"))
