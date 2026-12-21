# -*- coding: utf-8 -*-
"""红先证（两跑制）：packaged 桥有界重启 + CUI 目录同源。

- RED：源码反事实变异（禁用重启 / 移除 CUI env 注入）→ vitest 对应用例失败；
- GREEN：恢复源码 → 全绿。
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:  # noqa: BLE001
    pass

_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_CHERRY = os.path.join(_ROOT, "cherry-studio-v1.9")
_TS = os.path.join(_CHERRY, "src", "main", "services", "BridgeProcessManager.ts")
_TEST = "src/main/services/__tests__/BridgeProcessManager.test.ts"


def _run_vitest():
    cmd = ["node", "node_modules/vitest/vitest.mjs", "run", "--project", "main", _TEST]
    r = subprocess.run(cmd, cwd=_CHERRY, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=280)
    out = re.sub(r"\x1b\[[0-9;]*m", "", r.stdout + r.stderr)
    m = re.search(r"Tests\s+(\d+) failed", out)
    failed = int(m.group(1)) if m else 0
    passed = bool(re.search(r"Tests\s+\d+ passed", out)) and r.returncode == 0
    return r.returncode, failed, passed, out


def _mutate_replace(old, new):
    backup = _TS + ".redbak"
    shutil.copyfile(_TS, backup)
    try:
        text = open(_TS, "r", encoding="utf-8").read()
        if old not in text:
            raise AssertionError("mutation anchor not found")
        open(_TS, "w", encoding="utf-8").write(text.replace(old, new, 1))
    except Exception:
        shutil.copyfile(backup, _TS)
        os.remove(backup)
        raise
    return backup


def _restore(backup):
    shutil.copyfile(backup, _TS)
    os.remove(backup)


def _case(name, old, new):
    backup = _mutate_replace(old, new)
    try:
        red_rc, red_failed, _, _ = _run_vitest()
    finally:
        _restore(backup)
    green_rc, green_failed, green_passed, _ = _run_vitest()
    red_ok = red_rc != 0 and red_failed > 0
    green_ok = green_rc == 0 and green_passed and green_failed == 0
    print("%-28s RED(failed=%d) %s | GREEN %s" % (
        name, red_failed, "ok" if red_ok else "FAILED",
        "ok" if green_ok else "FAILED"))
    return red_ok and green_ok


def main():
    results = [
        _case("packaged 桥有界重启",
              "    this._scheduleRestart(now)",
              "    // disabled restart (red probe)"),
        _case("CUI 目录同源 env",
              "    env.EUREKA_CUI_DATA_DIR = resolveBridgeCuiDataDir(spec, this.envFn(), this.getUserDataDir())",
              "    // disabled cui env (red probe)"),
    ]
    print("summary:", "RED+GREEN ok" if all(results) else "FAILED")
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
