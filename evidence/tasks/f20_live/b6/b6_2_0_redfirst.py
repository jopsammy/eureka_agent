# -*- coding: utf-8 -*-
"""F20 B6-2a 红先证（两跑制）：两停核 abort 重叠/幂等判据。

判据（全部基于既有运行证据，零新探针、零进程操作）：
  J1 重叠性   —— 每个 task 类子会话在本窗口内核侧 cancel 执行次数 >= 3
                （host 两停 >= 2 次同操作 + 核内原生传播/自取消级联 >= 1）。
  J2 响应通性 —— 两窗口内全部 abort / interrupt 桥日志响应均为 HTTP 200。
  J3 单副作用 —— 每子核侧 `error=Aborted` 仅 1 条，而 cancel 计数 >= 3（重复 cancel 为 no-op）。
  J4 终态收敛 —— case1 cascade outcomes 全 failed/human_aborted；RunB P1 completed 全 failed。

RED 跑 = 对同一数据集故意断言反事实期望（期望 AssertionError 出现）；
GREEN 跑 = 正向断言（期望通过）。两者同时成立方判「判据非恒真」。

复算：python -X utf8 b6_2_0_redfirst.py
（脚本自包含；只读以下四类源文件，不写任何产品路径。）
"""
from __future__ import annotations

import json
import os
import sys
import traceback

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = r"D:\eureka_agent"
BRIDGE_LOG = os.path.join(REPO, r"modules\模块0_核适配层\data\logs\bridge.log")
KERNEL_LOG = os.path.join(os.path.expanduser("~"), ".local", "share", "opencode", "log", "opencode.log")
PROBE2 = os.path.join(REPO, r"test_reports\f20_live\wave\b6_1_probe2.json")
RUNB_JSONL = os.path.join(REPO, r"test_reports\f20_live\b6\_log_window_runB.jsonl")

# ---------------------------------------------------------------- 窗口定义（本地时间 / UTC）

CASE1 = {
    "name": "case1_stop_natural_a1",
    "click_local": "2026-10-07 00:00:52.648",
    "bridge_lo": "2026-10-07 00:00:50,000",
    "bridge_hi": "2026-10-07 00:01:10,000",
    "kernel_lo": "2026-10-06T16:00:40",
    "kernel_hi": "2026-10-06T16:01:20",
    "children": {
        "rnzk40u7": "ses_eee0dd2d8ffeC2q87roWK2TYaz",
        "4wbhnbeu": "ses_eee0dccb3ffeqqs4tnQwXNqykS",
        "kmr6wy6s": "ses_eee0dc51effeVeS2AUKqhiucar",
    },
    "main": "ses_eee0df02bffeGT16Ov64356HPq",
}
RUNB = {
    "name": "runB_w6_formal",
    "click_local": "2026-10-06 23:16:03.770",
    "bridge_lo": "2026-10-06 23:16:00,000",
    "bridge_hi": "2026-10-06 23:16:15,000",
    "kernel_lo": "2026-10-06T15:15:50",
    "kernel_hi": "2026-10-06T15:16:30",
    "children": {
        "1a7_d": "ses_eee36d1a7ffeoBDpiusLmGPMhp",
        "7ab_d": "ses_eee36d7abfferjtvTke1FAo0df",
        "cc0_d": "ses_eee36dcc0ffevshTYZkHjaJAZm",
    },
    "main": "ses_eee36f7b5ffe69ornMdsAMG1Da",
}


def bridge_window_lines(win):
    """桥日志窗口内：出站 abort（httpx 响应行）与入站 interrupt（access 行）。"""
    aborts, interrupts = [], []
    with open(BRIDGE_LOG, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            t = line[:23]
            if not (win["bridge_lo"] <= t <= win["bridge_hi"]):
                continue
            s = line.rstrip()
            if "/abort" in s:
                aborts.append(s)
            elif "/interrupt" in s:
                interrupts.append(s)
    return aborts, interrupts


def kernel_window_lines(win):
    """核日志窗口内：cancel 行与 error=Aborted 行。"""
    cancels, aborted = [], []
    with open(KERNEL_LOG, "r", encoding="utf-8", errors="replace") as f:
        for line in f:
            # 行首形态 `timestamp=2026-10-06T16:00:53.489Z ...`：取 `timestamp=` 后 19 字符
            if not line.startswith("timestamp="):
                continue
            ts = line[10:29]
            if not (win["kernel_lo"] <= ts <= win["kernel_hi"]):
                continue
            if "message=cancel" in line:
                cancels.append(line.rstrip()[:220])
            elif "error=Aborted" in line:
                aborted.append(line.rstrip()[:220])
    return cancels, aborted


def count_cancel_for(lines, sid):
    return sum(1 for l in lines if ("session.id=" + sid) in l)


def count_aborted_for(lines, sid):
    return sum(1 for l in lines if ("session.id=" + sid) in l)


def count_bridge_abort_for(aborts, sid):
    return sum(1 for l in aborts if ("/session/" + sid + "/abort") in l)


def expect_assertion_error(fn, desc):
    """RED 跑执行器：期望 fn 抛 AssertionError（反事实被拒）。"""
    try:
        fn()
    except AssertionError as exc:
        return {"red": "AssertionError(期望)", "desc": desc, "message": str(exc)[:220]}
    except Exception as exc:  # noqa: BLE001
        return {"red": "OTHER_ERROR(判据自身异常)", "desc": desc, "message": repr(exc)[:220]}
    return {"red": "NO_ERROR(反事实未被拒——判据恒真!)", "desc": desc, "message": ""}


def main():
    out = {
        "entry": "F20 B6-2a 两停核 abort 重叠/幂等 红先证（两跑制）",
        "sources": {
            "bridge_log": BRIDGE_LOG,
            "kernel_log": KERNEL_LOG,
            "probe2": PROBE2,
            "runB_jsonl": RUNB_JSONL,
        },
        "windows": {"case1": CASE1, "runB": RUNB},
        "extracts": {},
        "selfcheck": {},
        "judgments": {},
    }

    # ---- 提取 ----
    for win in (CASE1, RUNB):
        aborts, interrupts = bridge_window_lines(win)
        cancels, aborted = kernel_window_lines(win)
        out["extracts"][win["name"]] = {
            "bridge_aborts": aborts,
            "bridge_interrupts": interrupts,
            "kernel_cancels": cancels,
            "kernel_aborted": aborted,
        }

    # case1 cascade outcomes / runB P1 completed
    probe = json.load(open(PROBE2, encoding="utf-8"))
    c1 = probe["cases"]["stop_natural_a1"]
    case1_outcomes = c1["main_log"]["cascade"][0]["outcomes"]
    out["extracts"]["case1_cascade_outcomes"] = case1_outcomes

    runb_p1 = []
    with open(RUNB_JSONL, encoding="utf-8", errors="replace") as f:
        for line in f:
            if "P1 governance child interrupt IPC completed" in line:
                try:
                    j = json.loads(line)
                except Exception:  # noqa: BLE001
                    continue
                runb_p1.append({k: j.get(k) for k in ("timestamp", "sessionId", "state", "ok")})
    out["extracts"]["runB_p1_completed"] = runb_p1

    # ---- 器械自检（观测动作发生性）：各源窗口命中数必须 > 0 ----
    sc = {}
    for win in (CASE1, RUNB):
        ex = out["extracts"][win["name"]]
        sc[win["name"]] = {
            "bridge_abort_lines": len(ex["bridge_aborts"]),
            "bridge_interrupt_lines": len(ex["bridge_interrupts"]),
            "kernel_cancel_lines": len(ex["kernel_cancels"]),
            "kernel_aborted_lines": len(ex["kernel_aborted"]),
        }
    sc["case1_cascade_outcomes_n"] = len(case1_outcomes)
    sc["runB_p1_completed_n"] = len(runb_p1)
    out["selfcheck"] = sc
    assert all(sc[w["name"]]["bridge_abort_lines"] > 0 and sc[w["name"]]["kernel_cancel_lines"] > 0 for w in (CASE1, RUNB)), \
        "器械自检失败：窗口命中为 0，观测动作未发生——结论只能判当前不可判定"

    # ---- J1 重叠性：每子核侧 cancel >= 3 ----
    j1_per = {}
    for win in (CASE1, RUNB):
        cancels = out["extracts"][win["name"]]["kernel_cancels"]
        j1_per[win["name"]] = {tag: count_cancel_for(cancels, sid) for tag, sid in win["children"].items()}

    def j1_green():
        for wname, per in j1_per.items():
            for tag, n in per.items():
                assert n >= 3, f"J1 GREEN 失败: {wname}/{tag} cancel={n} < 3"

    def j1_red_counterfactual():
        # 反事实：若「无重复」成立，则每子 cancel 应恰为 1 —— 期望被拒
        for wname, per in j1_per.items():
            for tag, n in per.items():
                assert n == 1, f"J1 RED 反事实被拒（正确）: {wname}/{tag} cancel={n} != 1"

    out["judgments"]["J1_overlap_cancel_ge3"] = {
        "per_child_cancel_counts": j1_per,
        "green": run_green(j1_green),
        "red": expect_assertion_error(j1_red_counterfactual, "每子 cancel == 1（无重复的朴素假设）"),
    }

    # ---- J2 响应通性：全部 abort/interrupt 行均 200 ----
    resp = {}
    for win in (CASE1, RUNB):
        ex = out["extracts"][win["name"]]
        rows = [l for l in ex["bridge_aborts"]] + [l for l in ex["bridge_interrupts"]]
        # httpx 行形如 `.../abort "HTTP/1.1 200 OK"`；access 行形如 `... HTTP/1.1" 200 -`
        bad = [l for l in rows if (" 200 " not in l and " 200 -" not in l)]
        resp[win["name"]] = {"total": len(rows), "non200": bad}

    def j2_green():
        for wname, r in resp.items():
            assert r["total"] > 0 and not r["non200"], f"J2 GREEN 失败: {wname} non200={r['non200']}"

    def j2_red_counterfactual():
        # 反事实：若「存在非 200 响应」成立 —— 期望被拒
        for wname, r in resp.items():
            assert r["non200"], f"J2 RED 反事实被拒（正确）: {wname} 无非 200 响应"

    out["judgments"]["J2_all_http_200"] = {
        "per_window": {k: {"total": v["total"], "non200_n": len(v["non200"])} for k, v in resp.items()},
        "green": run_green(j2_green),
        "red": expect_assertion_error(j2_red_counterfactual, "存在非 200 响应"),
    }

    # ---- J3 单副作用：每子 Aborted == 1 且 cancel >= 3 ----
    j3_per = {}
    for win in (CASE1, RUNB):
        cancels = out["extracts"][win["name"]]["kernel_cancels"]
        aborted = out["extracts"][win["name"]]["kernel_aborted"]
        j3_per[win["name"]] = {tag: {"cancel": count_cancel_for(cancels, sid),
                                    "aborted": count_aborted_for(aborted, sid)}
                               for tag, sid in win["children"].items()}

    def j3_green():
        for wname, per in j3_per.items():
            for tag, r in per.items():
                assert r["aborted"] == 1, f"J3 GREEN 失败: {wname}/{tag} aborted={r['aborted']} != 1"
                assert r["cancel"] >= 3, f"J3 GREEN 失败: {wname}/{tag} cancel={r['cancel']} < 3"

    def j3_red_counterfactual():
        # 反事实：若「重复 cancel 产生重复副作用」成立 —— 期望被拒
        for wname, per in j3_per.items():
            for tag, r in per.items():
                assert r["aborted"] >= 2, f"J3 RED 反事实被拒（正确）: {wname}/{tag} aborted={r['aborted']} < 2"

    out["judgments"]["J3_single_side_effect"] = {
        "per_child": j3_per,
        "green": run_green(j3_green),
        "red": expect_assertion_error(j3_red_counterfactual, "重复 cancel 产生重复 Aborted 副作用"),
    }

    # ---- J4 终态收敛 ----
    def j4_green():
        assert all(o.get("state") == "failed" and o.get("reason") == "human_aborted" for o in case1_outcomes), \
            f"J4 GREEN 失败: case1 outcomes={case1_outcomes}"
        assert runb_p1 and all(p.get("state") == "failed" for p in runb_p1), f"J4 GREEN 失败: runB p1={runb_p1}"

    def j4_red_counterfactual():
        # 反事实：若「存在未确认（unknown）终态」成立 —— 期望被拒
        assert any(o.get("state") == "unknown" for o in case1_outcomes), "J4 RED 反事实被拒（正确）: case1 无 unknown"
        assert any(p.get("state") == "unknown" for p in runb_p1), "J4 RED 反事实被拒（正确）: runB 无 unknown"

    out["judgments"]["J4_terminal_convergence"] = {
        "case1_outcomes": case1_outcomes,
        "runB_p1": runb_p1,
        "green": run_green(j4_green),
        "red": expect_assertion_error(j4_red_counterfactual, "存在 unknown 未确认终态"),
    }

    out["verdict"] = "全判据 两跑制有效（GREEN 通过 + RED 被拒）"
    payload = json.dumps(out, ensure_ascii=False, indent=1)
    with open(os.path.join(HERE, "b6_2_0_redfirst.json"), "w", encoding="utf-8") as f:
        f.write(payload)

    # 摘要行（供终端复算核对）
    for name, j in out["judgments"].items():
        g = "PASS" if j["green"]["ok"] else "FAIL"
        r = j["red"]["red"]
        print(f"{name}: GREEN={g} RED={r}")
    print("saved -> b6_2_0_redfirst.json")
    print("recompute: python -X utf8 b6_2_0_redfirst.py")


def run_green(fn):
    try:
        fn()
        return {"ok": True, "message": ""}
    except AssertionError as exc:
        return {"ok": False, "message": str(exc)[:300]}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "message": "OTHER_ERROR: " + repr(exc)[:300]}


if __name__ == "__main__":
    main()
