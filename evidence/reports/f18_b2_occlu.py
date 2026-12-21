# -*- coding: utf-8 -*-
"""F18 B2 · occlusion 解锁：z-order 勘察 + HWND_TOPMOST 一拍（topmost 必不被遮挡）→ rAF 复测。
窗口操作零进程触碰。若 topmost 后帧恢复 = 遮挡假说坐实。"""
import asyncio
import ctypes
import ctypes.wintypes as w
import json
import os
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "f16_live"))
sys.path.insert(0, os.path.join(HERE, "f16_live", "pw_probe"))

from e1_cdp_lib import connect_page, get_page_target, log  # noqa: E402
from e2_human_input import cdp_lock  # noqa: E402

user32 = ctypes.windll.user32


def dev_hwnd():
    out = subprocess.run(
        ["powershell", "-Command",
         "Get-NetTCPConnection -LocalPort 9333 -State Listen | Select-Object -ExpandProperty OwningProcess -Unique"],
        capture_output=True, text=True, timeout=15).stdout.split()
    pids = {int(x) for x in out if x.strip().isdigit()}
    EnumWindowsProc = ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    hits = []

    def cb(hwnd, lparam):
        if user32.IsWindowVisible(hwnd):
            n = user32.GetWindowTextLengthW(hwnd)
            if n:
                buf = ctypes.create_unicode_buffer(n + 1)
                user32.GetWindowTextW(hwnd, buf, n + 1)
                pid = w.DWORD()
                user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                if pid.value in pids:
                    r = w.RECT()
                    user32.GetWindowRect(hwnd, ctypes.byref(r))
                    hits.append({"hwnd": hwnd, "title": buf.value, "pid": pid.value,
                                 "rect": [r.left, r.top, r.right, r.bottom], "iconic": bool(user32.IsIconic(hwnd))})
        return True

    user32.EnumWindows(EnumWindowsProc(cb), 0)
    return hits


def zorder_top_list(limit=14):
    """按 z-order（顶到底）列出可见顶级窗。"""
    EnumWindowsProc = ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    lst = []

    def cb(hwnd, lparam):
        if user32.IsWindowVisible(hwnd):
            n = user32.GetWindowTextLengthW(hwnd)
            if n:
                buf = ctypes.create_unicode_buffer(n + 1)
                user32.GetWindowTextW(hwnd, buf, n + 1)
                pid = w.DWORD()
                user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                r = w.RECT()
                user32.GetWindowRect(hwnd, ctypes.byref(r))
                lst.append({"hwnd": hwnd, "title": buf.value[:40], "pid": pid.value,
                            "rect": [r.left, r.top, r.right, r.bottom]})
        return True

    user32.EnumWindows(EnumWindowsProc(cb), 0)  # EnumWindows 本身按 z-order 顶到底
    return lst[:limit]


def rect_overlap(a, b):
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])


def area(r):
    return max(0, r[2] - r[0]) * max(0, r[3] - r[1])


def cover_ratio(dev_rect, tops):
    """粗算 dev 窗被 z 序更高窗口覆盖比例。"""
    rect = [dev_rect[0], dev_rect[1], dev_rect[2], dev_rect[3]]
    total = area(rect)
    if total <= 0:
        return -1
    covered = 0
    cells = 40
    cw = (rect[2] - rect[0]) / cells
    ch = (rect[3] - rect[1]) / cells
    for i in range(cells):
        for j in range(cells):
            cx = rect[0] + (i + 0.5) * cw
            cy = rect[1] + (j + 0.5) * ch
            for t in tops:
                if t["rect"][0] <= cx < t["rect"][2] and t["rect"][1] <= cy < t["rect"][3]:
                    covered += 1
                    break
    return round(covered / (cells * cells), 3)


async def raf_on(cdp):
    await cdp.eval_js("(() => { window.__raf_n = 0; window.__raf_on = true; const c = () => { window.__raf_n++; if (window.__raf_on) requestAnimationFrame(c); }; requestAnimationFrame(c); return true; })()")
    await asyncio.sleep(1.2)
    return await cdp.eval_js("(() => { const n = window.__raf_n || 0; window.__raf_on = false; return n; })()")


async def main():
    result = {"ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    wins = dev_hwnd()
    result["dev_windows"] = wins
    tops = zorder_top_list()
    result["zorder"] = tops
    if wins:
        dev = wins[0]
        dev_idx = next((i for i, t in enumerate(tops) if t["hwnd"] == dev["hwnd"]), None)
        result["dev_zindex"] = dev_idx
        above = tops[:dev_idx] if dev_idx is not None else tops
        result["cover_ratio"] = cover_ratio(dev["rect"], [t for t in above if t["hwnd"] != dev["hwnd"]])
        log(f"dev z={dev_idx} cover≈{result['cover_ratio']}")

    async with cdp_lock("f18_b2_occlu", expected_seconds=150):
        get_page_target()
        async with connect_page() as cdp:
            result["raf_before"] = await raf_on(cdp)
            log(f"raf before = {result['raf_before']}")
            # topmost 一拍
            HWND_TOPMOST = w.HWND(-1)
            HWND_NOTOPMOST = w.HWND(-2)
            for win in wins:
                user32.SetWindowPos(w.HWND(win["hwnd"]), HWND_TOPMOST, 0, 0, 0, 0, 0x0001 | 0x0002)  # SWP_NOSIZE|SWP_NOMOVE
            time.sleep(0.8)
            for win in wins:
                user32.SetWindowPos(w.HWND(win["hwnd"]), HWND_NOTOPMOST, 0, 0, 0, 0, 0x0001 | 0x0002)
            time.sleep(1.0)
            result["raf_after_topmost"] = await raf_on(cdp)
            log(f"raf after topmost = {result['raf_after_topmost']}")
            result["ok"] = result["raf_after_topmost"] >= 60
            print(json.dumps(result, ensure_ascii=False, indent=1))

    with open(os.path.join(HERE, "f18_b2_occlu.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)


sys.exit(asyncio.run(main()))
