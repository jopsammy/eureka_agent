"""f13 B4 收口（C2-N7）：① 案5 遗留悬空上交 f13b3-c5-gn004-2fe79f36（账本已 6 段
execution_succeeded 但 UI 常驻「N 项待裁决」）——reply reject 观察幂等/终态流转/
U1 行/UI 卡消散；② 案15/16 测试产物上交 ×3 reply reject 清理。
证据 → evidence/B4/case19_adjudication/closeout.json
"""
import json
import sys

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b4_lib import (  # noqa: E402
    brg_post, dom_snapshot, ledger_chain, ledger_rows, save, u1_rows,
)

LEGACY = "f13b3-c5-gn004-2fe79f36"
TEST_SUBS = ["F13B4-5880642-public-probe-01", "F13B4-9345197-public-probe-01", "F13B4-3963690-anchor-probe-01"]


def main():
    ev = {}
    ev["u1_before"] = len(u1_rows())
    ev["dom_before"] = dom_snapshot()
    ev["chain_before"] = [{"seq": e.get("sequence"), "type": e.get("event_type")} for e in ledger_chain(LEGACY)]

    # ① 案5 遗留：reply reject
    ev["legacy_reply"] = brg_post(f"/api/governance/submission/{LEGACY}/reply",
                                  {"decision": "deny", "rationale": "f13 测试产物收口"})

    # ② 测试上交清理
    ev["test_replies"] = {}
    for sid in TEST_SUBS:
        ev["test_replies"][sid] = brg_post(f"/api/governance/submission/{sid}/reply",
                                           {"decision": "deny", "rationale": "f13 测试产物收口"})

    import time
    time.sleep(6)
    ev["u1_after"] = u1_rows()[ev["u1_before"]:]
    ev["chain_after"] = {}
    for sid in [LEGACY] + TEST_SUBS:
        ev["chain_after"][sid] = [{"seq": e.get("sequence"), "type": e.get("event_type")}
                                  for e in ledger_chain(sid)]
    ev["dom_after"] = dom_snapshot()

    legacy_types_after = [t["type"] for t in ev["chain_after"][LEGACY]]
    ev["legacy_new_segments"] = [t for t in legacy_types_after if t not in [x["type"] for x in ev["chain_before"]]]
    ev["summary"] = {
        "legacy_reply_http": ev["legacy_reply"][0],
        "legacy_chain_types_after": legacy_types_after,
        "dom_badges_before": [b[:80] for b in ev["dom_before"]["badges"]],
        "dom_badges_after": [b[:80] for b in ev["dom_after"]["badges"]],
        "u1_new_rows_n": len(ev["u1_after"]),
    }
    p = save("case19_adjudication/closeout.json", ev)
    print(json.dumps(ev["summary"], ensure_ascii=False, indent=1))
    print("->", p)


if __name__ == "__main__":
    main()
