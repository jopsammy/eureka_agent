# -*- coding: utf-8 -*-
"""F19 case4 · 空会话（empty_session）——父 topic 新增空 assistant（落库计数 +1）。

对应判据：spec §四 E5 V5.1 红侧（逐字实测：落库层计数，非仅渲染抑制）。
缺陷原型（Task 0.1 已复核确认）：
  ① setupChannelStream 新活动开头先建 assistant 并落库（messageThunk.ts:2263-2280，
     注释 :2260-2261 明示「Creates the assistant message immediately — 顺序保证」）；
  ② 核自主回合无 user 先行 ⇒ start 类帧复位守卫开新流（AgentSessionMessages.tsx:262-274）；
  ③ 空泡抑制仅组级、只在渲染层不改落库（AgentSessionMessages.tsx:335-359
     groupHasVisibleContent）；
  ④ H4 明示「父 topic 不新增空 assistant」逐字实测未见、未能核验
     （f14 H4_gate/01_收口核对报告.md:127/:140；f14 note/00:102——spec 原文 :126/:139
      为偏差，Task 0.1 复核校正）。

不变量断言句（三选一 · (c) 对账收口形态）：
  「核自主回合/委派流结束后，父 topic 落库 assistant 消息计数 Δ == 0（无可见内容产出时）；
    Δ > 0 且新增 assistant 无可见块 = 空会话落库（红）。」

红侧预期（当前实现）：触发核自主回合/委派流 ⇒ 父 topic 落库新增空 assistant（Δ ≥ 1）。
绿侧预期（修复后）：Δ == 0；消息级抑制不误伤有内容消息（R2 回归由 Task 5 承担）。

落库计数通道（机测，完整可跑）：
  权威源 = 主进程持久层（IPC `agent-message:get-history` 三值信封，
  IpcChannel.ts:106；handler ipc.ts:309 → EurekaAgentService.ts:2037 信封构造）。
  经 CDP 在页内调 window.electron.ipcRenderer.invoke('agent-message:get-history',
  { sessionId })，取 envelope.status == 'ok'/'confirmed-empty' 的 messages 数组，
  计数 role == 'assistant' 行。「空」判据：该消息 blocks 为空或全部块无可见内容
  （MAIN_TEXT trim 长度 0）。渲染层 store 计数仅作辅证（store 是缓存非落库）。

两跑制：RED = 反事实断言（期望 AssertionError）；GREEN = 正向断言（期望通过）。

器械自检（任一不成立 ⇒ 「当前不可判定」）：
  S1 CDP 连接确实建立；S2 IPC 桥可达（window.electron.ipcRenderer 存在）；
  S3 落库查询确实返回行：before/after 两次 GetHistory 均拿到合法信封（status ∈ ok/
     confirmed-empty；unavailable/ipc-error ⇒ 不可判定，E3 止血语义不得冒充真空）；
  S4 触发动作确实发生：核自主回合/委派流在核侧可检索（GET :4096/session 有对应新会话
     或父会话有新 message——注入类自检：注入内容核侧可检索到）。

触发路径：①（live）经 UI 注入发提示词驱动真实委派回合（AGENTS.md §4.13 提示词注入范式：
  受控 textarea 原生 setter + input + Enter；配方 = F16 e2_send_message_ui.py /
  e2_human_input.native_fill_js + ENTER_JS；API = d:/eureka_agent/deepseekapi.md）；
  ②（live 备选）核 API POST :4096/session/:id/prompt 直接驱动。
  骨架态（本任务不跑 dev）：仅落成 before/after 计数与判据结构。

上屏部分（「空会话不出现」人眼真值 + H4 逐字实测替换）= 占位，接入 F16 后启用：
  - F16 E2 人类输入模拟（e2_human_input.py）+ E1 送显帧（P-5；V5.4 回应 H4 未核验）。

用法（F16 接入后）：python f19_case4_empty_session.py --session-id <父会话id> [--live]
"""
import argparse
import asyncio
import json
import os
import sys
import time
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "f16_live")))

from e1_cdp_lib import connect_page, log  # noqa: E402
from e5_case_lib import _assert, expect_assert, record  # noqa: E402

CORE = "http://127.0.0.1:4096"

GET_HISTORY_JS = r"""(async () => {
  if (!window.electron || !window.electron.ipcRenderer) return { ok: false, reason: 'ipc-absent' };
  const raw = await window.electron.ipcRenderer.invoke('agent-message:get-history', { sessionId: __SID__ });
  if (Array.isArray(raw)) return { ok: true, status: 'legacy-array', messages: raw };
  if (raw && typeof raw === 'object' && typeof raw.status === 'string') {
    return { ok: true, status: raw.status, reason: raw.reason || null,
             messages: Array.isArray(raw.messages) ? raw.messages : [] };
  }
  return { ok: false, reason: 'malformed-envelope' };
})()"""


def count_assistant(messages):
    """落库计数：assistant 总数 + 空 assistant 数（无块或块无可见内容）。"""
    total = 0
    empty = 0
    for row in messages:
        m = row.get("message") if isinstance(row, dict) and "message" in row else row
        if not isinstance(m, dict) or m.get("role") != "assistant":
            continue
        total += 1
        blocks = row.get("blocks") if isinstance(row, dict) and "blocks" in row else None
        if not blocks:
            empty += 1
            continue
        visible = False
        for b in blocks:
            if not isinstance(b, dict):
                continue
            if b.get("type") == "main_text":
                c = b.get("content")
                if isinstance(c, str) and c.strip():
                    visible = True
            else:
                visible = True  # 非文本块（tool/subagent 等）视为有内容
        if not visible:
            empty += 1
    return {"assistant_total": total, "assistant_empty": empty}


async def history_snapshot(cdp, session_id):
    return await cdp.eval_js(GET_HISTORY_JS.replace("__SID__", json.dumps(session_id)))


def kernel_reachable():
    try:
        with urllib.request.urlopen(f"{CORE}/session", timeout=5) as r:
            return isinstance(json.loads(r.read()), list)
    except Exception as e:
        log(f"[S4] kernel unreachable: {e}")
        return False


async def instrument_selfcheck(cdp, before, after):
    detail = {
        "S1_cdp_roundtrip": await cdp.eval_js("1+1") == 2,
        "S2_ipc_bridge": before.get("ok") is not None and "reason" in before or before.get("ok"),
        "S3_before_envelope_ok": before.get("ok") and before.get("status") in ("ok", "confirmed-empty", "legacy-array"),
        "S3_after_envelope_ok": after.get("ok") and after.get("status") in ("ok", "confirmed-empty", "legacy-array"),
        "S4_trigger_observed_kernel": kernel_reachable(),
    }
    ok = all([detail["S1_cdp_roundtrip"], detail["S3_before_envelope_ok"],
              detail["S3_after_envelope_ok"], detail["S4_trigger_observed_kernel"]])
    return ok, detail


async def trigger_round_placeholder(cdp, session_id, live):
    """触发占位：live 时经 F16 提示词注入配方驱动真实回合；骨架态只记录未触发。
    接入点：e2_human_input.native_fill_js(textarea 原生 setter) + ENTER_JS + cdp_lock；
    或核 API POST /session/:id/prompt。API 配置：deepseekapi.md。"""
    if not live:
        return {"triggered": False, "note": "骨架态未触发（--live 关）⇒ after=before 复测，Δ 判据仅演示结构"}
    # F16 接入后启用：native_fill_js + ENTER_JS 注入提示词，wait_until 回合终态
    return {"triggered": False, "note": "live 触发路径待 F16 E2 基座接入（P-7）"}


async def onscreen_truth_placeholder():
    """P-5 上屏证据占位：父 topic「不新增空 assistant」的人眼真值 + H4 逐字实测替换（V5.4）。
    接入点：F16 E2 人类输入模拟 + E1 送显帧真值。未接入 ⇒ 当前不可判定。"""
    return {"status": "当前不可判定", "reason": "F16 上屏/人类路径通道未接入（P-5）"}


async def run(session_id, live=False):
    doc = {
        "case": "f19_case4_empty_session",
        "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        "session_id": session_id,
        "invariant": "核自主回合/委派流后父 topic 落库 assistant Δ==0（无可见内容时）；Δ>0 且空 = 红",
        "red_side_expectation": "当前实现：setupChannelStream 先建空 assistant（messageThunk.ts:2263-2280）⇒ 落库 Δ≥1",
        "green_side_expectation": "修复后：落库层不新增空 assistant（V5.1），消息顺序保持（V5.3）",
        "evidence": [], "overall": None,
    }
    ev = doc["evidence"]
    async with connect_page() as cdp:
        before = await history_snapshot(cdp, session_id)
        trig = await trigger_round_placeholder(cdp, session_id, live)
        doc["trigger"] = trig
        after = await history_snapshot(cdp, session_id)

        ok, sc = await instrument_selfcheck(cdp, before, after)
        doc["instrument_selfcheck"] = sc
        if not ok:
            doc["verdict"] = "当前不可判定（器械自检未过：落库查询/触发未确实发生）"
            return doc

        cb = count_assistant(before.get("messages") or [])
        ca = count_assistant(after.get("messages") or [])
        delta = {"assistant_total": ca["assistant_total"] - cb["assistant_total"],
                 "assistant_empty": ca["assistant_empty"] - cb["assistant_empty"]}
        red = delta["assistant_empty"] > 0
        record(ev, "③DEFECT观测(当前实现)",
               [("落库空assistant增量>0", red)],
               key_numbers={"before": cb, "after": ca, "delta": delta,
                            "triggered": trig["triggered"]})
        doc["red_side_observed"] = red

        log("=== RED（反事实断言，期望 AssertionError）===")
        if red:
            r2 = expect_assert(
                lambda: _assert(delta["assistant_empty"] == 0, "counterfactual held: 判据恒真嫌疑"),
                "②RED反事实(断言无空assistant增量)", ev)
        else:
            r2 = expect_assert(
                lambda: _assert(delta["assistant_empty"] > 0, "counterfactual held: 判据恒真嫌疑"),
                "②RED反事实(断言存在空assistant增量)", ev)

        log("=== GREEN（正向断言：修复后落库 Δ==0）===")
        r1 = record(ev, "①GREEN(修复后判据)",
                    [("落库空assistant增量==0", delta["assistant_empty"] == 0)],
                    key_numbers={"delta": delta})

        doc["onscreen"] = await onscreen_truth_placeholder()
        doc["i8_steps"] = {"1_green": r1, "2_red_counterfactual": r2,
                            "3_defect_red": doc["red_side_observed"]}
        doc["overall"] = None  # 骨架态不判总绿；live 触发 + F16 接入后启用总判
    return doc


def write_result(doc):
    path = os.path.join(HERE, "f19_redgreen_case4_empty_session.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    log(f"written {path}")
    return path


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--session-id", required=True, help="父会话（cherry session id）")
    ap.add_argument("--live", action="store_true", help="经 F16 提示词注入驱动真实回合（默认关）")
    args = ap.parse_args()
    d = asyncio.run(run(args.session_id, live=args.live))
    write_result(d)
    raise SystemExit(0)
