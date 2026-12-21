# -*- coding: utf-8 -*-
"""f13 T9-K E22 通道B 轻量活测：裁决中心三类呈现（advisory 悬空/绑定/普通）真链路。

链路（真端到端）：POST /api/governance/submit（advisory 信封，核会话寻址）→
Madoka 校验/组装（build_submission_question 透传 submission_type/bind_agent）→
U6 publish(question_card) → SSE u6_signal.v2.published → 主进程 GES tap →
renderer 入列 → 裁决中心 DOM 三类呈现（data-submission-kind + 徽标）。

判据（D12 卡面⑥ + ledger/33 §五·补 E22）：渲染中心三类呈现区分。
基线：提交前页面无 u6-item-kind 徽标（无 advisory 条目）。
收口（不留悬挂、不真拉 subagent）：悬空 → reply allow（record 终态）；
绑定 → reply deny（rejected 终态，无拉起）。

窗口标定（可复算）：SSE→GES→renderer 渲染链路实测 <2s（先例
useU6GovernanceLedgerReconcile 桥端往返 8-40ms + 渲染帧；u6 对账轮询拍 4s），
轮询窗口取 4s×3 安全系数 = 12s，0.5s 间隔。

产出：test_reports/f13_t9k_live_b1.json
"""
import asyncio
import json
import sqlite3
import sys
import time
from pathlib import Path

import requests
import websockets

BRIDGE = "http://127.0.0.1:8770"
CDP = "http://127.0.0.1:9333"
AGENTS_DB = r"C:\Users\jopsa\AppData\Roaming\CherryStudioDev\Data\agents.db"
OUT = Path(r"d:\eureka_agent\test_reports\f13_t9k_live_b1.json")

SUB_UNBOUND = "sub_e22_liveprobe_unbound_%d" % (int(time.time()) % 100000)
SUB_BOUND = "sub_e22_liveprobe_bound_%d" % (int(time.time()) % 100000)

POLL_WINDOW_S = 12  # = 4s 拍 × 3 安全系数（标定依据见模块 docstring）
POLL_STEP_S = 0.5


def active_kernel_session():
    """页面活跃核会话：DB 最近更新的 agent 会话（kernel session id）。"""
    con = sqlite3.connect(AGENTS_DB)
    cur = con.cursor()
    row = cur.execute(
        "SELECT id, agent_session_id, substr(name,1,40), updated_at "
        "FROM sessions WHERE agent_session_id IS NOT NULL AND agent_session_id != '' "
        "ORDER BY updated_at DESC LIMIT 1",
    ).fetchone()
    con.close()
    if not row:
        raise RuntimeError("agents.db 无活跃 agent 会话")
    return {"cherry_session_id": row[0], "kernel_session_id": row[1], "name": row[2], "updated_at": row[3]}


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


def submit_advisory(kernel_sid, sub_id, bind=None, skip=False):
    body = {
        "session_id": kernel_sid,
        "submission_type": "advisory",
        "submission_id": sub_id,
        "initiator": "eureka",
        "target": "E22 活测：三类呈现探针（%s）" % sub_id,
        "what": "通道B 活测探针：advisory %s 形态投递" % ("绑定 GN-004" if bind else "悬空"),
        "why": "E22 判据⑥ 裁决中心三类呈现区分（D12 卡面）",
        "excluded_alternatives": ["组件测试覆盖：已做（通道A）；本活测补真链路验证"],
        "wait": False,
    }
    if bind:
        body["advisory"] = {"bind_agent": bind}
    if skip:
        body["skip_human_review"] = True
    resp = requests.post(f"{BRIDGE}/api/governance/submit", json=body, timeout=30)
    payload = resp.json() if resp.status_code == 200 else {}
    # 桥 _send_success 包裹：{code, data:{...}}——ok 在 data 层
    inner = payload.get("data") if isinstance(payload, dict) else {}
    return {"http_status": resp.status_code, "ok": bool(inner.get("ok")), "body": inner or payload}


def reply(sid, decision, rationale):
    resp = requests.post(
        f"{BRIDGE}/api/governance/submission/{sid}/reply",
        json={"decision": decision, "rationale": rationale},
        timeout=30,
    )
    return {"http_status": resp.status_code, "body": resp.json() if resp.status_code == 200 else resp.text[:300]}


def status(sid):
    try:
        resp = requests.get(f"{BRIDGE}/api/governance/submission/{sid}/status", timeout=10)
        body = resp.json() if resp.status_code == 200 else {"http_status": resp.status_code}
        if isinstance(body, dict) and isinstance(body.get("data"), dict):
            body = body["data"]
        return body
    except Exception as exc:  # noqa: BLE001
        return {"error": repr(exc)}


READ_CENTER_JS = """
(() => {
  const center = document.querySelector('[data-testid="u6-adjudication-center"]');
  const store = window.store;
  const entries = store ? Object.values(store.getState().u6Adjudication.byQuestionId) : [];
  const probeEntries = entries.filter(e => e.submission_id && e.submission_id.startsWith('sub_e22_liveprobe'));
  return {
    center_present: !!center,
    center_kind: center ? (center.querySelector('[data-testid="u6-adjudication-dot"]') ? 'dot' : 'bar/panel') : null,
    probe_entries: probeEntries.map(e => ({
      question_id: e.question_id, submission_id: e.submission_id,
      submission_type: e.submission_type, bind_agent: e.bind_agent, status: e.status
    })),
    kind_badges: Array.from(document.querySelectorAll('[data-testid="u6-item-kind"]')).map(el => el.textContent),
    dom_kinds: Array.from(document.querySelectorAll('[data-submission-kind]')).map(el => el.getAttribute('data-submission-kind')),
  };
})()
"""

OPEN_PANEL_JS = """
(() => {
  const dot = document.querySelector('[data-testid="u6-adjudication-dot"]');
  if (dot) dot.click();
  const bar = document.querySelector('[data-testid="u6-adjudication-center"] [role="status"]');
  if (bar) bar.click();
  return true;
})()
"""


async def main():
    result = {"t_start": time.strftime("%Y-%m-%d %H:%M:%S"), "steps": []}
    session = active_kernel_session()
    result["session"] = session

    async with Cdp() as cdp:
        # 基线：提交前
        baseline = await cdp.eval(READ_CENTER_JS)
        result["steps"].append({"step": "baseline", "data": baseline})

        # 投递：悬空 + 绑定（wait=false，均经人类裁决通路——请示卡应投递）
        r1 = submit_advisory(session["kernel_session_id"], SUB_UNBOUND)
        r2 = submit_advisory(session["kernel_session_id"], SUB_BOUND, bind="GN-004")
        result["steps"].append({"step": "submit_unbound", "data": r1})
        result["steps"].append({"step": "submit_bound", "data": r2})
        assert r1["http_status"] == 200 and r1["ok"], "悬空 advisory 受理失败: %s" % r1
        assert r2["http_status"] == 200 and r2["ok"], "绑定 advisory 受理失败: %s" % r2

        # 轮询：渲染层入列 + 三类呈现（窗口 12s，标定见模块 docstring）
        deadline = time.time() + POLL_WINDOW_S
        observed = None
        while time.time() < deadline:
            snap = await cdp.eval(READ_CENTER_JS)
            ids = {e["submission_id"] for e in snap.get("probe_entries") or []}
            if {SUB_UNBOUND, SUB_BOUND} <= ids:
                observed = snap
                break
            await asyncio.sleep(POLL_STEP_S)
        result["steps"].append({"step": "poll_entries", "data": observed, "met_window": observed is not None})

        # 打开面板读 DOM 三类呈现（dot→bar→panel 两级点击 + 徽标断言）
        if observed:
            await cdp.eval(OPEN_PANEL_JS)
            await asyncio.sleep(0.6)
            dom = await cdp.eval(READ_CENTER_JS)
            result["steps"].append({"step": "panel_dom", "data": dom})

        # 收口：悬空 allow（record 终态）；绑定 deny（rejected，无拉起）
        rep1 = reply(SUB_UNBOUND, "allow", "E22 活测：悬空留痕收口")
        rep2 = reply(SUB_BOUND, "deny", "E22 活测：绑定形态活测收口（不拉起）")
        result["steps"].append({"step": "reply_unbound_allow", "data": rep1})
        result["steps"].append({"step": "reply_bound_deny", "data": rep2})
        await asyncio.sleep(1.0)
        result["final_status"] = {
            SUB_UNBOUND: {k: v for k, v in status(SUB_UNBOUND).items() if k in ("status", "decision", "submission_id")},
            SUB_BOUND: {k: v for k, v in status(SUB_BOUND).items() if k in ("status", "decision", "submission_id")},
        }

        # 收口后呈现：条目应脱离 pending（裁决后消散）
        after = await cdp.eval(READ_CENTER_JS)
        result["steps"].append({"step": "after_reply", "data": after})

    # 判定
    ok_entries = observed is not None
    unbound_entry = next((e for e in (observed or {}).get("probe_entries") or [] if e["submission_id"] == SUB_UNBOUND), None)
    bound_entry = next((e for e in (observed or {}).get("probe_entries") or [] if e["submission_id"] == SUB_BOUND), None)
    panel_dom = next((s["data"] for s in result["steps"] if s["step"] == "panel_dom"), None) or {}
    verdict = {
        "b1_entries_arrived": ok_entries,
        "b1_unbound_fields": bool(unbound_entry and unbound_entry.get("submission_type") == "advisory" and (unbound_entry.get("bind_agent") in ("", None))),
        "b1_bound_fields": bool(bound_entry and bound_entry.get("submission_type") == "advisory" and bound_entry.get("bind_agent") == "GN-004"),
        "b1_dom_kinds_distinct": set(panel_dom.get("dom_kinds") or []) >= {"advisory-unbound", "advisory-bound"},
        "b1_badges_text": sorted(panel_dom.get("kind_badges") or []),
        "b1_record_terminal": result["final_status"][SUB_UNBOUND].get("status") == "execution_succeeded",
        "b1_bound_rejected": result["final_status"][SUB_BOUND].get("status") == "rejected",
    }
    verdict["B1_PASS"] = all([
        verdict["b1_entries_arrived"], verdict["b1_unbound_fields"], verdict["b1_bound_fields"],
        verdict["b1_dom_kinds_distinct"], verdict["b1_record_terminal"], verdict["b1_bound_rejected"],
    ])
    result["verdict"] = verdict
    result["t_end"] = time.strftime("%Y-%m-%d %H:%M:%S")
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(verdict, ensure_ascii=False, indent=2))
    print(f"[probe] {OUT}")
    return 0 if verdict["B1_PASS"] else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
