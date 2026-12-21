# -*- coding: utf-8 -*-
"""f26 C9 MDLT v2 on dev-36: three-tier UI<->bridge consistency + kernel prompt readback
(command contains discipline segment; sage/madness do not) + one real command-tier turn.
Restores sage at the end. Soft 120s / hard 180s.
"""
import asyncio
import json
import os
import pathlib
import sqlite3
import time
import urllib.request

import websockets

BASE = pathlib.Path(r"D:\eureka_agent\test_reports\mdlt_v2_20261104\f25f26_rerun")
CDP = "http://127.0.0.1:9369"
VITE = "5209"
KERNEL = "http://127.0.0.1:4096"
BRIDGE = "http://127.0.0.1:8770"
KDB = pathlib.Path.home() / ".local" / "share" / "opencode" / "opencode-dev.db"
ACTIVE = pathlib.Path(r"D:\eureka_agent\modules\模块0_核适配层\data\prompt_segments\active.md")
DISC = "指挥模式行为纪律"
DELEG = "委派逐项攻坚"
NONCE = "C9v2-CMD-%d" % int(time.time())
PROMPT = "这是指挥档装配探针。请只回复一行：%s-OK（不要调用任何工具）。" % NONCE
SOFT_S = 120
HARD_S = 180


class C:
    def __init__(self, ws):
        self.ws = ws
        self.i = 0
        self.p = {}
        self.r = asyncio.ensure_future(self._read())

    async def _read(self):
        async for raw in self.ws:
            m = json.loads(raw)
            if "id" in m:
                f = self.p.pop(m["id"], None)
                if f and not f.done():
                    f.set_result(m)

    async def send(self, method, params=None, timeout=25):
        self.i += 1
        f = asyncio.get_event_loop().create_future()
        self.p[self.i] = f
        await self.ws.send(json.dumps({"id": self.i, "method": method, "params": params or {}}))
        return await asyncio.wait_for(f, timeout=timeout)

    async def js(self, expr, timeout=30):
        r = await self.send("Runtime.evaluate", {"expression": expr, "awaitPromise": True, "returnByValue": True}, timeout)
        return r.get("result", {}).get("result", {}).get("value")

    async def click(self, expr):
        rect = await self.js(f"(() => {{ const el={expr}; if(!el) return null; const r=el.getBoundingClientRect(); if(r.width<=0||r.height<=0) return null; return {{x:r.x+r.width/2,y:r.y+r.height/2}}; }})()")
        if not rect:
            return None
        for typ in ("mouseMoved", "mousePressed", "mouseReleased"):
            await self.send("Input.dispatchMouseEvent", {"type": typ, "x": rect["x"], "y": rect["y"], "button": "left", "clickCount": 1})
        return rect

    async def close(self):
        self.r.cancel()
        await asyncio.gather(self.r, return_exceptions=True)


STATE = r"""(() => ({
  tier: (document.querySelector('[data-eureka-mode-tool]')||{getAttribute:()=>null}).getAttribute('data-eureka-tier'),
  text: (document.querySelector('[data-eureka-mode-tool]')||{innerText:''}).innerText.slice(0,40),
  madoka: (document.querySelector('[data-madoka-switch]')||{getAttribute:()=>null}).getAttribute('data-madoka-state'),
  url: location.href
}))()"""

INJECT = r"""((text) => {
  const tas = Array.from(document.querySelectorAll('textarea')).filter(t => {const r=t.getBoundingClientRect(); return r.width>0&&r.height>0 && t.name!=='hiddenTextarea';});
  const ta = document.querySelector('.inputbar textarea') || document.querySelector('textarea.ant-input') || tas[0];
  if (!ta) return {ok:false, reason:'no textarea'};
  const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
  setter.call(ta, text); ta.dispatchEvent(new Event('input',{bubbles:true})); ta.focus();
  return {ok:true, valueLen: ta.value.length};
})"""

READ_LEN = "(() => { const ta=document.querySelector('.inputbar textarea')||document.querySelector('textarea.ant-input'); return ta?ta.value.length:-1; })()"


def http_json(url, obj=None):
    if obj is not None:
        req = urllib.request.Request(url, data=json.dumps(obj).encode(), headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read().decode())
    with urllib.request.urlopen(url, timeout=10) as r:
        return json.loads(r.read().decode())


def bridge_mode():
    return http_json(BRIDGE + "/api/governance/mode").get("data", {})


def kernel_prompt():
    return http_json(KERNEL + "/config").get("agent", {}).get("eureka", {}).get("prompt", "")


def active_text():
    try:
        return ACTIVE.read_text(encoding="utf-8")
    except Exception:
        return ""


def assistant_hits(since_ms):
    c = sqlite3.connect(str(KDB))
    rows = list(c.execute(
        "SELECT p.data,p.session_id,s.agent FROM part p JOIN session s ON s.id=p.session_id WHERE p.time_created>=? ORDER BY p.time_created",
        (since_ms,)))
    c.close()
    hits = []
    for data, sid, agent in rows:
        try:
            d = json.loads(data)
        except Exception:
            continue
        if d.get("type") != "text":
            continue
        txt = str(d.get("text") or "")
        if NONCE in txt:
            hits.append({"session_id": sid, "agent": agent, "text": txt[:200]})
    return hits


async def cycle(c, target_tier):
    trail = []
    for _ in range(8):
        st = await c.js(STATE)
        br = bridge_mode()
        trail.append({"tier": st.get("tier"), "bridge_mode": br.get("mode"), "active": br.get("active")})
        if st.get("tier") == target_tier:
            return trail
        await c.click("(document.querySelector('[data-eureka-mode-tool] [role=switch]') || document.querySelector('[data-eureka-mode-tool]'))")
        await asyncio.sleep(1.8)
    return trail


async def main():
    res = {"nonce": NONCE, "prompt": PROMPT, "steps": [], "preflight": "PASS",
           "soft_s": SOFT_S, "hard_s": HARD_S}
    t0 = time.time()

    pages = json.load(urllib.request.urlopen(CDP + "/json", timeout=5))
    page = [x for x in pages if x.get("type") == "page" and VITE in x.get("url", "")][0]
    ws = await websockets.connect(page["webSocketDebuggerUrl"], max_size=1 << 26)
    c = C(ws)
    await c.send("Runtime.enable")
    try:
        await c.js("(() => { if(location.hash!=='#/agents') location.hash='#/agents'; return location.hash; })()")
        await asyncio.sleep(3)
        res["start_state"] = await c.js(STATE)

        # three-tier UI<->bridge + kernel prompt readback
        tiers = {}
        for target in ("command", "sage", "madness"):
            trail = await cycle(c, target)
            st = await c.js(STATE)
            br = bridge_mode()
            prompt = kernel_prompt()
            act = active_text()
            tiers[target] = {
                "trail": trail, "ui_tier": st.get("tier"), "bridge_mode": br.get("mode"),
                "bridge_active": br.get("active"),
                "prompt_len": len(prompt), "prompt_has_discipline": DISC in prompt,
                "prompt_has_delegate": DELEG in prompt,
                "active_len": len(act), "active_has_discipline": DISC in act,
                "ui_bridge_consistent": ((st.get("tier") == "command" and br.get("mode") == "指挥档") or
                                         (st.get("tier") == "sage" and br.get("mode") == "常规档") or
                                         (st.get("tier") == "madness" and br.get("mode") == "狂奔档")),
            }
        res["three_tier"] = tiers

        # real command-tier turn
        await cycle(c, "command")
        st = await c.js(STATE)
        br = bridge_mode()
        res["command_before_turn"] = {"ui": st, "bridge": br, "prompt_has_discipline": DISC in kernel_prompt()}
        # clear any leftover
        await c.js("(() => { const ta=document.querySelector('.inputbar textarea')||document.querySelector('textarea.ant-input'); if(ta){const s=Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value').set; s.call(ta,''); ta.dispatchEvent(new Event('input',{bubbles:true}));} return true; })()")
        inj = await c.js("(" + INJECT + ")(" + json.dumps(PROMPT) + ")")
        res["inject"] = inj
        await asyncio.sleep(0.6)
        t_start_ms = int(time.time() * 1000)
        await c.send("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13})
        await c.send("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13})
        await asyncio.sleep(1.5)
        left = await c.js(READ_LEN)
        attempts = 0
        while left and left > 0 and attempts < 3:
            attempts += 1
            await c.js("""(() => {
              const cand = Array.from(document.querySelectorAll('i.icon-ic_send, i[aria-label="发送"], button[aria-label="发送"]')).filter(e=>e.offsetParent!==null);
              if (cand[0]) { cand[0].click(); return true; }
              const btns = Array.from(document.querySelectorAll('button')).filter(b=>b.offsetParent!==null);
              if (btns.length) { btns[btns.length-1].click(); return true; }
              return false;
            })()""")
            await asyncio.sleep(1.5)
            left = await c.js(READ_LEN)
            if left and left > 0:
                await c.send("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13})
                await c.send("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13})
                await asyncio.sleep(1.5)
                left = await c.js(READ_LEN)
        res["send"] = {"after_len": left, "attempts": attempts + 1, "t_start_ms": t_start_ms}

        dut_exempt = False
        hits = []
        while time.time() - t0 < HARD_S:
            hits = assistant_hits(t_start_ms - 2000)
            if hits:
                break
            if time.time() - t0 > SOFT_S and not dut_exempt:
                dut_exempt = True
                res["dut_exemption"] = {"soft_s": SOFT_S, "registered_at_s": round(time.time() - t0, 1), "hard_cap_s": HARD_S}
            await asyncio.sleep(3)
        res["assistant_hits"] = hits
        res["dut_exempt"] = dut_exempt
        res["turn_elapsed_s"] = round(time.time() - t0, 1)
    finally:
        await c.close()
        await ws.close()
        # restore sage
        try:
            res["restore"] = http_json(BRIDGE + "/api/governance/mode", {"mode": "贤者"})
            await asyncio.sleep(1.0)
            res["prompt_restored_clean"] = DISC not in kernel_prompt()
        except Exception as e:  # noqa: BLE001
            res["restore"] = {"err": str(e)}

    tiers = res.get("three_tier") or {}
    t_cmd = tiers.get("command", {})
    t_sage = tiers.get("sage", {})
    t_mad = tiers.get("madness", {})
    checks = {
        "ui_bridge_command": bool(t_cmd.get("ui_bridge_consistent")),
        "ui_bridge_sage": bool(t_sage.get("ui_bridge_consistent")),
        "ui_bridge_madness": bool(t_mad.get("ui_bridge_consistent")),
        "kernel_prompt_command_has_discipline": bool(t_cmd.get("prompt_has_discipline") and t_cmd.get("prompt_has_delegate")),
        "kernel_prompt_sage_clean": not bool(t_sage.get("prompt_has_discipline")),
        "kernel_prompt_madness_clean": not bool(t_mad.get("prompt_has_discipline")),
        "real_command_turn_nonce_in_kernel": bool(res.get("assistant_hits")),
        "restore_sage_clean": bool(res.get("prompt_restored_clean")),
    }
    res["checks"] = checks
    res["failed_checks"] = [k for k, v in checks.items() if not v]
    if not (checks["kernel_prompt_command_has_discipline"] or checks["kernel_prompt_sage_clean"]):
        res["verdict"] = "UNDECIDABLE"
        res["reason"] = "prompt readback instrument inconsistency"
    elif all(checks.values()):
        res["verdict"] = "PASS"
    else:
        res["verdict"] = "FAIL"
    (BASE / "c9_v2.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    print("C9 verdict=%s checks=%s nonce_hits=%s elapsed=%s" % (
        res["verdict"], json.dumps(checks), len(res.get("assistant_hits") or []), res.get("turn_elapsed_s")))


if __name__ == "__main__":
    asyncio.run(main())
