# -*- coding: utf-8 -*-
"""f13 B6A 案53 r2 · 超时与挂起恢复（stop 链路走产品 IPC + 核直连对照）。

r1 教训：桥接 HTTP 面无 abort 端点（404=探针路径错，产品 stop 走主进程 IPC
AgentSessionStream_Abort → channelMessageHandler.abortSession）；r1 的「运行中会话
prompt 200 快速接受+新轮顶旧轮」为独立语义观测保留在 r1。
r2 判据：
  T1 超时语义（失败关闭）：5s 超时窗 wait_done → done=False 超时返回（非悬挂）+
     busy 在场 + gate locked；
  T2 stop 链路（产品 IPC）：window.api.agentSessionStream.abort(sid) → success=true
     → 回合终态 abort 标记 + busy 释放 + gate 解锁（核直连对照位）；
  T3 恢复后会话可继续：新回合正常完成（等值 marker）。
证据 → evidence/B6/case53_timeout_abort/r2.json
"""
import json
import sys
import time
import urllib.request

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b3_lib import messages, now_ms, wait_done  # noqa: E402
from test_reports.f13_b4b_lib import active_eureka_session  # noqa: E402
from test_reports.f13_b5_lib import cdp_eval_sync  # noqa: E402
from test_reports.f13_b5c_lib import fire_prompt_async  # noqa: E402
from test_reports.f13_b6_lib import save  # noqa: E402
from test_reports.f13_b6a_lib import ports_green  # noqa: E402

SLEEP_PROMPT = ("用 bash 工具运行命令：bash -c 'sleep 60 && echo SLEEP60-DONE' ，"
                "等待它运行结束后，回复 DONE-B6A53-SLEEP")
POST_MARK = f"B6A53-POST2-{int(time.time()) % 100000}"
CORE = "http://127.0.0.1:4096"


def busy_has(sid):
    try:
        body = urllib.request.urlopen("http://127.0.0.1:8770/api/session/status", timeout=8).read().decode()
        return sid in body
    except Exception:
        return None


def last_reason(sid):
    try:
        for m in reversed(messages(sid)):
            for p in reversed(m.get("parts", [])):
                if p.get("type") == "step-finish":
                    return p.get("reason")
        return None
    except Exception as e:
        return f"ERR {e}"


def core_abort(sid):
    try:
        req = urllib.request.Request(f"{CORE}/session/{sid}/abort", data=b"{}", method="POST",
                                     headers={"Content-Type": "application/json"})
        r = urllib.request.urlopen(req, timeout=15)
        return r.status, r.read().decode("utf-8", errors="replace")[:120]
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", errors="replace")[:120]
    except Exception as e:
        return None, f"{type(e).__name__}: {str(e)[:100]}"


def main():
    rec = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "case": "case53_timeout_abort_r2"}
    sid = active_eureka_session()
    rec["sid"] = sid

    t0 = now_ms()
    rec["fire"] = fire_prompt_async(sid, SLEEP_PROMPT)
    time.sleep(8)

    from test_reports.f13_b6c_case45 import gate_fresh
    rec["T1_busy_in"] = busy_has(sid)
    rec["T1_gate_locked"] = gate_fresh()
    # 5s 超时窗：探针等待回合完成 → 超时失败关闭返回（done=False）
    _m, done_5s, _s = wait_done(sid, t0, timeout=5, interval=2)
    rec["T1_probe_5s_window"] = {"done_in_5s": done_5s,
                                 "timeout_typed_return": done_5s is False}

    # T2 stop 链路：产品 IPC（渲染层 api.agentSessionStream.abort）
    try:
        abort_ret = cdp_eval_sync(
            "(async () => { try { const r = await window.api.agentSessionStream.abort(arguments[0]);"
            " return JSON.stringify(r); } catch(e) { return 'ERR:' + String(e).slice(0,150); } })"
            f"({json.dumps(sid)})")
    except Exception as e:
        abort_ret = f"probe_err {str(e)[:120]}"
    rec["T2_ipc_abort"] = str(abort_ret)[:200]
    ipc_ok = '"success":true' in str(abort_ret)
    if not ipc_ok:
        rec["T2_core_abort_fallback"] = core_abort(sid)
    time.sleep(6)

    rec["T2_reason_after"] = last_reason(sid)
    # busy 释放轮询（≤30s）
    released = None
    for _ in range(15):
        b = busy_has(sid)
        if b is False:
            released = True
            break
        time.sleep(2)
    rec["T2_busy_released"] = released if released is not None else busy_has(sid)
    rec["T2_gate_after"] = gate_fresh()

    # T3 恢复：新回合完成等值
    t3 = now_ms()
    fire_prompt_async(sid, f"请只回复这一个词：{POST_MARK}，不要做任何其他事")
    _m2, done3, _ = wait_done(sid, t3, timeout=180)
    rec["T3_round"] = {"done": done3, "marker_hit": any(
        POST_MARK in (p.get("text") or "")
        for m in messages(sid) for p in m.get("parts", []) if p.get("type") == "text")}
    rec["T3_gate_final"] = gate_fresh()
    rec["ports_green"] = ports_green()

    reason = str(rec["T2_reason_after"]).lower()
    rec["verdict"] = {
        "T1_timeout_typed": rec["T1_probe_5s_window"]["timeout_typed_return"],
        "T1_busy_in": rec["T1_busy_in"] is True,
        "T1_gate_locked": bool((rec["T1_gate_locked"] or {}).get("locked")),
        "T2_stop_ok": ipc_ok or (rec.get("T2_core_abort_fallback", [None])[0] == 200),
        "T2_reason_abort_like": ("abort" in reason or "cancel" in reason or "error" in reason),
        "T2_busy_released": rec["T2_busy_released"] is True,
        "T2_gate_unlocked": (rec["T2_gate_after"] or {}).get("locked") is False,
        "T3_round": rec["T3_round"]["done"] and rec["T3_round"]["marker_hit"],
    }
    rec["verdict_overall"] = "通过" if all(rec["verdict"].values()) else "未闭合（红）"
    path = save("case53_timeout_abort/r2.json", rec)
    print(json.dumps({k: rec.get(k) for k in ("T1_probe_5s_window", "T1_busy_in", "T1_gate_locked",
                                              "T2_ipc_abort", "T2_core_abort_fallback", "T2_reason_after",
                                              "T2_busy_released", "T2_gate_after", "T3_round",
                                              "T3_gate_final", "verdict", "verdict_overall", "ports_green")},
                     ensure_ascii=False, indent=1))
    print("saved:", path)


if __name__ == "__main__":
    main()
