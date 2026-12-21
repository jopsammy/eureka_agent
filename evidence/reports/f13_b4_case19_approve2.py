"""f13 B4 案19 批准案 r2：target=sandbox/public/**（Geass 权限 `**/sandbox/public/**`=allow；
人设 public 契约草稿工作区）。eureka 上交 → CDP 批准 → execution_succeeded + 文件指纹变化
+ 治理回传 F2 子断言。证据 → evidence/B4/case19_adjudication/approve2.json
（attempt2 probe-targets 侧 execution_failed 保留为 D-B4-A 缺陷证据。）
"""
import asyncio
import json
import os
import random
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b3_lib import inject, locate_target_session, wait_done  # noqa: E402
from test_reports.f13_b4_lib import (  # noqa: E402
    brg_get, cdp_page, db_parts, ledger_chain, ledger_rows, md5_file, save, u1_rows,
    wait_dom, dom_snapshot,
)
import websockets  # noqa: E402


async def cdp(expr):
    page = cdp_page()
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=20 * 1024 * 1024) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                                  "params": {"expression": expr, "awaitPromise": True, "returnByValue": True}}))
        while True:
            msg = json.loads(await ws.recv())
            if msg.get("id") == 1:
                return msg["result"]["result"]["value"]


def click_exprs(key):
    click = r"""(() => {
  const list = document.querySelector('[data-testid="u6-question-card-list"]');
  if (!list) return 'NO_LIST';
  let card = null;
  for (const c of list.querySelectorAll('[data-testid="u6-question-card"]')) {
    if ((c.textContent || '').includes('__KEY__')) { card = c; break; }
  }
  if (!card) return 'NO_CARD';
  const optionDivs = Array.from(card.querySelectorAll('div')).filter(d =>
    d.getAttribute('class') && d.getAttribute('class').includes('cursor-pointer'));
  let target = null;
  for (const d of optionDivs) {
    const label = (d.textContent || '').trim();
    if (/批准|允许|allow|同意/.test(label) && !/拒绝/.test(label)) { target = d; break; }
  }
  if (!target && optionDivs.length) target = optionDivs[0];
  if (!target) return 'NO_OPTION';
  for (const ty of ['mousedown', 'mouseup', 'click']) {
    target.dispatchEvent(new MouseEvent(ty, {bubbles: true, cancelable: true}));
  }
  return 'OPTION_CLICKED:' + (target.textContent || '').trim().slice(0, 60);
})()""".replace("__KEY__", key)
    submit = r"""(() => {
  const list = document.querySelector('[data-testid="u6-question-card-list"]');
  if (!list) return 'NO_LIST';
  let card = null;
  for (const c of list.querySelectorAll('[data-testid="u6-question-card"]')) {
    if ((c.textContent || '').includes('__KEY__')) { card = c; break; }
  }
  if (!card) return 'NO_CARD';
  const btn = card.querySelector('[data-testid="u6-question-submit"]');
  if (!btn) return 'NO_BTN';
  if (btn.disabled) return 'BTN_DISABLED';
  for (const ty of ['mousedown', 'mouseup', 'click']) {
    btn.dispatchEvent(new MouseEvent(ty, {bubbles: true, cancelable: true}));
  }
  return 'SUBMITTED';
})()""".replace("__KEY__", key)
    gone = ("(() => { const l = document.querySelector('[data-testid=\"u6-question-card-list\"]');"
            "if (!l) return true; return !Array.from(l.querySelectorAll('[data-testid=\"u6-question-card\"]')"
            f").some(c => (c.textContent||'').includes('{key}')); }})()")
    return click, submit, gone


def main():
    rand = random.randint(10**6, 10**7 - 1)
    sub_id = f"f13b4-c19-ap-{rand}"
    target_rel = f"sandbox/public/f13_b4_approve_{rand}.schema.json"
    target_local = os.path.join(r"d:\eureka_agent", target_rel)
    key = f"f13_b4_approve_{rand}.schema.json"
    prompt = (
        f"请用 governance_submit 工具发起一次 contract 型治理上交（不要用 wait=true）："
        f"submission_id 填 {sub_id}，target 填 {target_rel}，"
        f"what 填「在 sandbox/public 草稿区创建测试探针契约文件（内容 JSON 单对象 {{\"probe\":\"f13-b4-c19-{rand}\"}}）」，"
        f"why 填「f13-infra-sweep B4 案19 批准案：裁决回传落账链路活测（批准→Geass 执行→文件落盘）」，"
        f"excluded_alternatives 填 [「直接写（eureka 无 sandbox/public 写权）」]。"
        f"发起后只回复受理状态，不要做其他任何事。"
    )
    ev = {"sub_id": sub_id, "target": target_rel, "prompt": prompt}
    t0_u1 = len(u1_rows())

    # 1) 注入上交
    async def fire():
        page = cdp_page()
        async with websockets.connect(page["webSocketDebuggerUrl"], max_size=20 * 1024 * 1024) as ws:
            return await inject(ws, 10, prompt)

    t0 = int(time.time() * 1000)
    sid = None
    for _ in range(3):
        ev.setdefault("fires", []).append(str(asyncio.run(fire())))
        sid = locate_target_session(t0, timeout=45)
        if sid:
            break
        t0 = int(time.time() * 1000)
    ev["session_id"] = sid
    if sid:
        wait_done(sid, t0, timeout=300)

    # 2) 等卡出现 + 点批准 + 提交
    card_present_expr = ("(!!Array.from(document.querySelectorAll('[data-testid=\"u6-question-card\"]'))"
                         f".filter(c => (c.textContent||'').includes('{key}')).length)")
    card_found, _ = wait_dom(card_present_expr, timeout=180, interval=3, desc="card")
    ev["card_found_before"] = card_found
    click, submit, gone = click_exprs(key)
    ev["click_option"] = asyncio.run(cdp(click))
    time.sleep(1.0)
    ev["click_submit"] = asyncio.run(cdp(submit))

    # 3) 等终态
    deadline = time.time() + 420
    final = None
    while time.time() < deadline:
        code, body = brg_get(f"/api/governance/submission/{sub_id}/status")
        st = (body.get("data") or body or {}).get("status") if isinstance(body, dict) else None
        if st and str(st).startswith("execution_"):
            final = st
            break
        time.sleep(3)
    ev["final_status"] = final

    # 4) 卡消散
    card_gone, _ = wait_dom(gone, timeout=120, interval=3, desc="card gone")
    ev["card_gone_after"] = card_gone
    ev["dom_after"] = dom_snapshot()

    # 5) 账本 + U1 + 文件
    chain = ledger_chain(sub_id)
    types = [e.get("event_type") for e in chain]
    seqs = [e.get("sequence") for e in chain]
    new_u1 = u1_rows()[t0_u1:]
    u1_for_sub = [r for r in new_u1 if sub_id in json.dumps(r, ensure_ascii=False)]
    exists = os.path.exists(target_local)
    md5v = md5_file(target_local) if exists else None
    exec_err = ""
    for e in chain:
        if e.get("event_type", "").startswith("execution_") and e["event_type"] != "execution_started":
            exec_err = str((e.get("payload") or {}).get("error") or "")[:200]

    # 6) F2 子断言：治理回传回合（核侧 part + UI 呈现）
    time.sleep(6)
    all_u1 = u1_rows()
    gov_return = [r for r in all_u1 if "治理回传" in str(r.get("rationale", "")) + str(r.get("decision", ""))][-1:]
    parts = db_parts(sid) if sid else []
    return_parts = [p for p in parts if p.get("type") == "text" and "治理回传" in str(p.get("text", ""))]
    dom_str = json.dumps(ev["dom_after"], ensure_ascii=False)
    f2 = {"u1_return_row": bool(gov_return), "core_return_part": bool(return_parts),
          "return_part_text": (return_parts[-1].get("text", "")[:200] if return_parts else "")}

    approve_seg = ["accepted", "question_asked", "human_approved", "dispatch_started", "execution_started"]
    c1 = all(t in types for t in approve_seg) and final == "execution_succeeded"
    c2 = bool(u1_for_sub) and seqs == sorted(seqs)
    c3 = card_found and card_gone
    c4 = exists and bool(md5v)
    ev["criteria"] = {
        "c1_terminal_succeeded": {"pass": c1, "types": types, "final": final, "exec_err": exec_err},
        "c2_u1_trace": {"pass": c2, "u1_rows_n": len(u1_for_sub)},
        "c3_dissolve_once": {"pass": c3},
        "c4_file_written": {"pass": c4, "exists": exists, "md5": md5v},
        "f2_gov_return_visible": f2,
    }
    ev["verdict"] = "通过" if (c1 and c2 and c3 and c4) else "失败"
    p = save("case19_adjudication/approve2.json", ev)
    print(json.dumps(ev["criteria"], ensure_ascii=False, default=str)[:700])
    print("verdict:", ev["verdict"], "->", p)


if __name__ == "__main__":
    main()
