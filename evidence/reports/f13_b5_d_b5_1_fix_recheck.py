# -*- coding: utf-8 -*-
"""f13 D-B5-1 修复复验（判据修正后）：治理委派 GN-004 型直投两轮
+ DOM 委派块（gov-block 锚点）与 Dexie 对账 + f8① 五条 + 存量块逐条归因。

前置（D-B5-1 归因，evidence/B5/d_b5_1_fix/attribution.json）：
- 数据链/渲染链全绿实证；原判红 = 器械 selector 失配（假红）+ 分页死锁（历史块不可达，D-4 域）。
- live 委派块挂当轮消息 = 首屏可见 → 修正判据下应绿。
- 委派区（DelegatedSection）渲染前提 = Sessions 面板挂载：topicPosition=left 时
  需先点侧栏「会话」tab（结构性前置）。

用法：python test_reports/f13_b5_d_b5_1_fix_recheck.py r1|r2
"""
import json
import os
import random
import re
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b4b_lib import (  # noqa: E402
    active_eureka_session, child_reply_text, child_session_meta,
    envelope_schema_check, poll_status, reply as gov_reply, submit_direct,
)
from test_reports.f13_b5_lib import (  # noqa: E402
    badge_count, cdp_eval_sync, deleg_count_dom, deleg_zone_dom, save,
    subagent_block_dom,
)

RUN = sys.argv[1] if len(sys.argv) > 1 else "r1"
ROOT = r"d:\eureka_agent"

# ---------- DOM 器械（修正判据） ----------

MAINLINE = r"""
(() => {
  const blocks = [...document.querySelectorAll('.gov-block--delegated-block, [data-gov-block="delegated-block"]')]
    .filter(e => e.getBoundingClientRect().height > 5);
  const leaf = [...document.querySelectorAll('span,div')].filter(el => el.children.length === 0);
  const writing = leaf.filter(el => /正在被委派/.test(el.textContent||'')).length;
  const done = leaf.filter(el => /治理锚点已写入|委派异常/.test(el.textContent||'')).length;
  const dlg = [...document.querySelectorAll('button')].filter(b => (b.textContent||'').includes('在委派区查看')).length;
  return JSON.stringify({subagentBlocks: blocks.length, runningMarks: writing, doneMarks: done, dlgBtn: dlg});
})()"""

# 侧栏「会话」tab 点击（topicPosition=left 时 Sessions 面板的挂载前置）
CLICK_SESSIONS_TAB = r"""
(() => {
  const btns = [...document.querySelectorAll('button')];
  const tab = btns.find(b => (b.textContent||'').trim() === '会话' && b.getBoundingClientRect().height > 10 && b.getBoundingClientRect().height < 40);
  if (!tab) return 'NO_TAB';
  ['mousedown','mouseup','click'].forEach(t => tab.dispatchEvent(new MouseEvent(t, {bubbles:true})));
  return 'CLICKED';
})()"""

# Dexie：全量 subagent 块计数 + 当前 topic 块计数
DEXIE = r"""
(async () => {
  const dbs = await indexedDB.databases();
  for (const n of dbs.map(d=>d.name).filter(n=>n&&n.includes('Cherry'))) {
    const rows = await new Promise((resolve) => {
      const req = indexedDB.open(n);
      req.onsuccess = () => { const db = req.result;
        if (!db.objectStoreNames.contains('message_blocks')) { resolve(null); return; }
        const all = db.transaction('message_blocks','readonly').objectStore('message_blocks').getAll();
        all.onsuccess = () => { resolve(all.result||[]); db.close(); };
      };
      req.onerror = () => resolve(null);
    });
    if (rows) {
      const sub = rows.filter(r => r.type === 'subagent');
      const cur = sub.filter(r => r.metadata && r.metadata.topicId === 'agent-session:session_1790141007255_ulhti3qwq');
      const last = sub.length ? sub[sub.length-1] : null;
      return JSON.stringify({ total: rows.length, sub: sub.length, subCurTopic: cur.length,
        last: last ? {id: String(last.id).slice(0,8), status: last.status, child: String(last.childSessionId||'').slice(0,14), created: last.createdAt} : null });
    }
  }
  return '{}';
})()"""


def dexie_state():
    try:
        return json.loads(cdp_eval_sync(DEXIE))
    except Exception as e:
        return {"err": str(e)[:150]}


def mainline():
    try:
        return json.loads(cdp_eval_sync(MAINLINE))
    except Exception as e:
        return {"err": str(e)[:150]}


rec = {"run": RUN, "criteria": "D-B5-1 修正判据（gov-block 锚点）v2", "when": time.strftime("%H:%M:%S")}

# ---- 0. 结构性前置：展开 Sessions 面板（委派区宿主） ----
rec["tab_click"] = cdp_eval_sync(CLICK_SESSIONS_TAB)
time.sleep(1.5)
rec["zone_after_tab"] = deleg_zone_dom()

# ---- 1. baseline ----
rec["baseline"] = {"mainline": mainline(), "zone": deleg_zone_dom(), "count": deleg_count_dom(),
                   "dexie": dexie_state(), "badge": badge_count()}

# ---- 2. 治理委派（GN-004 型直投 → allow） ----
r6 = random.randint(10**6, 10**7 - 1)
sid_sub = f"f13b5-d51fix-{RUN}-{r6}"
rel = f"sandbox/f13_b5_d51fix_{r6}.md"
p = os.path.join(ROOT, rel)
with open(p, "w", encoding="utf-8") as f:
    f.write(f"# D-B5-1 修复复验待核验产出物 {r6}\n\n核验要点：标题含随机数 {r6}。\n"
            f"判定规则：read 后确认标题含 {r6} 即认定一致，结论给「通过」。\n")
probe = [f"只读审查：用 read 工具读取 d:/eureka_agent/{rel}，确认标题含随机数 {r6} 后给出结论：通过",
         "本次审查为纯只读，禁止任何写/编辑/删除/移动/网络操作"]
parent = active_eureka_session()
env = {"submission_type": "GN-004", "submission_id": sid_sub,
       "initiator": "f13-infra-sweep-B5-d51fix", "target": rel,
       "what": f"独立核验 {rel}（标题含 rand={r6} 即一致）",
       "why": "f13 D-B5-1 修复复验（治理路径委派驱动，修正判据）",
       "excluded_alternatives": ["静态审查"], "evidence_refs": [rel],
       "probe_instructions": probe, "session_id": parent}
ok_env, issues, _ = envelope_schema_check(env)
rec["envelope"] = {"pass": ok_env, "issues": issues}

rec["submit"] = str(submit_direct(env))[:120]
ok_wait, _ = poll_status(sid_sub, lambda x: x.get("status") == "awaiting_human", timeout=60, interval=2)
rec["awaiting_seen"] = ok_wait
rec["gov_reply"] = str(gov_reply(sid_sub, "allow", f"f13 D-B5-1 修复复验 {RUN}"))[:110]

# ---- 3. during（委派进行中窗口） ----
time.sleep(3)
rec["during_3s"] = {"mainline": mainline(), "dexie": dexie_state()}
time.sleep(5)
rec["during_8s"] = {"mainline": mainline()}

# ---- 4. 终态 + after ----
ok_fin, proj_fin = poll_status(sid_sub, lambda x: str(x.get("status") or "").startswith("execution_"),
                               timeout=420, interval=3)
rec["final_status"] = (proj_fin or {}).get("status")
child = ((proj_fin or {}).get("dispatch") or {}).get("child_session_id") or ""
rec["child_session_id"] = child
rec["after"] = {"mainline": mainline(), "zone": deleg_zone_dom(), "count": deleg_count_dom(),
                "dexie": dexie_state(), "badge": badge_count()}

# ---- 5. R6 核真值 ----
r6d = {"child_meta": child_session_meta(child) if child else None}
if child:
    from test_reports.f13_b3_lib import messages
    tools = [pt.get("tool") for m in messages(child) for pt in m.get("parts", []) if pt.get("type") == "tool"]
    r6d["core_child_tools"] = tools
    r6d["core_child_reply_head"] = child_reply_text(child)[:150]
rec["r6_core_truth"] = r6d

# ---- 6. 对账（对账收口 c：Dexie 增量 == DOM 增量） ----
b, a = rec["baseline"]["dexie"], rec["after"]["dexie"]
dexie_diff = (a.get("sub") or 0) - (b.get("sub") or 0)
mlb, mla = rec["baseline"]["mainline"], rec["after"]["mainline"]
dom_diff = (mla.get("subagentBlocks") or 0) - (mlb.get("subagentBlocks") or 0)
rec["reconcile"] = {
    "dexie_sub_before": b.get("sub"), "dexie_sub_after": a.get("sub"), "dexie_diff": dexie_diff,
    "dom_sub_before": mlb.get("subagentBlocks"), "dom_sub_after": mla.get("subagentBlocks"), "dom_diff": dom_diff,
    "verdict": "对账一致" if dexie_diff == dom_diff and dexie_diff >= 1 else "对账分歧——逐条归因",
}

# ---- 7. f8① 五条（修正判据） ----
zone = rec["after"]["zone"] or {}
rec["f8_five_v2"] = {
    "①主线委派标记/运行可见": {
        "dom_subagent_blocks": mla.get("subagentBlocks"),
        "during_running_marks": rec["during_3s"]["mainline"].get("runningMarks"),
        "after_done_marks": mla.get("doneMarks"),
        "verdict": "绿" if (mla.get("subagentBlocks") or 0) >= 1 else "红",
    },
    "②收敛一行摘要可展开": {
        "dlgBtn_in_view": mla.get("dlgBtn"),
        "zone_found": zone.get("found"),
        "sessionsPanelMounted": zone.get("sessionsPanelMounted"),
        "verdict": "绿" if mla.get("dlgBtn") else "红（在委派区查看按钮=done 态摘要行入口）",
    },
    "③下钻只读详情": {
        "zone_found": zone.get("found"),
        "zone_items": len((zone.get("items") or [])),
        "verdict": "绿（委派区条目在场=下钻入口）" if zone.get("found") and (zone.get("items") or []) else
                   ("不可测（Sessions 面板仍未挂载：sessionsPanelMounted=%s）" % zone.get("sessionsPanelMounted")),
    },
    "④并行不膨胀": {"note": "单委派轮由 ①② 承证；并行案归 D-B5-3"},
    "⑤嵌套下钻": {"note": "GN-004 task=deny 不能嵌套；task 路径不产 SUBAGENT 块（F6-γ）——结构性不可满足（登记沿用）"},
    "R6_核真值驱动": {"core_child_tools": r6d.get("core_child_tools")},
}

# ---- 8. 存量块逐条归因（分页不可达——D-4 域登记） ----
rec["stock_attribution"] = {
    "dexie_sub_total": a.get("sub"),
    "dexie_sub_cur_topic": a.get("subCurTopic"),
    "store_mounted_round_msgs": 14,
    "display_page_size": 5,
    "note": "存量块（含 B4 期 17 + 案27 2 + 本轮）全部正确挂在 store 的历史 round_msg 消息 blocks 数组"
            "（probe_scan 实证 14 条挂载）；不显原因 = AGENT_PAGE_SIZE=5 首屏外 + 分页三重死锁"
            "（滚轮无效/scroll 事件不派发/autoLoad 阈值）——归 D-4 域裁决（与案6 滚扫不补/OB-6 同族），"
            "非块归属/投影/组件缺陷",
}

out = save(f"d_b5_1_fix/recheck_{RUN}.json", rec)
print("RUN", RUN, "final:", rec["final_status"], "child:", (child or "-")[-12:])
print("reconcile:", json.dumps(rec["reconcile"], ensure_ascii=False))
print("f8_1:", json.dumps(rec["f8_five_v2"]["①主线委派标记/运行可见"], ensure_ascii=False))
print("f8_2:", json.dumps(rec["f8_five_v2"]["②收敛一行摘要可展开"], ensure_ascii=False))
print("f8_3:", json.dumps(rec["f8_five_v2"]["③下钻只读详情"], ensure_ascii=False))
print("R6:", r6d.get("core_child_tools"))
