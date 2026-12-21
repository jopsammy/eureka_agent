"""f13 B4 案19 批准案 r3（anchor 型）：target=逻辑 checkpoint_ref → 批准 → Homura
写 .anchors/<safe_ref>.json（t16 ④-d 段一同型先例）→ execution_succeeded + 锚点文件指纹。
contract 型域外 target 两次 execution_failed 保留为 D-B4-A 证据（approve.json/approve2.json）。
证据 → evidence/B4/case19_adjudication/approve3_anchor.json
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
    brg_get, ledger_chain, md5_file, save, u1_rows, wait_dom, dom_snapshot,
)
from test_reports.f13_b4_case19_approve2 import cdp, click_exprs  # noqa: E402

ANCH = r"d:\eureka_agent\.anchors"


def safe_ref(ref):
    import re
    return re.sub(r"[^0-9A-Za-z_.-]+", "_", ref)


def main():
    rand = random.randint(10**6, 10**7 - 1)
    sub_id = f"f13b4-c19-an-{rand}"
    ref = f"F13:B4:case19-{rand}"
    anchor_file = os.path.join(ANCH, safe_ref(ref) + ".json")
    prompt = (
        f"请用 governance_submit 工具发起一次 anchor 型治理上交（不要用 wait=true）："
        f"submission_id 填 {sub_id}，submission_type 填 anchor，target 填逻辑 checkpoint_ref「{ref}」"
        f"（注意：不要填物理路径或 .json 文件名，系统会统一写入 .anchors/），"
        f"what 填「f13 B4 案19 批准案（anchor 型）：裁决回传落账链路活测——批准后 Homura 写状态锚点」，"
        f"why 填「验证批准→Homura 派发→锚点落盘→execution_succeeded 全链」，"
        f"excluded_alternatives 填 [「contract 型（Geass 可执行域仅三层契约目录，域外 target 必然 execution_failed，见 D-B4-A）」]。"
        f"发起后只回复受理状态，不要做其他任何事。"
    )
    ev = {"sub_id": sub_id, "ref": ref, "anchor_file": anchor_file, "prompt": prompt}
    t0_u1 = len(u1_rows())

    async def fire():
        from test_reports.f13_b3_lib import cdp_page
        from test_reports.f13_b3_lib import inject
        page = cdp_page()
        import websockets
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

    key = ref
    card_present_expr = ("(!!Array.from(document.querySelectorAll('[data-testid=\"u6-question-card\"]'))"
                         f".filter(c => (c.textContent||'').includes('{key}')).length)")
    card_found, _ = wait_dom(card_present_expr, timeout=180, interval=3, desc="card")
    ev["card_found_before"] = card_found
    click, submit, gone = click_exprs(key)
    ev["click_option"] = asyncio.run(cdp(click))
    time.sleep(1.0)
    ev["click_submit"] = asyncio.run(cdp(submit))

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

    card_gone, _ = wait_dom(gone, timeout=120, interval=3, desc="card gone")
    ev["card_gone_after"] = card_gone
    ev["dom_after"] = dom_snapshot()

    chain = ledger_chain(sub_id)
    types = [e.get("event_type") for e in chain]
    seqs = [e.get("sequence") for e in chain]
    new_u1 = u1_rows()[t0_u1:]
    u1_for_sub = [r for r in new_u1 if sub_id in json.dumps(r, ensure_ascii=False)]
    exists = os.path.exists(anchor_file)
    md5v = md5_file(anchor_file) if exists else None
    exec_err = ""
    for e in chain:
        if e.get("event_type", "").startswith("execution_") and e["event_type"] != "execution_started":
            exec_err = str((e.get("payload") or {}).get("error") or "")[:200]

    approve_seg = ["accepted", "question_asked", "human_approved", "dispatch_started", "execution_started"]
    c1_ruling = all(t in types for t in approve_seg[:3])  # 裁决终态 human_approved
    c1_exec_ok = final == "execution_succeeded"
    c2 = bool(u1_for_sub) and seqs == sorted(seqs)
    c3 = card_found and card_gone
    c4 = exists and bool(md5v)
    ev["criteria"] = {
        "c1_terminal": {"human_approved": c1_ruling, "final": final, "types": types, "exec_err": exec_err,
                        "pass": c1_ruling and c1_exec_ok},
        "c2_u1_trace": {"pass": c2, "u1_rows_n": len(u1_for_sub)},
        "c3_dissolve_once": {"pass": c3},
        "c4_anchor_written": {"pass": c4, "exists": exists, "md5": md5v},
    }
    ev["verdict"] = "通过" if (c1_ruling and c1_exec_ok and c2 and c3 and c4) else "失败"
    p = save("case19_adjudication/approve3_anchor.json", ev)
    print(json.dumps(ev["criteria"], ensure_ascii=False, default=str)[:700])
    print("verdict:", ev["verdict"], "->", p)


if __name__ == "__main__":
    main()
