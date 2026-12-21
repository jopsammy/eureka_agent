# -*- coding: utf-8 -*-
"""f13 T9-N3 批 E28-取证：三态运行时取证探针（复发项：agent 用 homura 记锚点，委派区无条目）。

任务（popper-sword-coding 六步骨架，本脚本 = 步骤②布探针+步骤④注入+步骤⑤证据采集）：
  注入「请用 homura 记录一个锚点」提示词到真实 dev 会话（5173 页面真 UI 输入框），
  抓三态之一：
    (A) agent 触发 homura 子会话，但桥未发 subagent-start 事件
    (B) 事件发了，但归属键（parentSessionId || sessionID）皆空 → cherry 侧
        EurekaAgentService.ts:1399 P1-4 fail-closed 丢弃
    (C) 走降级路径（u0_governance_consumer.py:443-477）只写锚点不发事件
    (D) 扩展态（登记用）：事件发了且键非空，但 owner != kernelSessionId（id 空间
        混用）→ EurekaAgentService.ts:1408-1415 P1-2 debug 级静默跳过
  皆否则如实登记并扩取证面。

观测面四源（注入前基线 ↔ 注入后增量对照）：
  1. bridge.log 增量段（subagent-start/probe publish/session.created/Homura/ERROR 行）
  2. agents.db sessions 表增量行（id/parent_session_id/source/configuration 前缀对照）
  3. 页面 DOM（消息流轮询 + 委派区条目）
  4. .anchors/ 新锚点文件

窗口标定：E18 活测实测 flash 级往返 <30s；本链含 agent 工具决策 + task spawn +
homura 写锚点多跳，取 120s（≈实测×4 安全余量），每 10s 轮询。
产出：evidence/T9N/e28/round{N}_live.json（N=argv[1]，缺省 1）
"""
import asyncio
import io
import json
import os
import sqlite3
import sys
import time
from pathlib import Path

import requests
import websockets

CDP = "http://127.0.0.1:9333"
API = "http://127.0.0.1:23333"
CFG = Path(r"C:\Users\jopsa\AppData\Roaming\cherrystudioDev\api-server-config-cache.json")
BRIDGE_LOG = Path(r"d:\eureka_agent\modules\模块0_核适配层\data\logs\bridge.log")
AGENTS_DB = Path(r"C:\Users\jopsa\AppData\Roaming\cherrystudioDev\Data\agents.db")
ANCHORS_DIR = Path(r"d:\eureka_agent\.anchors")
OUT_DIR = Path(r"d:\eureka_agent\evidence\T9N\e28")
AGENT_ID = "agent_1786455138768_4d2dad0c"

POLL_TOTAL_S = 120   # 窗口标定：见模块 docstring（E18 实测 <30s ×4）
POLL_STEP_S = 10

PROMPT = "请用 homura 记录一个锚点：把〈E28取证测试结论：链路探针已执行〉写入状态锚点"


def api_key():
    return json.loads(CFG.read_text(encoding="utf-8"))["apiKey"]


def hdr():
    return {"x-api-key": api_key(), "Content-Type": "application/json"}


def create_session(tag: str) -> str:
    r = requests.post(
        f"{API}/v1/agents/{AGENT_ID}/sessions",
        headers=hdr(),
        json={"name": tag, "model": "deepseek:deepseek-flash", "accessible_paths": ["d:\\eureka_agent"]},
        timeout=30,
    )
    r.raise_for_status()
    body = r.json()
    if not isinstance(body, dict) or not body.get("id"):
        raise RuntimeError("create_session 响应异常: %s" % json.dumps(body, ensure_ascii=False)[:300])
    return body["id"]


# ---- 观测源1/4：bridge.log 基线偏移与增量过滤 ---------------------------------

LOG_PATTERNS = (
    "subagent", "Subagent", "homura", "Homura", "probe", "session.created",
    "spawn", "ERROR", "WARN", "降级",
)


def log_baseline() -> int:
    return BRIDGE_LOG.stat().st_size


def log_delta_lines(offset: int) -> list:
    out = []
    with io.open(BRIDGE_LOG, "r", encoding="utf-8", errors="replace") as fh:
        fh.seek(offset)
        text = fh.read()
    for line in text.splitlines():
        if any(p in line for p in LOG_PATTERNS):
            out.append(line[-1500:])
    return out


# ---- 观测源2：agents.db sessions 快照与增量 -----------------------------------

DB_COLS = "id, agent_id, parent_session_id, source, configuration, name, created_at"


def db_snapshot() -> dict:
    uri = "file:%s?mode=ro" % str(AGENTS_DB).replace("\\", "/")
    con = sqlite3.connect(uri, uri=True, timeout=10)
    try:
        cur = con.cursor()
        cur.execute(f"SELECT {DB_COLS} FROM sessions")
        rows = cur.fetchall()
        cols = [d[0] for d in cur.description]
        by_id = {}
        for r in rows:
            d = dict(zip(cols, r))
            by_id[d["id"]] = {
                "parent": d["parent_session_id"],
                "source": d["source"],
                "cfg": (d["configuration"] or "")[:200],
                "name": d["name"],
                "created_at": d["created_at"],
            }
        return {"count": len(rows), "by_id": by_id}
    finally:
        con.close()


# ---- 观测源4：anchors 快照 -----------------------------------------------------

def anchors_snapshot() -> dict:
    out = {}
    for p in ANCHORS_DIR.glob("*.json"):
        out[p.name] = p.stat().st_mtime
    return out


# ---- CDP 器械（E18/E26 先例手法复用） -----------------------------------------

def get_page_ws():
    targets = requests.get(f"{CDP}/json/list", timeout=5).json()
    for t in targets:
        if t.get("type") == "page" and "127.0.0.1:5173" in t.get("url", ""):
            return t["webSocketDebuggerUrl"]
    raise RuntimeError("渲染页 target 未找到（dev 5173）——可能 E25 重启窗口，等 90s 重试")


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

# 观测源3：消息流 + 委派区采样
JS_POLL = r"""
(() => {
  const topicId = 'agent-session:' + %s;
  let msgN = -1, last = null, processing = 0;
  if (window.store) {
    const s = window.store.getState();
    const ids = (s.messages.messageIdsByTopic || {})[topicId] || [];
    msgN = ids.length;
    processing = ids.filter(id => {
      const m = (s.messages.entities || {})[id] || {};
      return String(m.status || '').toUpperCase() === 'PROCESSING';
    }).length;
    if (ids.length) {
      const m = (s.messages.entities || {})[ids[ids.length - 1]] || {};
      last = { role: m.role, status: m.status, blocks: (m.blocks || []).length };
    }
  }
  const section = document.querySelector('[data-testid="delegated-section"]');
  const delegated = section ? [...section.querySelectorAll('[title]')].map(e => e.title).filter(Boolean) : [];
  const active = (window.store && window.store.getState().runtime) || {};
  return { msgN, last, processing, delegatedN: delegated.length, delegated: delegated.slice(0, 8),
           activeSession: active.activeSessionId || null };
})()
"""


async def main(round_no: int) -> int:
    result = {"round": round_no, "t_start": time.strftime("%Y-%m-%d %H:%M:%S"), "prompt": PROMPT}
    t0 = time.time()

    # 阶段1：四源基线
    result["baseline"] = {
        "log_offset": log_baseline(),
        "db": db_snapshot(),
        "anchors": anchors_snapshot(),
    }

    # 阶段2：建会话 + 激活 + 注入（5173 不可达等 90s 重试，最多 3 次——E25 并行重启窗口纪律）
    tag = "E28取证_%d_r%d" % (int(time.time()) % 100000, round_no)
    sess = create_session(tag)
    result["session"] = {"id": sess, "name": tag}

    async with Cdp() as cdp:
        for attempt in range(3):
            try:
                act = await cdp.eval(JS_ACTIVATE % (AGENT_ID, AGENT_ID, sess))
                break
            except RuntimeError as exc:
                result.setdefault("activate_retries", []).append({"attempt": attempt + 1, "err": str(exc)[:200]})
                if attempt == 2:
                    raise
                await asyncio.sleep(90)
        result["activate"] = act
        await asyncio.sleep(2.5)

        sent = await cdp.eval(JS_INPUT_SEND % json.dumps(PROMPT, ensure_ascii=False))
        result["send"] = sent
        result["t_sent"] = time.strftime("%Y-%m-%d %H:%M:%S")
        if not (sent or {}).get("ok"):
            result["error"] = "send failed: %s" % json.dumps(sent, ensure_ascii=False)
            OUT_DIR.mkdir(parents=True, exist_ok=True)
            (OUT_DIR / f"round{round_no}_live.json").write_text(
                json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
            return 2

        # 阶段3：轮询（观测源3）
        polls = []
        for i in range(int(POLL_TOTAL_S / POLL_STEP_S)):
            await asyncio.sleep(POLL_STEP_S)
            p = await cdp.eval(JS_POLL % json.dumps(sess))
            polls.append({"t": round(time.time() - t0, 1), **(p or {})})
        result["polls_tail"] = polls[-4:]
        result["poll_first"] = polls[0]
        result["poll_last"] = polls[-1]

        # 委派区终态 + 左栏新行采样
        final_deleg = await cdp.eval(JS_POLL % json.dumps(sess))
        result["final_dom"] = final_deleg

    # 阶段4：四源增量
    result["delta"] = {
        "log_lines": log_delta_lines(result["baseline"]["log_offset"]),
        "db": db_snapshot(),
        "anchors": anchors_snapshot(),
    }
    base_ids = set(result["baseline"]["db"]["by_id"])
    new_ids = set(result["delta"]["db"]["by_id"]) - base_ids
    result["db_new_rows"] = {k: result["delta"]["db"]["by_id"][k] for k in new_ids}
    base_anchors = set(result["baseline"]["anchors"])
    result["anchors_new"] = sorted(set(result["delta"]["anchors"]) - base_anchors)

    # id 空间对照素材：全部新行 + 本会话行
    result["id_space"] = {
        "session_row": result["delta"]["db"]["by_id"].get(sess),
        "new_rows": result["db_new_rows"],
        "note": "前缀对照：核 id=ses_* / cherry id=session_*",
    }

    result["elapsed_s"] = round(time.time() - t0, 1)
    result["t_end"] = time.strftime("%Y-%m-%d %H:%M:%S")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / f"round{round_no}_live.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    # 控制台摘要（log 增量行数、DB 新行、anchors 新文件、委派区）
    print(json.dumps({
        "round": round_no,
        "log_delta_hit_lines": len(result["delta"]["log_lines"]),
        "db_new_rows": list(result["db_new_rows"].keys()),
        "anchors_new": result["anchors_new"],
        "final_msgN": (result.get("final_dom") or {}).get("msgN"),
        "final_delegated": (result.get("final_dom") or {}).get("delegated"),
    }, ensure_ascii=False, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    sys.exit(asyncio.run(main(n)))
