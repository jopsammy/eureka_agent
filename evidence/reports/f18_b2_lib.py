# -*- coding: utf-8 -*-
"""F18 B2 共享库：CDP Input 域 trusted 点击/滚轮 + trust 探针 + 断言工具 + 器械自检。

背景：本 dev 实例帧管线死亡（rAF/screencast/captureScreenshot 全停）但输入链路活
（Input.dispatchMouseEvent 直接驱动 React，isTrusted=true）。本库 = 在该约束下的
活测执行基座（e1_cdp_lib 之上）。"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "f16_live"))
sys.path.insert(0, os.path.join(HERE, "f16_live", "pw_probe"))

from e1_cdp_lib import log  # noqa: E402


# ---------------------------------------------------------------- 器械自检

def port_owners_check():
    """进程类自检：5173/9333/4096 端口 owner 全量去重（C-2-1 口径，禁 Select -First 1）。"""
    ps = ("Get-NetTCPConnection -LocalPort {p} -State Listen -ErrorAction SilentlyContinue | "
          "Select-Object -ExpandProperty OwningProcess -Unique")
    out = {}
    for port in (5173, 9333, 4096):
        r = subprocess.run(["powershell", "-Command", ps.format(p=port)],
                           capture_output=True, text=True, timeout=15)
        out[port] = sorted({int(x) for x in r.stdout.split() if x.strip().isdigit()})
    return {"owners": out, "ok": bool(out[5173]) and bool(out[9333]) and bool(out[4096])}


# ---------------------------------------------------------------- trust 探针（页内）

INSTALL_TRUST_JS = r"""(() => {
  if (window.__b2_trust_installed) return { already: true };
  window.__b2_trust_installed = true;
  window.__b2_events = [];
  const rec = (e) => {
    try { window.__b2_events.push({ type: e.type, isTrusted: e.isTrusted,
      target: e.target && e.target.tagName ? e.target.tagName : null,
      t: Math.round(performance.now()) }); } catch (err) {}
  };
  for (const t of ['click', 'mousedown', 'mouseup', 'wheel', 'keydown']) document.addEventListener(t, rec, true);
  return { installed: true };
})()"""

TRUST_EVENTS_SINCE_JS = "((since) => (window.__b2_events || []).filter(e => e.t >= since))"


# ---------------------------------------------------------------- CDP Input 域 trusted 操作

async def cdp_click_xy(cdp, x, y, timeout=8):
    """CDP Input 坐标点击（trusted：isTrusted=true）。返回命令结果。"""
    await cdp.send("Input.dispatchMouseEvent",
                   {"type": "mouseMoved", "x": x, "y": y}, timeout=timeout)
    await cdp.send("Input.dispatchMouseEvent",
                   {"type": "mousePressed", "x": x, "y": y, "button": "left", "clickCount": 1}, timeout=timeout)
    await cdp.send("Input.dispatchMouseEvent",
                   {"type": "mouseReleased", "x": x, "y": y, "button": "left", "clickCount": 1}, timeout=timeout)
    return {"clicked": [x, y]}


async def cdp_click_selector(cdp, selector_js, timeout=8):
    """selector_js 返回 {found:true,x,y} 的取坐标表达式 → trusted 点击。"""
    info = await cdp.eval_js(selector_js)
    if not info or not info.get("found"):
        return {"found": False, "info": info}
    await cdp_click_xy(cdp, info["x"], info["y"], timeout)
    return {"found": True, **info}


async def cdp_wheel_xy(cdp, x, y, dy, timeout=8):
    """CDP Input 滚轮（trusted wheel 事件）。"""
    await cdp.send("Input.dispatchMouseEvent",
                   {"type": "mouseMoved", "x": x, "y": y}, timeout=timeout)
    await cdp.send("Input.dispatchMouseEvent",
                   {"type": "mouseWheel", "x": x, "y": y, "deltaX": 0, "deltaY": dy}, timeout=timeout)
    return {"wheeled": [x, y, dy]}


async def cdp_key(cdp, key, timeout=8):
    """CDP Input 键盘（trusted）。"""
    await cdp.send("Input.dispatchKeyEvent",
                   {"type": "keyDown", "key": key, "code": key,
                    "windowsVirtualKeyCode": 0}, timeout=timeout)
    await cdp.send("Input.dispatchKeyEvent",
                   {"type": "keyUp", "key": key, "code": key,
                    "windowsVirtualKeyCode": 0}, timeout=timeout)
    return {"key": key}


# ---------------------------------------------------------------- 断言（红先证支持）

class AssertLog:
    """断言记录器：每次断言落名+结果，AssertionError 由外层决定（红先证期望 AssertionError）。"""

    def __init__(self):
        self.records = []

    def check(self, cond, name, detail=None):
        ok = bool(cond)
        self.records.append({"name": name, "ok": ok, "detail": detail})
        log(f"[assert] {'PASS' if ok else 'FAIL'} {name}" + (f" | {detail}" if detail else ""))
        return ok

    def expect_fail(self, cond, name, detail=None):
        """红先证：断言 cond 为 False（反事实期望 AssertionError）。cond 为 True ⇒ 红先证失败。"""
        return self.check(not cond, f"RED|{name}", detail)

    @property
    def all_ok(self):
        return all(r["ok"] for r in self.records)


def dump(name, data):
    path = os.path.join(HERE, f"f18_b2_{name}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    log(f"[evidence] {path}")
    return path
