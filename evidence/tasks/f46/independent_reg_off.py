"""f46 P5e 独立复核 · 回归 off 基线（f45 既有精确 prompt 断言 + 新核 rules/skills）。

自写命令：EUREKA_SYSTEM_HINT=off 跑 3 个既有/相邻套件，断言全绿。
"""

from __future__ import annotations

import re

import independent_common as C

FILES = (
    "test_prompt_assembly_suffix.py",
    "test_prompt_assembly_cache.py",
    "test_kernel_rules_skills.py",
)


def main():
    C.bootstrap()
    run = C.run_pytest(FILES, {"EUREKA_SYSTEM_HINT": "off"}, 90.0, "reg_off")
    summary = run.get("summary", "")
    if run["timed_out"]:
        raise RuntimeError("off 回归 pytest 超时（deadline 90s）")
    if run["rc"] != 0:
        raise C.VerificationError("off 回归 rc=%s summary=%r stderr=%s"
                                  % (run["rc"], summary, run["stderr_tail"]))
    if "failed" in summary or "error" in summary.lower():
        raise C.VerificationError("off 回归非全绿 summary=%r" % summary)
    if "passed" not in summary:
        raise C.VerificationError("off 回归无 passed 摘要: %r" % summary)
    match = re.search(r"(\d+) passed", summary)
    passed = int(match.group(1)) if match else None
    if not passed:
        raise C.VerificationError("off 回归 passed 数为 0: %r" % summary)
    return {
        "files": list(FILES),
        "rc": run["rc"],
        "summary": summary,
        "passed": passed,
        "cmd": run["cmd"],
        "stdout_path": run["stdout_path"],
    }


if __name__ == "__main__":
    raise SystemExit(C.run_gate(main, "reg_off"))
