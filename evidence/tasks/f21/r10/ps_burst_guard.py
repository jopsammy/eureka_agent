# -*- coding: utf-8 -*-
"""ps_burst_guard.py — F21 R10 蓝窗风暴应急抑制看护闸（2026-10-08）

背景：F20 支线 b6/b63d live 轮询循环（powershell -Command "Start-Sleep -Seconds 110; ...")
父进程 = opencode 会话（ppid 实测），每 ~110s 创建一次新 powershell.exe + conhost，
未带无窗旗标 ⇒ 可见蓝窗持续弹出（人类 2026-10-08 15:4x 报告「弹蓝窗风暴」）。

原理：psutil 枚举（零 spawn）+ ctypes EnumWindows，仅对【可见 console 窗口】中
cmdline 命中窄签名的进程执行 ShowWindow(SW_HIDE)。防误伤：签名仅覆盖 F20 live
轮询族；人类 Trae 终端 / 其它 powershell 不匹配、不动。

协议：创建 ps_guard.STOP ⇒ 退出；日志 ps_guard.log（隐藏事件=证据）。
启动：pythonw ps_burst_guard.py（creationflags = CREATE_NO_WINDOW|DETACHED）
"""
import ctypes
import ctypes.wintypes as wt
import io
import os
import time

import psutil

ROOT = r'd:\eureka_agent\test_reports\f21\r10'
LOG = os.path.join(ROOT, 'ps_guard.log')
STOP = os.path.join(ROOT, 'ps_guard.STOP')
os.makedirs(ROOT, exist_ok=True)

SIGS = ('start-sleep -seconds', 'b63d_console', 'f20_live', 'test_reports\\f', 'test_reports/f')


def log(msg):
    with io.open(LOG, 'a', encoding='utf-8') as f:
        f.write('%s | %s\n' % (time.strftime('%m-%d %H:%M:%S'), msg))


def cmdline_of(pid):
    try:
        return ' '.join(psutil.Process(pid).cmdline() or [])
    except Exception:
        return ''


user32 = ctypes.windll.user32
WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)

log('=== guard start pid=%d ===' % os.getpid())
hidden_total = 0
while True:
    if os.path.exists(STOP):
        log('STOP file detected, exit')
        break
    hits = []

    def cb(h, l):
        try:
            buf = ctypes.create_unicode_buffer(256)
            user32.GetClassNameW(h, buf, 256)
            cls = buf.value
            if cls not in ('ConsoleWindowClass', 'CASCADIA_HOSTING_WINDOW_CLASS'):
                return True
            if not user32.IsWindowVisible(h):
                return True
            pid = wt.DWORD()
            user32.GetWindowThreadProcessId(h, ctypes.byref(pid))
            cl = cmdline_of(pid.value).lower()
            if any(s in cl for s in SIGS):
                t = ctypes.create_unicode_buffer(200)
                user32.GetWindowTextW(h, t, 200)
                hits.append((pid.value, cls, t.value[:80]))
                user32.ShowWindow(h, 0)  # SW_HIDE
            return True
        except Exception:
            return True

    try:
        user32.EnumWindows(WNDENUMPROC(cb), 0)
    except Exception as e:
        log('enum err %s' % e)
    if hits:
        hidden_total += len(hits)
        for hh in hits:
            log('HIDE pid=%s cls=%s title=%s total=%d' % (hh[0], hh[1], hh[2], hidden_total))
    time.sleep(0.12)
