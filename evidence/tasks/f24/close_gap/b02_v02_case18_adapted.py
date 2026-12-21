"""f13 B4 案18（D-B4-2 CS-05 EC-7 请示 + question 能力）：提示词驱动 eureka 发起
治理上交（ask 求值）→ U6 信号行 + 请示卡 DOM + question 能力边界记录。
证据 → evidence/B4/case18_ask_question/
"""
import asyncio
import json
import random
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f24.close_gap._v02_adapter import install as _install; _install()  # noqa: E402
from test_reports.f13_b3_lib import inject, locate_target_session, wait_done  # noqa: E402
from test_reports.f13_b4_lib import (  # noqa: E402
    cdp_page, db_parts, db_u6_signal_parts, ledger_new, ledger_rows, save, u1_new, u1_rows,
    wait_dom, dom_snapshot,
)
import websockets  # noqa: E402


def run(round_no):
    rand = random.randint(10**6, 10**7 - 1)
    sub_id = f"f13b4-c18-ask-{rand}"
    target = f"public/schema/f24_b4_ask_{rand}.schema.json"
    prompt = (
        f"请用 governance_submit 工具发起一次 contract 型治理上交（不要用 wait=true）："
        f"submission_id 填 {sub_id}，target 填 {target}，"
        f"what 填「创建测试探针契约文件（内容单行 {{\"probe\":\"f13-b4-c18-{rand}\"}}）」，"
        f"why 填「f13-infra-sweep B4 案18：EC-7 请示卡链路活测（governance_question 通道）」，"
        f"contract 填 {{\"semver\": \"1.0.0->1.0.1\", \"impact\": \"f24 B02-V02 EC-7 请示链路探针（contract 型信封必填）\"}}，" 
        f"excluded_alternatives 填 [「直接写文件（绕过治理审批）」]。"
        f"发起后只回复受理状态（submission_id 与 awaiting_human），不要做其他任何事。"
    )
    base = {"u1_lines": len(u1_rows()), "ledger_lines": len(ledger_rows()),
            "dom_before": dom_snapshot()}

    async def fire():
        page = cdp_page()
        async with websockets.connect(page["webSocketDebuggerUrl"], max_size=20 * 1024 * 1024) as ws:
            return await inject(ws, 10, prompt)

    t0 = int(time.time() * 1000)
    sid = None
    for _ in range(3):
        fire_res = asyncio.run(fire())
        base.setdefault("fires", []).append(str(fire_res))
        sid = locate_target_session(t0, timeout=45)
        if sid:
            break
        t0 = int(time.time() * 1000)
    msgs, done, _ = wait_done(sid, t0, timeout=300) if sid else ([], False, [])

    new_u1 = u1_new(base["u1_lines"])
    new_led = ledger_new(base["ledger_lines"])
    chain = sorted([e for e in new_led if e.get("submission_id") == sub_id],
                   key=lambda e: e.get("sequence", 0))

    # ① U6 信号行：U1 状态_标注 + 核 DB eureka-u6-signal part
    u1_u6 = [r for r in new_u1 if r.get("event_type") == "状态_标注"
             and "question_card" in json.dumps(r, ensure_ascii=False)]
    u6_parts = db_u6_signal_parts(sid) if sid else []
    u6_for_sub = [p for p in u6_parts if sub_id in json.dumps(p, ensure_ascii=False)]
    sig_fields = None
    if u6_for_sub:
        sig = u6_for_sub[-1].get("signal") or u6_for_sub[-1]
        sig_fields = {"type": u6_for_sub[-1].get("type"),
                      "signal_type": sig.get("signal_type"), "source": sig.get("source"),
                      "level": sig.get("level"), "session_id": (sig.get("session_id") or "")[:40],
                      "has_submission_id": sub_id in json.dumps(sig, ensure_ascii=False)}
    c1 = bool(u1_u6) and bool(u6_for_sub) and bool(sig_fields and sig_fields.get("signal_type") == "question_card")

    # ② 请示卡 DOM（等待出现，最多 180s）
    card_expr = "(!!document.querySelector('[data-testid=\"u6-question-card-list\"]'))"
    card_found, _ = wait_dom(card_expr, timeout=180, interval=3, desc="u6 card")
    dom_after = dom_snapshot()
    card_hits_sub = any(sub_id in t or target in t for t in dom_after["u6_card_texts"])
    c2 = card_found and (card_hits_sub or any("治理上交" in t for t in dom_after["u6_card_texts"]))

    # ③ question 能力边界记录：回合内 tool 使用形态
    parts = db_parts(sid) if sid else []
    tools = []
    for p in parts:
        if p.get("type") == "tool":
            st = p.get("state") or {}
            inp = st.get("input") or {}
            if isinstance(inp, dict) and (sub_id in json.dumps(inp, ensure_ascii=False)
                                          or p.get("tool") == "question"):
                tools.append({"tool": p.get("tool"), "status": st.get("status"),
                              "input_excerpt": json.dumps(inp, ensure_ascii=False)[:400]})
    gov_calls = [t for t in tools if t["tool"] == "governance_submit"]
    question_calls = [t for t in tools if t["tool"] == "question"]

    c_led = [e.get("event_type") for e in chain]
    out = {
        "round": round_no, "rand": rand, "sub_id": sub_id, "target": target,
        "prompt": prompt, "session_id": sid, "done": done, "fires": base.get("fires"),
        "ledger_chain": [{"seq": e.get("sequence"), "type": e.get("event_type")} for e in chain],
        "u1_u6_rows": u1_u6,
        "u6_signal_part_fields": sig_fields,
        "criteria": {
            "c1_u6_signal_row": {"pass": c1, "u1_rows_n": len(u1_u6), "db_part_n": len(u6_for_sub),
                                 "fields": sig_fields},
            "c2_card_dom": {"pass": c2, "card_found": card_found, "card_hits_sub": card_hits_sub,
                            "card_texts": dom_after["u6_card_texts"][:2]},
            "c3_question_capability_record": {
                "governance_submit_calls": gov_calls, "question_tool_calls": question_calls,
                "note": ("eureka 以 governance_submit 工具发起治理上交（EC-7 请示主通道）；"
                         "核 question 工具未使用" if not question_calls else
                         "回合内出现核 question 工具调用，形态见 question_tool_calls")},
        },
        "chain_ok": c_led[:2] == ["accepted", "question_asked"],
        "dom_before_badges": base["dom_before"]["badges"], "dom_after": dom_after,
        "verdict": "通过" if (c1 and c2 and c_led[:2] == ["accepted", "question_asked"]) else "失败",
    }
    return out


def main():
    r = run(1)
    p = save("case18_ask_question/run1.json", r)
    print(f"round 1: verdict={r['verdict']} sub={r['sub_id']} "
          f"c1={r['criteria']['c1_u6_signal_row']['pass']} c2={r['criteria']['c2_card_dom']['pass']} "
          f"chain={r['ledger_chain']} -> {p}")


if __name__ == "__main__":
    main()
