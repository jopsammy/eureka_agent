# -*- coding: utf-8 -*-
"""F18 B2 · 窗口遮挡处置：dev 窗口 rAF 停摆（occlusion）恢复——CDP setWindowBounds +
minimize→restore 强制 occlusion 重算 + SetForegroundWindow 兜底。全程窗口操作，零进程触碰。"""
import asyncio
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "f16_live"))
sys.path.insert(0, os.path.join(HERE, "f16_live", "pw_probe"))

from e1_cdp_lib import connect_page, get_page_target, log  # noqa: E402
from e2_human_input import cdp_lock  # noqa: E402

RAF_START_JS = "(() => { window.__raf_n = 0; window.__raf_on = true; const c = () => { window.__raf_n++; if (window.__raf_on) requestAnimationFrame(c); }; requestAnimationFrame(c); return true; })()"
RAF_READ_JS = "(() => { const n = window.__raf_n || 0; window.__raf_on = false; return n; })()"


async def raf_frames(cdp, dur=1.6):
    await cdp.eval_js(RAF_START_JS)
    await asyncio.sleep(dur)
    return await cdp.eval_js(RAF_READ_JS)


def foreground_pid_windows(minrestore=False):
    """ctypes 窗口操作：把 9333 owner 的 cherry 窗恢复/前台化（可选 minimize→restore 强制 occlusion 重算）。"""
    import ctypes
    import ctypes.wintypes as w
    import subprocess
    out = subprocess.run(
        ["powershell", "-Command",
         "Get-NetTCPConnection -LocalPort 9333 -State Listen | Select-Object -ExpandProperty OwningProcess -Unique"],
        capture_output=True, text=True, timeout=15).stdout.split()
    pids = {int(x) for x in out if x.strip().isdigit()}
    user32 = ctypes.windll.user32
    EnumWindowsProc = ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    hits = []

    def cb(hwnd, lparam):
        if user32.IsWindowVisible(hwnd):
            n = user32.GetWindowTextLengthW(hwnd)
            if n:
                buf = ctypes.create_unicode_buffer(n + 1)
                user32.GetWindowTextW(hwnd, buf, n + 1)
                if "cherry" in buf.value.lower():
                    pid = w.DWORD()
                    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                    if pid.value in pids:
                        hits.append((hwnd, buf.value, bool(user32.IsIconic(hwnd))))
        return True

    user32.EnumWindows(EnumWindowsProc(cb), 0)
    acted = []
    for hwnd, title, iconic in hits:
        rec = {"hwnd": hwnd, "title": title, "was_iconic": iconic}
        if minrestore:
            user32.ShowWindow(hwnd, 6)  # SW_MINIMIZE
            time.sleep(0.7)
            user32.ShowWindow(hwnd, 9)  # SW_RESTORE
            time.sleep(0.7)
            rec["minrestore"] = True
        else:
            user32.ShowWindow(hwnd, 9)  # SW_RESTORE（no-op 若非最小化）
        user32.SetForegroundWindow(hwnd)
        user32.BringWindowToTop(hwnd)
        acted.append(rec)
    return {"pids": sorted(pids), "windows": acted}


async def main():
    result = {"ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    async with cdp_lock("f18_b2_windowfx", expected_seconds=180):
        get_page_target()
        async with connect_page() as cdp:
            # 步骤0：初始 rAF
            result["raf_initial"] = await raf_frames(cdp)
            log(f"raf initial = {result['raf_initial']}")

            # 步骤1：ctypes SW_RESTORE + SetForegroundWindow（若已最小化则恢复）
            if result["raf_initial"] < 60:
                result["step1_restore"] = foreground_pid_windows(minrestore=False)
                await asyncio.sleep(1.2)
                result["raf_after_restore"] = await raf_frames(cdp)
                log(f"raf after restore = {result['raf_after_restore']}")

            # 步骤2：minimize→restore 强制 occlusion 重算
            final = result.get("raf_after_restore", result["raf_initial"])
            if final < 60:
                result["step2_minrestore"] = foreground_pid_windows(minrestore=True)
                await asyncio.sleep(1.2)
                result["raf_after_minrestore"] = await raf_frames(cdp)
                log(f"raf after min->restore = {result['raf_after_minrestore']}")
                final = result["raf_after_minrestore"]

            # 页面可见性终态记录
            result["page_state"] = await cdp.eval_js(
                "(() => ({ visibility: document.visibilityState, hasFocus: document.hasFocus(), hidden: document.hidden }))()")
            result["raf_final"] = final
            result["ok"] = final >= 60  # 1.6s @ 120Hz ≈ 192；≥60 = 明确非节流
            print(json.dumps(result, ensure_ascii=False, indent=1))

    out = os.path.join(HERE, "f18_b2_windowfx.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    log(f"-> {out}")
    return 0 if result.get("ok") else 1


sys.exit(asyncio.run(main()))
