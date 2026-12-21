"""f13 B4 案18 复算 + eventTail U6 事件证据补采。
c1 修正口径（三通道，U1 状态_标注行 + blackbox eventTail u6_signal.v2.published 任二；
核 part 表无 U6 part 为通道边界事实——U6 part 由 cherry 主进程构造走 cherry 消息流，
不落核 part 表，实测 0 行）。"""
import asyncio
import json
import sys

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b4_lib import cdp_page, save  # noqa: E402
import websockets  # noqa: E402

RUN = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B4\case18_ask_question\run1.json"

EXPR = r"""(async () => {
  const wrap = await window.api.blackbox.getSnapshot();
  const snap = wrap.snapshot || wrap;
  const evs = (snap.eventTail && snap.eventTail.events) || [];
  return evs.filter(e => e.type === 'u6_signal.v2.published').slice(-6);
})()"""


async def fetch_u6_events():
    page = cdp_page()
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=40 * 1024 * 1024) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                                  "params": {"expression": EXPR, "awaitPromise": True, "returnByValue": True}}))
        while True:
            msg = json.loads(await ws.recv())
            if msg.get("id") == 1:
                return msg["result"]["result"]["value"]


def main():
    d = json.load(open(RUN, encoding="utf-8"))
    u6_events = asyncio.run(fetch_u6_events())
    save("case18_ask_question/eventtail_u6_events.json", u6_events)

    t_prompt_ms = None  # run1 注入时刻近似：以 U1 U6 行 timestamp 反推窗口即可
    u1_ok = len(d["u1_u6_rows"]) >= 1
    # U1 行载荷字段结构断言
    row = d["u1_u6_rows"][0] if u1_ok else {}
    rationale = str(row.get("rationale", ""))
    fields_ok = all(k in rationale for k in ("signal_id", "signal_type", "level", "session_id"))
    ev_ok = any(e.get("type") == "u6_signal.v2.published" for e in u6_events)
    c1 = u1_ok and fields_ok and ev_ok

    c2 = d["criteria"]["c2_card_dom"]["pass"]
    chain_ok = d["chain_ok"]
    verdict = "通过" if (c1 and c2 and chain_ok) else "失败"

    summary = {
        "sub_id": d["sub_id"], "target": d["target"], "session_id": d["session_id"],
        "c1_u6_signal_row": {"pass": c1,
                             "u1_row_present": u1_ok, "u1_payload_fields_ok": fields_ok,
                             "eventtail_u6_published_present": ev_ok,
                             "u1_row": row,
                             "core_part_table_note": "核 part 表无 U6 part（实测 0 行）——U6 part 由 cherry 主进程构造、走 cherry 消息流与渲染 store，不落核 part 表；取证通道=U1 行 + eventTail 事件 + DOM（下游）"},
        "c2_card_dom": d["criteria"]["c2_card_dom"],
        "c3_question_capability": d["criteria"]["c3_question_capability_record"],
        "chain_ok": chain_ok, "ledger_chain": d["ledger_chain"],
        "final_verdict": verdict,
        "recalc_cmd": "python test_reports/f13_b4_case18_recalc.py",
    }
    save("case18_ask_question/summary.json", summary)
    print(json.dumps({k: summary[k] for k in ("sub_id", "chain_ok", "final_verdict")}, ensure_ascii=False))
    print("c1:", json.dumps({kk: vv for kk, vv in summary["c1_u6_signal_row"].items() if kk != "u1_row"}, ensure_ascii=False, default=str)[:400])


if __name__ == "__main__":
    main()
