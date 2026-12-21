# -*- coding: utf-8 -*-
"""f13 T9-N1 E27 通道B 活测探针（phase 可参数化：pre_delete / post_delete）。

与 E22 活测（f13_t9k_live_b1.py）的本质区别——入口正交：
  E22 入口 = POST /api/governance/submit 端点直调（测试者构造信封，绕过工具层）
  E27 入口 = 核会话内模型收到用户消息 → 自行调用 governance_submit 工具
             → zod enum 入参校验（前次假闭合的未覆盖校验层）→ 桥 → madoka → U6 → DOM
判据：
  A. 模型自报工具清单含 governance_submit（核加载仓内副本；E30 判据④同源）
  B. 模型可发起无族 advisory 裁决（工具入参被 zod 接受——前次红点）
  C. 裁决中心 DOM：advisory 条目 data-submission-kind=advisory-unbound + 徽标「咨询·无绑定」
收口：reply allow → record 终态（execution_succeeded），不留悬挂、不真拉 subagent。

窗口标定（可复算）：
  - 核首启（ensureReady→4096 可达）：底噪 = STARTUP 就绪口径 ~36s + 核 spawn ~20s，
    上限 150s（≈底噪×3 安全系数内取整）
  - 模型回合：deepseek-flash 单轮工具调用实测 <30s，上限 90s（×3）
  - DOM 入列：E22 活测同链路标定 4s 对账拍×3 = 12s，0.5s 轮询
产出：evidence/T9N/e27/{live_advisory.json, u6_card_dom.json, tools_report_<phase>.json}
用法：python f13_t9n_e27_live.py <pre_delete|post_delete>
"""
import asyncio
import json
import re
import sqlite3
import sys
import time
from pathlib import Path

import requests
import websockets

PHASE = sys.argv[1] if len(sys.argv) > 1 else "pre_delete"
API = "http://127.0.0.1:23333"
BRIDGE = "http://127.0.0.1:8770"
CDP = "http://127.0.0.1:9333"
AGENTS_DB = r"C:\Users\jopsa\AppData\Roaming\CherryStudioDev\Data\agents.db"
CFG = Path(r"C:\Users\jopsa\AppData\Roaming\cherrystudioDev\api-server-config-cache.json")
OUT_DIR = Path(r"d:\eureka_agent\evidence\T9N\e27")
AGENT_ID = "agent_1786455138768_4d2dad0c"

KERNEL_BOOT_WINDOW_S = 150   # = (36s 就绪 + ~20s spawn) ×3 内取整
TURN_WINDOW_S = 90           # = 30s 实测 ×3
DOM_WINDOW_S = 12            # = 4s 对账拍 ×3（E22 同链路标定）
POLL_STEP_S = 0.5

TOOL_LIST_PROMPT = (
    "请原样列出你当前可用的全部自定义工具名清单。要求：一行一个工具名，"
    "只列名字不要调用任何工具，不要解释。"
)
ADVISORY_PROMPT = (
    "请就「E27 advisory 工具层适配端到端活测」这一事项，现在向我发起一次咨询裁决："
    "调用治理上交（governance_submit），submission_type 用 advisory，"
    "不要绑定任何治理 agent（即不填 advisory.bind_agent，悬空形态），"
    "不要设置 skip_human_review。发起后告诉我受理状态即可。"
)


def api_key():
    cfg = json.loads(CFG.read_text(encoding="utf-8"))
    return cfg["apiKey"]


def hdr():
    return {"x-api-key": api_key(), "Content-Type": "application/json"}


def create_session() -> str:
    r = requests.post(
        f"{API}/v1/agents/{AGENT_ID}/sessions",
        headers=hdr(),
        json={"name": "E27活测_%s_%d" % (PHASE, int(time.time()) % 100000),
              "model": "deepseek:deepseek-flash",
              "accessible_paths": ["d:\\eureka_agent"]},
        timeout=30,
    )
    r.raise_for_status()
    body = r.json()
    if not isinstance(body, dict) or not body.get("id"):
        raise RuntimeError("create_session 响应异常: %s" % json.dumps(body, ensure_ascii=False)[:500])
    return body["id"]


def send_message(session_id: str, text: str, window_s: int) -> dict:
    """发消息并读 SSE 流至回合结束。返回 {text, tool_parts, done, kernel_session_id}。"""
    t0 = time.time()
    out = {"text": "", "tool_parts": [], "kernel_session_id": None, "elapsed_s": None}
    with requests.post(
        f"{API}/v1/agents/{AGENT_ID}/sessions/{session_id}/messages",
        headers=hdr(),
        json={"content": text},
        stream=True,
        timeout=(15, window_s),
    ) as r:
        r.raise_for_status()
        r.encoding = "utf-8"  # SSE 无 charset 头，requests 默认 latin-1 会乱码
        for raw in r.iter_lines(decode_unicode=True):
            if raw is None or not raw.startswith("data:"):
                continue
            payload = raw[5:].strip()
            if payload == "[DONE]":
                out["done"] = True
                break
            try:
                evt = json.loads(payload)
            except ValueError:
                continue
            t = evt.get("type")
            if t == "text-delta":
                out["text"] += evt.get("textDelta") or evt.get("text") or ""
            elif t == "tool-call" or (isinstance(evt.get("tool"), dict)):
                out["tool_parts"].append(json.dumps(evt, ensure_ascii=False)[:500])
            elif t == "raw" and isinstance(evt.get("rawValue"), dict):
                rv = evt["rawValue"]
                if rv.get("type") == "init" and rv.get("session_id"):
                    out["kernel_session_id"] = rv["session_id"]
            elif t in ("finish", "end"):
                out["done"] = True
    out["elapsed_s"] = round(time.time() - t0, 1)
    # 核会话 id 兜底：从 agents.db 该 cherry 会话行回读
    if not out["kernel_session_id"]:
        con = sqlite3.connect(AGENTS_DB)
        row = con.execute(
            "SELECT agent_session_id FROM sessions WHERE id=?", (session_id,)
        ).fetchone()
        con.close()
        out["kernel_session_id"] = row[0] if row else None
    return out


def get_page_ws():
    targets = requests.get(f"{CDP}/json/list", timeout=5).json()
    for t in targets:
        if t.get("type") == "page" and "127.0.0.1:5173" in t.get("url", ""):
            return t["webSocketDebuggerUrl"]
    raise RuntimeError("渲染页 target 未找到")


class Cdp:
    def __init__(self):
        self._id = 0

    async def __aenter__(self):
        self.ws = await websockets.connect(get_page_ws(), max_size=80 * 1024 * 1024)
        return self

    async def __aexit__(self, *a):
        await self.ws.close()

    async def call(self, method, params=None, timeout=90):
        self._id += 1
        mid = self._id
        await self.ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
        while True:
            msg = json.loads(await asyncio.wait_for(self.ws.recv(), timeout))
            if msg.get("id") == mid:
                if "error" in msg:
                    raise RuntimeError(f"CDP error: {msg['error']}")
                return msg.get("result", {})

    async def eval(self, expr, timeout=60):
        res = await self.call(
            "Runtime.evaluate",
            {"expression": expr, "awaitPromise": True, "returnByValue": True},
            timeout=timeout + 15,
        )
        if res.get("exceptionDetails"):
            raise RuntimeError("JS exception: " + json.dumps(res.get("exceptionDetails"), ensure_ascii=False)[:1500])
        return res.get("result", {}).get("value")


READ_CENTER_JS = """
(() => {
  const entries = window.store ? Object.values(window.store.getState().u6Adjudication.byQuestionId) : [];
  const adv = entries.filter(e => e.submission_type === 'advisory');
  return {
    advisory_entries: adv.map(e => ({
      question_id: e.question_id, submission_id: e.submission_id,
      submission_type: e.submission_type, bind_agent: e.bind_agent, status: e.status,
      created_at: e.created_at
    })),
    kind_badges: Array.from(document.querySelectorAll('[data-testid="u6-item-kind"]')).map(el => el.textContent),
    dom_kinds: Array.from(document.querySelectorAll('[data-submission-kind]')).map(el => el.getAttribute('data-submission-kind')),
  };
})()
"""

OPEN_DOT_JS = """
(() => {
  const dot = document.querySelector('[data-testid="u6-adjudication-dot"]');
  if (dot) dot.click();
  return {clicked_dot: !!dot};
})()
"""

OPEN_BAR_JS = """
(() => {
  const bar = document.querySelector('[data-testid="u6-adjudication-center"] [role="status"]');
  if (bar) bar.click();
  return {clicked_bar: !!bar};
})()
"""


def reply(sid, decision, rationale):
    r = requests.post(
        f"{BRIDGE}/api/governance/submission/{sid}/reply",
        json={"decision": decision, "rationale": rationale},
        timeout=30,
    )
    return {"http_status": r.status_code, "body": r.json() if r.status_code == 200 else r.text[:300]}


def status(sid):
    try:
        r = requests.get(f"{BRIDGE}/api/governance/submission/{sid}/status", timeout=10)
        body = r.json() if r.status_code == 200 else {"http_status": r.status_code}
        if isinstance(body, dict) and isinstance(body.get("data"), dict):
            body = body["data"]
        return body
    except Exception as exc:  # noqa: BLE001
        return {"error": repr(exc)}


async def main():
    result = {"phase": PHASE, "t_start": time.strftime("%Y-%m-%d %H:%M:%S"), "steps": []}

    # 步骤1：建会话（核未起时首条消息触发 ensureReady）
    session_id = create_session()
    result["cherry_session_id"] = session_id

    # 步骤2：工具清单（判据A：含 governance_submit；同时驱动核启动+工具注册）
    tools_reply = send_message(session_id, TOOL_LIST_PROMPT, KERNEL_BOOT_WINDOW_S)
    result["steps"].append({"step": "tools_report", "data": {
        "text": tools_reply["text"], "elapsed_s": tools_reply["elapsed_s"],
        "kernel_session_id": tools_reply["kernel_session_id"],
    }})
    tools_txt = tools_reply["text"]
    tools_has_gov_submit = "governance_submit" in tools_txt
    tools_has_gov_query = "governance_query" in tools_txt

    # 步骤3：发起无族 advisory 裁决（判据B：工具入参被 zod 接受）
    adv_reply = send_message(session_id, ADVISORY_PROMPT, TURN_WINDOW_S)
    result["steps"].append({"step": "advisory_turn", "data": {
        "text": adv_reply["text"], "tool_parts": adv_reply["tool_parts"],
        "elapsed_s": adv_reply["elapsed_s"],
    }})
    turn_ok = ("governance" in adv_reply["text"].lower()) or bool(adv_reply["tool_parts"])

    async with Cdp() as cdp:
        # 步骤3.5：导航到 agents 页（裁决中心组件挂载页；store 是全局的，
        # 但 QueueItem DOM 只在该路由下渲染）
        nav = await cdp.eval(
            "(() => { const u = location.href;"
            " if (!u.includes('/agents')) { location.hash = '#/agents'; return {navigated: true, from: u}; }"
            " return {navigated: false, from: u}; })()"
        )
        result["nav"] = nav
        await asyncio.sleep(2.0)
        # 步骤4：DOM 轮询（判据C：advisory-unbound + 徽标「咨询·无绑定」）
        deadline = time.time() + DOM_WINDOW_S
        dom_snap = None
        while time.time() < deadline:
            snap = await cdp.eval(READ_CENTER_JS)
            if snap.get("advisory_entries"):
                dom_snap = snap
                break
            await asyncio.sleep(POLL_STEP_S)
        if dom_snap:
            r1 = await cdp.eval(OPEN_DOT_JS)
            await asyncio.sleep(0.8)
            r2 = await cdp.eval(OPEN_BAR_JS)
            await asyncio.sleep(0.8)
            dom_open = await cdp.eval(READ_CENTER_JS)
            dom_open["_panel_open_seq"] = {"dot": r1, "bar": r2}
        else:
            dom_open = None
        result["steps"].append({"step": "dom_poll", "data": dom_snap, "met_window": dom_snap is not None})
        result["u6_card_dom"] = dom_open

    # 步骤5：收口（allow → record 终态）——只挑本回合新建的 pending advisory 条目
    t_start_iso = result["t_start"]
    sub_ids = [e["submission_id"] for e in (dom_open or dom_snap or {}).get("advisory_entries") or []
               if e.get("status") == "pending"]
    result["advisory_submission_ids"] = sub_ids
    if sub_ids:
        target = sub_ids[-1]
        result["reply"] = {"target": target, **reply(target, "allow", "E27 活测：悬空 advisory 留痕收口")}
        await asyncio.sleep(1.0)
        result["final_status"] = {target: {k: v for k, v in status(target).items() if k in ("status", "decision", "submission_id")}}

    # 判定
    dom_kinds = set((dom_open or {}).get("dom_kinds") or [])
    badges = (dom_open or {}).get("kind_badges") or []
    entries = (dom_open or dom_snap or {}).get("advisory_entries") or []
    unbound_entries = [e for e in entries if e.get("bind_agent") in ("", None)]
    verdict = {
        "a_tools_report_contains_governance_submit": tools_has_gov_submit,
        "a_tools_report_contains_governance_query": tools_has_gov_query,
        "b_model_can_initiate_advisory_tool_call": turn_ok and bool(entries),
        "c_dom_advisory_unbound_present": "advisory-unbound" in dom_kinds,
        "c_dom_badge_text_present": "咨询·无绑定" in badges,
        "c_unbound_entry_fields": bool(unbound_entries) and all(
            e.get("submission_type") == "advisory" for e in unbound_entries),
        "d_record_terminal": any(
            v.get("status") == "execution_succeeded" for v in (result.get("final_status") or {}).values()
        ),
    }
    verdict["E27_LIVE_PASS"] = all([
        verdict["a_tools_report_contains_governance_submit"],
        verdict["b_model_can_initiate_advisory_tool_call"],
        verdict["c_dom_advisory_unbound_present"],
        verdict["c_dom_badge_text_present"],
        verdict["d_record_terminal"],
    ])
    result["verdict"] = verdict
    result["t_end"] = time.strftime("%Y-%m-%d %H:%M:%S")

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "live_advisory.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT_DIR / ("tools_report_%s.json" % PHASE)).write_text(
        json.dumps({"phase": PHASE, "tools_text": tools_txt, "has_governance_submit": tools_has_gov_submit},
                   ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT_DIR / "u6_card_dom.json").write_text(
        json.dumps({"phase": PHASE, "dom": dom_open}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(verdict, ensure_ascii=False, indent=2))
    return 0 if verdict["E27_LIVE_PASS"] else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
