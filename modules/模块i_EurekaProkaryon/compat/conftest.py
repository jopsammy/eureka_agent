"""pytest 会话级代码时间墙（A0-COMPAT）。

- 整轮 ≤ 120s：超出则把退出码改为 1（不让超墙跑被当成绿）。
- 每用例 ≤ 30s：见 test_compat.py 的 autouse `_case_wall` fixture。
"""

from __future__ import annotations

import time

import pytest

SESSION_WALL_S = 120.0
_T0 = time.monotonic()


def pytest_sessionfinish(session, exitstatus):  # noqa: ARG001
    elapsed = time.monotonic() - _T0
    if elapsed > SESSION_WALL_S:
        print(f"\n[wall] SESSION WALL EXCEEDED: {elapsed:.2f}s > {SESSION_WALL_S:.0f}s")
        if session.exitstatus == 0:
            session.exitstatus = 1
    else:
        print(f"\n[wall] session elapsed {elapsed:.2f}s (limit {SESSION_WALL_S:.0f}s)")
