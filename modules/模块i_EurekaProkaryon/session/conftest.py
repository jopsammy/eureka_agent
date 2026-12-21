"""代码级时间墙（AGENTS §4.13 v46）。

- 单用例 ≤30s（`EUREKA_TEST_CASE_WALL_S` 可覆写）
- 整轮 ≤120s（`EUREKA_TEST_WHOLE_WALL_S` 可覆写）
- 触发即 `os._exit(97/98)`：不做"能超墙还继续跑"的假绿。
- 外部 `subprocess.run(timeout=)` 只作第二层，不替代本墙。
"""

from __future__ import annotations

import os
import sys
import threading
import time

import pytest

_PROCESS_START = time.monotonic()
_CASE_WALL_S = float(os.environ.get("EUREKA_TEST_CASE_WALL_S", "30"))
_WHOLE_WALL_S = float(os.environ.get("EUREKA_TEST_WHOLE_WALL_S", "120"))


def _arm(seconds: float, label: str, exit_code: int) -> threading.Timer:
    def _fire() -> None:
        sys.stderr.write(f"\n[WALL] {label} exceeded {seconds:.1f}s -> abort (code-level wall)\n")
        sys.stderr.flush()
        os._exit(exit_code)

    timer = threading.Timer(max(0.5, seconds), _fire)
    timer.daemon = True
    timer.start()
    return timer


if os.environ.get("EUREKA_TEST_WHOLE_WALL_ARMED") != "1":
    os.environ["EUREKA_TEST_WHOLE_WALL_ARMED"] = "1"
    _arm(_WHOLE_WALL_S, "whole-round", 98)


@pytest.fixture(autouse=True)
def _case_wall(request):
    elapsed = time.monotonic() - _PROCESS_START
    remaining = _WHOLE_WALL_S - elapsed
    seconds = max(0.5, min(_CASE_WALL_S, remaining))
    timer = _arm(seconds, f"case {request.node.name}", 97)
    try:
        yield
    finally:
        timer.cancel()


@pytest.fixture(autouse=True)
def _system_hint_off_baseline(monkeypatch):
    """f46 P5a：默认关闭系统环境提示，保护 f45 既有精确 prompt 断言。

    新测试需要开启时，在用例内再次 ``monkeypatch.setenv("EUREKA_SYSTEM_HINT", "on")``；
    用例内的 setenv 晚于本 fixture 执行，会覆盖 off 基线。不影响既有 ``_case_wall``。
    """
    monkeypatch.setenv("EUREKA_SYSTEM_HINT", "off")
    yield
