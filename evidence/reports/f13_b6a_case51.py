# -*- coding: utf-8 -*-
"""f13 B6A 案51 · 杀桥恢复（D-B6-1，K5）+ D-B6-C 归因窗口。

回合运行中杀桥（8770 owner 单进程精确杀）→ Cherry 侧 GetHistory 失败呈现（经桥——
失败语义明确非静默）→ STARTUP §四 规程复起桥（PYTHONPATH 纪律）→ 恢复判据：
  R1 checkpoint 健康检查 ok
  R2 历史会话拉取恢复（等值：某历史会话消息数 kill 前后一致）
  R3 治理 ask 链恢复可用（一次 anchor submit→awaiting→reply deny 200）
  R4 D-B6-C 归因窗口：桥死/恢复窗内 trace/terminal 帧管道行为——bash 真跑时帧
     增量基线对照（新鲜世界线 vs 桥死窗）→ 采集链断点定位
证据 → evidence/B6/case51_killbridge/
复算：python test_reports/f13_b6a_case51.py
"""
import io
import json
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b3_lib import now_ms, wait_done  # noqa: E402
from test_reports.f13_b4b_lib import active_eureka_session, reply, status, submit_direct  # noqa: E402
from test_reports.f13_b5c_lib import env_anchor, fire_prompt_async, v3_reload  # noqa: E402
from test_reports.f13_b6_lib import panel_snap, save  # noqa: E402
from test_reports.f13_b6a_lib import (  # noqa: E402
    brg_checkpoint, gov_diff, kill_bridge, ledger_n, msg_count, msg_blob_marker,
    ports_green, recon3, restart_bridge, u1_n)

SH = "d:/eureka_agent/sandbox/b6a_case50_run.sh"  # 复用 20s 分步脚本
BASH_PROMPT = "用 bash 工具运行命令：bash {sh} ，等待它运行结束后，回复 DONE-B6A51-{tag}"
DEV_LOG = r"d:\eureka_agent\test_reports\start_dev_latest.log"


def trace_observables():
    s = panel_snap()
    return {"timelineItems": s.get("timelineItems"), "xtermTextLen": s.get("xtermTextLen"),
            "xtermRows": s.get("xtermRows"), "ts": time.time()}


def bash_round_and_sample(sid, tag, sample_s=26, interval=3):
    """bash 真跑一轮 + 期间持续采样帧面（时间线/xterm 增量）。返回 (fire, samples, done)。"""
    t0 = now_ms()
    fire = fire_prompt_async(sid, BASH_PROMPT.format(sh=SH, tag=tag))
    samples = []
    deadline = time.time() + sample_s
    while time.time() < deadline:
        samples.append(trace_observables())
        time.sleep(interval)
    _msgs, done, _ = wait_done(sid, t0, timeout=180)
    samples.append(trace_observables())
    return fire, samples, done


def frames_delta(samples):
    a, b = samples[0], samples[-1]
    return {"timeline_delta": (b["timelineItems"] or 0) - (a["timelineItems"] or 0),
            "xterm_delta": (b["xtermTextLen"] or 0) - (a["xtermTextLen"] or 0),
            "timeline_first_last": [a["timelineItems"], b["timelineItems"]],
            "xterm_first_last": [a["xtermTextLen"], b["xtermTextLen"]]}


def dev_log_window(t0_line_hint=None, keys=("GetHistory", "8770", "bridge", "ECONNREFUSED", "fetch failed")):
    """dev 代理日志尾部窗内错误行（GetHistory 失败呈现取证）。"""
    try:
        with open(DEV_LOG, encoding="utf-8", errors="replace") as f:
            lines = f.readlines()[-4000:]
        hits = [l.strip()[:220] for l in lines
                if any(k in l for k in keys) and ("ERROR" in l or "Error" in l or "error" in l)]
        return hits[-15:]
    except Exception as e:
        return [f"ERR {e}"]


def hist_probe_via_renderer(marker=None):
    """桥死时渲染层拉历史失败呈现：reload 触发 GetHistory（经桥）→ 错误/空态采样。"""
    r = v3_reload(settle_s=7)
    time.sleep(3)
    from test_reports.f13_b6a_lib import render_liveness
    dom = render_liveness()
    return {"reload": r, "dom_after": dom}


def main():
    rec = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "case": "case51_killbridge"}
    sid = active_eureka_session()
    rec["sid"] = sid
    u1_0, led_0 = u1_n(), ledger_n()

    # ---- 基线窗（桥活） ----
    rec["baseline_checkpoint"] = brg_checkpoint()
    # 历史会话锚：挑一个非当前会话的稳定历史会话（消息数等值判据）
    from test_reports.f13_b3_lib import sessions
    hist_sid = None
    for s in sorted(sessions(), key=lambda x: (x.get("time") or {}).get("updated", 0), reverse=True):
        if s.get("id") != sid:
            hist_sid = s["id"]
            break
    rec["hist_sid"] = hist_sid
    rec["hist_msgs_before"] = msg_count(hist_sid)

    # bash 基线轮（D-B6-C 对照面：新鲜世界线帧增量）
    fire, samples, done = bash_round_and_sample(sid, "BASE")
    rec["baseline_bash"] = {"fire": fire, "done": done, "frames": frames_delta(samples),
                            "samples_head_tail": [samples[0], samples[-1]]}
    rec["baseline_recon"] = recon3("c51-baseline")

    # ---- 杀桥（回合运行中）----
    t_kill = now_ms()
    fire2 = fire_prompt_async(sid, BASH_PROMPT.format(sh=SH, tag="KILL"))
    rec["fire_kill_round"] = fire2
    time.sleep(4)
    rec["kill"] = kill_bridge()
    # 桥死窗观测：帧面采样 + 渲染层历史拉取失败呈现
    rec["fault_bash_frames"] = None  # kill 轮的帧观测（下）
    samples2 = [trace_observables()]
    time.sleep(20)
    samples2.append(trace_observables())
    rec["fault_frames_during_dead"] = frames_delta(samples2)
    rec["fault_hist_probe"] = hist_probe_via_renderer()
    rec["fault_log_lines"] = dev_log_window()
    rec["fault_recon"] = recon3("c51-fault")
    _msgs, kill_done, _ = wait_done(sid, t_kill, timeout=180)
    rec["kill_round_done"] = kill_done  # 核侧回合不受桥死影响（桥只是中转——核直接跑）

    # ---- 复起桥（STARTUP §四 规程）----
    rec["revive"] = restart_bridge()

    # ---- 恢复判据 ----
    rec["R1_checkpoint"] = brg_checkpoint()
    rec["R2_hist_msgs_after"] = msg_count(hist_sid)
    rec["R2_equal"] = rec["R2_hist_msgs_after"] == rec["hist_msgs_before"]

    # R3：治理 ask 链（anchor deny 快速链——不派发执行）
    sub = f"f13b6a-c51-ask-{int(time.time()) % 10000000}"
    env = env_anchor(sub, sid, "f13-b6a-c51-anchor", "案51 杀桥恢复后治理 ask 链可用性复验",
                     "D-B6-1 故障注入：桥恢复后 submit→awaiting→reply 链路闭合")
    env["evidence_refs"] = ["evidence/B6/case51_killbridge/r1.json"]
    rec["R3_submit"] = str(submit_direct(env))[:150]
    from test_reports.f13_b4b_lib import poll_status
    ok_wait, proj = poll_status(sub, lambda p: p.get("status") == "awaiting_human", timeout=60, interval=2)
    rec["R3_awaiting_seen"] = ok_wait
    rec["R3_reply"] = str(reply(sub, "deny", "f13 B6A 案51 恢复复验 deny 收口（不派发）"))[:150]
    ok_rej, proj_fin = poll_status(sub, lambda p: p.get("status") == "rejected", timeout=90, interval=2)
    rec["R3_rejected_seen"] = ok_rej
    rec["R3_final_status"] = (proj_fin or {}).get("status")

    # R4：恢复窗 bash 轮（帧管道恢复观测 + D-B6-C 对照）
    fire3, samples3, done3 = bash_round_and_sample(sid, "REC")
    rec["recovered_bash"] = {"fire": fire3, "done": done3, "frames": frames_delta(samples3)}

    rec["R4_db6c_attribution"] = {
        "baseline_frames": rec["baseline_bash"]["frames"],
        "fault_frames": rec["fault_frames_during_dead"],
        "recovered_frames": rec["recovered_bash"]["frames"],
        "note": "D-B6-C 归因判读见案卷（三窗对照）",
    }

    d = gov_diff(u1_0, led_0, needle="f13b6a")
    rec["govdiff"] = d
    rec["recon_recovered"] = recon3("c51-recovered")
    rec["ports_green"] = ports_green()

    j = {
        "R1": bool(rec["R1_checkpoint"][0]),
        "R2": rec["R2_equal"],
        "R3": rec["R3_awaiting_seen"] and rec["R3_rejected_seen"],
    }
    rec["verdict"] = j
    rec["verdict_overall"] = "通过" if all(j.values()) else "未闭合（红）"
    path = save("case51_killbridge/r1.json", rec)
    print(json.dumps({"sid": sid, "kill": rec["kill"], "revive_ready_s": (rec["revive"] or {}).get("ready_s"),
                      "verdict": rec["verdict"], "overall": rec["verdict_overall"],
                      "frames": {"base": rec["baseline_bash"]["frames"],
                                 "fault": rec["fault_frames_during_dead"],
                                 "rec": rec["recovered_bash"]["frames"]},
                      "hist": [rec["hist_msgs_before"], rec["R2_hist_msgs_after"]],
                      "R3": {k: rec.get(k) for k in ("R3_awaiting_seen", "R3_reply", "R3_final_status")},
                      "fault_log": rec["fault_log_lines"][-4:],
                      "govdiff": {k: d[k] for k in ("u1_new", "led_new", "led_new_subs")},
                      "ports": rec["ports_green"]}, ensure_ascii=False, indent=1))
    print("saved:", path)


if __name__ == "__main__":
    main()
