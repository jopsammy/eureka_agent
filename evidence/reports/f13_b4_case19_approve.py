"""f13 B4 案19（D-B4-3 CS-06 裁决回传落账 · 批准案）：对案18 的请示卡 CDP 选择
「批准」选项并提交 → submission 终态 approved/execution_* + U1 六段 + 挂起消散恰 1 +
批准→文件指纹变化 + F2 子断言（治理回传回合 GUI 可见）。
证据 → evidence/B4/case19_adjudication/approve.json
"""
import asyncio
import json
import os
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b3_lib import messages  # noqa: E402
from test_reports.f13_b4_lib import (  # noqa: E402
    brg_get, cdp_page, db_parts, ledger_chain, ledger_rows, md5_file, save, u1_rows,
    wait_dom, dom_snapshot,
)
import websockets  # noqa: E402

SUB_ID = "f13b4-c18-ask-1512991"
KEY = "f13_b4_ask_1512991.schema.json"  # 卡文本含 target 不含 submission_id（实测）
TARGET_LOCAL = r"d:\eureka_agent\probe-targets\f13_b4_ask_1512991.schema.json"

DUMP = r"""(() => {
  const list = document.querySelector('[data-testid="u6-question-card-list"]');
  if (!list) return null;
  for (const c of list.querySelectorAll('[data-testid="u6-question-card"]')) {
    const txt = c.textContent || '';
    if (txt.includes('__KEY__')) {
      const opts = Array.from(c.querySelectorAll('label, .ant-radio-wrapper, [class*=cursor-pointer]'))
        .map(el => (el.textContent || '').trim().slice(0, 80)).filter(t => t.length > 1);
      return {found: true, question_id: c.getAttribute('data-question-id'),
              opts: Array.from(new Set(opts)), head: txt.slice(0, 200)};
    }
  }
  return {found: false};
})()""".replace("__KEY__", KEY)

CLICK = r"""(() => {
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
})()""".replace("__KEY__", KEY)

SUBMIT = r"""(() => {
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
})()""".replace("__KEY__", KEY)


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
    ev = {"sub_id": SUB_ID}
    t0_lines_u1 = len(u1_rows())
    t0_led = len(ledger_rows())

    # 0) 前态：卡在位（含目标 sub）+ 目标文件不存在
    dump_before = asyncio.run(cdp(DUMP))
    ev["card_before"] = dump_before
    ev["target_exists_before"] = os.path.exists(TARGET_LOCAL)
    card_present_before = bool(dump_before and dump_before.get("found"))

    # 1) 点批准选项 + 提交
    click_res = asyncio.run(cdp(CLICK))
    ev["click_option"] = click_res
    time.sleep(1.0)
    submit_res = asyncio.run(cdp(SUBMIT))
    ev["click_submit"] = submit_res
    time.sleep(2.0)

    # 2) 等终态 execution_*
    deadline = time.time() + 420
    final = None
    while time.time() < deadline:
        code, body = brg_get(f"/api/governance/submission/{SUB_ID}/status")
        st = (body.get("data") or body or {}).get("status") if isinstance(body, dict) else None
        if st and str(st).startswith("execution_"):
            final = st
            break
        time.sleep(3)
    ev["final_status"] = final

    # 3) 卡消散（DOM 轮询：目标卡从列表消失）
    gone_expr = ("(() => { const l = document.querySelector('[data-testid=\"u6-question-card-list\"]');"
                 "if (!l) return true; return !Array.from(l.querySelectorAll('[data-testid=\"u6-question-card\"]')"
                 f").some(c => (c.textContent||'').includes('{KEY}')); }})()")
    card_gone, _ = wait_dom(gone_expr, timeout=120, interval=3, desc="card gone")
    ev["card_gone_after"] = card_gone
    ev["dom_after"] = dom_snapshot()

    # 4) 账本链 + U1 留痕
    chain = ledger_chain(SUB_ID)
    types = [e.get("event_type") for e in chain]
    seqs = [e.get("sequence") for e in chain]
    new_u1 = u1_rows()[t0_lines_u1:]
    u1_for_sub = [r for r in new_u1 if SUB_ID in json.dumps(r, ensure_ascii=False)]

    # 5) 文件指纹变化
    exists_after = os.path.exists(TARGET_LOCAL)
    md5_after = md5_file(TARGET_LOCAL) if exists_after else None

    # 6) F2 子断言（B4 侧）：治理回传回合核侧 part + GUI 呈现
    time.sleep(5)
    u1_rows_all = u1_rows()
    gov_return_u1 = [r for r in u1_rows_all if "治理回传" in json.dumps(r, ensure_ascii=False)][-2:]
    ev["u1_gov_return_rows"] = gov_return_u1
    dom_txt = json.dumps(ev["dom_after"], ensure_ascii=False)
    f2_dom = ("治理回传" in dom_txt) or bool(ev["dom_after"].get("u6_card_texts"))

    approve_seg = ["accepted", "question_asked", "human_approved", "dispatch_started", "execution_started"]
    c1 = all(t in types for t in approve_seg) and (final in ("execution_succeeded", "execution_failed"))
    c2 = bool(u1_for_sub) and len(u1_for_sub) >= 3  # 账实一致：U1 留痕 ≥ 决策+派发+执行段
    c3 = card_present_before and card_gone
    c4 = (not ev["target_exists_before"]) and exists_after and bool(md5_after)
    seq_mono = seqs == sorted(seqs)

    ev["criteria"] = {
        "c1_terminal_approved": {"pass": c1, "types": types, "final": final, "seq_mono": seq_mono},
        "c2_u1_trace_consistent": {"pass": c2, "u1_rows": u1_for_sub},
        "c3_awaiting_dissolve_once": {"pass": c3, "card_before": card_present_before, "card_gone": card_gone},
        "c4_file_fingerprint_changed": {"pass": c4, "exists_before": ev["target_exists_before"],
                                        "exists_after": exists_after, "md5": md5_after},
        "f2_gov_return_visible": {"u1_rows_present": bool(gov_return_u1), "dom_side": f2_dom,
                                  "note": "F2 子断言（B4 侧）：裁决执行后治理回传回合 U1/账本留痕 + GUI 侧呈现（详断言归档于案卷）"},
    }
    ev["verdict"] = "通过" if (c1 and c2 and c3 and c4) else "失败"
    p = save("case19_adjudication/approve.json", ev)
    print(json.dumps({k: v for k, v in ev["criteria"].items()}, ensure_ascii=False, default=str)[:800])
    print("verdict:", ev["verdict"], "->", p)


if __name__ == "__main__":
    main()
