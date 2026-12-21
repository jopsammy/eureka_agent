# -*- coding: utf-8 -*-
"""SI（self-iteration-20000）自核拉起验证探针（一次性器械，不属交付判据）。
用途：验证 CDP 29333 -> 页面 25173 -> window.api.kernel.ensureReady() 拉起 SI 自核（24096）
      + 28770 kernelChannel=up。只读/只拉起，不 kill 任何进程。
"""
from __future__ import annotations
import asyncio
import json
import os
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "f16_live", "pw_probe"))

import pw_lib  # noqa: E402
import pw_prewarm  # noqa: E402
import wlib  # noqa: E402
from wlib import pw_connect, save, log  # noqa: E402

SI_CDP = "http://127.0.0.1:29333"
SI_CDP_PORT = 29333
SI_KERNEL = 24096
SI_BRIDGE = 28770
SI_VITE = 25173

pw_lib.ENDPOINT = SI_CDP
_orig_prewarm = pw_prewarm.prewarm


async def _si_prewarm(*a, **k):
    k.setdefault("endpoint", SI_CDP)
    return await _orig_prewarm(*a, **k)


pw_lib.prewarm = _si_prewarm


def http_status(url, timeout=6):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            r.read(64)
            return r.status
    except Exception as e:  # noqa: BLE001
        return getattr(e, "code", -1)


def bridge_kernel_channel():
    try:
        d = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{SI_BRIDGE}/healthz",
                                              timeout=6).read())
        return ((d.get("data") or d) or {}).get("kernelChannel")
    except Exception as e:  # noqa: BLE001
        return f"err:{e}"[:80]


def ensure_si_window_visible():
    try:
        import ctypes
        import ctypes.wintypes as w
        import subprocess
        out = subprocess.run(
            ["powershell", "-Command",
             f"Get-NetTCPConnection -LocalPort {SI_CDP_PORT} -State Listen | "
             f"Select-Object -ExpandProperty OwningProcess -Unique"],
            capture_output=True, text=True, timeout=15,
            creationflags=0x08000000).stdout.split()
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
                            hits.append((hwnd, bool(user32.IsIconic(hwnd))))
            return True

        user32.EnumWindows(EnumWindowsProc(cb), 0)
        if not hits:
            return {"status": "unknown", "pids": sorted(pids)}
        restored = []
        for hwnd, iconic in hits:
            if iconic:
                user32.ShowWindow(hwnd, 9)
                restored.append(hwnd)
        time.sleep(1.0)
        return {"status": "restored" if restored else "already_visible",
                "restored": restored, "pids": sorted(pids)}
    except Exception as e:  # noqa: BLE001
        return {"status": "unknown", "err": str(e)[:200]}


async def main():
    rec = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "steps": []}
    rec["pre"] = {
        "cdp": http_status(f"http://127.0.0.1:{SI_CDP_PORT}/json/version"),
        "vite": http_status(f"http://127.0.0.1:{SI_VITE}/"),
        "kernel": http_status(f"http://127.0.0.1:{SI_KERNEL}/api/health"),
        "bridge": http_status(f"http://127.0.0.1:{SI_BRIDGE}/healthz"),
        "kernelChannel": bridge_kernel_channel(),
    }
    rec["window"] = ensure_si_window_visible()
    async with pw_connect(do_prewarm=True) as w:
        page = w.page
        rec["page_url"] = page.url
        rec["prewarm"] = w.prewarm_result
        # 页面就绪探测
        rec["has_kernel_api"] = await page.evaluate(
            "() => !!(window.api && window.api.kernel && window.api.kernel.ensureReady)")
        try:
            r = await asyncio.wait_for(page.evaluate("window.api.kernel.ensureReady()"),
                                       timeout=120)
            rec["steps"].append({"ensureReady": str(r)[:300]})
        except Exception as e:  # noqa: BLE001
            rec["steps"].append({"ensureReady_err": f"{type(e).__name__}: {e}"[:300]})
    # 轮询核就绪
    t0 = time.monotonic()
    last = {}
    while time.monotonic() - t0 < 120:
        last = {"kernel": http_status(f"http://127.0.0.1:{SI_KERNEL}/api/health"),
                "kernelChannel": bridge_kernel_channel(),
                "t": round(time.monotonic() - t0, 1)}
        if last["kernel"] == 200 and last["kernelChannel"] == "up":
            break
        await asyncio.sleep(3)
    rec["post"] = last
    rec["ok"] = (rec["pre"]["kernel"] == 200 or last.get("kernel") == 200) and last.get("kernelChannel") == "up"
    p = save("si_kernel_up_probe", rec)
    print(json.dumps({"ok": rec["ok"], "pre": rec["pre"], "post": last,
                      "page_url": rec.get("page_url"),
                      "has_kernel_api": rec.get("has_kernel_api"),
                      "steps": rec["steps"], "evidence": p}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    asyncio.run(main())
