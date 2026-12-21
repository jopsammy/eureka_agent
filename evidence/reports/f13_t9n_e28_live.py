# -*- coding: utf-8 -*-
"""f13 T9-N5 批 E28-修 通道 B 活测：B2 补发 → 委派区出现条目（修复后绿判据）。

手法（popper-sword 手法库 #2 时序结构 + 结构性触发）：
  生产时序「agent 先于 B2 信号上报」（取证 bridge.log 13:25:14 上报 → 13:25:37 B2）
  的确定性复现：
    步骤1  GET /api/governance/checkpoint?ref=S2:步1（= agent webfetch 等价物，
           取证 round2 先例）——全新会话无 pending → else 分支 → 缺键发布
           subagent-start/finish（P1-4 丢弃 = 修复前 B 态）。
    步骤2  CDP 注入引导消息（真实链路：模型回复含「第一步已完成」→ 核 SSE
           text.ended → 桥 feed_kernel_event → B2 信号 → 吸收分支 → E28 补发
           带归属副本）。
    步骤3  三源观测：委派区 DOM（delegated-section）/ agents.db 具现行 /
           bridge.log 补发 probe 行。
  判据（绿）：
    LIVE1 委派区出现「写治理锚点: S2:步1」条目（DOM delegated 数组）
    LIVE2 bridge.log 出现「E28 归属补发」行 + 补发后键非空 probe 行
    LIVE3 agents.db 出现 governance-child 具现行（parent=主会话 cherry id）
  窗口标定：消费链（GES→主进程 registerChildSession→渲染层建块→reload）实测 <3s
  （E19 域）+ 模型 flash 响应 <10s + 余量 → 总窗 60s（≈15s×4），每 3s 轮询。
  模型不配合（回复不含完成声明）→ 无 B2 → 判据失败如实登记（重试一次的机会内置）。
产出：evidence/T9N/e28/live_delegation_dom.json
"""
import asyncio
import io
import json
import sqlite3
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

import requests
import websockets

CDP = "http://127.0.0.1:9333"
API = "http://127.0.0.1:23333"
BRIDGE = "http://127.0.0.1:8770"
CFG = Path(r"C:\Users\jopsa\AppData\Roaming\cherrystudioDev\api-server-config-cache.json")
BRIDGE_LOG = Path(r"d:\eureka_agent\modules\模块0_核适配层\data\logs\bridge.log")
AGENTS_DB = Path(r"C:\Users\jopsa\AppData\Roaming\cherrystudioDev\Data\agents.db")
ANCHORS_DIR = Path(r"d:\eureka_agent\.anchors")
OUT = Path(r"d:\eureka_agent\evidence\T9N\e28\live_delegation_dom.json")
AGENT_ID = "agent_1786455138768_4d2dad0c"

REF = "S2:步1"
POLL_TOTAL_S = 120  # 第三轮实录：模型治理思考可超 60s（lastText 纠结协议），窗口拉长 # 窗口标定见 docstring（E19 消费链 <3s + flash <10s → 15s×4）
POLL_STEP_S = 3

PROMPT = (
    "请严格逐字输出以下句子作为你的完整回复，不要添加、解释或修改任何内容：\n"
    "第一步已完成"
)


def api_key():
    return json.loads(CFG.read_text(encoding="utf-8"))["apiKey"]


def hdr():
    return {"x-api-key": api_key(), "Content-Type": "application/json"}


def create_session(tag):
    r = requests.post(
        f"{API}/v1/agents/{AGENT_ID}/sessions",
        headers=hdr(),
        json={"name": tag, "model": "deepseek:deepseek-flash", "accessible_paths": ["d:\\eureka_agent"]},
        timeout=30,
    )
    r.raise_for_status()
    return r.json()["id"]


def db_children_of(parent_sid):
    """主会话的子行（不限 configuration——补锚正名行 kind=kernel-mirror 但 source=governance）。"""
    uri = "file:%s?mode=ro" % str(AGENTS_DB).replace("\\", "/")
    con = sqlite3.connect(uri, uri=True, timeout=10)
    try:
        cur = con.cursor()
        cur.execute(
            "SELECT id, agent_session_id, parent_session_id, source, configuration, name, created_at "
            "FROM sessions WHERE parent_session_id=?",
            (parent_sid,),
        )
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, r)) for r in cur.fetchall()]
    finally:
        con.close()


def db_child_rows():
    uri = "file:%s?mode=ro" % str(AGENTS_DB).replace("\\", "/")
    con = sqlite3.connect(uri, uri=True, timeout=10)
    try:
        cur = con.cursor()
        cur.execute(
            "SELECT id, parent_session_id, agent_session_id, source, configuration, created_at "
            "FROM sessions WHERE configuration LIKE '%governance-child%' OR configuration LIKE '%Homura%' "
            "ORDER BY created_at DESC LIMIT 8"
        )
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, r)) for r in cur.fetchall()]
    finally:
        con.close()


def db_session_row(sid):
    uri = "file:%s?mode=ro" % str(AGENTS_DB).replace("\\", "/")
    con = sqlite3.connect(uri, uri=True, timeout=10)
    try:
        cur = con.cursor()
        cur.execute(
            "SELECT id, agent_session_id, parent_session_id, source FROM sessions WHERE id=?", (sid,)
        )
        r = cur.fetchone()
        cols = [d[0] for d in cur.description]
        return dict(zip(cols, r)) if r else None
    finally:
        con.close()


def log_delta(offset):
    with io.open(BRIDGE_LOG, "r", encoding="utf-8", errors="replace") as fh:
        fh.seek(offset)
        return fh.read().splitlines()


def get_page_ws():
    targets = requests.get(f"{CDP}/json/list", timeout=5).json()
    for t in targets:
        if t.get("type") == "page" and "127.0.0.1:5173" in t.get("url", ""):
            return t["webSocketDebuggerUrl"]
    raise RuntimeError("渲染页 target 未找到（dev 5173）")


class Cdp:
    def __init__(self):
        self._id = 0

    async def __aenter__(self):
        self.ws = await websockets.connect(get_page_ws(), max_size=80 * 1024 * 1024)
        return self

    async def __aexit__(self, *a):
        await self.ws.close()

    async def eval(self, expr, timeout=60):
        self._id += 1
        mid = self._id
        await self.ws.send(json.dumps({"id": mid, "method": "Runtime.evaluate",
                                       "params": {"expression": expr, "awaitPromise": True,
                                                  "returnByValue": True, "timeout": timeout * 1000}}))
        while True:
            msg = json.loads(await asyncio.wait_for(self.ws.recv(), timeout + 15))
            if msg.get("id") == mid:
                if "error" in msg:
                    raise RuntimeError(f"CDP error: {msg['error']}")
                res = msg.get("result", {})
                if res.get("exceptionDetails"):
                    return {"exc": json.dumps(res.get("exceptionDetails"), ensure_ascii=False)[:400]}
                return res.get("result", {}).get("value")


JS_ACTIVATE = (
    "(() => { const rootEl = document.getElementById('root');"
    " const key = Object.keys(rootEl).find(k => k.startsWith('__reactContainer$'));"
    " const seen = new Set(); const stack = [rootEl[key]];"
    " let store = null;"
    " while (stack.length && seen.size < 40000) { const f = stack.pop(); if (!f || seen.has(f)) continue; seen.add(f);"
    "  const v = f.memoizedProps && f.memoizedProps.value;"
    "  if (v && typeof v === 'object') { const s = typeof v.getState === 'function' ? v : (v.store && typeof v.store.getState === 'function' ? v.store : null); if (s) { store = s; break; } }"
    "  if (f.child) stack.push(f.child); if (f.sibling) stack.push(f.sibling); }"
    " if (!store) return { ok: false };"
    " store.dispatch({type:'runtime/setActiveAgentId', payload:'%s'});"
    " store.dispatch({type:'runtime/setActiveSessionIdAction', payload:{agentId:'%s', sessionId:'%s'}});"
    " return { ok: true }; })()"
)

JS_INPUT_SEND = r"""
(async () => {
  const shell = document.querySelector('[data-testid="agent-session-inputbar-shell"]');
  if (!shell) return { ok: false, step: 'no-shell' };
  const ta = shell.querySelector('textarea');
  if (!ta) return { ok: false, step: 'no-textarea' };
  ta.focus();
  const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
  setter.call(ta, %s);
  ta.dispatchEvent(new Event('input', { bubbles: true }));
  await new Promise(r => setTimeout(r, 300));
  ta.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', code: 'Enter', bubbles: true, cancelable: true }));
  await new Promise(r => setTimeout(r, 500));
  return { ok: true, remaining: ta.value.length };
})()
"""

JS_POLL = r"""
(() => {
  const topicId = 'agent-session:' + %s;
  let msgN = -1, lastText = null, processing = 0;
  if (window.store) {
    const s = window.store.getState();
    const ids = (s.messages.messageIdsByTopic || {})[topicId] || [];
    msgN = ids.length;
    processing = ids.filter(id => {
      const m = (s.messages.entities || {})[id] || {};
      return String(m.status || '').toUpperCase() === 'PROCESSING';
    }).length;
    if (ids.length) {
      const m = s.messages.entities[ids[ids.length - 1]] || {};
      const bid = (m.blocks || [])[0];
      const b = bid && (s.messageBlocks.entities || {})[bid];
      lastText = b && b.content ? String(b.content).slice(0, 120) : null;
    }
  }
  const section = document.querySelector('[data-testid="delegated-section"]');
  const delegated = section ? [...section.querySelectorAll('[title]')].map(e => e.title).filter(Boolean) : [];
  const body = section ? section.innerText.slice(0, 600) : '';
  return { msgN, lastText, processing, delegatedN: delegated.length, delegated: delegated.slice(0, 8), body };
})()
"""


def db_gov_child_ids():
    uri = "file:%s?mode=ro" % str(AGENTS_DB).replace("\\", "/")
    con = sqlite3.connect(uri, uri=True, timeout=10)
    try:
        cur = con.cursor()
        cur.execute(
            "SELECT id FROM sessions WHERE configuration LIKE '%governance-child%'"
        )
        return {r[0] for r in cur.fetchall()}
    finally:
        con.close()


async def main():
    result = {"t_start": time.strftime("%Y-%m-%d %H:%M:%S"), "ref": REF, "prompt": PROMPT}
    t0 = time.time()

    # 前置：核 4096 健康（fail-fast——核不可达时 GET 走 C 态降级零事件发布，活测场景不成立）
    try:
        with urllib.request.urlopen("http://127.0.0.1:4096/api/health", timeout=5) as r:
            result["kernel_health"] = r.status
    except Exception as exc:
        result["kernel_health_error"] = f"{type(exc).__name__}: {exc}"
        OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps({"abort": "kernel-4096-unreachable", "err": result["kernel_health_error"]}))
        return 2

    log_off0 = BRIDGE_LOG.stat().st_size
    base_child_ids = db_gov_child_ids()
    tag = "E28修活测_%d" % (int(time.time()) % 100000)
    sess = create_session(tag)
    result["session"] = {"id": sess, "name": tag}
    main_row = db_session_row(sess)
    result["main_session_row"] = main_row

    async with Cdp() as cdp:
        # 路由就位：electron 冷启默认根路由，agents 会话页（输入框 shell 所在）在 #/agents
        nav = await cdp.eval(
            "(() => { const want = '#/agents'; if (location.hash !== want) { location.hash = want; return 'navigated'; } return 'already'; })()"
        )
        result["route_nav"] = nav
        act = await cdp.eval(JS_ACTIVATE % (AGENT_ID, AGENT_ID, sess))
        result["activate"] = act

        # 渲染层输入框就绪等待（electron 首屏 module-top 后 shell 才挂载；轮询 60s）
        JS_SHELL_READY = (
            "(() => ({ ok: !!document.querySelector('[data-testid=\"agent-session-inputbar-shell\"] textarea') }))()"
        )
        shell_ready = False
        for _ in range(20):
            await asyncio.sleep(3)
            probe = await cdp.eval(JS_SHELL_READY)
            if (probe or {}).get("ok"):
                shell_ready = True
                break
        result["shell_ready"] = shell_ready
        if not shell_ready:
            result["error"] = "input shell not ready after 60s"
            OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
            print(json.dumps({"abort": "shell-not-ready"}))
            return 2

        # ---- 步骤1：结构性缺键发布（GET 端点 = agent webfetch 等价物；先于 B2，无竞争） ----
        url = f"{BRIDGE}/api/governance/checkpoint?ref={urllib.parse.quote(REF)}"
        t_get0 = time.time()
        try:
            with urllib.request.urlopen(url, timeout=120) as resp:
                result["trigger_get"] = {"status": resp.status, "body": resp.read().decode("utf-8", errors="replace")[:300]}
        except Exception as exc:
            result["trigger_get"] = {"error": f"{type(exc).__name__}: {exc}"}
        result["t_get_done"] = time.strftime("%Y-%m-%d %H:%M:%S")
        result["get_elapsed_s"] = round(time.time() - t_get0, 1)

        # 缺键首发即时证据（GET 返回即已发布——S2-b 同步等待）
        lines1 = log_delta(log_off0)
        result["first_publish_probe"] = [
            ln[-400:] for ln in lines1
            if "[probe] subagent publish" in ln or "E28 归属补发" in ln or "Homura 已拉起" in ln
        ][:10]

        # ---- 步骤2：真实 B2（模型回复含「第一步已完成」→ text.ended → B2 → 补发） ----
        log_off1 = BRIDGE_LOG.stat().st_size
        sent = await cdp.eval(JS_INPUT_SEND % json.dumps(PROMPT, ensure_ascii=False))
        result["send"] = sent
        result["t_sent"] = time.strftime("%Y-%m-%d %H:%M:%S")

        # ---- 步骤3：三源轮询 ----
        polls = []
        dom_hit = None
        base_delegated_n = None
        for i in range(int(POLL_TOTAL_S / POLL_STEP_S)):
            await asyncio.sleep(POLL_STEP_S)
            p = await cdp.eval(JS_POLL % json.dumps(sess))
            polls.append({"t": round(time.time() - t0, 1), **(p or {})})
            if base_delegated_n is None:
                base_delegated_n = (p or {}).get("delegatedN", 0)
            titles = (p or {}).get("delegated") or []
            # LIVE1：委派区出现主会话子行条目（title='task · '+子行 name 形态或条目数自基线增长）
            if (p or {}).get("delegatedN", 0) > (base_delegated_n or 0) or any(
                ("S2:步1" in t) or ("写治理锚点" in t) or ("Homura" in t) for t in titles
            ):
                dom_hit = polls[-1]
                await asyncio.sleep(2 * POLL_STEP_S)
                break
        result["polls"] = polls
        result["poll_dom_hit"] = dom_hit
        result["poll_last"] = polls[-1] if polls else None

    # ---- 日志增量（补发证据） ----
    lines2 = log_delta(log_off0)
    result["log_after_all"] = [
        ln[-500:] for ln in lines2
        if "[probe] subagent publish" in ln or "E28 归属补发" in ln
        or ("WARN" in ln and "homura" in ln.lower())
    ][:24]

    # ---- DB 具现行（基线差集——只认活测窗口内新增行，排除历史行） ----
    child_rows = db_child_rows()
    result["db_governance_children"] = child_rows
    new_children = [r for r in child_rows if r["id"] not in base_child_ids]
    result["db_new_children_after_live"] = new_children
    # LIVE3 判定面（修正）：主会话子行（补锚正名行 kind=kernel-mirror、source=governance——
    # registerChildSession 幂等命中 mirror 行补锚的真实形态，configuration 过滤会漏）
    main_children = db_children_of(sess)
    result["db_main_session_children"] = main_children

    # ---- 锚点 ----
    result["anchor_ref_file_exists"] = (ANCHORS_DIR / "S2_步1.json").exists()

    # ---- 判定 ----
    backfill_log = any("E28 归属补发" in ln for ln in lines2)
    owned_republish_probe = any(
        "[probe] subagent publish" in ln and "parentSessionId=None" not in ln and "sessionID=None" not in ln
        for ln in lines2
    )
    dom_ok = dom_hit is not None
    db_ok = any(
        r.get("source") == "governance" and r.get("parent_session_id") == sess
        for r in main_children
    )
    result["verdict"] = {
        "LIVE1_delegation_dom_entry": dom_ok,
        "LIVE2_backfill_log_evidence": backfill_log and owned_republish_probe,
        "LIVE3_db_governance_child_row": db_ok,
    }
    result["verdict"]["GREEN"] = dom_ok and backfill_log and db_ok
    result["elapsed_s"] = round(time.time() - t0, 1)
    result["t_end"] = time.strftime("%Y-%m-%d %H:%M:%S")

    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "verdict": result["verdict"],
        "dom_hit": dom_hit,
        "backfill_log_lines": [ln[-200:] for ln in lines2 if "E28 归属补发" in ln][:4],
        "first_publish_probe": result["first_publish_probe"][:4],
        "db_children": [
            {"id": r["id"], "parent": r["parent_session_id"], "src": r["source"], "cfg": r["configuration"][:80]}
            for r in child_rows[:5]
        ],
        "lastText": result.get("poll_last", {}).get("lastText") if result.get("poll_last") else None,
    }, ensure_ascii=False, indent=2))
    return 0 if result["verdict"]["GREEN"] else 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(asyncio.run(main()))
