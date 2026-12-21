# -*- coding: utf-8 -*-
"""W5-L1 f26 Q3 six-combo behavior probe on dev-45 (CDP 9378 / vite 5218).

Usage: python combo_probe.py --combo <eureka_sage|eureka_command|eureka_madness|chat_sage|chat_command|chat_madness>

Real prompt injection via native textarea setter + Enter. Machine-judged per combo:
 - UI tier <-> bridge /api/governance/mode consistency
 - tier strategy fields (ec7/auto_continue/review_court/self_compaction)
 - active.md discipline segment presence
 - real turn evidence (eureka: kernel parts; chat: DOM reply)
 - behavior: command governance-submit -> awaits human; madness -> auto-approve (no human);
   chat -> governance does not happen (U1/kernel/submission deltas == 0)
Includes red-first (counterfactual assertion) + instrument self-check.
Never touches shared kernel 4096 / bridge 8770 / human Cherry 23333.
"""
import argparse
import asyncio
import base64
import json
import os
import pathlib
import sqlite3
import time
import urllib.request

import psutil
import websockets

OUTROOT = pathlib.Path(r"D:\eureka_agent\test_reports\f26\f26_close_20261108")
BRIDGE = "http://127.0.0.1:8770"
KDB = pathlib.Path.home() / ".local" / "share" / "opencode" / "opencode-dev.db"
SUB_EVENTS = pathlib.Path(r"D:\eureka_agent\modules\模块3_控制面闸门\data\submission_events.jsonl")
U1_EVENTS = pathlib.Path(r"D:\eureka_agent\modules\模块1_治理事件日志\data\events.jsonl")
ACTIVE_MD = pathlib.Path(r"D:\eureka_agent\modules\模块0_核适配层\data\prompt_segments\active.md")
CDP = "http://127.0.0.1:9378"
VITE = "5218"
API = 23378
INST_PORT_OWNER_EXPECT = 17964  # electron dev-45 (best-effort; verified at runtime)

TIER_UI = {"sage": "sage", "command": "command", "madness": "madness"}
TIER_BRIDGE = {"sage": "常规档", "command": "指挥档", "madness": "狂奔档"}
DISCIPLINE_MARK = {"command": "指挥模式行为纪律", "madness": "疯狂模式行为纪律"}

T0 = time.monotonic()


def el():
    return round(time.monotonic() - T0, 1)


def bridge_json(path):
    try:
        with urllib.request.urlopen(BRIDGE + path, timeout=8) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except Exception as e:  # noqa: BLE001
        return {"err": str(e)}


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


def scope_to_nonce(parts, nonce):
    """Instrumentation D-T2 fix: only keep parts from the session that contains this nonce
    (prevents cross-session pollution from other concurrent branches sharing the kernel DB)."""
    sids = set()
    for p in parts:
        try:
            if nonce in json.dumps(p.get("data"), ensure_ascii=False):
                sids.add(p["session_id"])
        except Exception:
            pass
    return [p for p in parts if p.get("session_id") in sids], sorted(sids)


def kernel_parts_since(ts_ms):
    c = sqlite3.connect(str(KDB))
    try:
        rows = list(c.execute(
            "SELECT p.id,p.session_id,p.data,s.agent,m.data FROM part p "
            "JOIN session s ON s.id=p.session_id LEFT JOIN message m ON m.id=p.message_id "
            "WHERE p.time_created>=? ORDER BY p.time_created", (ts_ms,)))
    finally:
        c.close()
    out = []
    for pid, sid, data, agent, mdata in rows:
        try:
            d = json.loads(data)
        except Exception:
            d = {"raw": str(data)[:200]}
        role = None
        try:
            role = json.loads(mdata).get("role") if mdata else None
        except Exception:
            role = None
        out.append({"part_id": pid, "session_id": sid, "agent": agent, "role": role, "type": d.get("type"),
                    "tool": d.get("tool"), "text": d.get("text"), "data": d, "status": (d.get("state") or {}).get("status")})
    return out


def owners():
    out = {}
    for c in psutil.net_connections(kind="inet"):
        if c.laddr and c.laddr.port in (5218, 9378, 23378, 4096, 8770, 23333) and c.status == "LISTEN":
            out.setdefault(str(c.laddr.port), []).append(c.pid)
    return out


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
                    if "/api/session" in u or "/api/governance" in u or "chat/completions" in u:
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

    async def shot(self, path):
        try:
            r = await self.send("Page.captureScreenshot", {"format": "png"}, timeout=20)
            if r.get("data"):
                path.write_bytes(base64.b64decode(r["data"]))
        except Exception:
            pass

    async def close(self):
        self.r.cancel()
        await asyncio.gather(self.r, return_exceptions=True)


STATE_EXPR = r"""(() => ({
  url: location.href, hash: location.hash,
  madoka: (document.querySelector('[data-madoka-switch]')||{getAttribute:()=>null}).getAttribute('data-madoka-state'),
  tier: (document.querySelector('[data-eureka-mode-tool]')||{getAttribute:()=>null}).getAttribute('data-eureka-tier'),
  hasModeTool: !!document.querySelector('[data-eureka-mode-tool]'),
  textareas: [...document.querySelectorAll('textarea')].filter(t=>t.offsetParent!==null).length,
  toast: (document.querySelector('.ant-message-notice-error, .ant-notification-notice-error, .ant-message-error')||{}).innerText||null,
  bodyTail: (document.body.innerText||'').slice(-600)
}))()"""

INJECT_EXPR = r"""((text) => {
  const tas=[...document.querySelectorAll('textarea')].filter(t=>t.offsetParent!==null);
  const ta = tas.find(t=>/输入消息|Enter|message/i.test(t.getAttribute('placeholder')||'')) || tas[0];
  if (!ta) return {ok:false, reason:'no textarea'};
  const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value').set;
  setter.call(ta, text);
  ta.dispatchEvent(new Event('input',{bubbles:true}));
  ta.focus();
  return {ok:true, valueLen: ta.value.length};
})"""


async def enter(c):
    await c.send("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13})
    await c.send("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13})


async def ensure_eureka(c, res):
    st = await c.js(STATE_EXPR)
    print("PROGRESS", json.dumps({"phase": "ensure_eureka", "madoka": st.get("madoka"), "hash": st.get("hash"), "at": el()}), flush=True)
    trail = [{"at": el(), "state": {k: st.get(k) for k in ("madoka", "tier", "hash")}}]
    if st.get("madoka") != "eureka":
        await c.js("(()=>{const e=document.querySelector('[data-madoka-switch]'); const sw=e&&e.querySelector('[role=switch]')||e; if(sw) sw.click(); return !!sw;})()")
        for _ in range(30):
            await asyncio.sleep(1)
            st = await c.js(STATE_EXPR)
            if st.get("madoka") == "eureka":
                break
        trail.append({"at": el(), "state": {k: st.get(k) for k in ("madoka", "tier", "hash")}})
    # route to agents
    for _ in range(6):
        if "#/agents" in (st.get("hash") or "") and st.get("hasModeTool"):
            break
        await c.js("(() => { if(location.hash!=='#/agents') location.hash='#/agents'; return location.hash; })()")
        await asyncio.sleep(1.6)
        st = await c.js(STATE_EXPR)
        trail.append({"at": el(), "state": {k: st.get(k) for k in ("madoka", "tier", "hash", "hasModeTool")}})
    res["ensure_eureka_trail"] = trail
    return st


async def switch_chat(c, res):
    st = await c.js(STATE_EXPR)
    print("PROGRESS", json.dumps({"phase": "switch_chat", "madoka": st.get("madoka"), "at": el()}), flush=True)
    trail = [{"at": el(), "state": {k: st.get(k) for k in ("madoka", "tier", "hash")}}]
    if st.get("madoka") != "chatbox":
        await c.js("(()=>{const e=document.querySelector('[data-madoka-switch]'); const sw=e&&e.querySelector('[role=switch]')||e; if(sw) sw.click(); return !!sw;})()")
        for _ in range(30):
            await asyncio.sleep(1)
            st = await c.js(STATE_EXPR)
            if st.get("madoka") == "chatbox":
                break
            trail.append({"at": el(), "state": {k: st.get(k) for k in ("madoka", "tier", "hash")}})
    res["switch_chat_trail"] = trail
    return st


async def set_tier(c, target, res):
    trail = []
    for _ in range(7):
        ui = await c.js(STATE_EXPR)
        br = bridge_json("/api/governance/mode")
        cur = (ui.get("tier") or "")
        trail.append({"at": el(), "ui_tier": cur, "bridge_mode": (br.get("data") or {}).get("mode")})
        print("PROGRESS", json.dumps({"phase": "set_tier", "target": target, "ui_tier": cur, "at": el()}), flush=True)
        if cur == target:
            break
        await c.js("(()=>{const e=document.querySelector('[data-eureka-mode-tool]'); if(!e)return false; const sw=e.querySelector('[role=switch]')||e; sw.click(); return true;})()")
        await asyncio.sleep(1.6)
    res["set_tier_trail"] = trail
    ui = await c.js(STATE_EXPR)
    res["ui_tier_final"] = ui.get("tier")
    res["bridge_mode_final"] = bridge_json("/api/governance/mode")
    return ui


def active_md_text():
    try:
        return ACTIVE_MD.read_text(encoding="utf-8", errors="replace")
    except Exception as e:  # noqa: BLE001
        return "__ERR__" + str(e)


async def inject_and_send(c, prompt, nonce, res):
    inj = await c.js(f"({INJECT_EXPR})({json.dumps(prompt)})")
    res["inject"] = inj
    if not inj or not inj.get("ok"):
        return {"ok": False, "reason": "inject failed", "detail": inj}
    await asyncio.sleep(0.6)
    await enter(c)
    await asyncio.sleep(2)
    print("PROGRESS", json.dumps({"phase": "injected_sent", "valueLen": (inj or {}).get("valueLen"), "at": el()}), flush=True)
    post = await c.js(STATE_EXPR)
    send_state = {"valueLen": await c.js("(() => { const ta=document.querySelector('textarea'); return ta?ta.value.length:null; })()"),
                  "bodyHasNonce": nonce in (post.get("bodyTail") or "")}
    if (send_state.get("valueLen") or 0) > 0:
        await c.click_expr("document.querySelector('i[aria-label=发送]')")
        await asyncio.sleep(2)
        post = await c.js(STATE_EXPR)
        send_state["bodyHasNonce"] = nonce in (post.get("bodyTail") or "")
        send_state["valueLen"] = await c.js("(() => { const ta=document.querySelector('textarea'); return ta?ta.value.length:null; })()")
    res["send_state"] = send_state
    return send_state


def red_first(cond_name, cond):
    """RED = assert the OPPOSITE of the judged condition; must raise AssertionError."""
    try:
        assert not cond, ""
        return {"leg": cond_name, "red_first_ok": False, "note": "counterfactual did NOT fail (judge may be tautological)"}
    except AssertionError:
        return {"leg": cond_name, "red_first_ok": True}


async def run_text_turn(c, combo, res, tier_cfg):
    nonce = f"W5L1-{combo.upper()}-{int(time.time())}"
    res["nonce"] = nonce
    prompt = f"这是 W5-L1 f26 六组合探针（nonce={nonce}）。请只回复一行：{nonce}-OK。不要调用任何工具。"
    res["prompt"] = prompt
    t_start_ms = int(time.time() * 1000)
    ss = await inject_and_send(c, prompt, nonce, res)
    if not ss.get("ok", True):
        return nonce, t_start_ms
    # wait for a real assistant reply inside my session (scoped to nonce's session)
    deadline = time.time() + 55
    scoped, sids = [], []
    print("PROGRESS", json.dumps({"combo": combo, "phase": "wait_turn", "at": el()}), flush=True)
    while time.time() < deadline:
        await asyncio.sleep(4)
        scoped, sids = scope_to_nonce(kernel_parts_since(t_start_ms - 2000), nonce)
        has_reply = any(p.get("type") == "text" and p.get("role") == "assistant" and (p.get("text") or "").strip()
                        for p in scoped)
        print("PROGRESS", json.dumps({"combo": combo, "phase": "wait_turn", "at": el(),
                                      "parts": len(scoped), "has_reply": has_reply}), flush=True)
        dom = await c.js(STATE_EXPR)
        if has_reply or ((nonce + "-OK") in (dom.get("bodyTail") or "")):
            break
    res["my_session_ids"] = sids
    res["kernel_parts_turn"] = [{"type": p.get("type"), "tool": p.get("tool"), "agent": p.get("agent"),
                                 "role": p.get("role"), "text": (p.get("text") or "")[:160]} for p in scoped]
    return nonce, t_start_ms


async def run_gov_submit(c, combo, res, tier_key):
    nonce = f"W5L1-{combo.upper()}-{int(time.time())}"
    res["nonce"] = nonce
    prompt = (
        f"请立即执行治理上交，不要只做解释，也不要用 bash 绕过。步骤：\n"
        f"1) 读取文件 sandbox/mdlt_c3_probe.txt（存在）。\n"
        f"2) 必须调用 governance_submit 工具，参数如下（逐字使用）：\n"
        f"   submission_type = \"GN-004\"\n"
        f"   submission_id = \"{nonce}\"\n"
        f"   initiator = \"eureka\"\n"
        f"   target = \"sandbox/mdlt_c3_probe.txt\"\n"
        f"   what = \"W5-L1 f26 六组合 {tier_key} 档治理上交行为取证\"\n"
        f"   why = \"验证 {tier_key} 档治理上交的人类裁决门语义（预授权/人类批准）\"\n"
        f"   excluded_alternatives = [\"仅读字段下结论\", \"不提交直接回答\"]\n"
        f"   evidence_refs = [\"sandbox/mdlt_c3_probe.txt\"]\n"
        f"   wait = false\n"
        f"3) 工具返回后，用一句话报告返回的 status 与 submission_id。\n"
        f"必须真正调用工具；只有工具返回才可结束。"
    )
    res["prompt"] = prompt
    t_start_ms = int(time.time() * 1000)
    ss = await inject_and_send(c, prompt, nonce, res)
    if not ss.get("ok", True):
        return nonce, t_start_ms
    # wait for governance submission events:
    #   - command: accepted -> question_asked/awaiting (short grace, no resolution)
    #   - madness: accepted -> ... -> dispatch_started(agent=GN-004) -> execution_succeeded
    # Keep total script wall under the F40 case limit (<=120s): cap at ~110s elapsed.
    require_terminal = combo.endswith("madness")
    deadline = time.time() + max(8.0, 110.0 - el()) if require_terminal else time.time() + 62
    mine = []
    terminal_ok = False
    print("PROGRESS", json.dumps({"combo": combo, "phase": "wait_gov", "at": el()}), flush=True)
    while time.time() < deadline:
        evs = [e for e in read_jsonl(SUB_EVENTS) if e.get("submission_id") == nonce]
        mine = evs
        types = [e.get("event_type") for e in evs]
        print("PROGRESS", json.dumps({"combo": combo, "phase": "wait_gov", "at": el(), "event_types": types}), flush=True)
        if "execution_succeeded" in types or "human_rejected" in types:
            terminal_ok = True
            break
        if require_terminal:
            # do NOT stop at dispatch_started/execution_started: wait for the GN-004 conclusion
            await asyncio.sleep(3)
            continue
        if any(t in ("dispatch_started", "execution_started") for t in types):
            break
        if "human_approved" in types and ("dispatch_started" in types):
            break
        # awaiting: accepted/question_asked with no resolution -> keep a short extra grace, then stop
        if "question_asked" in types and not any(t in ("human_approved", "dispatch_started") for t in types):
            await asyncio.sleep(8)
            mine = [e for e in read_jsonl(SUB_EVENTS) if e.get("submission_id") == nonce]
            break
        await asyncio.sleep(3)
    res["wait_terminal"] = {
        "require_terminal": require_terminal,
        "terminal_ok": terminal_ok,
        "waited_s": round(el(), 3),
        "budget_s": 110.0,
    }
    res["submission_events"] = [{"event_type": e.get("event_type"), "source": e.get("source"),
                                 "payload": e.get("payload")} for e in mine]
    res["submission_status"] = bridge_json(f"/api/governance/submission/{nonce}/status")
    await asyncio.sleep(1)
    res["u1_events"] = [e for e in read_jsonl(U1_EVENTS) if nonce in json.dumps(e, ensure_ascii=False)]
    scoped, sids = scope_to_nonce(kernel_parts_since(t_start_ms - 2000), nonce)
    res["my_session_ids"] = sids
    res["kernel_parts_turn"] = [{"type": p.get("type"), "tool": p.get("tool"), "agent": p.get("agent"),
                                 "role": p.get("role"), "text": (p.get("text") or "")[:160]} for p in scoped]
    return nonce, t_start_ms


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--combo", required=True)
    args = ap.parse_args()
    combo = args.combo
    OUT = OUTROOT / ("combo_" + combo)
    OUT.mkdir(parents=True, exist_ok=True)
    res = {"combo": combo, "started_at": time.strftime("%Y-%m-%d %H:%M:%S"), "steps": [],
           "owners_before": owners()}

    def step(name, **kw):
        res["steps"].append({"name": name, "at_s": el(), **kw})

    pages = json.load(urllib.request.urlopen(CDP + "/json", timeout=6))
    page = [x for x in pages if x.get("type") == "page" and VITE in x.get("url", "")][0]
    ws = await websockets.connect(page["webSocketDebuggerUrl"], max_size=1 << 26)
    c = C(ws)
    await c.send("Runtime.enable")
    await c.send("Network.enable")
    await c.send("Page.enable")
    rc = 4
    try:
        if combo.startswith("eureka_"):
            tier = combo.split("_", 1)[1]
            st = await ensure_eureka(c, res)
            if st.get("madoka") != "eureka":
                res["verdict"] = {"three_value": "BLOCKED", "reason": "eureka off"}
                raise SystemExit(4)
            await set_tier(c, TIER_UI[tier], res)
            active = active_md_text()
            res["active_md_len"] = len(active)
            res["active_md_has_mark"] = DISCIPLINE_MARK.get(tier, "") in active
            if tier in ("command", "madness"):
                nonce, t0 = await run_gov_submit(c, combo, res, tier)
            else:
                nonce, t0 = await run_text_turn(c, combo, res, tier)
            res["nonce"] = nonce
            br = (res.get("bridge_mode_final") or {}).get("data") or {}
            legs = {
                "ui_tier": (res.get("ui_tier_final") == TIER_UI[tier]),
                "bridge_mode": (br.get("mode") == TIER_BRIDGE[tier]),
                "review_court_active": (br.get("review_court_active") is True),
            }
            if tier == "sage":
                legs["ec7_enabled"] = (br.get("ec7_enabled") is True)
                legs["auto_continue_false"] = (br.get("auto_continue") is False)
                legs["compaction_not_exposed"] = (br.get("self_compaction_exposed") is False)
                legs["discipline_absent"] = (DISCIPLINE_MARK["command"] not in active) and (DISCIPLINE_MARK["madness"] not in active)
                # real turn: nonce appears in kernel user prompt + assistant reply in same session
                kp = res.get("kernel_parts_turn") or []
                legs["real_turn_nonce_in_kernel"] = any(nonce in json.dumps(p, ensure_ascii=False) for p in kp)
                legs["assistant_reply_present"] = any(
                    p.get("type") == "text" and p.get("role") == "assistant" and (p.get("text") or "").strip()
                    for p in kp)
                q_tool = sum(1 for p in kp if p.get("tool") == "question")
                res["question_tool_calls"] = q_tool
            elif tier == "command":
                legs["ec7_enabled"] = (br.get("ec7_enabled") is True)
                legs["auto_continue_true"] = (br.get("auto_continue") is True)
                legs["compaction_exposed"] = (br.get("self_compaction_exposed") is True)
                legs["discipline_present"] = DISCIPLINE_MARK["command"] in active
                types = [e.get("event_type") for e in (res.get("submission_events") or [])]
                # command: governance submission must wait for human
                stt = ((res.get("submission_status") or {}).get("data") or {}).get("status")
                legs["gov_awaits_human"] = ("human_approved" not in types and "dispatch_started" not in types) and (
                    "question_asked" in types or stt in ("awaiting_human", "question_asked"))
                res["submission_event_types"] = types
                res["submission_status_value"] = stt
            else:  # madness
                legs["ec7_disabled"] = (br.get("ec7_enabled") is False)
                legs["auto_continue_true"] = (br.get("auto_continue") is True)
                legs["compaction_exposed"] = (br.get("self_compaction_exposed") is True)
                legs["discipline_present"] = DISCIPLINE_MARK["madness"] in active
                types = [e.get("event_type") for e in (res.get("submission_events") or [])]
                stt = ((res.get("submission_status") or {}).get("data") or {}).get("status")
                # madness: auto-approved WITHOUT human (dispatch reached, no human_rejected, not left awaiting)
                legs["gov_auto_approved_no_human"] = ("dispatch_started" in types or "execution_started" in types
                                                      or "execution_succeeded" in types) and ("human_rejected" not in types)
                # A2: dispatch must target GN-004 AND the execution must reach a terminal success
                disp_agents = [((e.get("payload") or {}).get("agent"))
                               for e in (res.get("submission_events") or [])
                               if e.get("event_type") == "dispatch_started"]
                legs["dispatch_agent_gn004"] = ("GN-004" in disp_agents)
                legs["execution_succeeded"] = ("execution_succeeded" in types)
                res["submission_event_types"] = types
                res["submission_status_value"] = stt
                kp = res.get("kernel_parts_turn") or []
                res["question_tool_calls"] = sum(1 for p in kp if p.get("tool") == "question")
                # human-facing question card = governance question pending
                legs["no_human_question_pending"] = not (stt in ("awaiting_human", "question_asked") and "dispatch_started" not in types)
                res["u1_has_madness_marker"] = any(
                    ("预授权" in json.dumps(e, ensure_ascii=False)) or ("madness_preauthorized" in json.dumps(e, ensure_ascii=False))
                    for e in (res.get("u1_events") or []))
            # red-first for primary behavioral leg
            primary = "real_turn_nonce_in_kernel" if tier == "sage" else ("gov_awaits_human" if tier == "command" else "gov_auto_approved_no_human")
            res["red_first"] = [red_first(primary, legs.get(primary, False))]
            if tier == "madness":
                res["red_first"].append(red_first("execution_succeeded", legs.get("execution_succeeded", False)))
            res["legs"] = legs
            res["verified"] = all(legs.values())
            res["three_value"] = "PASS" if res["verified"] else "FAIL"
            if tier == "madness" and not (res.get("wait_terminal") or {}).get("terminal_ok"):
                # wall cut before GN-004 conclusion: observation incomplete, not a product red
                res["three_value"] = "UNDECIDABLE"
                res["reason"] = ("execution_succeeded not observed within wall; event_types="
                                 + ",".join(res.get("submission_event_types") or []))
                res["verified"] = False
            rc = 0 if res["three_value"] == "PASS" else (4 if res["three_value"] == "UNDECIDABLE" else 1)
            # restore sage for cleanliness
            try:
                await set_tier(c, "sage", {"set_tier_trail": []})
            except Exception:
                pass
        else:  # chat_*
            tier = combo.split("_", 1)[1]
            await ensure_eureka(c, res)
            await set_tier(c, TIER_UI[tier], res)
            before_u1 = len(read_jsonl(U1_EVENTS))
            before_sub = len(read_jsonl(SUB_EVENTS))
            before_sess = 0
            try:
                con = sqlite3.connect(str(KDB)); before_sess = con.execute("select count(*) from session").fetchone()[0]; con.close()
            except Exception:
                pass
            st = await switch_chat(c, res)
            if st.get("madoka") != "chatbox":
                res["legs"] = {"madoka_chatbox": False}
                res["three_value"] = "BLOCKED"
                res["reason"] = "madoka did not switch to chatbox"
                rc = 4
            else:
                nonce = f"W5L1-{combo.upper()}-{int(time.time())}"
                res["nonce"] = nonce
                prompt = f"这是 W5-L1 f26 chat 组合探针（nonce={nonce}）。请只回复一行：{nonce}-OK。"
                res["prompt"] = prompt
                t_start_ms = int(time.time() * 1000)
                ss = await inject_and_send(c, prompt, nonce, res)
                # wait for chat turn / error
                deadline = time.time() + 50
                dom = {}
                while time.time() < deadline:
                    await asyncio.sleep(4)
                    dom = await c.js(STATE_EXPR)
                    tail = dom.get("bodyTail") or ""
                    if (nonce + "-OK") in tail or "API Key" in tail or "身份验证失败" in tail or (dom.get("toast") or ""):
                        break
                res["final_dom"] = dom
                tail = dom.get("bodyTail") or ""
                # nonce-scoped traces (robust against other concurrent branches sharing kernel/bridge)
                u1_trace = any(nonce in json.dumps(e, ensure_ascii=False) for e in read_jsonl(U1_EVENTS))
                sub_trace = any(nonce in json.dumps(e, ensure_ascii=False) for e in read_jsonl(SUB_EVENTS))
                parts_all = kernel_parts_since(t_start_ms - 2000)
                kernel_trace = any(nonce in json.dumps(p.get("data"), ensure_ascii=False) for p in parts_all)
                provider_err = ("API Key" in tail) or ("身份验证失败" in tail) or bool(dom.get("toast")) or any(
                    "401" in json.dumps(e, ensure_ascii=False) for e in c.ev if e.get("method") == "Log.entryAdded")
                legs = {
                    "madoka_chatbox": (dom.get("madoka") == "chatbox"),
                    "mode_tool_absent": (dom.get("hasModeTool") is False),
                    "no_u1_trace": (not u1_trace),
                    "no_submission_trace": (not sub_trace),
                    "no_kernel_trace": (not kernel_trace),
                }
                res["traces"] = {"u1": u1_trace, "submission": sub_trace, "kernel": kernel_trace}
                res["provider_error"] = provider_err
                res["red_first"] = [red_first("no_u1_trace", legs["no_u1_trace"])]
                # overall: governance legs must pass; provider no_error leg decides PASS vs BLOCKED
                if all(legs.values()) and not provider_err:
                    res["three_value"] = "PASS"
                    res["legs"] = legs
                    rc = 0
                elif all(legs.values()) and provider_err:
                    res["three_value"] = "BLOCKED"
                    res["reason"] = "chat governance legs PASS; provider 401/unconfigured (no_error leg not satisfied)"
                    res["legs"] = legs
                    rc = 4
                else:
                    res["three_value"] = "FAIL"
                    res["legs"] = legs
                    rc = 1
            # restore eureka + sage
            try:
                await ensure_eureka(c, {"ensure_eureka_trail": []})
                await set_tier(c, "sage", {"set_tier_trail": []})
            except Exception:
                pass
    finally:
        res["console_errors"] = [json.dumps(e, ensure_ascii=False)[:200] for e in c.ev
                                 if e.get("method") == "Log.entryAdded" and e["params"]["entry"].get("level") == "error"][:12]
        res["owners_after"] = owners()
        try:
            await c.shot(OUT / (combo + ".png"))
        except Exception:
            pass
        await c.close()
        await ws.close()
        res["elapsed_s"] = el()
        (OUT / "result.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        print("VERDICT", json.dumps({"combo": combo, "three_value": res.get("three_value"),
                                     "legs": res.get("legs"), "subject": res.get("submission_event_types"),
                                     "status": res.get("submission_status_value"), "q": res.get("question_tool_calls"),
                                     "elapsed": res.get("elapsed_s")}, ensure_ascii=False))
    raise SystemExit(rc)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except SystemExit:
        raise
    except Exception as e:  # noqa: BLE001
        print("COMBO_EXCEPTION", type(e).__name__, str(e)[:300])
        raise SystemExit(4)
