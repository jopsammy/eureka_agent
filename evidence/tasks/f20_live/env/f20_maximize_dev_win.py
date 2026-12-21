# -*- coding: utf-8 -*-
"""最大化 baseline dev 主窗口（electron pid=23352 顶层可见窗口）并验证视口变化。
只改窗口几何；不动任何进程与页面状态。"""
import ctypes
import ctypes.wintypes as w
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")

TARGET_PID = int(sys.argv[1]) if len(sys.argv) > 1 else 23352
user32 = ctypes.windll.user32
SW_MAXIMIZE = 3
SW_RESTORE = 9

found = []


@ctypes.WINFUNCTYPE(ctypes.c_bool, w.HWND, w.LPARAM)
def cb(hwnd, _):
    pid = w.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    if pid.value != TARGET_PID:
        return True
    if not user32.IsWindowVisible(hwnd):
        return True
    # 跳过有 owner 的子窗（工具/模态）；取顶层主窗
    if user32.GetWindow(hwnd, 4):  # GW_OWNER=4
        return True
    ln = user32.GetWindowTextLengthW(hwnd)
    title = ctypes.create_unicode_buffer(ln + 2)
    user32.GetWindowTextW(hwnd, title, ln + 1)
    found.append((hwnd, title.value))
    return True


user32.EnumWindows(cb, 0)
print("candidate windows:", [(h, t[:40]) for h, t in found])
assert found, "no visible top-level window for pid"

for hwnd, title in found:
    user32.ShowWindow(hwnd, SW_RESTORE)
    time.sleep(0.3)
    user32.ShowWindow(hwnd, SW_MAXIMIZE)
    time.sleep(0.5)
ry = w.RECT()
user32.GetWindowRect(found[0][0], ctypes.byref(ry))
print("window rect after maximize:", ry.left, ry.top, ry.right, ry.bottom,
      "size:", ry.right - ry.left, ry.bottom - ry.top)
