# -*- coding: utf-8 -*-
"""F19 Task6 E6 · case3 duplicate_render —— live 真值采集（playwright 主轨 · E4 V4.2/V4.3）。

判据（spec §四 E4）：
  V4.3 同块仅一次：同一 childSessionId 在 store 投影中 SUBAGENT 块数 == 1（跨策略 A/B 去重）；
                  DOM 上屏该身份锚点计数 == 1。
  V4.2 数据面基线：store 消息集稳定（子视图进出部分归 e6_subview_tracing.py）。

本案独特优势（P-8 复用）：TARGET_SESSION 的 Dexie 存有**修前持久化双块残留**
（uuid 块 + blk_subagent_session_* 确定性块，同 childSessionId 两块，2026-10-04 落盘）——
E4 修正在投影面生效 ⇒ Dexie 原始层 dup>0 ∧ store 投影层 dup==0（去重实承重的活体对照）。

输入轨 = playwright 真实滚轮（陷阱㉑）+ 真实点击展开；读数 = page.evaluate。
七要素齐备；证据 = e6_case3_duplicate_live.json。
"""
import asyncio
import json
import os
import sys
import time
from collections import Counter

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
F16 = os.path.abspath(os.path.join(HERE, "..", "f16_live"))
sys.path.insert(0, F16)
sys.path.insert(0, os.path.join(F16, "pw_probe"))

from e5_case_lib import _assert, expect_assert, record, ensure_dev_window_visible  # noqa: E402
from pw_lib import pw_connect, ev, log  # noqa: E402
from pw_e2lib import prepare, scroll_search_gov_group, GET_ACTIVE_JS  # noqa: E402
from e2_human_input import cdp_lock  # noqa: E402

TARGET_SESSION = "session_1791118518465_sdseqj234"  # 默认（核侧 404，历史不可载——环境边界已登记）
LIVE_SESSION = "session_1790511177578_y9ic1nt3d"    # 核侧在册备选（有 3 块史）


def build_js(session_id):
    global TARGET_SESSION
    TARGET_SESSION = session_id

STORE_SNAPSHOT_JS = r"""(() => {
  const st = window.store.getState();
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
      subBlocks[b.id] = { childSessionId: b.childSessionId || null, messageId: b.messageId,
                          status: b.status, topicId: (b.metadata && b.metadata.topicId) || null };
    }
  }
  return { ok: true, topics, subBlocks };
})()"""

DEXIE_RAW_JS_HEAD = r"""(async () => {
  const open = (name) => new Promise((res, rej) => {
    const rq = indexedDB.open(name);
    rq.onsuccess = () => res(rq.result); rq.onerror = () => rej(rq.error);
  });
  let dbx;
  try { dbx = await open('CherryStudio'); } catch (e) { return { ok: false, reason: 'open:' + e }; }
  try {
    const tx = dbx.transaction('message_blocks', 'readonly');
    const all = await new Promise((res, rej) => {
      const rq = tx.objectStore('message_blocks').getAll();
      rq.onsuccess = () => res(rq.result); rq.onerror = () => rej(rq.error);
    });
    const subs = (all || []).filter(b => b && b.type === 'subagent');
    const topicFilter = """ + '__TOPIC__' + r""";
    const tgt = subs.filter(b => (b.metadata && b.metadata.topicId) === topicFilter);
    return { ok: true, targetTopic: tgt.map(b => ({ id: b.id, child: b.childSessionId || null, status: b.status })),
             allSubagent: subs.length };
  } catch (e) { return { ok: false, reason: 'scan:' + e }; }
})()"""


def dexie_raw_js(topic):
    return DEXIE_RAW_JS_HEAD.replace("__TOPIC__", json.dumps(topic))

EXPAND_JS = r"""(() => {
  const group = document.querySelector('[data-gov-block="delegation-group"]');
  if (!group) return { ok: false, reason: 'no delegation group' };
  const headers = group.querySelectorAll('.ant-collapse-header');
  headers.forEach(h => { if (h.parentElement && !h.parentElement.classList.contains('ant-collapse-item-active')) h.click(); });
  return { ok: true, headers: headers.length };
})()"""

COUNT_JS_HEAD = r"""(() => {
  const childIds = __IDS__;
  const blocks = Array.from(document.querySelectorAll('[data-gov-block="delegated-block"]'));
  const out = {};
  for (const cid of childIds) out[cid] = blocks.filter(b => (b.textContent || '').includes(cid)).length;
  return { ok: true, delegated_blocks: blocks.length,
           third_state: document.querySelectorAll('[data-delegation-third-state="restored-unknown"]').length,
           counts: out };
})()"""


def count_js(ids):
    return COUNT_JS_HEAD.replace("__IDS__", json.dumps(ids))


def dup_analysis(snap, topic_key):
    msgs = (snap.get("topics") or {}).get(topic_key) or []
    sub = snap.get("subBlocks") or {}
    occurrences = Counter()
    for m in msgs:
        for bid in m.get("blocks") or []:
            if bid in sub:
                occurrences[bid] += 1
    by_child = {}
    for bid, b in sub.items():
        cid = b.get("childSessionId")
        if cid:
            by_child.setdefault(cid, []).append(bid)
    return {
        "messages_in_topic": len(msgs),
        "subagent_blocks_in_store": sum(1 for b in sub.values() if b.get("topicId") == topic_key),
        "dup_block_ids_cross_message": {k: v for k, v in occurrences.items() if v > 1},
        "dup_child_sessions": {c: v for c, v in by_child.items() if len(v) > 1},
        "child_sessions": {c: len(v) for c, v in by_child.items()},
    }


async def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--session", default=TARGET_SESSION)
    ap.add_argument("--tag", default="a")
    args = ap.parse_args()
    build_js(args.session)
    doc = {"case": f"f19_task6_e6_case3_duplicate_live_{args.tag}",
           "ts": time.strftime("%Y-%m-%d %H:%M:%S"), "rail": "playwright",
           "target": TARGET_SESSION, "evidence": [], "overall": None}
    doc["env_window"] = ensure_dev_window_visible()
    async with cdp_lock("f19-task6-e6-case3", expected_seconds=300):
        async with pw_connect() as w:
            page = w.page
            doc["prewarm"] = w.prewarm_result
            st = await prepare(page, require_target_session=False)
            if st.get("ok"):
                from pw_e2lib import ensure_active_session
                sw = await ensure_active_session(page, sid=TARGET_SESSION)
                st["switch"] = {"found": sw.get("found") or sw.get("already") or sw.get("clicked")}
            doc["prepare"] = {"ok": st.get("ok"), "reason": st.get("reason")}
            sc = {"S0_prepare_ok": bool(st.get("ok"))}
            if not st.get("ok"):
                doc["instrument_selfcheck"] = sc
                doc["verdict"] = f"当前不可判定（前置失败：{st.get('reason')}）"
                return doc
            active = await ev(page, GET_ACTIVE_JS)
            sc["S5_session_active"] = active.get("sessionId") == TARGET_SESSION

            # ㉑ 真实滚轮搜索委派组（历史加载）
            scroll = await scroll_search_gov_group(page, max_wheels=30)
            doc["scroll_search"] = {"found": scroll.get("found"), "wheels": scroll.get("wheels"),
                                    "trail_tail": (scroll.get("trail") or [])[-4:]}
            sc["S4_gov_group_loaded"] = bool(scroll.get("found"))

            snap = await ev(page, STORE_SNAPSHOT_JS)
            dex = await ev(page, dexie_raw_js(f"agent-session:{TARGET_SESSION}"))
            topic_key = f"agent-session:{TARGET_SESSION}"
            sc["S2_store_reachable"] = bool(snap and snap.get("ok"))
            sc["S4b_dexie_scannable"] = bool(dex and dex.get("ok"))
            ana = dup_analysis(snap, topic_key) if snap.get("ok") else {}

            exp = await ev(page, EXPAND_JS)
            await asyncio.sleep(1.2)
            child_ids = sorted((ana.get("child_sessions") or {}).keys())
            dom = (await ev(page, count_js(child_ids))
                   if child_ids else {"ok": False, "reason": "no child ids in store"})
            sc["S3_store_blocks_positive"] = ana.get("subagent_blocks_in_store", 0) > 0
            sc["S3b_dom_anchor_positive"] = bool(dom.get("ok")) and dom.get("delegated_blocks", 0) > 0
            sc["S1_pw_eval_roundtrip"] = True  # 上述 evaluate 全部真实返回
            doc["instrument_selfcheck"] = sc
            doc["instrument_selfcheck_ok"] = all(sc.values())

            dex_target = dex.get("targetTopic") or []
            dex_by_child = {}
            for b in dex_target:
                if b.get("child"):
                    dex_by_child.setdefault(b["child"], []).append(b["id"])
            doc["evidence_data"] = {
                "store_analysis": ana,
                "dexie_raw_by_child": {c: len(v) for c, v in dex_by_child.items()},
                "dom": dom, "expand": exp, "dexie_all_subagent": dex.get("allSubagent"),
            }
            if not doc["instrument_selfcheck_ok"]:
                doc["verdict"] = "当前不可判定（器械自检未过）"
                doc["overall"] = None
                return doc

            evd = doc["evidence"]
            store_dup = len(ana["dup_child_sessions"]) + len(ana["dup_block_ids_cross_message"])
            dex_dup = sum(1 for c, v in dex_by_child.items() if len(v) > 1)
            dom_dup = {c: n for c, n in (dom.get("counts") or {}).items() if n > 1}
            log(f"store dup={store_dup} dexie raw dup={dex_dup} dom dup={dom_dup}")

            record(evd, "③DEFECT观测(当前实现·投影面)", [("重复计数(记录)", True)],
                   key_numbers={"store_dup": store_dup, "dexie_raw_dup": dex_dup, "dom_dup": len(dom_dup)})
            doc["red_side_observed"] = store_dup > 0

            log("=== RED（反事实断言，期望 AssertionError）===")
            r2 = expect_assert(
                lambda: _assert(store_dup > 0, "counterfactual held: 投影层判据恒真嫌疑"),
                "②RED反事实(断言投影层存在重复)", evd)

            log("=== GREEN（V4.3 正向断言）===")
            checks = [
                ("store_同childSessionId仅1块", len(ana["dup_child_sessions"]) == 0),
                ("store_同block_id跨消息仅1次", len(ana["dup_block_ids_cross_message"]) == 0),
                ("DOM_身份锚点计数均==1", all(n == 1 for n in (dom.get("counts") or {}).values())),
                ("去重承重对照_Dexie原始层确有残留双块", dex_dup > 0),
            ]
            r1 = record(evd, "①GREEN(V4.3 投影去重+DOM唯一)", checks,
                        key_numbers={"dexie_raw_dup": dex_dup})
            doc["i8_steps"] = {"1_green": r1, "2_red_counterfactual": r2,
                               "3_defect_red": doc["red_side_observed"]}
            doc["overall"] = bool(r1 and r2) and not doc["red_side_observed"]
            doc["verdict"] = ("GREEN：投影层去重实承重（Dexie 残留双块 → 投影 1 块 → DOM 锚点 1）"
                              if doc["overall"] else "未达绿（见 evidence）")
    return doc


if __name__ == "__main__":
    d = asyncio.run(main())
    import sys as _sys
    tag = "a"
    for a in _sys.argv[1:]:
        if a.startswith("--tag="):
            tag = a.split("=", 1)[1]
    out = os.path.join(HERE, f"e6_case3_duplicate_live_{tag}.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1, default=str)
    log(f"written {out}")
    print(json.dumps({k: d.get(k) for k in ("overall", "verdict", "instrument_selfcheck",
                                            "evidence_data", "i8_steps", "scroll_search")},
                     ensure_ascii=False, indent=1)[:3000])
