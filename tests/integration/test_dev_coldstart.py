# -*- coding: utf-8 -*-
"""F：dev 冷启动冒烟（2026-08-26 策略文档 §八 Batch 3）。

防的是哪类漂移：rolldown/vite dev 四连错（2026-08-26 逃逸实证——dev 冷启动
路径零自动化，配置漂移直到人类手动起 dev 才暴露）。

两条不变量：
1. electron-vite build 冷构建成功（不带 typecheck——类型检查有独立覆盖口径，
   本测试钉的是构建管线本身）。
2. dev 冷启动后渲染层 5173 与 API 面 23334 可访问，且启动日志无致命模式。

注意：node.exe 被 PowerShell 直启拒绝（环境策略），一律经本进程 python
subprocess 拉起 pnpm（shell=True 走 pnpm.cmd）。
"""
from __future__ import annotations

import os
import socket
import subprocess
import tempfile
import time

import pytest

CHERRY_DIR = os.path.join(REPO_ROOT := os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")), "cherry-studio-v1.9")
DEV_LOG = os.path.join(tempfile.gettempdir(), "eureka_itest_dev_coldstart.log")
BUILD_LOG = os.path.join(tempfile.gettempdir(), "eureka_itest_build.log")

# 启动日志致命模式（ denylist 刻意收紧：只钉"确定致命"，不误伤 warning 噪音）
FATAL_PATTERNS = [
    "Failed to resolve",
    "Cannot find module",
    "Module not found",
    "EADDRINUSE",
    "Uncaught",
    # 2026-09-13 F7 G-7a：Electron 主进程 load 期崩溃签名补项——原清单漏报
    # `App threw an error during load`（F7 watcher 宿主早于 app ready 创建缺陷的日志形态，
    # 仅被端口断言捕获）。见 .trae/documents/20260913_模块0_dev冷启动致命模式补项.md。
    "App threw an error during load",
    "cannot be created before app is ready",
]


def _port_open(port: int) -> bool:
    """双栈探测：vite 在 localhost 上可能只听 IPv6 ::1（2026-08-26 实证：
    vite 报 5173 占用但 127.0.0.1 connect 不通——5173 被 ::1 绑定者占着）。"""
    for family, addr in ((socket.AF_INET, "127.0.0.1"), (socket.AF_INET6, "::1")):
        s = socket.socket(family, socket.SOCK_STREAM)
        s.settimeout(1)
        try:
            if s.connect_ex((addr, port)) == 0:
                return True
        except OSError:
            continue
        finally:
            s.close()
    return False


def _wait_port(port: int, timeout: float) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if _port_open(port):
            return True
        time.sleep(1.0)
    return False


def test_build_smoke():
    """冷构建：electron-vite build 必须零错误完成。"""
    with open(BUILD_LOG, "w", encoding="utf-8", errors="replace") as log:
        r = subprocess.run(
            "pnpm exec electron-vite build",
            shell=True, cwd=CHERRY_DIR, stdout=log, stderr=subprocess.STDOUT,
            timeout=600,
         creationflags=(0x08000000 if os.name == "nt" else 0))
    assert r.returncode == 0, f"electron-vite build 失败（日志: {BUILD_LOG}）"


def _read_log() -> str:
    try:
        with open(DEV_LOG, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def _read_log_stripped() -> str:
    """剥 ANSI 颜色码（rolldown-vite 输出把端口号也裹在样式码里，2026-08-26 实证）。"""
    import re

    return re.sub(r"\x1b\[[0-9;]*m", "", _read_log())


def _wait_renderer_port(timeout: float, exclude: set[int] | None = None) -> int:
    """探测渲染层实际端口（vite 从 5173 起顺移）。

    2026-08-26 实证：dev 日志经 pnpm→npm→electron-vite 多层管道缓冲，解析日志
    等就绪行会假超时（行在缓冲区里没落盘）。改为直接扫端口 + HTTP 确认；
    exclude 排除测试启动前已监听的端口（既有 dev 实例），防止误判通过。
    """
    import httpx

    excluded = exclude or set()
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        for port in range(5173, 5181):
            if port in excluded or not _port_open(port):
                continue
            try:
                r = httpx.get(f"http://localhost:{port}/", timeout=2.0, trust_env=False)
                if r.status_code == 200:
                    return port
            except Exception:
                continue
        time.sleep(1.0)
    raise AssertionError(f"渲染层新端口 5173-5180 均未就绪（排除既有: {sorted(excluded)}，日志: {DEV_LOG}）")


def _wait_log_pattern(pattern: str, timeout: float) -> None:
    """等 dev 日志出现指定模式（日志有多层管道缓冲，给足超时）。"""
    import re

    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if re.search(pattern, _read_log_stripped()):
            return
        time.sleep(2.0)
    raise AssertionError(f"dev 日志未出现模式 {pattern!r}（日志: {DEV_LOG}）")


def test_dev_cold_start_log_healthy():
    """冷启动日志健康：构建三阶段成功 + 渲染层就绪行 + 无致命模式（任何环境可跑）。

    2026-08-26 实证：Cherry 有单实例锁（index.ts requestSingleInstanceLock），
    已有实例在跑时第二个 dev 会在 "starting electron app" 后退出并拆掉 vite
    监听——所以端口级断言拆到 test_dev_cold_start_ports（需空闲环境）。
    """
    with open(DEV_LOG, "w", encoding="utf-8", errors="replace") as log:
        proc = subprocess.Popen(
            "pnpm dev",
            shell=True, cwd=CHERRY_DIR, stdout=log, stderr=subprocess.STDOUT,
         creationflags=(0x08000000 if os.name == "nt" else 0))
        try:
            _wait_log_pattern(r"electron main process built successfully", 120.0)
            _wait_log_pattern(r"electron preload scripts built successfully", 60.0)
            _wait_log_pattern(r"dev server running for the electron renderer process at:", 180.0)
            _wait_log_pattern(r"starting electron app", 60.0)
            # 稳态观察，捕获延迟暴露的启动错误
            time.sleep(10.0)
        finally:
            subprocess.run(f"taskkill /PID {proc.pid} /T /F", shell=True, capture_output=True, creationflags=(0x08000000 if os.name == "nt" else 0))

    content = _read_log_stripped()
    hits = [p for p in FATAL_PATTERNS if p in content]
    assert not hits, f"dev 冷启动日志含致命模式 {hits}（日志: {DEV_LOG}）"


def test_dev_cold_start_ports():
    """冷启动端口级断言（要求无既有 dev 实例——单实例锁下第二实例必退出）。"""
    preoccupied = {p for p in range(5173, 5181) if _port_open(p)}
    api_preoccupied = _port_open(23334)
    if preoccupied or api_preoccupied:
        pytest.skip(
            f"存在运行中的 dev 实例（占用 {sorted(preoccupied)}"
            f"{'+23334' if api_preoccupied else ''}）——Cherry 单实例锁下第二实例"
            "必退出，端口级冷启动断言需空闲环境；日志健康面由 test_dev_cold_start_log_healthy 覆盖"
        )

    with open(DEV_LOG, "w", encoding="utf-8", errors="replace") as log:
        proc = subprocess.Popen(
            "pnpm dev",
            shell=True, cwd=CHERRY_DIR, stdout=log, stderr=subprocess.STDOUT,
         creationflags=(0x08000000 if os.name == "nt" else 0))
        try:
            renderer_port = _wait_renderer_port(timeout=180.0, exclude=preoccupied)
            assert _wait_port(23334, timeout=60.0), f"API 面 23334 未就绪（日志: {DEV_LOG}）"
            time.sleep(10.0)
            assert proc.poll() is None, f"dev 进程提前退出，rc={proc.returncode}（日志: {DEV_LOG}）"
        finally:
            subprocess.run(f"taskkill /PID {proc.pid} /T /F", shell=True, capture_output=True, creationflags=(0x08000000 if os.name == "nt" else 0))

    content = _read_log_stripped()
    hits = [p for p in FATAL_PATTERNS if p in content]
    assert not hits, f"dev 冷启动日志含致命模式 {hits}（日志: {DEV_LOG}）"
