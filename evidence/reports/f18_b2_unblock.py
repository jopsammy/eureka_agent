# -*- coding: utf-8 -*-
"""F18 B2 · 遮挡解除 v2：持久 topmost + 移位（避开并行支线 35844 重叠窗）→ rAF 复测。
跑毕恢复原 rect + NOTOPMOST。只动 pid 8296（本 dev）窗口，零进程触碰；23333（24988）零接触。"""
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
SWP_NOSIZE = 0x0001


def find_dev_window():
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
                if pid.value in pids and "cherry" in buf.value.lower():
                    r = w.RECT()
                    user32.GetWindowRect(hwnd, ctypes.byref(r))
                    hits.append({"hwnd": hwnd, "title": buf.value,
                                 "rect": [r.left, r.top, r.right, r.bottom]})
        return True

    user32.EnumWindows(EnumWindowsProc(cb), 0)
    return hits


def z_pos(dev_hwnd_val):
    """返回 dev 窗在可见顶级窗 z 序中的位置（0=顶）。"""
    EnumWindowsProc = ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    order = []

    def cb(hwnd, lparam):
        if user32.IsWindowVisible(hwnd) and user32.GetWindowTextLengthW(hwnd) > 0:
            order.append(hwnd)
        return True

    user32.EnumWindows(EnumWindowsProc(cb), 0)
    try:
        return order.index(dev_hwnd_val)
    except ValueError:
        return -1


async def raf_on(cdp):
    await cdp.eval_js("(() => { window.__raf_n = 0; window.__raf_on = true; const c = () => { window.__raf_n++; if (window.__raf_on) requestAnimationFrame(c); }; requestAnimationFrame(c); return true; })()")
    await asyncio.sleep(1.2)
    return await cdp.eval_js("(() => { const n = window.__raf_n || 0; window.__raf_on = false; return n; })()")


async def main():
    result = {"ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    wins = find_dev_window()
    if not wins:
        result["error"] = "dev window not found"
        print(json.dumps(result, ensure_ascii=False))
        return 1
    dev = wins[0]
    orig = list(dev["rect"])
    result["orig_rect"] = orig
    result["z_before"] = z_pos(dev["hwnd"])
    log(f"dev z before = {result['z_before']}")

    async with cdp_lock("f18_b2_unblock", expected_seconds=200):
        get_page_target()
        async with connect_page() as cdp:
            result["raf_before"] = await raf_on(cdp)

            # 移位 + 持久 topmost（避开 35844 的 240,126-1216,734：移到 x=260,y=120 依然重叠——
            # 屏 1440x860 无空位，靠 topmost 保证 z 顶即可）
            HWND_TOPMOST = w.HWND(-1)
            ok1 = user32.SetWindowPos(w.HWND(dev["hwnd"]), HWND_TOPMOST, 260, 60, orig[2] - orig[0], orig[3] - orig[1], 0)
            result["setwindowpos_ret"] = ok1
            time.sleep(0.6)
            result["z_after_top"] = z_pos(dev["hwnd"])
            r = w.RECT()
            user32.GetWindowRect(dev["hwnd"], ctypes.byref(r))
            result["rect_after"] = [r.left, r.top, r.right, r.bottom]
            log(f"topmost ret={ok1} z={result['z_after_top']} rect={result['rect_after']}")

            await asyncio.sleep(2.5)  # 给 occlusion 缓存时间
            result["raf_after_topmost"] = await raf_on(cdp)
            log(f"raf after topmost = {result['raf_after_topmost']}")

            # 若仍 0：再 minimize->restore 一次（topmost 态下）
            if result["raf_after_topmost"] < 60:
                user32.ShowWindow(dev["hwnd"], 6)
                time.sleep(0.8)
                user32.ShowWindow(dev["hwnd"], 9)
                time.sleep(1.5)
                user32.SetWindowPos(w.HWND(dev["hwnd"]), HWND_TOPMOST, 0, 0, 0, 0, SWP_NOSIZE)
                await asyncio.sleep(2.0)
                result["raf_after_minrestore_topmost"] = await raf_on(cdp)
                log(f"raf after minrestore+topmost = {result['raf_after_minrestore_topmost']}")

            final = result.get("raf_after_minrestore_topmost", result["raf_after_topmost"])
            result["raf_final"] = final
            result["ok"] = final >= 60

            # 截图验证（合成器活则 captureScreenshot 应通）
            if result["ok"]:
                try:
                    await cdp.send("Page.captureScreenshot", {"format": "jpeg", "quality": 30}, timeout=12)
                    result["screenshot_ok"] = True
                except Exception as e:
                    result["screenshot_ok"] = f"err {str(e)[:100]}"

            print(json.dumps(result, ensure_ascii=False, indent=1))

    # 恢复原位 + 取消 topmost（无论成败）——若 rAF 已恢复则保持现场供后续案执行，恢复放到案后？
    # 策略：本脚本只做「解锁验证」，验证成功则保持 topmost+新位（后续 J 案在此状态跑），
    # 由收尾脚本恢复。验证失败才恢复原位。
    if not result.get("ok"):
        HWND_NOTOPMOST = w.HWND(-2)
        user32.SetWindowPos(w.HWND(dev["hwnd"]), HWND_NOTOPMOST, orig[0], orig[1], orig[2] - orig[0], orig[3] - orig[1], 0)
        result["restored_orig"] = True
        with open(os.path.join(HERE, "f18_b2_unblock.json"), "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=1)
        return 1
    with open(os.path.join(HERE, "f18_b2_unblock.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    return 0


sys.exit(asyncio.run(main()))
