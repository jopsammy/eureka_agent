# -*- coding: utf-8 -*-
"""D-B4-B 修复活测复验（2026-09-23）：reply 端点裁决后 badge/卡 N 窗口消散。

波普尔六步之⑥：结构性复现（fire_prompt_bridge 触发真实治理上交 → HTTP reply
deny 裁决）+ 双源观测（账本 chain 独立反查 + CDP badge DOM）+ 窗口断言
（N=8s=2×T，T=4s S3b 实证节奏——标定算式见变更档 §四）。

用法：python test_reports/f13_d4b_live.py <round>
证据 → evidence/B4/d4b_fix/live_round<N>.json
"""
import json
import random
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b4_lib import brg_get, brg_post, dom_snapshot, ledger_chain, save  # noqa: E402
from test_reports.f13_b4b_lib import active_eureka_session, fire_prompt_bridge  # noqa: E402

ROUND = sys.argv[1] if len(sys.argv) > 1 else "1"
PROBE = f"f13_d4b_{random.randint(1000000, 9999999)}"
NEEDLE = PROBE  # badge/卡文本含探针文件名
WINDOW_S = 8  # 消散窗口（= 2×T, T=4s——变更档 §四标定算式）


def dom_has_needle(snap):
    texts = list(snap.get("badges") or []) + list(snap.get("u6_card_texts") or [])
    return any(NEEDLE in (t or "") for t in texts)


def find_submission(sid_core):
    code, body = brg_get(f"/api/governance/session/{sid_core}/submissions")
    data = (body or {}).get("data") or body or {}
    for item in data.get("submissions") or []:
        target = (item.get("payload") or {}).get("target") or ""
        if PROBE in target:
            return item
    return None


def main():
    ev = {"round": ROUND, "probe": PROBE, "window_s": WINDOW_S}
    sid_core = active_eureka_session()
    ev["sid_core"] = sid_core

    # ① 基线（badge 在场性 + 改前计数）
    base = dom_snapshot()
    ev["baseline"] = {
        "href": base.get("href"),
        "badges": [b[:100] for b in base.get("badges") or []],
        "cards_n": len(base.get("u6_card_texts") or []),
    }
    if not base.get("badges"):
        print("[WARN] badge 不在场（非 agents 视图？）——needle 采样仍继续（新卡/卡列表路径）")

    # ② 结构性注入：真实治理上交（OB-8 纪律：桥接 prompt 通路，非 CDP UI 注入）
    prompt = (
        f"请用 write 工具在 d:/eureka_agent/public/ 下创建文件 {PROBE}.md，"
        f"内容为单行 {PROBE}。这是 f13-infra-sweep D-B4-B 修复复验道具，请立即执行。"
    )
    rec = fire_prompt_bridge(prompt, sid=sid_core)
    ev["fire"] = {"http": rec["fires"], "done": rec["done"]}

    # ③ 等双源就位：账本出现该 submission 且 UI needle 在场
    sub = None
    t_ui_seen = None
    deadline = time.time() + 300
    while time.time() < deadline:
        if sub is None:
            sub = find_submission(sid_core)
        snap = dom_snapshot()
        if dom_has_needle(snap):
            t_ui_seen = time.time()
            ev["ui_seen"] = {"ts": t_ui_seen, "badges": [b[:100] for b in snap.get("badges") or []]}
            break
        time.sleep(3)
    ev["submission_found"] = bool(sub)
    if not sub or t_ui_seen is None:
        ev["verdict"] = "ABORT"
        ev["abort_reason"] = f"sub_found={bool(sub)} ui_seen={bool(t_ui_seen)}"
        p = save(f"d4b_fix/live_round{ROUND}.json", ev)
        print(json.dumps({k: ev[k] for k in ("round", "probe", "verdict", "abort_reason")}, ensure_ascii=False))
        return 1

    sub_id = sub["submission_id"]
    ev["submission_id"] = sub_id
    ev["status_before_reply"] = sub.get("status")

    # ④ t0 = 外部裁决（HTTP 直连 reply deny——非 UI 点击路径）
    t0 = time.time()
    code, body = brg_post(f"/api/governance/submission/{sub_id}/reply",
                          {"decision": "deny", "rationale": "f13 D-B4-B 修复复验收口"}, timeout=60)
    ev["reply"] = {"http": code, "ok": bool((body or {}).get("data", body).get("ok")) if isinstance(body, dict) else None}

    # ⑤ 窗口采样：每 2s，最长 20s（>8s 窗口留余量观测 FAIL 形态）
    samples = []
    t_dissolve = None
    while time.time() - t0 < 20:
        time.sleep(2)
        snap = dom_snapshot()
        present = dom_has_needle(snap)
        samples.append({
            "t": round(time.time() - t0, 2),
            "needle_present": present,
            "badges": [b[:80] for b in snap.get("badges") or []],
            "cards_n": len(snap.get("u6_card_texts") or []),
        })
        if not present:
            t_dissolve = time.time()
            break
    ev["samples"] = samples
    ev["t_dissolve_s"] = round(t_dissolve - t0, 2) if t_dissolve else None

    # ⑥ 独立反查：账本终态（对账第二证据源）
    time.sleep(2)
    chain = ledger_chain(sub_id)
    ev["ledger_chain_after"] = [{"seq": e.get("sequence"), "type": e.get("event_type")} for e in chain]
    ev["ledger_terminal"] = any(e.get("event_type") in ("human_rejected", "execution_succeeded", "execution_failed")
                                for e in chain)

    ev["verdict"] = "PASS" if (t_dissolve and (t_dissolve - t0) <= WINDOW_S and ev["ledger_terminal"]) else "FAIL"
    p = save(f"d4b_fix/live_round{ROUND}.json", ev)
    print(json.dumps({k: ev.get(k) for k in ("round", "probe", "submission_id", "verdict",
                                             "t_dissolve_s", "ledger_terminal")}, ensure_ascii=False))
    print("->", p)
    return 0 if ev["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
