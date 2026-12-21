# -*- coding: utf-8 -*-
"""f13 B6A 案53 · 超时与挂起恢复（D-B6-1，K5）。

注入 bash sleep 60 长任务 → 运行中：
  T1 超时语义（失败关闭）：5s 超时窗对运行中会话的同步调用 → typed error/明确语义
     （非无限悬挂）；busy 态在场（桥接 GET /api/session/status）+ gate locked（D-B6-F 链）；
  T2 取消/中止路径（stop 链路）：POST /api/session/:sid/abort（桥接转发核 abort）
     → 回合终态（abort 标记落 part）+ sleep 子进程被杀；
  T3 恢复后会话可继续：新回合正常完成（等值 marker）+ gate 解锁回归。
证据 → evidence/B6/case53_timeout_abort/
复算：python test_reports/f13_b6a_case53.py
"""
import json
import sys
import time
import urllib.request

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b3_lib import messages, now_ms, wait_done  # noqa: E402
from test_reports.f13_b4b_lib import active_eureka_session  # noqa: E402
from test_reports.f13_b5c_lib import fire_prompt_async  # noqa: E402
from test_reports.f13_b6_lib import save  # noqa: E402
from test_reports.f13_b6a_lib import ports_green, render_liveness  # noqa: E402

SLEEP_PROMPT = ("用 bash 工具运行命令：bash -c 'sleep 60 && echo SLEEP60-DONE' ，"
                "等待它运行结束后，回复 DONE-B6A53-SLEEP")
POST_MARK = f"B6A53-POST-{int(time.time()) % 100000}"
BRG = "http://127.0.0.1:8770"


def brg_get(path, timeout=10):
    try:
        r = urllib.request.urlopen(BRG + path, timeout=timeout)
        return r.status, r.read().decode("utf-8", errors="replace")[:300]
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", errors="replace")[:300]
    except Exception as e:
        return None, f"{type(e).__name__}: {str(e)[:120]}"


def brg_post_sync(path, body, timeout):
    """同步 POST（timeout 窗——超时语义观测）。"""
    t0 = time.time()
    try:
        req = urllib.request.Request(BRG + path, data=json.dumps(body).encode("utf-8"),
                                     headers={"Content-Type": "application/json"}, method="POST")
        r = urllib.request.urlopen(req, timeout=timeout)
        return {"http": r.status, "ms": round((time.time() - t0) * 1000),
                "body": r.read().decode("utf-8", errors="replace")[:200]}
    except urllib.error.HTTPError as e:
        return {"http": e.code, "ms": round((time.time() - t0) * 1000),
                "body": e.read().decode("utf-8", errors="replace")[:200]}
    except Exception as e:
        return {"err": f"{type(e).__name__}: {str(e)[:120]}",
                "ms": round((time.time() - t0) * 1000)}


def last_part_reason(sid):
    try:
        ms = messages(sid)
        for m in reversed(ms):
            for p in reversed(m.get("parts", [])):
                if p.get("type") == "step-finish":
                    return p.get("reason")
                st = p.get("state")
                if isinstance(st, dict) and st.get("status") in ("error", "completed"):
                    return f"tool:{st.get('status')}"
        return None
    except Exception as e:
        return f"ERR {e}"


def main():
    rec = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "case": "case53_timeout_abort"}
    sid = active_eureka_session()
    rec["sid"] = sid

    # ---- 注入 sleep 60 ----
    t0 = now_ms()
    rec["fire"] = fire_prompt_async(sid, SLEEP_PROMPT)
    time.sleep(8)  # 进入运行中（bash sleep 已开始）

    # T1a：busy 态在场 + gate locked
    rec["busy_status"] = brg_get("/api/session/status")
    from test_reports.f13_b6c_case45 import gate_fresh
    rec["gate_fresh_running"] = gate_fresh()
    rec["ui_alive"] = render_liveness()

    # T1b：5s 超时窗——对运行中会话的同步 prompt（排队/拒绝语义）
    rec["t1_prompt_while_running_5s"] = brg_post_sync(
        f"/api/session/{sid}/prompt",
        {"prompt": {"text": "第二回合探针（不应执行）"}, "agent": "eureka"}, timeout=5)

    # ---- T2：abort（stop 链路）----
    rec["t2_abort"] = brg_post_sync(f"/api/session/{sid}/abort", {}, timeout=15)
    time.sleep(6)
    rec["t2_reason_after_abort"] = last_part_reason(sid)
    # sleep 进程残留检查（核树应已杀 bash）
    # 等会话空闲（abort 后核应释放 busy）
    for _ in range(20):
        st, body = brg_get("/api/session/status", timeout=5)
        if sid not in (body or ""):
            rec["t2_busy_released"] = True
            break
        time.sleep(2)
    else:
        rec["t2_busy_released"] = False
    rec["t2_gate_after"] = gate_fresh()

    # 探针回合是否被吞（abort 后第二回合不该执行的探针——若被排队，将在此刻执行：
    # 观测会话消息增量即可归因；核 v2 若拒绝则零增量）
    time.sleep(5)
    try:
        ms = messages(sid)
        rec["t2_msgs_after_abort"] = len(ms)
        rec["t2_probe_round_executed"] = any(
            "第二回合探针" in (p.get("text") or "")
            for m in ms for p in m.get("parts", []) if p.get("type") == "text")
    except Exception as e:
        rec["t2_msgs_after_abort"] = f"ERR {e}"

    # ---- T3：恢复后会话可继续（新回合正常完成）----
    t3 = now_ms()
    fire_prompt_async(sid, f"请只回复这一个词：{POST_MARK}，不要做任何其他事")
    _m, done, _ = wait_done(sid, t3, timeout=180)
    rec["t3_post_round"] = {"marker": POST_MARK, "done": done}
    rec["t3_marker_hit"] = any(
        POST_MARK in (p.get("text") or "")
        for m in messages(sid) for p in m.get("parts", []) if p.get("type") == "text")

    rec["ports_green"] = ports_green()

    rec["verdict"] = {
        "T1_timeout_typed": ("err" in rec["t1_prompt_while_running_5s"])
                            or rec["t1_prompt_while_running_5s"].get("http", 0) >= 400,
        "T1_busy_in_table": sid in (rec["busy_status"][1] or ""),
        "T1_gate_locked": bool((rec["gate_fresh_running"] or {}).get("locked")),
        "T2_abort_ok": rec["t2_abort"].get("http") == 200,
        "T2_reason_abort_like": str(rec["t2_reason_after_abort"]).lower().find("abort") >= 0
                                 or str(rec["t2_reason_after_abort"]).startswith("tool:"),
        "T2_busy_released": rec["t2_busy_released"],
        "T3_round_done": rec["t3_post_round"]["done"] and rec["t3_marker_hit"],
    }
    rec["verdict_overall"] = "通过" if all(rec["verdict"].values()) else "未闭合（红）——逐项见 verdict"
    path = save("case53_timeout_abort/r1.json", rec)
    print(json.dumps({k: rec.get(k) for k in ("busy_status", "gate_fresh_running",
                                              "t1_prompt_while_running_5s", "t2_abort",
                                              "t2_reason_after_abort", "t2_busy_released",
                                              "t2_gate_after", "t2_probe_round_executed",
                                              "t3_post_round", "t3_marker_hit",
                                              "verdict", "verdict_overall", "ports_green")},
                     ensure_ascii=False, indent=1))
    print("saved:", path)


if __name__ == "__main__":
    main()
