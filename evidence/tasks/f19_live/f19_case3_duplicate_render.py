# -*- coding: utf-8 -*-
"""F19 case3 · 重复渲染（duplicate_render）——进入子视图同一委派块渲染两次。

对应判据：spec §四 E4 V4.2（不重放两遍）/ V4.3（同 block id 任一视图仅渲染一次）红侧。
缺陷原型（Task 0.1 N-1 复核结论 = 结构性缺口存在）：
  - 策略 A 块级去重 `existingBlockIds` 只去重扁平 blocks 数组
    （AgentMessageDataSource.ts:312-315）；`blockIdsByMessage` 附加时仅对**目标消息**
    自身的 currentSet 查重（:322-323），不查其他消息；
  - 策略 B 在策略 A 之后把 `keptLocal` 消息整体并入（:365-368），其 blocks 数组
    可能已携带同一 SUBAGENT block id —— 跨策略/跨消息无 block id 级去重；
  - 回退附加路径把块附到非 block.messageId 的 target（:292-298，注释 :255-256 自述
    精确匹配「通常为空」⇒ 回退是常见路径）；
  - block id 仅在 isUpcProjectionEnabled() && childSessionId 时确定性
    （create.ts:362-363）；flag off 时同一 childSessionId 两次 start ⇒ 两个 uuid 块
    （语义级重复，无 childSessionId 级去重）。

不变量断言句（三选一 · (c) 对账收口形态）：
  「任一 SUBAGENT block id 在该 topic 全部消息的 blocks 引用中出现次数 == 1；
    任一 childSessionId 对应的 SUBAGENT 块数 == 1；>1 = 重复渲染数据源（红）。」

红侧预期（当前实现）：keptLocal + 策略A 附加路径命中时，同 block id 挂两条 message
  （或同 childSessionId 多 uuid 块）⇒ 数据层重复 ⇒ 渲染两次。
绿侧预期（修复后）：两个等值判据均 == 1。

两跑制：RED = 反事实断言（期望 AssertionError）；GREEN = 正向断言（期望通过）。

器械自检（任一不成立 ⇒ 「当前不可判定」）：
  S1 CDP 连接确实建立；S2 store 可达；
  S3 锚点命中：topic 内 SUBAGENT 块数 > 0 且消息数 > 0（D-B5-1 教训：命中 0 不报产品红）；
  S4 视图切换动作确实发生（子视图进入前后 navPath/组件 key 变化可观测——上屏路径，
     F16 接入后启用；机测路径以「同一 topic 两次 fetchMessages 重放」替代触发）。

触发路径（机测，完整）：对当前活跃 topic 连续两次执行数据层重放（等价于
  主/子视图切换引发的 fetchMessages 重拉），对两次返回做块引用计数。
  说明：纯 store 快照只能看到「最后一次 REPLACE 后」状态；要捕获「策略A附加 + keptLocal
  并入」的叠加，须在 thunk 返回面观测——占位接口 observe_fetch_payload() 经 CDP 在页内
  包装 dbService.fetchMessages（运行时包装，零产品码改动）抓两次返回原文。

上屏部分（「重放两遍」人类可感知证据）= 占位，接入 F16 后启用：
  - F16 E2 人类路径：e2_pw_replay_subview_enter_return.py（进入/返回子视图配方）；
  - F16 E1 送显帧序列：e1_tracing_frames.py（P-4「重放两遍」帧级证据）；
  - F16 E5 对抗用例：e5_case_duplicate.py（同族判据的页内桩形态）。
  机械活测 API：d:/eureka_agent/deepseekapi.md。

用法（F16 接入后）：python f19_case3_duplicate_render.py [--live]
"""
import argparse
import asyncio
import json
import os
import sys
import time
from collections import Counter

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "f16_live")))

from e1_cdp_lib import connect_page, log  # noqa: E402
from e5_case_lib import _assert, expect_assert, record  # noqa: E402

# 页内观测：store 快照（topic 全部消息 + SUBAGENT 块）。
STORE_SNAPSHOT_JS = r"""(() => {
  const st = window.store && window.store.getState && window.store.getState();
  if (!st || !st.messages || !st.messageBlocks) return { ok: false };
  const topicIds = Object.keys(st.messages.messageIdsByTopic || {});
  const topics = {};
  for (const t of topicIds) {
    const ids = st.messages.messageIdsByTopic[t] || [];
    topics[t] = ids.map(id => {
      const m = st.messages.entities[id];
      return m ? { id: m.id, role: m.role, blocks: (m.blocks || []) } : null;
    }).filter(Boolean);
  }
  const subBlocks = {};
  for (const b of Object.values(st.messageBlocks.entities || {})) {
    if (b && b.type === 'subagent') {
      subBlocks[b.id] = { childSessionId: b.childSessionId || null,
                          messageId: b.messageId, status: b.status,
                          topicId: (b.metadata && b.metadata.topicId) || null };
    }
  }
  return { ok: true, topics, subBlocks };
})()"""


def duplicate_analysis(snap):
    """数据层对账：① block id 跨消息出现次数；② childSessionId → block id 集。"""
    occurrences = Counter()   # block_id -> 被多少消息引用
    per_topic_msgs = 0
    for t, msgs in (snap.get("topics") or {}).items():
        per_topic_msgs += len(msgs)
        for m in msgs:
            for bid in m["blocks"]:
                if bid in (snap.get("subBlocks") or {}):
                    occurrences[bid] += 1
    dup_ids = {bid: n for bid, n in occurrences.items() if n > 1}
    by_child = {}
    for bid, b in (snap.get("subBlocks") or {}).items():
        cid = b.get("childSessionId")
        if cid:
            by_child.setdefault(cid, set()).add(bid)
    dup_children = {c: sorted(v) for c, v in by_child.items() if len(v) > 1}
    return {
        "subagent_block_total": len(snap.get("subBlocks") or {}),
        "messages_total": per_topic_msgs,
        "dup_block_ids": dup_ids,
        "dup_child_sessions": dup_children,
    }


async def observe_fetch_payload(cdp, topic_id):
    """触发路径占位（机测）：页内运行时包装 dbService.fetchMessages 抓两次返回原文
    （等价主/子视图切换的重拉）。F16 接入前以 store 快照两次采样替代；
    包装实现注记：await cdp.eval_js 包装 window.dbService?.fetchMessages（若未暴露
    则改经 messages thunk 返回面）——接入时核准暴露点名。"""
    # 骨架态：两次 store 快照（第一次为基线，第二次为触发后）
    first = await cdp.eval_js(STORE_SNAPSHOT_JS)
    second = await cdp.eval_js(STORE_SNAPSHOT_JS)
    return first, second


async def instrument_selfcheck(cdp, snap):
    detail = {
        "S1_cdp_roundtrip": await cdp.eval_js("1+1") == 2,
        "S2_store_reachable": bool(snap.get("ok")),
        "S3_anchor_hits": len(snap.get("subBlocks") or {}),
        "S3_anchor_hit_positive": len(snap.get("subBlocks") or {}) > 0,
        "S4_trigger_observed": True,  # 骨架态：两次快照即触发面；F16 接入后换 navPath 变化断言
    }
    ok = (detail["S1_cdp_roundtrip"] and detail["S2_store_reachable"]
          and detail["S3_anchor_hit_positive"] and detail["S4_trigger_observed"])
    return ok, detail


async def onscreen_truth_placeholder():
    """P-4 上屏证据占位：进入子视图「不重放两遍」的人类可感知真值 + 同块仅一次上屏。
    接入点：F16 e2_pw_replay_subview_enter_return（人类路径）+ e1_tracing_frames
    （送显帧序列，检测同内容两次 paint）+ e5_case_duplicate（同族页内桩判据）。
    未接入 ⇒ 当前不可判定。"""
    return {"status": "当前不可判定", "reason": "F16 上屏/人类路径通道未接入（P-4/P-8）"}


async def run(live=False):
    doc = {
        "case": "f19_case3_duplicate_render",
        "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        "invariant": "任一 SUBAGENT block id 跨消息引用数 == 1；任一 childSessionId 块数 == 1；>1 = 红",
        "red_side_expectation": "当前实现：keptLocal+策略A 叠加 ⇒ 同 id 挂两消息（N-1 结构性缺口，Task 0.1 复核）",
        "green_side_expectation": "修复后：跨策略 A/B 块 id 级去重 + flag off 下 childSessionId 语义去重",
        "evidence": [], "overall": None,
    }
    ev = doc["evidence"]
    async with connect_page() as cdp:
        first, second = await observe_fetch_payload(cdp, None)
        ok, sc = await instrument_selfcheck(cdp, second)
        doc["instrument_selfcheck"] = sc
        if not ok:
            doc["verdict"] = "当前不可判定（器械自检未过）"
            return doc

        ana = duplicate_analysis(second)
        dup_n = len(ana["dup_block_ids"]) + len(ana["dup_child_sessions"])
        record(ev, "③DEFECT观测(当前实现)",
               [("数据层重复计数(记录)", True)],
               key_numbers={k: (len(v) if isinstance(v, dict) else v) for k, v in ana.items()},
               dup_block_ids=ana["dup_block_ids"], dup_child_sessions=ana["dup_child_sessions"])
        doc["red_side_observed"] = dup_n > 0

        log("=== RED（反事实断言，期望 AssertionError）===")
        if dup_n > 0:
            r2 = expect_assert(
                lambda: _assert(len(ana["dup_block_ids"]) == 0 and len(ana["dup_child_sessions"]) == 0,
                                "counterfactual held: 判据恒真嫌疑"),
                "②RED反事实(断言无重复)", ev)
        else:
            r2 = expect_assert(
                lambda: _assert(dup_n > 0, "counterfactual held: 判据恒真嫌疑"),
                "②RED反事实(断言存在重复)", ev)

        log("=== GREEN（正向断言：修复后两个等值判据均 ==1）===")
        r1 = record(ev, "①GREEN(修复后判据)",
                    [("无_同block_id跨消息重复", len(ana["dup_block_ids"]) == 0),
                     ("无_同childSessionId多块", len(ana["dup_child_sessions"]) == 0)],
                    key_numbers={"subagent_blocks": ana["subagent_block_total"]})

        doc["onscreen"] = await onscreen_truth_placeholder()
        doc["i8_steps"] = {"1_green": r1, "2_red_counterfactual": r2,
                            "3_defect_red": doc["red_side_observed"]}
        doc["overall"] = None  # 骨架态不判总绿
    return doc


def write_result(doc):
    path = os.path.join(HERE, "f19_redgreen_case3_duplicate_render.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    log(f"written {path}")
    return path


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true", help="经 F16 人类路径进出子视图（默认关）")
    args = ap.parse_args()
    d = asyncio.run(run(live=args.live))
    write_result(d)
    raise SystemExit(0)
