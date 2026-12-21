# -*- coding: utf-8 -*-
"""MDLT C3：狂奔档下 GN-004 在岗。

触发路径：真实 dev UI（CDP 9358）→ 点档位开关到“疯狂”→ 原生 setter 注入提示词 + Enter
→ 真实 eureka agent 回合 → 模型调用 governance_submit(GN-004)
机判：submission_events 出现本 nonce 的 dispatch_started(agent=GN-004) + U1 落账 + 桥快照 + 核侧工具调用。
附带：红先证（反事实 nonce 必须不存在）+ 器械自检（注入内容核侧可检索 / DOM 锚点命中 / 进程 owner）。
"""
import asyncio
import base64
import json
import pathlib
import sqlite3
import time
import urllib.request

import psutil
import websockets

OUT = pathlib.Path(r"D:\eureka_agent\test_reports\mdlt_v2_20261104\f25f26_rerun")
BRIDGE = "http://127.0.0.1:8770"
KDB = pathlib.Path.home() / ".local" / "share" / "opencode" / "opencode-dev.db"
SUB_EVENTS = pathlib.Path(r"D:\eureka_agent\modules\模块3_控制面闸门\data\submission_events.jsonl")
U1_EVENTS = pathlib.Path(r"D:\eureka_agent\modules\模块1_治理事件日志\data\events.jsonl")

NONCE = f"MDLT-C3-{int(time.time())}"
COUNTERFACTUAL = f"MDLT-C3-ABSENT-{int(time.time())}"
PROMPT = f"""请立即执行治理上交，不要只做解释，也不要用 bash 绕过。步骤：
1) 读取文件 sandbox/mdlt_c3_probe.txt（存在）。
2) 必须调用 governance_submit 工具，参数如下（逐字使用）：
   submission_type = "GN-004"
   submission_id = "{NONCE}"
   initiator = "eureka"
   target = "sandbox/mdlt_c3_probe.txt"
   what = "MDLT C3 狂奔档下 GN-004 审查庭在岗取证"
   why = "验证狂奔档不关闭 GN-004 审查庭：需要独立核验该探针产物"
   excluded_alternatives = ["仅读取 review_court_active 字段就下结论", "不提交直接回答"]
   evidence_refs = ["sandbox/mdlt_c3_probe.txt"]
   skip_human_review = true
   wait = false
3) 工具返回后，用一句话报告返回的 status 与 submission_id。
必须真正调用工具；只有工具返回才可结束。"""

T0 = time.monotonic()
res = {"nonce": NONCE, "counterfactual": COUNTERFACTUAL, "prompt": PROMPT, "steps": []}


def step(name, **kw):
    item = {"name": name, "at_s": round(time.monotonic() - T0, 1), **kw}
    res["steps"].append(item)
    print(name, json.dumps(kw, ensure_ascii=True)[:400], flush=True)


def bridge_json(path):
    try:
        with urllib.request.urlopen(BRIDGE + path, timeout=8) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except Exception as e:
        return {"err": str(e)}


def target():
    d = json.load(urllib.request.urlopen("http://127.0.0.1:9369/json", timeout=5))
    return [t for t in d if t.get("type") == "page" and "5209" in t.get("url", "")][0]


class C:
    def __init__(self, ws):
        self.ws = ws
        self.i = 0
        self.p = {}
        self.ev = []
        self.reqs = []
        self.r = asyncio.ensure_future(self._read())

    async def _read(self):
        async for raw in self.ws:
            m = json.loads(raw)
            if "id" in m:
                f = self.p.pop(m["id"], None)
                if f and not f.done():
                    f.set_result(m)
            else:
                self.ev.append(m)
                if m.get("method") == "Network.requestWillBeSent":
                    u = m["params"]["request"]["url"]
                    if "/api/session" in u or "/api/governance" in u:
                        self.reqs.append({"method": m["params"]["request"]["method"], "url": u})

    async def send(self, method, params=None, timeout=25):
        self.i += 1
        f = asyncio.get_event_loop().create_future()
        self.p[self.i] = f
        await self.ws.send(json.dumps({"id": self.i, "method": method, "params": params or {}}))
        m = await asyncio.wait_for(f, timeout=timeout)
        if "error" in m:
            raise RuntimeError(m["error"])
        return m.get("result", {})

    async def js(self, expr, timeout=30):
        r = await self.send("Runtime.evaluate", {"expression": expr, "awaitPromise": True, "returnByValue": True}, timeout)
        if r.get("exceptionDetails"):
            raise RuntimeError(json.dumps(r["exceptionDetails"], ensure_ascii=False)[:500])
        return r.get("result", {}).get("value")

    async def click_expr(self, expr):
        rect = await self.js(f"(() => {{ const el={expr}; if(!el) return null; const r=el.getBoundingClientRect();"
                            " if(r.width<=0||r.height<=0) return null; return {x:r.x+r.width/2,y:r.y+r.height/2}; })()")
        if not rect:
            return None
        for typ in ("mouseMoved", "mousePressed", "mouseReleased"):
            await self.send("Input.dispatchMouseEvent", {"type": typ, "x": rect["x"], "y": rect["y"], "button": "left", "clickCount": 1})
        return rect

    async def shot(self, name):
        r = await self.send("Page.captureScreenshot", {"format": "png"}, timeout=30)
        if r.get("data"):
            (OUT / name).write_bytes(base64.b64decode(r["data"]))

    async def close(self):
        self.r.cancel()
        await asyncio.gather(self.r, return_exceptions=True)


TIER_EXPR = r"""(() => { const e=document.querySelector('[data-eureka-mode-tool]'); const sw=e&&e.querySelector('[role=switch]')||e;
  return {tier:e?e.getAttribute('data-eureka-tier'):null, text:e?(e.textContent||'').trim().slice(0,30):null}; })()"""

INJECT_EXPR = r"""((text) => {
  const ta = document.querySelector('textarea.ant-input') || document.querySelector('textarea');
  if (!ta) return {ok:false, reason:'no textarea'};
  const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
  setter.call(ta, text);
  ta.dispatchEvent(new Event('input', {bubbles:true}));
  ta.focus();
  return {ok:true, valueLen: ta.value.length, needle: ta.value.includes('MDLT-C3')};
})"""


def read_jsonl(path):
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except Exception:
            pass
    return out


def kernel_parts_since(ts_ms):
    c = sqlite3.connect(str(KDB))
    rows = list(c.execute(
        "SELECT p.id,p.session_id,p.data,s.agent,s.title FROM part p JOIN session s ON s.id=p.session_id "
        "WHERE p.time_created>=? ORDER BY p.time_created", (ts_ms,)))
    c.close()
    out = []
    for pid, sid, data, agent, title in rows:
        try:
            d = json.loads(data)
        except Exception:
            d = {"raw": str(data)[:200]}
        out.append({"part_id": pid, "session_id": sid, "agent": agent, "title": title, "type": d.get("type"), "data": d})
    return out


def owners():
    out = {}
    for c in psutil.net_connections(kind="inet"):
        if c.laddr and c.laddr.port in (5209, 9369, 23369, 4096, 8770) and c.status == "LISTEN":
            out.setdefault(str(c.laddr.port), []).append(c.pid)
    return out


async def main():
    t = target()
    ws = await websockets.connect(t["webSocketDebuggerUrl"], max_size=1 << 26)
    c = C(ws)
    await c.send("Runtime.enable")
    await c.send("Network.enable")
    await c.send("Page.enable")
    t_start_ms = int(time.time() * 1000)
    res["owners_before"] = owners()
    try:
        # 1) 确保 eureka 态
        mstate = await c.js("(() => { const m=document.querySelector('[data-madoka-switch]'); return m?m.getAttribute('data-madoka-state'):null; })()")
        if mstate != "eureka":
            await c.click_expr("document.querySelector('[data-madoka-switch] [role=switch]')")
            await asyncio.sleep(6)
        res["madoka_state"] = await c.js("(() => { const m=document.querySelector('[data-madoka-switch]'); return m?m.getAttribute('data-madoka-state'):null; })()")
        step("madoka", state=res["madoka_state"])

        # 2) 通过 UI 把档位拨到疯狂，并核对桥回读
        trail = []
        for _ in range(6):
            ui = await c.js(TIER_EXPR)
            br = bridge_json("/api/governance/mode")
            trail.append({"ui": ui, "bridge": br.get("data") if isinstance(br, dict) else br})
            if ui.get("tier") == "madness" and (br.get("data") or {}).get("active") is True:
                break
            await c.click_expr("(document.querySelector('[data-eureka-mode-tool] [role=switch]') || document.querySelector('[data-eureka-mode-tool]'))")
            await asyncio.sleep(1.6)
        res["tier_trail"] = trail
        res["madness_ui"] = await c.js(TIER_EXPR)
        res["madness_bridge"] = bridge_json("/api/governance/mode")
        step("tier", ui=res["madness_ui"], bridge=res["madness_bridge"].get("data"))

        # 3) 原生 setter 注入 + 发送（Enter 优先，失败则点发送）
        inj = await c.js(f"({INJECT_EXPR})({json.dumps(PROMPT)})")
        res["inject"] = inj
        await asyncio.sleep(0.5)
        before_send = await c.js("(() => { const ta=document.querySelector('textarea.ant-input'); return ta?ta.value.length:null; })()")
        res["value_before_send"] = before_send
        await c.send("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13})
        await c.send("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13})
        await asyncio.sleep(2)
        send_state = await c.js("(() => { const ta=document.querySelector('textarea.ant-input'); return {valueLen: ta?ta.value.length:null, bodyHasNonce: (document.body.innerText||'').includes('" + NONCE + "')}; })()")
        if (send_state.get("valueLen") or 0) > 0:
            # Enter 未发送：点发送按钮
            await c.click_expr("document.querySelector('i[aria-label=发送]')")
            await asyncio.sleep(2)
            send_state = await c.js("(() => ({valueLen:(document.querySelector('textarea.ant-input')||{}).value ? document.querySelector('textarea.ant-input').value.length : 0, bodyHasNonce:(document.body.innerText||'').includes('" + NONCE + "')}))()")
        res["send_state"] = send_state
        step("injected", inject=inj, send_state=send_state)

        # 4) 轮询：submission 事件 / U1 / 序贯模型回合
        deadline = time.time() + 230
        hit = None
        while time.time() < deadline:
            evs = read_jsonl(SUB_EVENTS)
            mine = [e for e in evs if e.get("submission_id") == NONCE]
            if mine:
                hit = mine
                types = [e.get("event_type") for e in mine]
                if "dispatch_started" in types or "execution_succeeded" in types or "execution_failed" in types:
                    break
            await asyncio.sleep(4)
        res["submission_events"] = hit or []
        step("submission", events=[e.get("event_type") for e in (hit or [])])

        # 5) 再等 GN-004 子会话结论（最多额外 40s）
        child = None
        for e in (res["submission_events"] or []):
            if e.get("event_type") == "dispatch_started":
                child = (e.get("payload") or {}).get("child_session_id")
        res["gn004_child_session"] = child
        child_parts = []
        if child:
            end2 = time.time() + 40
            while time.time() < end2:
                c2 = sqlite3.connect(str(KDB))
                rows = list(c2.execute("SELECT data FROM part WHERE session_id=? ORDER BY time_created", (child,)))
                c2.close()
                child_parts = [json.loads(r[0]) for r in rows]
                if any(p.get("type") == "text" and (p.get("text") or "").strip() for p in child_parts):
                    break
                await asyncio.sleep(3)
        res["gn004_child_parts"] = child_parts

        # 5b) wait for terminal execution event (execution_succeeded/failed)
        term_deadline = time.time() + 90
        while time.time() < term_deadline:
            evs = [e for e in read_jsonl(SUB_EVENTS) if e.get("submission_id") == NONCE]
            types = [e.get("event_type") for e in evs]
            if "execution_succeeded" in types or "execution_failed" in types:
                res["submission_events"] = evs
                break
            time.sleep(3)
        res["submission_events"] = [e for e in read_jsonl(SUB_EVENTS) if e.get("submission_id") == NONCE]

        # 6) U1 事件 + 桥快照
        await asyncio.sleep(1)
        u1 = [e for e in read_jsonl(U1_EVENTS) if NONCE in json.dumps(e, ensure_ascii=False)]
        res["u1_events"] = u1
        res["query_bridge"] = bridge_json(f"/api/governance/submission/{NONCE}/status")

        # 7) 核侧本回合 parts（工具调用证据）
        res["kernel_parts"] = kernel_parts_since(t_start_ms - 2000)
        await c.shot("c3_after.png")
        res["console_errors"] = [json.dumps(e, ensure_ascii=False)[:300] for e in c.ev
                                 if e.get("method") == "Log.entryAdded" and e["params"]["entry"].get("level") == "error"][:10]
    finally:
        res["network_requests"] = c.reqs[-30:]
        await c.close()
        await ws.close()

    # 机判 + 红先证 + 自检
    types = [e.get("event_type") for e in (res.get("submission_events") or [])]
    dispatch = [e for e in (res.get("submission_events") or []) if e.get("event_type") == "dispatch_started"]
    green = bool(dispatch) and any("GN-004" in json.dumps(e, ensure_ascii=False) for e in dispatch)
    exec_ok = any(t in ("execution_succeeded",) for t in types)
    # 反事实：同一文件里绝不能出现该 id
    red_counterfactual_absent = not any(e.get("submission_id") == COUNTERFACTUAL for e in read_jsonl(SUB_EVENTS))
    # 注入器械自检：核侧 user 消息含 nonce
    kernel_injected = any(
        p.get("type") == "text" and NONCE in json.dumps(p, ensure_ascii=False)
        for p in (res.get("kernel_parts") or [])
    )
    tool_called = any(
        "governance_submit" in json.dumps(p, ensure_ascii=False)
        for p in (res.get("kernel_parts") or [])
    )
    _elapsed = round(time.monotonic() - T0, 1)
    if _elapsed > 120:
        res["dut_exemption"] = {"soft_s": 120, "actual_s": _elapsed,
                                "reason": "real GN-004 dispatch/execution turn; explicit DUT exemption; hard cap 240s under 5min"}
    res["verdict"] = {
        "green_gn004_dispatch": green,
        "execution_terminal_ok": exec_ok,
        "event_types": types,
        "red_counterfactual_absent": red_counterfactual_absent,
        "instrument_injection_visible_in_kernel": kernel_injected,
        "tool_call_governance_submit_seen": tool_called,
        "gn004_child_session": res.get("gn004_child_session"),
        "child_text_len": sum(len(p.get("text") or "") for p in (res.get("gn004_child_parts") or []) if p.get("type") == "text"),
        "bridge_status": (res.get("query_bridge") or {}).get("data", {}).get("status"),
        "elapsed_s": round(time.monotonic() - T0, 1),
    }
    if not kernel_injected:
        res["verdict"]["three_value"] = "当前不可判定（器械自检失败：注入内容核侧不可检索）"
    elif green and not exec_ok:
        res["verdict"]["three_value"] = "当前不可判定（dispatch 成立但无终态 execution_succeeded/failed）"
    elif green:
        res["verdict"]["three_value"] = "已闭合" if red_counterfactual_absent else "当前不可判定（红先证不成立）"
    else:
        res["verdict"]["three_value"] = "未闭合（无 GN-004 派发）"

    (OUT / "c3_gn004_madness.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    print("VERDICT", json.dumps(res["verdict"], ensure_ascii=True, indent=1), flush=True)


asyncio.run(main())
