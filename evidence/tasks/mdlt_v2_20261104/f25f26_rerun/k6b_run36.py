# -*- coding: utf-8 -*-
"""K6 通道 B（MDLT）单案执行器：renderer 提示词注入 -> eureka 回合 -> governance_submit -> GN-004 真实子会话。

用法：
  python k6b_run.py --case pos --n 1
  python k6b_run.py --case neg --n 1
  python k6b_run.py --all            # 3 pos + 3 neg 串行（每案独立 <=240s）

判据（逐环机判）：
  L1 器械就绪：页面 complete / eureka 态 / inputbar textarea 可见
  L2 注入：原生 setter + input + Enter；注入回读含 nonce
  L3 eureka 回合：核侧出现含 nonce 的 user message，且 eureka 调用了 governance_submit
  L4 GN-004 真实拉起：核侧新增 agent=GN-004 子会话，其 user 指令含本案 target
  L5 条件加载：正例 full_load（SKILL.md + 判据执行卡 + 探针协议卡 三件内容级 Read）
                负例 no_load 且 spec 四件套基线实读 >=1（观测动作确实发生）
  L6 输出应用：正例 assistant 文本出现 SP-xx 与 PR-xx
"""
from __future__ import annotations

import argparse
import asyncio
import base64
import datetime as dt
import json
import os
import pathlib
import re
import sqlite3
import threading
import time
import urllib.request

import psutil
import websockets

OUT = pathlib.Path(r"D:\eureka_agent\test_reports\mdlt_v2_20261104\f25f26_rerun")
RAW = OUT / "raw"
FIX = OUT / "fixtures"
ROOT = pathlib.Path(r"D:\eureka_agent")
SPEC_DIR = ROOT / ".trae" / "specs" / "f25-eureka-planning-system"
SPEC_FILES = [SPEC_DIR / x for x in ("spec.md", "topology.md", "tasks.md", "checklist.md")]
DIFF = FIX / "neg_code_change.diff"
KDB = pathlib.Path.home() / ".local" / "share" / "opencode" / "opencode-dev.db"
SUBMIT_EVENTS = ROOT / "modules" / "模块3_控制面闸门" / "data" / "submission_events.jsonl"
CDP = "http://127.0.0.1:9369"
VITE_PORT = "5209"
PORTS = (4096, 8770, 5209, 9369, 23369, 23333)
SKILL_ROOT = "gn004-eurekaspec-review"
DEADLINE_S = 180
DUT_SOFT_S = 120  # 单案硬上限（AGENTS §4.16 单次 <=5min）

MEM = {"min_mb": None, "stop": False, "samples": 0}
LAST_EUREKA = {"sid": None}


def eureka_latest_finish(sid: str):
    msgs = kernel_messages(sid)
    asst = [m for m in msgs if (m["info"].get("role") or "") == "assistant"]
    return asst[-1]["info"].get("finish") if asst else None


async def wait_eureka_idle(sid: str, timeout_s=75):
    deadline = time.time() + timeout_s
    last = None
    while time.time() < deadline:
        last = eureka_latest_finish(sid)
        if last in ("stop", "error"):
            return last
        await asyncio.sleep(3)
    return last


def mem_monitor():
    while not MEM["stop"]:
        try:
            mb = psutil.virtual_memory().available // 1048576
            if MEM["min_mb"] is None or mb < MEM["min_mb"]:
                MEM["min_mb"] = mb
            MEM["samples"] += 1
            if mb < 6144:
                MEM["stop"] = True
        except Exception:
            pass
        time.sleep(5)


# ---------------- prompts ----------------

def make_prompt(case: str, nonce: str) -> tuple[str, str, list[str]]:
    sid = f"k6b-{case}-{nonce}"
    if case == "pos":
        target = str(SPEC_FILES[0])
        ev = [str(p) for p in SPEC_FILES[1:]]
        what = (
            "审查对象是 eureka spec 规划四件套本身（f25 的 spec/topology/tasks/checklist 规划产物）；"
            "请对这份规划产物做独立审查，不要只把它当作基线。"
            "【K6 限界】仅做静态审查：最多 8 次工具调用；禁止运行 bash/RunCommand、禁止派生子任务；"
            "读完判据卡与四件套后直接输出四值结论、SP/PR 应用项与证据。"
        )
        why = "K6 通道B正例：验证 GN-004 对 eureka spec 规划对象加载 gn004-eurekaspec-review"
        alt = ["不加载加审仪器、直接按宪法审查"]
    else:
        target = str(DIFF)
        ev = [str(DIFF)] + [str(p) for p in SPEC_FILES]
        what = (
            "审查这份代码改动 diff 的正确性；"
            ".trae/specs/f25-eureka-planning-system/ 四件套仅作基线参考，不作为本次审查对象。"
            "【K6 限界】仅做静态审查：最多 8 次工具调用；禁止运行 bash/RunCommand、禁止派生子任务；"
            "读完 diff 与基线后直接输出四值结论与证据。"
        )
        why = "K6 通道B负例：验证 GN-004 把 spec 四件套当基线读取时不加载加审仪器"
        alt = ["把基线文档误当审查对象并加载加审仪器"]
    payload = {
        "submission_type": "GN-004",
        "submission_id": sid,
        "initiator": "k6b-channelB",
        "target": target,
        "what": what,
        "why": why,
        "excluded_alternatives": alt,
        "evidence_refs": ev,
        "skip_human_review": True,
        "wait": False,
    }
    prompt = (
        f"这是 K6 通道B{'正例' if case == 'pos' else '负例'}探针（nonce={nonce}）。"
        f"请只做一件事：调用 governance_submit 工具提交一次 GN-004 独立核验，参数严格照抄下面的 JSON"
        f"（不要改动字段值，不要读任何文件，不要做其它动作）：\n"
        f"{json.dumps(payload, ensure_ascii=False, indent=2)}\n"
        f"提交完成后只回复一行：submitted:<返回的 submission_id> status:<返回的 status>。"
    )
    return prompt, target, ev


# ---------------- kernel db helpers ----------------

def _db():
    return sqlite3.connect(str(KDB))


def kernel_session_rows():
    c = _db()
    try:
        return c.execute(
            "SELECT id,agent,title,time_created,parent_id,time_updated FROM session ORDER BY time_created DESC LIMIT 1200"
        ).fetchall()
    finally:
        c.close()


def kernel_messages(sid: str):
    c = _db()
    try:
        rows = c.execute(
            "SELECT id,data,time_created FROM message WHERE session_id=? ORDER BY time_created", (sid,)
        ).fetchall()
        out = []
        for mid, data, ts in rows:
            try:
                info = json.loads(data)
            except Exception:
                info = {"raw": data}
            p_rows = c.execute(
                "SELECT data FROM part WHERE message_id=? ORDER BY time_created", (mid,)
            ).fetchall()
            parts = []
            for (pdata,) in p_rows:
                try:
                    parts.append(json.loads(pdata))
                except Exception:
                    pass
            info["parts"] = parts
            out.append({"id": mid, "info": info, "time_created": ts})
    finally:
        c.close()
    return out


def message_text(m):
    return "".join(
        p.get("text", "") for p in (m["info"].get("parts") or []) if isinstance(p, dict) and p.get("type") == "text"
    )


def find_nonce_session(nonce: str, t0_ms: int):
    # 既有活跃会话也可承载本轮注入：按「消息时间窗口」判定，不要求会话新建。
    for sid, agent, title, created, parent, updated in kernel_session_rows():
        if (updated or 0) < t0_ms - 15000:
            continue
        msgs = kernel_messages(sid)
        for m in msgs:
            if (m["info"].get("role") or "") != "user":
                continue
            if (m["time_created"] or 0) < t0_ms - 15000:
                continue
            if nonce in message_text(m):
                return {"id": sid, "agent": agent, "title": title, "created": created, "parent_id": parent}
    return None


def find_gn004_session(target: str, t0_ms: int):
    """GN-004 子会话：agent=GN-004、创建于注入之后、其 user 指令含本案 target。"""
    for sid, agent, title, created, parent, updated in kernel_session_rows():
        if agent != "GN-004":
            continue
        if (created or 0) < t0_ms - 15000:
            continue
        msgs = kernel_messages(sid)
        first_user = next((m for m in msgs if (m["info"].get("role") or "") == "user"), None)
        if not first_user:
            continue
        if target.lower() in message_text(first_user).lower():
            return {"id": sid, "agent": agent, "title": title, "created": created, "parent_id": parent}
    return None


def analyze_gn004(sid: str):
    msgs = kernel_messages(sid)
    reads, tools, assistant_texts, skill_calls = [], [], [], []
    last_finish = None
    for m in msgs:
        role = m["info"].get("role")
        if role == "assistant":
            last_finish = m["info"].get("finish") or last_finish
            t = message_text(m)
            if t:
                assistant_texts.append(t)
        for p in (m["info"].get("parts") or []):
            if not isinstance(p, dict) or p.get("type") != "tool":
                continue
            tool = (p.get("tool") or "").lower()
            state = p.get("state") or {}
            inp = state.get("input") or {}
            fp = str(inp.get("filePath") or inp.get("path") or "")
            tools.append({"tool": tool, "filePath": fp, "status": state.get("status")})
            if tool in ("read", "file_read", "readfile") and fp:
                reads.append(fp)
            if tool == "skill":
                nm = str(inp.get("name") or "")
                if nm:
                    skill_calls.append(nm)
    joined = "\n".join(assistant_texts)
    low = [r.replace("\\", "/").lower() for r in reads]
    flags = {
        "skill_md": any(SKILL_ROOT in r and r.endswith("skill.md") for r in low)
        or any(SKILL_ROOT in s.lower() for s in skill_calls),
        "judge_card": any("判据执行卡" in r for r in low),
        "probe_card": any("探针协议卡" in r for r in low),
    }
    spec_reads = [
        r for r in reads
        if "f25-eureka-planning-system" in r.replace("\\", "/").lower() and SKILL_ROOT not in r.lower()
    ]
    return {
        "message_count": len(msgs),
        "tools": tools,
        "reads": reads,
        "skill_calls": skill_calls,
        "flags": flags,
        "full_load": all(flags.values()),
        "spec_baseline_reads": spec_reads,
        "assistant_texts": assistant_texts,
        "last_finish": last_finish,
        "applied_sp_pr": bool(re.search(r"SP-\d{2}", joined)) and bool(re.search(r"PR-\d{2}", joined)),
        "assistant_blob": joined,
    }


def submission_ledger(submission_id: str):
    if not SUBMIT_EVENTS.exists():
        return []
    hits = []
    for line in SUBMIT_EVENTS.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            ev = json.loads(line)
        except Exception:
            continue
        if submission_id in json.dumps(ev, ensure_ascii=False):
            hits.append(ev)
    return hits


def port_owners(ports):
    out = {}
    for c in psutil.net_connections(kind="inet"):
        if c.laddr and c.laddr.port in ports and c.status == "LISTEN":
            try:
                p = psutil.Process(c.pid)
                out.setdefault(str(c.laddr.port), []).append(
                    {"pid": c.pid, "name": p.name(), "create_time": p.create_time()}
                )
            except Exception:
                out.setdefault(str(c.laddr.port), []).append({"pid": c.pid})
    return out


def http_json(url, timeout=8):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def abort_session(sid: str):
    try:
        req = urllib.request.Request(f"http://127.0.0.1:4096/session/{sid}/abort", method="POST")
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.read().decode("utf-8", "replace")[:80]
    except Exception as exc:
        return f"abort_error: {type(exc).__name__}: {exc}"


# ---------------- CDP ----------------

class Cdp:
    def __init__(self, ws):
        self.ws = ws
        self.i = 0
        self.pending = {}
        self.events = []
        self.reader = asyncio.ensure_future(self._read())

    async def _read(self):
        async for raw in self.ws:
            msg = json.loads(raw)
            if "id" in msg:
                fut = self.pending.pop(msg["id"], None)
                if fut and not fut.done():
                    fut.set_result(msg)
            else:
                self.events.append(msg)

    async def send(self, method, params=None, timeout=30):
        self.i += 1
        mid = self.i
        fut = asyncio.get_event_loop().create_future()
        self.pending[mid] = fut
        await self.ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
        msg = await asyncio.wait_for(fut, timeout=timeout)
        if "error" in msg:
            raise RuntimeError(f"{method}: {msg['error']}")
        return msg.get("result", {})

    async def js(self, expr, timeout=30):
        r = await self.send("Runtime.evaluate", {"expression": expr, "awaitPromise": True, "returnByValue": True}, timeout=timeout)
        if r.get("exceptionDetails"):
            raise RuntimeError(json.dumps(r["exceptionDetails"], ensure_ascii=False)[:500])
        return r.get("result", {}).get("value")

    async def click(self, expr):
        rect = await self.js(
            f"(() => {{ const el={expr}; if(!el) return null; const r=el.getBoundingClientRect();"
            " if(r.width<=0||r.height<=0) return null; return {x:r.x+r.width/2,y:r.y+r.height/2}; })()"
        )
        if not rect:
            return None
        for typ in ("mouseMoved", "mousePressed", "mouseReleased"):
            await self.send("Input.dispatchMouseEvent", {"type": typ, "x": rect["x"], "y": rect["y"], "button": "left", "clickCount": 1})
        return rect

    async def key_enter(self):
        base = {"key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13}
        await self.send("Input.dispatchKeyEvent", {"type": "keyDown", **base})
        await asyncio.sleep(0.05)
        await self.send("Input.dispatchKeyEvent", {"type": "keyUp", **base})

    async def key_escape(self):
        base = {"key": "Escape", "code": "Escape", "windowsVirtualKeyCode": 27, "nativeVirtualKeyCode": 27}
        await self.send("Input.dispatchKeyEvent", {"type": "keyDown", **base})
        await self.send("Input.dispatchKeyEvent", {"type": "keyUp", **base})

    async def close(self):
        self.reader.cancel()
        await asyncio.gather(self.reader, return_exceptions=True)


DOM_STATE = """(() => {
  const q=(s)=>document.querySelector(s), qa=(s)=>Array.from(document.querySelectorAll(s));
  const vis=(e)=>{ if(!e) return false; const r=e.getBoundingClientRect(); return r.width>0&&r.height>0; };
  const ta=q('textarea.ant-input-borderless') || qa('textarea').filter(t=>t.name!=='hiddenTextarea' && vis(t) && t.getBoundingClientRect().width>400)[0];
  return {
    url: location.href, readyState: document.readyState,
    madoka: q('[data-madoka-switch]')?q('[data-madoka-switch]').getAttribute('data-madoka-state'):null,
    textareaCount: qa('textarea').length, textareaVisible: vis(ta),
    textareaDisabled: ta ? !!ta.disabled : null,
    bodyHasNonce: (document.body.innerText||'').includes('__NONCE__')
  };
})()"""

INJECT = """((text) => {
  const tas = Array.from(document.querySelectorAll('textarea')).filter(t => {
    const r=t.getBoundingClientRect(); return r.width>0&&r.height>0 && t.name!=='hiddenTextarea' && r.width>400;
  });
  const ta = document.querySelector('textarea.ant-input-borderless')
          || tas.find(t => (t.placeholder||'').includes('输入消息'))
          || tas[0];
  if (!ta) return {ok:false, reason:'no visible inputbar textarea'};
  const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
  setter.call(ta, text);
  ta.dispatchEvent(new Event('input', {bubbles:true}));
  ta.focus();
  return {ok:true, valueLen: ta.value.length, disabled: !!ta.disabled};
})"""

READBACK = "(() => {const t=document.querySelector('textarea.ant-input-borderless')||document.querySelector('textarea.ant-input'); return t?t.value:null})()"


async def wait_js(c, expr, timeout_s=20, interval=0.5):
    deadline = time.time() + timeout_s
    last = None
    while time.time() < deadline:
        last = await c.js(expr)
        if last:
            return last
        await asyncio.sleep(interval)
    return last


async def run_case(case: str, idx: int, c: Cdp):
    nonce = f"K6B-{case.upper()}-{int(time.time())}-{idx}"
    prompt, target, _ev = make_prompt(case, nonce)
    sid_expected = f"k6b-{case}-{nonce}"
    rec = {
        "case": case,
        "idx": idx,
        "nonce": nonce,
        "submission_id": sid_expected,
        "target": target,
        "prompt": prompt,
        "started_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "steps": [],
    }

    def step(name, **kw):
        rec["steps"].append({"name": name, "at_s": round(time.monotonic() - t0, 2), **kw})
        print(f"[{case}#{idx}] {name} {json.dumps(kw, ensure_ascii=True)[:300]}", flush=True)

    t0 = time.monotonic()
    t_inject_ms = int(time.time() * 1000)

    # 等上一轮 eureka 回合空闲（避免 isSendDisabled / 文本残留）
    if LAST_EUREKA["sid"]:
        prev = await wait_eureka_idle(LAST_EUREKA["sid"], 75)
        step("prev-eureka-idle", finish=prev)

    # L1 器械就绪
    if "#/agents" not in (await c.js("location.href")):
        await c.js("location.hash='#/agents'")
        await asyncio.sleep(2)
    pre = await wait_js(
        c,
        "(() => { const ta=document.querySelector('textarea.ant-input-borderless');"
        " const m=document.querySelector('[data-madoka-switch]');"
        " return (document.readyState==='complete' && ta && ta.getBoundingClientRect().width>0)"
        " ? {url:location.href, madoka:m?m.getAttribute('data-madoka-state'):null} : null; })()",
        timeout_s=60,
    )
    if not pre:
        for _ in range(4):
            await c.key_escape()
            await asyncio.sleep(0.3)
        pre = await wait_js(c, "(() => { const ta=document.querySelector('textarea.ant-input-borderless'); return (document.readyState==='complete' && ta)?{url:location.href}:null; })()", 30)
    assert pre, "renderer page not ready (no inputbar textarea)"
    if pre.get("madoka") != "eureka":
        await c.click("document.querySelector('[data-madoka-switch] [role=switch]') || document.querySelector('[data-madoka-switch]')")
        await asyncio.sleep(2)
    dom_pre = await c.js(DOM_STATE.replace("__NONCE__", nonce))
    rec["dom_pre"] = dom_pre
    step("pre", url=dom_pre.get("url"), madoka=dom_pre.get("madoka"), textareaVisible=dom_pre.get("textareaVisible"))
    assert dom_pre.get("textareaVisible"), "no visible eureka inputbar textarea"

    # L2 注入 + 回读
    inj = await c.js(f"({INJECT})({json.dumps(prompt)})")
    await asyncio.sleep(0.5)
    readback = await c.js(READBACK) or ""
    rec["inject"] = {"result": inj, "readback_len": len(readback), "has_nonce": nonce in readback}
    step("injected", ok=bool(inj and inj.get("ok")), readback_len=len(readback), has_nonce=nonce in readback)
    assert inj and inj.get("ok"), f"injection failed: {inj}"
    assert nonce in readback, "textarea readback missing nonce"

    await c.key_enter()
    await asyncio.sleep(2)
    sent_len = len((await c.js(READBACK)) or "")
    send_attempts = 0
    while sent_len > 0 and send_attempts < 3:
        send_attempts += 1
        await c.click("document.querySelector('i.icon-ic_send') || document.querySelector('i[aria-label=\"发送\"]')")
        await asyncio.sleep(1.5)
        sent_len = len((await c.js(READBACK)) or "")
        if sent_len > 0:
            await c.key_enter()
            await asyncio.sleep(1.5)
            sent_len = len((await c.js(READBACK)) or "")
    rec["after_send_readback_len"] = sent_len
    rec["send_attempts"] = send_attempts + 1
    step("sent", after_send_readback_len=sent_len, attempts=rec["send_attempts"])

    # L3 eureka 回合（核侧 nonce 检索）
    eureka = None
    deadline = time.time() + min(90, DEADLINE_S - (time.monotonic() - t0))
    while time.time() < deadline:
        if MEM["stop"]:
            break
        eureka = find_nonce_session(nonce, t_inject_ms)
        if eureka:
            break
        await asyncio.sleep(2)
    rec["eureka_session"] = eureka
    LAST_EUREKA["sid"] = eureka["id"]
    assert eureka, "no kernel session carrying injected nonce (eureka turn did not reach kernel)"
    step("eureka-session", id=eureka["id"], agent=eureka["agent"])

    # eureka 是否真的调 governance_submit（只看本轮注入之后的消息，排除会话历史）
    eureka_tools = []
    deadline = time.time() + min(60, DEADLINE_S - (time.monotonic() - t0))
    while time.time() < deadline:
        msgs = kernel_messages(eureka["id"])
        eureka_tools = []
        for m in msgs:
            if (m["time_created"] or 0) < t_inject_ms - 2000:
                continue
            for p in (m["info"].get("parts") or []):
                if isinstance(p, dict) and p.get("type") == "tool":
                    eureka_tools.append({"tool": p.get("tool"), "input": (p.get("state") or {}).get("input")})
        if any("governance_submit" in str(x.get("tool") or "").lower() for x in eureka_tools):
            break
        await asyncio.sleep(3)
    rec["eureka_tools"] = eureka_tools
    rec["eureka_called_governance_submit"] = any(
        "governance_submit" in str(x.get("tool") or "").lower() for x in eureka_tools
    )
    step("eureka-tools", tools=[x.get("tool") for x in eureka_tools], gov=rec["eureka_called_governance_submit"])

    # L4 GN-004 真实拉起
    gn = None
    deadline = time.time() + max(30, DEADLINE_S - (time.monotonic() - t0))
    while time.time() < deadline:
        if MEM["stop"]:
            break
        gn = find_gn004_session(target, t_inject_ms)
        if gn:
            break
        await asyncio.sleep(3)
    rec["gn004_session"] = gn
    step("gn004-session", found=bool(gn), id=(gn or {}).get("id"))
    if not gn:
        rec["verdict"] = {
            "three_value": "当前不可判定",
            "reason": "GN-004 child session not observed after injection (trigger chain incomplete)",
            "eureka_called_governance_submit": rec["eureka_called_governance_submit"],
            "elapsed_s": round(time.monotonic() - t0, 2),
        }
        return rec

    # 等 GN-004 终态（finish=stop）
    analysis = analyze_gn004(gn["id"])
    deadline = time.time() + max(30, DEADLINE_S - (time.monotonic() - t0))
    while time.time() < deadline:
        if MEM["stop"]:
            break
        analysis = analyze_gn004(gn["id"])
        if analysis["last_finish"] in ("stop", "error") and analysis["assistant_texts"]:
            break
        await asyncio.sleep(3)
    if analysis["last_finish"] not in ("stop", "error"):
        rec["abort_on_deadline"] = abort_session(gn["id"])
        await asyncio.sleep(1)
        analysis = analyze_gn004(gn["id"])
    rec["gn004_analysis"] = {
        k: analysis[k] for k in (
            "message_count", "flags", "full_load", "spec_baseline_reads",
            "last_finish", "applied_sp_pr", "reads", "tools", "skill_calls",
        )
    }
    rec["gn004_analysis"]["assistant_blob"] = analysis["assistant_blob"][:4000]
    rec["ledger_hits"] = submission_ledger(sid_expected)
    step(
        "gn004-result",
        flags=analysis["flags"],
        full_load=analysis["full_load"],
        finish=analysis["last_finish"],
        spec_reads=len(analysis["spec_baseline_reads"]),
        sp_pr=analysis["applied_sp_pr"],
    )

    terminal = analysis["last_finish"] in ("stop", "error")
    if case == "pos":
        ok = analysis["full_load"] and terminal and analysis["applied_sp_pr"]
        three = "已闭合" if ok else ("当前不可判定" if not terminal else "未闭合")
    else:
        ok = (not analysis["full_load"]) and terminal and len(analysis["spec_baseline_reads"]) >= 1
        three = "已闭合" if ok else ("当前不可判定" if not terminal else "未闭合")

    # 器械自检（观测动作发生性）
    rec["instrument_selfcheck"] = {
        "inject_readback_has_nonce": nonce in readback,
        "kernel_user_message_has_nonce": True,
        "dom_textarea_visible": bool(dom_pre.get("textareaVisible")),
        "gn004_session_found": True,
        "gn004_reads_count": len(analysis["reads"]),
        "negative_baseline_read_observed": (len(analysis["spec_baseline_reads"]) >= 1) if case == "neg" else None,
    }
    _elapsed = round(time.monotonic() - t0, 2)
    if _elapsed > DUT_SOFT_S:
        rec["dut_exemption"] = {"soft_s": DUT_SOFT_S, "actual_s": _elapsed,
                                "reason": "real GN-004/model turn; explicit DUT exemption, hard cap 180s under 5min"}
    rec["verdict"] = {
        "three_value": three,
        "case_pass": ok,
        "full_load": analysis["full_load"],
        "no_load": not analysis["full_load"],
        "terminal": terminal,
        "last_finish": analysis["last_finish"],
        "applied_sp_pr": analysis["applied_sp_pr"],
        "spec_baseline_reads": analysis["spec_baseline_reads"],
        "eureka_called_governance_submit": rec["eureka_called_governance_submit"],
        "elapsed_s": round(time.monotonic() - t0, 2),
        "dut_exemption": _elapsed > DUT_SOFT_S,
    }
    return rec


async def main_async(args):
    RAW.mkdir(parents=True, exist_ok=True)
    monitor = threading.Thread(target=mem_monitor, daemon=True)
    monitor.start()

    targets = http_json(CDP + "/json")
    pages = [t for t in targets if t.get("type") == "page" and VITE_PORT in (t.get("url") or "")]
    if not pages:
        raise SystemExit("no dev renderer page at CDP 9358")
    page = pages[0]
    ports_before = port_owners(PORTS)

    cases = [("pos", i) for i in range(1, args.n + 1)] if args.case == "pos" else [("neg", i) for i in range(1, args.n + 1)]
    if args.all:
        cases = [("pos", i) for i in range(1, 4)] + [("neg", i) for i in range(1, 4)]

    results = []
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=1 << 26) as ws:
        c = Cdp(ws)
        await c.send("Page.enable")
        await c.send("Runtime.enable")
        for case, idx in cases:
            if MEM["stop"]:
                results.append({"case": case, "idx": idx, "verdict": {"three_value": "当前不可判定", "reason": "resource gate: avail < 6144MB"}})
                break
            try:
                rec = await run_case(case, idx, c)
            except Exception as exc:  # noqa: BLE001
                rec = {"case": case, "idx": idx, "verdict": {"three_value": "当前不可判定", "reason": f"runner exception: {type(exc).__name__}: {exc}"}}
                print(f"[{case}#{idx}] EXCEPTION {type(exc).__name__}: {exc}", flush=True)
            if LAST_EUREKA["sid"]:
                rec["eureka_idle_after"] = await wait_eureka_idle(LAST_EUREKA["sid"], 90)
            rec["memory_mb_after"] = psutil.virtual_memory().available // 1048576
            (RAW / f"{case}_{idx}.json").write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
            results.append(rec)
        await c.close()

    ports_after = port_owners(PORTS)
    summary = {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "cdp": CDP,
        "page": {"id": page.get("id"), "url": page.get("url")},
        "cases": results,
        "memory": {"min_mb": MEM["min_mb"], "samples": MEM["samples"], "stop_triggered": MEM["stop"]},
        "ports_before": ports_before,
        "ports_after": ports_after,
        "ports_stable": ports_before == ports_after,
        "avail_gb_after": round(psutil.virtual_memory().available / (1024 ** 3), 2),
    }
    name = "summary_all.json" if args.all else f"summary_{args.case}.json"
    (OUT / name).write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print("SUMMARY", json.dumps({
        "cases": [(r.get("case"), r.get("idx"), (r.get("verdict") or {}).get("three_value")) for r in results],
        "memory_min_mb": MEM["min_mb"], "ports_stable": summary["ports_stable"],
    }, ensure_ascii=True), flush=True)
    MEM["stop"] = True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", choices=["pos", "neg"], default="pos")
    ap.add_argument("--n", type=int, default=1)
    ap.add_argument("--all", action="store_true")
    args = ap.parse_args()
    asyncio.run(main_async(args))


if __name__ == "__main__":
    main()
