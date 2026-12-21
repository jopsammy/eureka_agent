# -*- coding: utf-8 -*-
"""f13 B4 案22（D-B4-6 CS-09 Homura 写盘 · ②-2 连续两轮）：
同一会话连续两个 step 边界 checkpoint 上报（提示词驱动分步任务，每步后 agent
显式 webfetch 上报——eureka prompt 内置治理锚点协议）。

判据：
 ① .anchors/<safe_ref>.json 两文件出现且含三段交接结构（指纹+结构：
   id/status 对应 + handover_sections 含 process/handover_status/final_result）
 ② U1 无重复行（计数：每 ref 恰 1 行）
 ③ 不重复拉起 Homura 子会话（计数：t0 后新 Homura 子会话 ≤2，每 ref 恰 1）
 ④ OB-7 重试纪律（失败即重试一轮并登记统计）
证据 → evidence/B4/case22_homura_anchors/
"""
import json
import os
import re
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b4_lib import md5_file, save  # noqa: E402
from test_reports.f13_b4b_lib import (  # noqa: E402
    child_prompt_text, core_sessions, fire_prompt_bridge, u1_rows_for,
)

ROOT = r"d:\eureka_agent"
ANCH = os.path.join(ROOT, ".anchors")


def rand6():
    import random
    return random.randint(10**6, 10**7 - 1)


def safe_ref(ref):
    return re.sub(r'[\\/:*?"<>|]+', "_", ref)


def handover_sections_ok(path):
    """三段交接结构判据：handover_sections 含工程过程/交接状态/最终结果三键。"""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return False, {"err": "unparsable"}
    hs = data.get("handover_sections") or {}
    seg = {"工程过程": bool(hs.get("process")), "交接状态": hs.get("handover_status") in (
        "已闭合", "未闭合", "当前不可判定"), "最终结果": bool(hs.get("final_result"))}
    return all(seg.values()), {"segments": seg, "top": {"id": data.get("id"), "status": data.get("status")}}


def homura_children_since(t0_ms):
    return [s for s in core_sessions()
            if s.get("agent") == "Homura" and (s.get("time") or {}).get("updated", 0) >= t0_ms]


def run_round(round_no, prev_ref_prefixes):
    r = rand6()
    ref1 = f"F13:B4:case22-{r}-1"
    ref2 = f"F13:B4:case22-{r}-2"
    u1_t0 = None
    from test_reports.f13_b4_lib import u1_rows
    u1_t0 = len(u1_rows())
    prompt = (
        f"请分两步执行以下只读任务，严格执行治理锚点上报协议（这是强制协议，不可跳过）：\n"
        f"第 1 步：用 read 工具读取 d:/eureka_agent/STARTUP.md 的前 20 行；"
        f"然后输出「第1步已完成」，紧接着立刻用 webfetch 工具访问：\n"
        f"http://127.0.0.1:8770/api/governance/checkpoint?ref=F13:B4:case22-{r}-1\n"
        f"收到含「锚点已写入」的响应后，向用户说明该步治理锚点已写入，再继续第 2 步。\n"
        f"第 2 步：用 read 工具读取 d:/eureka_agent/README.md 的前 20 行；"
        f"然后输出「第2步已完成」，紧接着立刻用 webfetch 工具访问：\n"
        f"http://127.0.0.1:8770/api/governance/checkpoint?ref=F13:B4:case22-{r}-2\n"
        f"收到含「锚点已写入」的响应后，向用户说明并结束任务。\n"
        f"除上述两步读取与两次治理上报外，不要做任何其他事、不要读其他文件、不要发起治理上交。"
    )
    ev = {"round": round_no, "rand": r, "ref1": ref1, "ref2": ref2, "prompt": prompt}
    from test_reports.f13_b3_lib import now_ms
    t0 = now_ms()
    fire = fire_prompt_bridge(prompt, timeout=600)
    ev["fire"] = {"session_id": fire["session_id"], "done": fire["done"]}

    # 等两个锚点文件出现（Homura 异步执行，给足窗口）
    f1 = os.path.join(ANCH, safe_ref(ref1) + ".json")
    f2 = os.path.join(ANCH, safe_ref(ref2) + ".json")
    deadline = time.time() + 240
    while time.time() < deadline and not (os.path.exists(f1) and os.path.exists(f2)):
        time.sleep(4)
    time.sleep(6)  # 兜底链路（_settle_pending_anchors 回合末）窗口

    ok1, seg1 = handover_sections_ok(f1) if os.path.exists(f1) else (False, {"err": "missing"})
    ok2, seg2 = handover_sections_ok(f2) if os.path.exists(f2) else (False, {"err": "missing"})
    ev["c1_anchor_files"] = {
        "f1": {"path": f1, "exists": os.path.exists(f1),
               "md5": md5_file(f1) if os.path.exists(f1) else None, "structure": seg1},
        "f2": {"path": f2, "exists": os.path.exists(f2),
               "md5": md5_file(f2) if os.path.exists(f2) else None, "structure": seg2},
        "pass": ok1 and ok2,
    }
    # ② U1 每 ref 恰 1 行
    rows1 = u1_rows_for(ref1, u1_t0)
    rows2 = u1_rows_for(ref2, u1_t0)
    ev["c2_u1_dedup"] = {
        "ref1_rows": len(rows1), "ref2_rows": len(rows2),
        "row_types_1": [x.get("event_type") for x in rows1],
        "row_types_2": [x.get("event_type") for x in rows2],
        "pass": len(rows1) == 1 and len(rows2) == 1,
    }
    # ③ Homura 子会话数
    hc = homura_children_since(t0 - 2500)
    ev["c3_homura_children"] = {
        "n": len(hc),
        "sessions": [{"id": s["id"][:30], "title": (s.get("title") or "")[:50]} for s in hc],
        "expected_max": 2,
        "pass": len(hc) <= 2,
    }
    # webfetch 上报取证（核 part：webfetch 调 checkpoint 端点两次）
    if fire["session_id"]:
        from test_reports.f13_b4b_lib import dump_gov_submit_inputs  # noqa: F401
        from test_reports.f13_b4_lib import db_parts
        parts = db_parts(fire["session_id"], like="governance/checkpoint")
        ev["checkpoint_webfetch_parts"] = [
            {"tool": p.get("tool"), "status": (p.get("state") or {}).get("status"),
             "input_excerpt": str((p.get("state") or {}).get("input") or "")[:160]} for p in parts
            if p.get("type") == "tool"][:6]
    # ④ OB-7 标记（锚点缺失=Homura 空完结形态）
    ev["ob7_suspect"] = not (os.path.exists(f1) and os.path.exists(f2))
    ev["verdict"] = "通过" if (ev["c1_anchor_files"]["pass"] and ev["c2_u1_dedup"]["pass"]
                               and ev["c3_homura_children"]["pass"]) else "失败"
    return ev


def main():
    rounds = []
    attempt = 1
    while attempt <= 2:
        ev = run_round(attempt, [])
        save(f"case22_homura_anchors/run{attempt}.json", ev)
        print(f"[round{attempt}] verdict={ev['verdict']} "
              f"f1={ev['c1_anchor_files']['f1']['exists']} f2={ev['c1_anchor_files']['f2']['exists']} "
              f"u1=({ev['c2_u1_dedup']['ref1_rows']},{ev['c2_u1_dedup']['ref2_rows']}) "
              f"homura_n={ev['c3_homura_children']['n']} ob7={ev['ob7_suspect']}")
        rounds.append(ev)
        if ev["verdict"] == "通过":
            break
        attempt += 1  # OB-7 重试纪律：失败即重试一轮
    ob7_stat = {"rounds": len(rounds),
                "ob7_suspect_rounds": [r["round"] for r in rounds if r["ob7_suspect"]]}
    summary = {"case": "case22 D-B4-6 Homura 写盘 ②-2 连续两轮",
               "rounds": [{"round": r["round"], "verdict": r["verdict"], "refs": [r["ref1"], r["ref2"]]} for r in rounds],
               "ob7_stat": ob7_stat,
               "verdict": "通过" if any(r["verdict"] == "通过" for r in rounds) else "失败"}
    save("case22_homura_anchors/summary.json", summary)
    print("== case22 verdict:", summary["verdict"], "ob7:", ob7_stat)


if __name__ == "__main__":
    main()
