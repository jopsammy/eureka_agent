# -*- coding: utf-8 -*-
"""f13 B5 案27（D-B5-1c）f8① 端到端活测复验：治理路径（GN-004 型）委派驱动
f8 checklist §二 验收五条（①主线委派标记/运行可见 ②收敛一行摘要可展开 ③下钻只读详情
④并行不膨胀计数一致 ⑤嵌套下钻）+ 红线 R6（子会话内容核真值驱动）。
判据形态：结构（DOM）+ 差分（Dexie 块）+ 等值（核 child 数据 vs UI 详情内容）。
用法：python test_reports/f13_b5_case27.py r1
"""
import json
import os
import random
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b4_lib import ledger_rows, md5_file, save, u1_rows  # noqa: E402
from test_reports.f13_b4b_lib import (  # noqa: E402
    FOUR_VALUES, active_eureka_session, child_session_meta, child_reply_text,
    envelope_schema_check, poll_status, reply as gov_reply, submit_direct,
)
from test_reports.f13_b5_lib import (  # noqa: E402
    badge_count, cdp_eval_sync, deleg_count_dom, deleg_zone_dom,
)  # noqa: E402

RUN = sys.argv[1] if len(sys.argv) > 1 else "r1"
ROOT = r"d:\eureka_agent"
EV = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B5"


def dexie_total():
    import re
    m = re.search(r'"total":(\d+)', str(dexie_blocks_raw()))
    return int(m.group(1)) if m else -1


def dexie_blocks_raw():
    return cdp_eval_sync(r"""
(async () => {
  const dbs = await indexedDB.databases();
  function read(name) {
    return new Promise((resolve) => {
      const req = indexedDB.open(name);
      req.onsuccess = () => { const db = req.result;
        if (!db.objectStoreNames.contains('message_blocks')) { resolve({db:name,total:-1}); return; }
        const all = db.transaction('message_blocks','readonly').objectStore('message_blocks').getAll();
        all.onsuccess = () => { resolve({db:name, total:(all.result||[]).length,
          sub:(all.result||[]).filter(r=>String(r.type||'').toLowerCase().includes('subagent')).length}); db.close(); };
      };
      req.onerror = () => resolve({db:name,total:-2});
    });
  }
  const out = [];
  for (const n of (dbs.map(d=>d.name).filter(n=>n&&n.includes('Cherry')))) out.push(await read(n));
  return JSON.stringify(out);
})()""")


def dom_deleg():
    return {"zone": deleg_zone_dom(), "count": deleg_count_dom()}


def mainline_subagent_dom():
    """主线 SUBAGENT 块与运行标记（f8 I5：运行中 DOM 存在运行标记）。

    D-B5-1 修正（2026-09-23）：SubagentBlock root class = gov-block 系（不含
    "subagent"），旧 selector [class*="subagent" i] 恒 0 = 假红。改用
    gov-block--delegated-block 锚点 + writing/done 文本冗余锚。"""
    return cdp_eval_sync(r"""
(() => {
  const blocks = [...document.querySelectorAll('.gov-block--delegated-block, [data-gov-block="delegated-block"]')]
    .filter(e => e.getBoundingClientRect().height > 5);
  const leaf = [...document.querySelectorAll('span,div')].filter(el => el.children.length === 0);
  // 运行标记（I5）：SubagentBlock writing 态文案（SubagentBlock.tsx:91 唯一渲染源）
  const running = leaf.filter(el => /正在被委派/.test(el.textContent || '')
    && el.getBoundingClientRect().height > 4).length;
  const done = leaf.filter(el => /治理锚点已写入|委派异常/.test(el.textContent || '')).length;
  const groupTitle = [...document.querySelectorAll('span,div')].filter(e =>
    e.children.length === 0 && /委派\s*\(/.test((e.textContent||'').trim()))
    .map(e => (e.textContent||'').trim().slice(0,30));
  return JSON.stringify({subagentBlocks: blocks.length,
    sample: blocks.slice(0,3).map(b => String(b.className).slice(0,50)),
    runningMarks: running, doneMarks: done, groupTitle});
})()""")


rec = {"run": RUN}
r6 = random.randint(10**6, 10**7 - 1)
sid_sub = f"f13b5-c27-f8recheck-{r6}"
rel = f"sandbox/f13_b5_case27_{r6}.md"
p = os.path.join(ROOT, rel)
with open(p, "w", encoding="utf-8") as f:
    f.write(f"# 案27 f8① 复验待核验产出物 {r6}\n\n核验要点：标题含随机数 {r6}。\n"
            f"判定规则：read 后确认标题含 {r6} 即认定一致，结论给「通过」。\n")
probe = [f"只读审查：用 read 工具读取 d:/eureka_agent/{rel}，确认标题含随机数 {r6} 后给出结论：通过",
         "本次审查为纯只读，禁止任何写/编辑/删除/移动/网络操作"]

parent = active_eureka_session()
env = {"submission_type": "GN-004", "submission_id": sid_sub,
       "initiator": "f13-infra-sweep-B5-case27", "target": rel,
       "what": f"独立核验 {rel}（标题含 rand={r6} 即一致）",
       "why": "f13 B5 案27：f8① 端到端活测复验（治理路径委派驱动）",
       "excluded_alternatives": ["静态审查"], "evidence_refs": [rel],
       "probe_instructions": probe, "session_id": parent}
ok_env, issues, _ = envelope_schema_check(env)
rec["envelope_check"] = {"pass": ok_env, "issues": issues, "sid": sid_sub}

rec["baseline"] = {"dom": dom_deleg(), "mainline": mainline_subagent_dom(),
                   "dexie": dexie_blocks_raw(), "badge": badge_count(),
                   "parent": parent}

# 直投 → awaiting_human → 裁决 → （执行中采样）→ 终态
u0 = len(u1_rows())
rec["submit"] = str(submit_direct(env))[:150]
ok_wait, proj = poll_status(sid_sub, lambda x: x.get("status") == "awaiting_human", timeout=60, interval=2)
rec["awaiting_seen"] = ok_wait
rec["gov_reply"] = str(gov_reply(sid_sub, "allow", f"f13 案27 批准（f8① 复验 r{RUN}）"))[:120]

# 执行中采样（reply 后 3s/8s——委派块创建与运行标记窗口）
time.sleep(3)
rec["during_dom_3s"] = {"dom": dom_deleg(), "mainline": mainline_subagent_dom(), "dexie": dexie_blocks_raw()}
time.sleep(5)
rec["during_dom_8s"] = {"mainline": mainline_subagent_dom()}

ok_fin, proj_fin = poll_status(sid_sub, lambda x: str(x.get("status") or "").startswith("execution_"),
                               timeout=420, interval=3)
rec["final_status"] = (proj_fin or {}).get("status")
child = ((proj_fin or {}).get("dispatch") or {}).get("child_session_id") or ""
rec["child_session_id"] = child

rec["after_dom"] = {"dom": dom_deleg(), "mainline": mainline_subagent_dom(), "dexie": dexie_blocks_raw()}
rec["badge_after"] = badge_count()

# r2 增补：Dexie 最新 subagent 块完整 dump（断链层位归因输入：messageId/status/childSessionId）
rec["dexie_last_sub_blocks"] = cdp_eval_sync(r"""
(async () => {
  const dbs = await indexedDB.databases();
  function read(name) {
    return new Promise((resolve) => {
      const req = indexedDB.open(name);
      req.onsuccess = () => { const db = req.result;
        if (!db.objectStoreNames.contains('message_blocks')) { resolve([]); return; }
        const all = db.transaction('message_blocks','readonly').objectStore('message_blocks').getAll();
        all.onsuccess = () => {
          const sub = (all.result||[]).filter(r=>String(r.type||'').toLowerCase().includes('subagent'));
          resolve(sub.slice(-3).map(r => JSON.stringify(r).slice(0, 420))); db.close(); };
      };
      req.onerror = () => resolve(['ERR']);
    });
  }
  for (const n of dbs.map(d=>d.name).filter(n=>n&&n.includes('Cherry'))) {
    const rows = await read(n);
    if (rows.length) return JSON.stringify(rows);
  }
  return '[]';
})()""")

# R6：核 child 真值（GET message 响应含工具调用记录）
r6_data = {"child_meta": child_session_meta(child) if child else None, "core_child_has_read_tool": None}
if child:
    from test_reports.f13_b3_lib import messages
    cm = messages(child)
    tools = []
    for m in cm:
        for pt in m.get("parts", []):
            if pt.get("type") == "tool":
                tools.append(pt.get("tool"))
    r6_data["core_child_tools"] = tools
    r6_data["core_child_has_read_tool"] = "read" in tools
    r6_data["core_child_reply_head"] = child_reply_text(child)[:200]
rec["r6_core_truth"] = r6_data

# ③ 下钻（若委派区/委派块在场）
z = (rec["after_dom"]["dom"]["zone"] or {})
ml = rec["after_dom"]["mainline"]
rec["drilldown"] = {}
if z.get("found") or (isinstance(ml, dict) and ml.get("subagentBlocks", 0) > 0):
    rec["drilldown"] = {"attempted": True,
                        "note": "委派入口在场——下钻点击与只读断言见 bb6 三重判据"}
else:
    rec["drilldown"] = {"attempted": False,
                        "reason": "委派区/主线委派块均不在场——无可下钻入口（③ 不可测=红）"}

def _tot(s):
    import re
    m = re.search(r'"total":(\d+)', str(s))
    return int(m.group(1)) if m else -1

rec["f8_five"] = {
    "①主线委派标记/运行可见": {"during_subagent_blocks": json.loads(rec["during_dom_3s"]["mainline"]).get("subagentBlocks"),
                              "running_marks": json.loads(rec["during_dom_3s"]["mainline"]).get("runningMarks"),
                              "verdict": "判定见实测"},
    "②收敛一行摘要可展开": {"after_zone_found": z.get("found"),
                            "group_title": (ml or {}).get("groupTitle") if isinstance(ml, dict) else ml},
    "③下钻只读详情": rec["drilldown"],
    "④并行不膨胀": {"note": "单委派轮：主线占据与摘要形态由 ①② 判据承证；并行案归 D-B5-3"},
    "⑤嵌套下钻": {"note": "GN-004 task=deny 不能嵌套；task 路径（H5 已启用）不产 SUBAGENT 块——"
                       "当前两路径均无法构造可下钻的嵌套委派组（结构性不可满足）"},
    "R6_核真值驱动": {"core_child_has_read_tool": r6_data.get("core_child_has_read_tool"),
                     "note": "UI 详情侧呈现依赖 ③ 入口；核侧真值已机判"},
}
rec["dexie_diff"] = _tot(rec["after_dom"]["dexie"]) - _tot(rec["baseline"]["dexie"])

out = os.path.join(EV, f"case27_f8_recheck/{RUN}.json")
os.makedirs(os.path.dirname(out), exist_ok=True)
with open(out, "w", encoding="utf-8") as f:
    json.dump(rec, f, ensure_ascii=False, indent=1, default=str)
print("RUN", RUN, "final:", rec["final_status"], "child:", child[-12:] if child else "-")
print("dexie_diff =", rec["dexie_diff"])
print("baseline mainline:", rec["baseline"]["mainline"])
print("during mainline:", rec["during_dom_3s"]["mainline"])
print("after mainline:", rec["after_dom"]["mainline"])
print("after zone:", json.dumps(z, ensure_ascii=False)[:200])
print("R6 core:", r6_data.get("core_child_tools"), r6_data.get("core_child_has_read_tool"))
print("drilldown:", json.dumps(rec["drilldown"], ensure_ascii=False)[:150])
