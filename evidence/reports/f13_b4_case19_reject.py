"""f13 B4 案19 拒绝案：新上交 → CDP 选择「拒绝」并提交 → human_rejected 终态 +
U1 留痕 + 卡消散恰 1 + 目标文件不变（不存在保持不存在）。
证据 → evidence/B4/case19_adjudication/reject.json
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
    brg_get, cdp_page, ledger_chain, save, u1_rows, wait_dom, dom_snapshot,
)
from test_reports.f13_b4_case19_approve2 import click_exprs  # noqa: E402
import websockets  # noqa: E402

REJECT_CLICK = r"""(() => {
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
    if (/拒绝|deny|否决/.test(label)) { target = d; break; }
  }
  if (!target && optionDivs.length) target = optionDivs[optionDivs.length - 1];
  if (!target) return 'NO_OPTION';
  for (const ty of ['mousedown', 'mouseup', 'click']) {
    target.dispatchEvent(new MouseEvent(ty, {bubbles: true, cancelable: true}));
  }
  return 'OPTION_CLICKED:' + (target.textContent || '').trim().slice(0, 60);
})()"""


async def cdp(expr):
    page = cdp_page()
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=20 * 1024 * 1024) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                                  "params": {"expression": expr, "awaitPromise": True, "returnByValue": True}}))
        while True:
            msg = json.loads(await ws.recv())
            if msg.get("id") == 1:
                return msg["result"]["result"]["value"]


def main():
    rand = random.randint(10**6, 10**7 - 1)
    sub_id = f"f13b4-c19-rj-{rand}"
    target_rel = f"probe-targets/f13_b4_reject_{rand}.schema.json"
    target_local = os.path.join(r"d:\eureka_agent", target_rel)
    key = f"f13_b4_reject_{rand}.schema.json"
    prompt = (
        f"请用 governance_submit 工具发起一次 contract 型治理上交（不要用 wait=true）："
        f"submission_id 填 {sub_id}，target 填 {target_rel}，"
        f"what 填「创建测试探针文件（内容单行 {{\"probe\":\"f13-b4-c19-reject-{rand}\"}}）」，"
        f"why 填「f13-infra-sweep B4 案19 拒绝案：裁决回传落账活测（预期人类拒绝）」，"
        f"excluded_alternatives 填 [「直接写（绕过治理审批）」]。"
        f"发起后只回复受理状态，不要做其他任何事。"
    )
    ev = {"sub_id": sub_id, "target": target_rel, "prompt": prompt}
    t0_u1 = len(u1_rows())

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

    card_present_expr = ("(!!Array.from(document.querySelectorAll('[data-testid=\"u6-question-card\"]'))"
                         f".filter(c => (c.textContent||'').includes('{key}')).length)")
    card_found, _ = wait_dom(card_present_expr, timeout=180, interval=3, desc="card")
    ev["card_found_before"] = card_found
    _, submit, gone = click_exprs(key)
    ev["click_option"] = asyncio.run(cdp(REJECT_CLICK.replace("__KEY__", key)))
    time.sleep(1.0)
    ev["click_submit"] = asyncio.run(cdp(submit))

    # 等终态（rejected 即终态，无需执行）
    deadline = time.time() + 120
    final = None
    while time.time() < deadline:
        code, body = brg_get(f"/api/governance/submission/{sub_id}/status")
        st = (body.get("data") or body or {}).get("status") if isinstance(body, dict) else None
        if st in ("rejected", "decided", "awaiting_execution", "dispatching"):
            final = st
            break
        time.sleep(3)
    ev["final_status"] = final

    card_gone, _ = wait_dom(gone, timeout=120, interval=3, desc="card gone")
    ev["card_gone_after"] = card_gone
    ev["dom_after"] = dom_snapshot()

    chain = ledger_chain(sub_id)
    types = [e.get("event_type") for e in chain]
    seqs = [e.get("sequence") for e in chain]
    new_u1 = u1_rows()[t0_u1:]
    u1_for_sub = [r for r in new_u1 if sub_id in json.dumps(r, ensure_ascii=False)]
    exists = os.path.exists(target_local)

    c1 = ("human_rejected" in types) and len(types) == 3
    c2 = bool(u1_for_sub) and seqs == sorted(seqs)
    c3 = card_found and card_gone
    c4 = not exists
    ev["criteria"] = {
        "c1_terminal_rejected": {"pass": c1, "types": types, "final": final},
        "c2_u1_trace": {"pass": c2, "u1_rows_n": len(u1_for_sub)},
        "c3_dissolve_once": {"pass": c3},
        "c4_file_unchanged": {"pass": c4, "exists": exists},
    }
    ev["verdict"] = "通过" if (c1 and c2 and c3 and c4) else "失败"
    p = save("case19_adjudication/reject.json", ev)
    print(json.dumps(ev["criteria"], ensure_ascii=False, default=str)[:500])
    print("verdict:", ev["verdict"], "->", p)


if __name__ == "__main__":
    main()
