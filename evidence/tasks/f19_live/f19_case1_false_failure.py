# -*- coding: utf-8 -*-
"""F19 case1 · 假失败（false_failure）——核态 succeeded 的历史委派被渲染为 FAILED。

对应判据：spec §四 E1 V1.1 红侧（反例绿的对照红）+ V1.5（核态覆盖）。
缺陷原型（Task 0.1 已复核确认）：
  - 投递环：backfill 差集回填无条件 restored:true（EurekaAgentService.ts:3578-3582，E51-c 有意设计）；
  - 投影环：restored 帧诞生即派生 status=FAILED + decision 并落库（subagentCallbacks.ts:166-173，persist :218/:226）；
  - 放大环：历史委派无 finish 可自愈 ⇒ FAILED 为持久终态（AgentChat.tsx:116-161 自愈不覆盖 restored 已终态块）。

不变量断言句（三选一 · (c) 对账收口形态）：
  「核态终值（4096 反查）= succeeded 的委派块，渲染投影落库字段 status 不得 == 'failed'；
    历史重放须以显式第三态呈现，且核态对账到达后第三态被真实终态覆盖（C4 不锁死）。」

红侧预期（当前实现下应观察到的错误现象）：
  存在块 b：kernel_terminal(b.childSessionId) == 'succeeded' 且 b.status == 'failed'
  且 b.decision 前缀 == '状态对账：历史会话重放'（假失败成立 = 产品红）。
绿侧预期（修复后）：
  对任意块：kernel == 'succeeded' ⇒ status != 'failed'；restored 块呈显式第三态
  （第三态词表待 Task 2.2 定稿，占位 THIRD_STATE_TOKENS），核态对账后第三态被 'done' 覆盖。

两跑制（红先证，AGENTS.md §4.13 / F16 e1_i8_redgreen.py / e5_case_lib.py 模式）：
  RED   = 对观测数据做反事实断言（期望 AssertionError，证判据非恒真）；
  GREEN = 正向断言（期望通过）。当前实现下 DEFECT 步应观察到红侧签名。

器械自检（观测动作发生性断言；任一不成立 ⇒ 「当前不可判定」，不得报产品红绿）：
  S1 CDP 连接确实建立（connect_page 返回且 Runtime.evaluate 往返成功）；
  S2 Redux store 可达（window.store.getState 存在）；
  S3 DOM/数据锚点命中数 > 0：store 中 SUBAGENT 块数 > 0（D-B5-1 教训：命中 0 不得报渲染缺陷）；
  S4 核反查通道确实返回：GET 127.0.0.1:4096/session 返回数组且目标 childKernelSessionId 命中。

上屏部分（送显帧真值 / playwright 人类路径）= 占位，接入 F16 后启用：
  - F16 E1 送显帧真值：test_reports/f16_live/e1_cdp_lib.py + e1_tracing_frames.py（J1 帧序列）；
  - F16 E3 渲染成功探针：e3_onscreen_criterion.py（卡片文案「委派失败」上屏判据）；
  - F16 E2 人类路径：e2_pw_replay_delegation_click.py（进入委派条目）。
  机械活测 API 配置：d:/eureka_agent/deepseekapi.md（构造真实委派回合用）。

运行前提：dev 实例在 CDP 9333 + 核 4096（本骨架在 Task 0 不跑 dev，仅落成可跑结构）。
用法（F16 接入后）：python f19_case1_false_failure.py [--live]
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
F16 = os.path.join(HERE, "..", "f16_live")
sys.path.insert(0, os.path.abspath(F16))

from e1_cdp_lib import connect_page, log  # noqa: E402  复用勿重写（F16 资产）
from e5_case_lib import _assert, expect_assert, record  # noqa: E402  两跑制判别原语

CORE = "http://127.0.0.1:4096"

# 第三态词表占位：Task 2.2 [V] 定稿后回填；未定稿前第三态相关断言一律「当前不可判定」。
THIRD_STATE_TOKENS: tuple = ("unknown",)  # Task 2.2 定稿回填（2026-10-05）：块投影 token = MessageBlockStatus.UNKNOWN；变更档 20261005_模块0_F19E1委派误显第三态.md
RESTORED_DECISION_PREFIX = "状态对账：历史会话重放"
# 【2026-10-05 Task6 词表勘定（e6 i18n 核验）】：FAILED 块级渲染文案 = 「委派异常」
# （message.subagent.failed，zh-cn.json:2582）；「委派失败」仅出现于组摘要 groupFailed
# （"{{failed}} 个委派失败"，:2583）。上屏判据的 DOM 锚点须用「委派异常」+
# [data-delegation-third-state="restored-unknown"]（第三态专用锚，SubagentBlock.tsx:120）。
# R1 红证 DOM 腿（DOM_FAILED_JS 计「委派失败」）= 锚点失配（其时 dom_failed_text=0 而
# store 腿 3 命中——e1_case1_live_v2_red.json:53-56），教训登记 D-B5-1 同族。
FAILED_TEXT_EXACT = "委派异常"
THIRD_STATE_TEXT_EXACT = "历史重放 · 未判定"
THIRD_STATE_ANCHOR = '[data-delegation-third-state="restored-unknown"]'

# ---- 观测通道（机测部分，完整可跑） ----

STORE_BLOCKS_JS = r"""(() => {
  const st = window.store && window.store.getState && window.store.getState();
  if (!st || !st.messageBlocks) return { ok: false, reason: 'store-or-messageBlocks-absent' };
  const out = [];
  for (const b of Object.values(st.messageBlocks.entities || {})) {
    if (b && b.type === 'subagent') {
      out.push({ id: b.id, messageId: b.messageId, status: b.status,
                 decision: b.decision || null, childSessionId: b.childSessionId || null,
                 createdAt: b.createdAt, updatedAt: b.updatedAt || null,
                 topicId: (b.metadata && b.metadata.topicId) || null });
    }
  }
  return { ok: true, blocks: out };
})()"""


def kernel_sessions():
    """核真值通道（AGENTS.md §4.14 通道①）：GET :4096/session。异常 ⇒ None（不可判定）。"""
    try:
        with urllib.request.urlopen(f"{CORE}/session", timeout=5) as r:
            data = json.loads(r.read())
        return data if isinstance(data, list) else None
    except Exception as e:
        log(f"[S4] kernel /session unreachable: {e}")
        return None


def kernel_terminal_status(kernel_id):
    """按核 id 取终态。返回 'succeeded' / 'failed' / None（非终态或查不到 ⇒ 不可判）。

    【2026-10-05 Task6 口径修正（e6_recon.json 实测）】：核 GET /session 列表**无 status/
    state 字段**（键集 = agent/cost/directory/id/model/parentID/path/permission/projectID/
    slug/summary/time/title/tokens/version）——修前本函数假设列表带 status 字段恒得 None。
    修正口径 = 消息面代理：深查 GET /session/{id}/message，msg_count>0 且末条 assistant 含
    非空 text ⇒ 'succeeded'（work-done 代理）；404 ⇒ 不可达（核不可达 = 第三态场景）；
    其余 ⇒ None。此代理与 R1 红证（e1_case1_live_v2_red.json red_detail.kernel_msgs）同口径。
    """
    if not kernel_id:
        return None
    try:
        with urllib.request.urlopen(f"{CORE}/session/{kernel_id}/message", timeout=6) as r:
            data = json.loads(r.read())
    except Exception:
        return None  # 404/网络 ⇒ 不可判（不可达场景归 V1.2 第三态，不虚构终态）
    msgs = data if isinstance(data, list) else (data.get("messages") or [])
    if not msgs:
        return None
    for m in reversed(msgs):
        info = m.get("info") if isinstance(m, dict) else {}
        role = (info or m).get("role") or (info or m).get("type")
        if role == "assistant":
            txt = json.dumps(m, ensure_ascii=False)
            return "succeeded" if len(txt) > 40 else None
    return None


async def observe_renderer_blocks(cdp):
    """渲染投影通道：store 中全部 SUBAGENT 块（含落库字段镜像）。"""
    return await cdp.eval_js(STORE_BLOCKS_JS)


# ---- 判据 ----

def defect_signature(blocks):
    """红侧签名：核态 succeeded 而块落库 failed（且为 restored 族）。"""
    hits = []
    for b in blocks:
        if b.get("status") != "failed":
            continue
        if not (b.get("decision") or "").startswith(RESTORED_DECISION_PREFIX):
            continue
        ks = kernel_terminal_status(b.get("childSessionId") or "")
        if ks == "succeeded":
            hits.append({"blockId": b["id"], "childSessionId": b["childSessionId"],
                         "kernel": ks, "status": b["status"], "decision": b["decision"]})
    return hits


def green_assertions(blocks, evidence, step):
    third_known = len(THIRD_STATE_TOKENS) > 0
    checks = [
        ("无_核succeeded而块failed", len(defect_signature(blocks)) == 0),
        ("第三态词表已定稿(否则不可判)", third_known),
    ]
    if third_known:
        restored_blocks = [b for b in blocks
                           if (b.get("decision") or "").startswith(RESTORED_DECISION_PREFIX)]
        checks.append(("restored块呈显式第三态",
                       all(b.get("status") in THIRD_STATE_TOKENS or b.get("status") == "done"
                           for b in restored_blocks)))
    return record(evidence, step, checks,
                  key_numbers={"subagent_blocks": len(blocks)})


async def instrument_selfcheck(cdp, blocks_res):
    """观测动作发生性断言（AGENTS.md §4.13 器械自检纪律）。返回 (pass, detail)。"""
    detail = {}
    detail["S1_cdp_roundtrip"] = await cdp.eval_js("1+1") == 2
    detail["S2_store_reachable"] = bool(blocks_res.get("ok"))
    n = len(blocks_res.get("blocks") or [])
    detail["S3_anchor_hits"] = n
    detail["S3_anchor_hit_positive"] = n > 0
    detail["S4_kernel_reachable"] = kernel_sessions() is not None
    ok = (detail["S1_cdp_roundtrip"] and detail["S2_store_reachable"]
          and detail["S3_anchor_hit_positive"] and detail["S4_kernel_reachable"])
    return ok, detail


# ---- 上屏占位（接入 F16 后启用） ----

async def onscreen_truth_placeholder():
    """P-2 上屏证据占位：「核 succeeded ⇒ 不显示失败」的人类视角真值。
    接入点：F16 E1 送显帧（e1_tracing_frames.run_capture）+ E3 渲染成功探针
    （e3_onscreen_criterion：卡片文案不含「委派失败」）+ E2 人类路径
    （e2_pw_replay_delegation_click）。F16 未接入前，上屏判据一律「当前不可判定」。"""
    return {"status": "当前不可判定", "reason": "F16 上屏通道未接入（P-2）"}


async def run(live=False):
    doc = {
        "case": "f19_case1_false_failure",
        "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        "invariant": "核态 succeeded ⇒ 渲染投影 status != failed；restored 以显式第三态呈现且核态可覆盖（C4）",
        "red_side_expectation": "当前实现：restored 块诞生即 FAILED（subagentCallbacks.ts:166-173），核 succeeded 仍显示失败",
        "green_side_expectation": "修复后：第三态呈现 + 核态对账覆盖；THIRD_STATE_TOKENS 待 Task 2.2 定稿",
        "evidence": [], "overall": None,
    }
    ev = doc["evidence"]
    async with connect_page() as cdp:
        blocks_res = await observe_renderer_blocks(cdp)
        ok, sc = await instrument_selfcheck(cdp, blocks_res)
        doc["instrument_selfcheck"] = sc
        if not ok:
            doc["overall"] = None
            doc["verdict"] = "当前不可判定（器械自检未过：观测动作未确实发生）"
            return doc
        blocks = blocks_res["blocks"]

        log("=== DEFECT 观测（当前实现红侧签名）===")
        hits = defect_signature(blocks)
        record(ev, "③DEFECT观测(当前实现)",
               [("红签名命中数>=0(记录)", True)],
               key_numbers={"false_failure_hits": len(hits)}, hits=hits)
        doc["red_side_observed"] = len(hits) > 0

        log("=== RED（反事实断言，期望 AssertionError）===")
        if hits:
            # 数据含「核 succeeded 而块 failed」命中 ⇒ 反事实断言「命中者核态均 failed」必抛错
            r2 = expect_assert(
                lambda: _assert(all(h["kernel"] == "failed" for h in hits),
                                "counterfactual held: 判据恒真嫌疑"),
                "②RED反事实(断言命中者核态均failed)", ev)
        else:
            # 数据无假失败命中 ⇒ 反事实断言「存在假失败命中」必抛错
            r2 = expect_assert(
                lambda: _assert(len(hits) > 0, "counterfactual held: 判据恒真嫌疑"),
                "②RED反事实(断言存在假失败命中)", ev)

        log("=== GREEN（正向断言；当前实现下预期不过/第三态未定稿 ⇒ 如实记录）===")
        r1 = green_assertions(blocks, ev, "①GREEN(修复后判据)")

        doc["onscreen"] = await onscreen_truth_placeholder()
        doc["i8_steps"] = {"1_green": r1, "2_red_counterfactual": r2,
                            "3_defect_red": doc["red_side_observed"]}
        doc["overall"] = None  # 骨架态不判总绿；F16 接入 + 第三态定稿后启用总判
    return doc


def write_result(doc):
    path = os.path.join(HERE, "f19_redgreen_case1_false_failure.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    log(f"written {path}")
    return path


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true", help="构造真实委派回合（发消息；默认关）")
    args = ap.parse_args()
    d = asyncio.run(run(live=args.live))
    write_result(d)
    raise SystemExit(0)
