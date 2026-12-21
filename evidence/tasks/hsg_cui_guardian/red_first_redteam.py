# -*- coding: utf-8 -*-
"""红队 S5/S8/S9 红先证（两跑制，直接驱动红队 repro）。

对每条：先做**源码反事实变异**（禁用被测行为）→ 跑红队 repro 期望 VULNERABLE/False；
恢复源码 → 再跑期望 SAFE/True。S1b 仅记录（外部硬杀 producer 的 learner 兜底为 residual）。

运行：python test_reports/hsg_cui_guardian/red_first_redteam.py
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:  # noqa: BLE001
    pass

_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_RT = os.path.join(_ROOT, "test_reports", "redteam_hsg_cui")
_AUX = os.path.join(_ROOT, "modules", "模块0_核适配层", "u0_aux_guardian.py")
_WD = os.path.join(_ROOT, "modules", "模块0_核适配层", "u0_parent_watchdog.py")
_LEARNER = os.path.join(_ROOT, "modules", "模块14_崔判官系统", "cui", "f1",
                        "concurrency", "b4", "learner_process.py")


def _run(script, timeout=90):
    r = subprocess.run([sys.executable, os.path.join(_RT, script)],
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=timeout)
    for line in (r.stdout + "\n" + r.stderr).splitlines():
        if line.startswith("RESULT "):
            try:
                return json.loads(line[len("RESULT "):])
            except ValueError:
                pass
    return {"verdict": "NO_RESULT", "raw": (r.stdout + r.stderr)[-500:]}


def _mutate(path, old, new):
    backup = path + ".redbak"
    shutil.copyfile(path, backup)
    try:
        text = open(path, "r", encoding="utf-8").read()
        if old not in text:
            raise AssertionError("mutation anchor not found in %s" % path)
        open(path, "w", encoding="utf-8").write(text.replace(old, new))
    except Exception:
        shutil.copyfile(backup, path)
        os.remove(backup)
        raise
    return backup


def _restore(path, backup):
    shutil.copyfile(backup, path)
    os.remove(backup)


def _run_with_mutation(path, old, new, script, *, corrupt_key, corrupt_val):
    """RED = 变异后 repro verdict 为 corrupt_val；GREEN = 恢复后 != corrupt_val。"""
    backup = _mutate(path, old, new)
    try:
        red = _run(script)
    finally:
        _restore(path, backup)
    red_ok = red.get("verdict") == corrupt_val
    green = _run(script)
    green_ok = green.get("verdict") != corrupt_val
    return red_ok and green_ok, red.get("verdict"), green.get("verdict")


def main():
    results = {}

    # ---- S5：禁用 lease 复读 → repro_5 应 VULNERABLE；恢复 → SAFE ----
    ok, red_v, green_v = _run_with_mutation(
        _AUX, 'if self.kernel_backend != "opencode":', 'if True:',
        "repro_5_lease_stale.py",
        corrupt_key="verdict", corrupt_val="VULNERABLE")
    results["S5"] = (ok, red_v, green_v)

    # ---- S8：禁用默认递归子进程清理 → repro_8 应 VULNERABLE；恢复 → SAFE ----
    ok, red_v, green_v = _run_with_mutation(
        _WD, "_kill_descendants(os.getpid())", "pass  # disabled",
        "repro_8_job_fallback.py",
        corrupt_key="verdict", corrupt_val="VULNERABLE")
    results["S8"] = (ok, red_v, green_v)

    # ---- S9：移除 start_new_session（连同注释串）→ static_audit False；恢复 → True ----
    s9_old = (
        '    # S9：POSIX 无 creationflags 语义，必须 start_new_session（等价 setsid）才算真 detached。\n'
        '    if os.name != "nt":\n'
        '        kwargs["start_new_session"] = True\n')
    s9_new = "    pass\n"
    backup = _mutate(_AUX, s9_old, s9_new)
    try:
        rec_red = _run_static()
    finally:
        _restore(_AUX, backup)
    rec_green = _run_static()
    red_ok = rec_red is False
    green_ok = rec_green is True
    results["S9"] = (red_ok and green_ok, "start_new_session=%s" % rec_red,
                     "start_new_session=%s" % rec_green)

    # ---- S1b（产品层真实 learner）：禁用 learner 侧看门狗 → VULNERABLE；恢复 → SAFE ----
    ok, red_v, green_v = _run_with_mutation(
        _LEARNER,
        "        start_learner_parent_watchdog()\n",
        "        pass  # disabled learner watchdog\n",
        "repro_1b_learner_real.py",
        corrupt_key="verdict", corrupt_val="VULNERABLE")
    results["S1b_real"] = (ok, red_v, green_v)

    # ---- S1b（generic mp，语言事实）：预期 VULNERABLE，记录不作为产品红 ----
    s1b = _run("repro_1b_mp_child_survival.py")
    results["S1b_generic"] = (s1b.get("verdict") == "VULNERABLE",
                              s1b.get("verdict"), "(语言事实)")

    print("\n=== red-first (red team repro) ===")
    all_ok = True
    for name, (ok, red, green) in results.items():
        # S1b_generic 是预期 VULNERABLE 的语言事实，不纳入 all_ok
        if name != "S1b_generic":
            all_ok = all_ok and ok
        print("%-11s %s | RED=%s | GREEN=%s" % (
            name, "RED+GREEN ok" if ok else "FAILED", red, green))
    return 0 if all_ok else 1


def _run_static():
    r = subprocess.run([sys.executable, os.path.join(_RT, "static_audit.py")],
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=90)
    text = r.stdout
    try:
        start = text.index("{")
        data = json.loads(text[start:])
        return bool(data["findings"]["S9_non_windows"]
                    ["uses_setsid_or_start_new_session"])
    except Exception:  # noqa: BLE001
        return None


if __name__ == "__main__":
    raise SystemExit(main())
