# -*- coding: utf-8 -*-
"""f13 E19 通道B B3：断核（kill 4096）→ unavailable banner 出现 → 核恢复 → 重试自愈消失。

标定（j1_recon §四）：banner 出现窗口 N=5s（GetHistory 快速失败路径：kernel-unreachable
走桥 502 快速返回实测亚秒 ×余量）；自愈窗口 10s（重试 dispatch + GetHistory 往返 + REPLACE 清标记）。
授权：B3 断核/起核在案（任务书【环境与授权】）。
"""
import asyncio
import json
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import requests
import websockets

CDP = "http://127.0.0.1:9333"
OUT = Path(r"d:\eureka_agent\test_reports\f13_t9mdlt_e19_b3.json")

result = {"probe": "e19_b3", "captured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z")}


def kernel_pid():
    """按端口找核 pid（netstat）。"""
    out = subprocess.run(["netstat", "-ano"], capture_output=True, text=True).stdout
    for line in out.splitlines():
        if "127.0.0.1:4096" in line and "LISTENING" in line:
            return int(line.split()[-1])
    return None


def kernel_alive():
    s = socket.socket()
    s.settimeout(2)
    try:
        s.connect(("127.0.0.1", 4096))
        return True
    except Exception:
        return False
    finally:
        s.close()


def get_page_ws():
    targets = requests.get(f"{CDP}/json/list", timeout=5).json()
    for t in targets:
        if t.get("type") == "page" and "127.0.0.1:5173" in t.get("url", ""):
            return t["webSocketDebuggerUrl"]
    raise RuntimeError("渲染页未找到")


async def main():
    pid = kernel_pid()
    result["kernel_pid"] = pid
    assert pid, "核 pid 未找到"
    assert kernel_alive(), "核不在位"

    async with websockets.connect(get_page_ws(), max_size=80 * 1024 * 1024) as ws:
        mid = 0

        async def ev(expr, timeout=60):
            nonlocal mid
            mid += 1
            await ws.send(json.dumps({"id": mid, "method": "Runtime.evaluate",
                                      "params": {"expression": expr, "awaitPromise": True, "returnByValue": True}}))
            while True:
                msg = json.loads(await asyncio.wait_for(ws.recv(), timeout + 15))
                if msg.get("id") == mid:
                    r = msg.get("result", {})
                    if r.get("exceptionDetails"):
                        return {"exc": json.dumps(r.get("exceptionDetails"), ensure_ascii=False)[:300]}
                    return r.get("result", {}).get("value")

        read_banner = ("(() => { const b = document.querySelector('[data-testid=\"history-unavailable-banner\"]');"
                       " return { present: !!b, text: b ? b.textContent.trim().slice(0, 90) : null,"
                       " retryBtn: b ? b.querySelectorAll('button').length : 0 }; })()")

        s0 = await ev(read_banner)
        result["baseline"] = s0

        # 1) kill 核
        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)
        await asyncio.sleep(1.5)
        result["kernel_killed"] = not kernel_alive()

        # 2) 触发新子会话视图（点另一委派条目 → AgentSessionMessages 重挂载 → GetHistory）
        click = await ev(
            "(() => { const section = document.querySelector('[data-testid=\"delegated-section\"]');"
            " if (!section) return {clicked:false};"
            " const cands = [...section.querySelectorAll('[title]')].filter(e => e.title && e.title.includes('沙箱写 md 文件 B'));"
            " if (!cands.length) return {clicked:false, reason:'no-B'};"
            " cands[0].dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true}));"
            " return {clicked:true}; })()"
        )
        result["click_child_B"] = click

        # 3) banner 出现（窗口 5s，标定 §四）
        t0 = time.time()
        banner = None
        appeared_s = None
        while time.time() - t0 < 8:
            banner = await ev(read_banner)
            if banner.get("present"):
                appeared_s = round(time.time() - t0, 2)
                break
            await asyncio.sleep(0.5)
        result["banner_appeared_s"] = appeared_s
        result["banner_state"] = banner

        # 4) 重启核
        relaunch = subprocess.run(
            ["python", r"d:\eureka_agent\test_reports\f13_t9mdlt_kernel_launch.py"],
            capture_output=True, text=True, timeout=90,
        )
        result["kernel_relaunch"] = {"rc": relaunch.returncode, "tail": (relaunch.stdout or "").strip()[-100:]}

        # 5) 点 banner 重试按钮 → 自愈（banner 消失窗口 10s）
        if banner and banner.get("present"):
            retry = await ev(
                "(() => { const b = document.querySelector('[data-testid=\"history-unavailable-banner\"]');"
                " if (!b) return {clicked:false};"
                " const btn = b.querySelector('button');"
                " if (!btn) return {clicked:false, reason:'no-btn'};"
                " btn.dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true}));"
                " return {clicked:true}; })()"
            )
            result["retry_click"] = retry
            t0 = time.time()
            gone_s = None
            final_banner = None
            while time.time() - t0 < 12:
                final_banner = await ev(read_banner)
                if not final_banner.get("present"):
                    gone_s = round(time.time() - t0, 2)
                    break
                await asyncio.sleep(0.6)
            result["banner_gone_s"] = gone_s
            result["final_banner"] = final_banner

        result["kernel_final_alive"] = kernel_alive()

    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    asyncio.run(main())
