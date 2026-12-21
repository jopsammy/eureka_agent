"""f46 P5a：``server.main`` 启动日志（通道 A 单测）。

覆盖（f46 接口冻结 §六）：
1. 设置 ``EUREKA_KERNEL_LOG_PATH`` 临时文件 → ``main`` 在 ``build_runtime`` 之前写一行
   ``system_hint: enabled=... os=... chinese=... text=...``（四字段）。
2. ``EUREKA_SYSTEM_HINT=off`` → 日志 ``enabled=False`` / ``text=None``。
3. 证明「日志先于 build_runtime」：桩在 build_runtime 入口读日志文件，此时已含该行。

时间墙：``session/conftest.py``（单例 ≤30s、整轮 ≤120s；f46 autouse 默认 off）。
"""

from __future__ import annotations

import logging
import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import server  # noqa: E402

_HINT = "本系统属于 windows 系统，是中文系统。"


class _Sentinel(Exception):
    """在 build_runtime 处抛出，阻断真实启动，证明日志已先写入。"""


def _drop_kernel_handlers() -> None:
    logger = logging.getLogger("eureka.kernel")
    for handler in list(logger.handlers):
        if getattr(handler, "_eureka_kernel_log", None):
            logger.removeHandler(handler)
            try:
                handler.close()
            except Exception:  # noqa: BLE001 - 清理失败不影响判定
                pass


@pytest.fixture(autouse=True)
def _clean_kernel_logger(monkeypatch):
    monkeypatch.delenv("EUREKA_EXEC_CONFIG", raising=False)
    monkeypatch.delenv("EUREKA_TRUTH_DB", raising=False)
    _drop_kernel_handlers()
    yield
    _drop_kernel_handlers()


def _run_main_with_sentinel(tmp_path, monkeypatch, observed: dict) -> None:
    log_path = tmp_path / "kernel.log"
    monkeypatch.setenv(server.KERNEL_LOG_PATH_ENV, str(log_path))

    def fake_build_runtime(config, json_data=None):
        observed["log_at_build"] = (
            log_path.read_text(encoding="utf-8", errors="replace")
            if log_path.exists() else ""
        )
        raise _Sentinel("stop before real startup")

    monkeypatch.setattr(server, "build_runtime", fake_build_runtime)
    with pytest.raises(_Sentinel):
        server.main(["--host", "127.0.0.1", "--port", "0"])
    observed["log_path"] = log_path


def test_main_logs_hint_line_before_build_runtime(tmp_path, monkeypatch):
    observed: dict = {}
    monkeypatch.setenv("EUREKA_SYSTEM_HINT", "on")
    monkeypatch.setenv("EUREKA_SYSTEM_HINT_OS", "windows")
    monkeypatch.setenv("EUREKA_SYSTEM_HINT_CHINESE", "true")

    _run_main_with_sentinel(tmp_path, monkeypatch, observed)

    at_build = observed["log_at_build"]
    assert "system_hint:" in at_build, "日志未在 build_runtime 之前写入"

    content = observed["log_path"].read_text(encoding="utf-8", errors="replace")
    lines = [line for line in content.splitlines() if "system_hint:" in line]
    assert len(lines) == 1, lines
    line = lines[0]
    assert line.count("system_hint:") == 1
    assert "enabled=True" in line
    assert "os=windows" in line
    assert "chinese=True" in line
    assert _HINT in line


def test_main_logs_disabled_when_off(tmp_path, monkeypatch):
    observed: dict = {}
    monkeypatch.setenv("EUREKA_SYSTEM_HINT", "off")

    _run_main_with_sentinel(tmp_path, monkeypatch, observed)

    content = observed["log_path"].read_text(encoding="utf-8", errors="replace")
    lines = [line for line in content.splitlines() if "system_hint:" in line]
    assert len(lines) == 1, lines
    line = lines[0]
    assert "enabled=False" in line
    assert "text=None" in line
    assert "os=" in line
    assert "chinese=" in line
