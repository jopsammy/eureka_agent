# -*- coding: utf-8 -*-
"""f13 B6 案42 · ③-1 工作台 EC-7 相关性（D-B6-3，CS-18/T13）。
链路：工作台上下文（树在位/diff 区现状/终端现状）→ 触发一次 ask 请示（task 委派）
→ 采样三区域同屏 + 请示卡 ↔ 工作台内容 join → reply 闭合。
判据：①diff/文件树/终端三区域同屏非空（结构）②内容与本请示 join 命中（账实一致：
请示卡内容 ↔ 工作台上下文可机械关联部分）。「是否确实相关」人类保留项只登记。
证据 → evidence/B6/case42_ec7_workbench/
"""
import json
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b4_lib import log_size  # noqa: E402
from test_reports.f13_b5_lib import cdp_eval_sync, core_permission_reply, log_asks, wait_ask  # noqa: E402
from test_reports.f13_b5c_lib import fire_prompt_async  # noqa: E402
from test_reports.f13_b4b_lib import active_eureka_session  # noqa: E402
from test_reports.f13_b6_lib import panel_snap, save  # noqa: E402

PROMPT = "用 task 工具委派一个子任务：让子代理只回复 READY-B6C42，不要做其他任何事"

ZONES_SNAP = r"""
(() => {
  const zone = (s) => { const el = document.querySelector(`[data-workspace-zone="${s}"]`);
    return el ? { present: true, textLen: (el.textContent || '').length } : { present: false, textLen: 0 }; };
  const qcard = document.querySelector('[data-testid="u6-question-card"]');
  const diffPanel = document.querySelector('[data-testid="ide-panel-diff"]');
  const diffEmpty = document.querySelector('[data-testid="ide-panel-diff-empty"]');
  const diffList = document.querySelector('[data-testid="ide-panel-diff-list"]');
  const term = document.querySelector('[data-testid="ide-panel-terminal"]');
  const termEmpty = document.querySelector('[data-testid="ide-panel-terminal-empty"]');
  const tree = document.querySelector('[data-testid="ide-panel-tree"]');
  return JSON.stringify({
    treeZone: zone('tree'), contentZone: zone('editor-diff-terminal'),
    treeNonEmpty: !!tree && tree.querySelectorAll('[data-path]').length > 0,
    treeNodes: tree ? tree.querySelectorAll('[data-path]').length : 0,
    diffNonEmpty: !!diffPanel, diffEmpty: !!diffEmpty,
    diffListCount: diffList ? diffList.getAttribute('data-count') : null,
    terminalNonEmpty: !!term && !termEmpty && (term.textContent || '').length > 0,
    terminalTextLen: term ? (term.textContent || '').length : 0,
    terminalEmpty: !!termEmpty,
    questionCards: document.querySelectorAll('[data-testid="u6-question-card"]').length,
    questionCardText: qcard ? (qcard.textContent || '').replace(/\s+/g, ' ').slice(0, 200) : null,
    awaitingBar: !!document.querySelector('[data-testid="u6-awaiting-human"], [data-testid="ide-panel-awaiting-human"]')
  });
})()"""


def zones():
    try:
        return json.loads(cdp_eval_sync(ZONES_SNAP))
    except Exception as e:
        return {"err": str(e)[:150]}


def main():
    rec = {"ts": time.strftime("%H:%M:%S")}
    rec["zones_before"] = zones()
    rec["panel"] = {k: panel_snap().get(k) for k in ("panelOpen", "treeRoots", "gateLocked")}

    # 触发 ask（task 委派 → permission ask）
    log0 = log_size()
    sid = active_eureka_session()
    rec["sid"] = sid
    rec["fire"] = fire_prompt_async(sid, PROMPT)
    ask = wait_ask(log0, permission="task", timeout=180)
    rec["ask"] = ask
    time.sleep(3)
    rec["zones_during_ask"] = zones()
    # ask 呈现面全景（r2 扩：task 权限 ask 的卡形态=ToolPermissionRequestCard（消息流）
    # 或 U6 卡（治理）；badge 差分基线 adjPending 已知 16）
    try:
        rec["ask_present_dom"] = json.loads(cdp_eval_sync(r"""
(() => {
  const body = (document.body.innerText || '');
  const permCards = [...document.querySelectorAll('div')].filter(d => {
    const t = (d.textContent || '');
    return (t.includes('允许') || t.includes('拒绝') || t.includes('批准')) && t.length < 300
      && d.getBoundingClientRect().height > 40 && d.getBoundingClientRect().height < 400;
  }).length;
  const badge = [...document.querySelectorAll('*')].filter(e => e.children.length === 0 && /项待裁决/.test(e.textContent || ''))
    .map(e => (e.textContent || '').trim()).slice(0, 2);
  const hasTask = body.includes('READY-B6C42') || body.includes('task');
  return JSON.stringify({ permLikeCards: permCards, badge, hasTaskMention: hasTask });
})()"""))
    except Exception as e:
        rec["ask_present_dom"] = {"err": str(e)[:150]}

    # join 判据：请示卡在场 + 机械可关联证据（树 root=工作区在场；终端/时间线含本会话
    # 命令帧——现场态 trace 冻结则登记）
    zd = rec["zones_during_ask"]
    j = {
        "question_card_present": zd.get("questionCards", 0) >= 1,
        "tree_nonempty": zd.get("treeNonEmpty", False),
        "tree_join_root_is_workspace": any("eureka_agent" in (r or "") for r in (rec["panel"].get("treeRoots") or [])),
        "diff_zone_nonempty": zd.get("diffNonEmpty", False),
        "diff_zone_state": "diff 区有内容" if zd.get("diffNonEmpty") else ("空态占位" if zd.get("diffEmpty") else "未渲染"),
        "terminal_nonempty": zd.get("terminalNonEmpty", False),
        "terminal_state_note": "终端区为历史回放内容（现场态：trace/terminal 管道冻结——案41 两轮实证）",
    }
    rec["judgement"] = j
    rec["human_reserved"] = "「三区域内容与本次请示是否确实相关」为人类保留判断项——只登记不判"

    # 裁决闭合（核原生 reply once 允许 → 链路收口，不留悬挂）
    if ask:
        rec["reply"] = core_permission_reply(ask["rid"], "once", "f13-B6-case42 机判轮允许")
        time.sleep(5)
        rec["zones_after_reply"] = zones()

    # 结论：三区非空判据 + join
    three_zones = j["tree_nonempty"] and j["diff_zone_nonempty"] and j["terminal_nonempty"]
    rec["verdict_c1_three_zones"] = "通过" if three_zones else (
        f"失败（diff 区={j['diff_zone_state']}——生产 EC-7 上下文注入通道未接线："
        f"idePanelContextBus.publishEc7Context 全工程仅测试调用，生产零调用（源码勘察 2026-09-24））")
    rec["verdict_c2_join"] = ("通过（请示卡在场 + 树 root=工作区可关联）" if j["question_card_present"] and j["tree_join_root_is_workspace"]
                              else "失败")
    rec["verdict"] = "失败" if not (three_zones and j["question_card_present"]) else "通过"
    path = save("case42_ec7_workbench/run2.json", rec)
    print(json.dumps({"ask": bool(ask), "zones_during": {k: zd.get(k) for k in
                       ("treeNonEmpty", "diffNonEmpty", "diffEmpty", "terminalNonEmpty", "terminalEmpty",
                        "questionCards", "awaitingBar")},
                      "ask_dom": rec.get("ask_present_dom"),
                      "c1": rec["verdict_c1_three_zones"][:80], "c2": rec["verdict_c2_join"],
                      "reply": rec.get("reply", [None, None])[0]}, ensure_ascii=False, indent=1))
    print("saved:", path)


if __name__ == "__main__":
    main()
