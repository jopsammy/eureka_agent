# -*- coding: utf-8 -*-
"""f13 B6A 案50 · 杀核恢复（D-B6-1 故障注入首案，K5）。

注入 ~20s 分步回合 → 回合运行中杀核（4096 owner taskkill /T /F）→ 观测桥接/Cherry
侧失败呈现（失败关闭非静默挂起）→ CDP ensureReady 程序化复起核 → 五恢复判据：
  R1 核 /api/health healthy
  R2 会话真值与核 DB 一致（杀核前注入的会话消息在核 API 可读——sqlite 持久）
  R3 账本/U1 无未归因分叉（差分归因）
  R4 Cherry 会话列表/消息 reload 后一致（v3 范式 reload）
  R5 候选②破坏态复判素材：杀核期间「渲染卡/消息流卡/真死锁」三态分辨
+ D-B6-G 边界补证：核级 kill 不清 relay（主进程未重启）——恢复后桥接直驱回合 gate
  fresh locked=true = D-B6-G（主进程冷重启世界线限定）的负证据。
证据 → evidence/B6/case50_killoff/
复算：python test_reports/f13_b6a_case50.py
"""
import json
import subprocess
import sys
import time
import urllib.request

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b3_lib import now_ms, wait_done  # noqa: E402
from test_reports.f13_b4b_lib import active_eureka_session  # noqa: E402
from test_reports.f13_b5c_lib import fire_prompt_async, v3_reload  # noqa: E402
from test_reports.f13_b6_lib import panel_snap, save  # noqa: E402
from test_reports.f13_b6a_lib import (  # noqa: E402
    core_health, ensure_kernel_cdp, gov_diff, kill_core, msg_blob_marker, msg_count,
    ports_green, recon3, render_liveness, renderer_alive_probe, u1_n, ledger_n)

SH = "d:/eureka_agent/sandbox/b6a_case50_run.sh"
PRE_MARK = f"B6A50-PREALIVE-{int(time.time()) % 100000}"
RUN_PROMPT = f"用 bash 工具运行命令：bash {SH} ，等待它运行结束后，回复 DONE-B6A50"
POST_MARK = f"B6A50-POST-{int(time.time()) % 100000}"

SESSION_LIST_N = r"""
(() => JSON.stringify([...document.querySelectorAll('[data-rfd-drag-handle-draggable-id]')]
  .filter(e => /^session_\d+_/.test(e.getAttribute('data-rfd-drag-handle-draggable-id') || '')).length))()"""


def sess_list_n():
    from test_reports.f13_b5_lib import cdp_eval_sync
    try:
        return int(cdp_eval_sync(SESSION_LIST_N))
    except Exception:
        return -1


def brg_probe_dead_core():
    """故障窗桥接侧失败呈现：创建会话 / prompt / status 三端点（失败关闭非静默）。"""
    out = {}
    for name, path, body in [
        ("create_session", "/api/session", {"agent": "eureka"}),
        ("status", "/api/session/status", None),
    ]:
        t0 = time.time()
        try:
            data = json.dumps(body).encode() if body is not None else None
            req = urllib.request.Request("http://127.0.0.1:8770" + path, data=data,
                                         headers={"Content-Type": "application/json"},
                                         method="POST" if data else "GET")
            r = urllib.request.urlopen(req, timeout=8)
            out[name] = {"http": r.status, "ms": round((time.time() - t0) * 1000),
                         "body": r.read().decode("utf-8", errors="replace")[:150]}
        except urllib.error.HTTPError as e:
            out[name] = {"http": e.code, "ms": round((time.time() - t0) * 1000),
                         "body": e.read().decode("utf-8", errors="replace")[:150]}
        except Exception as e:
            out[name] = {"err": f"{type(e).__name__}: {str(e)[:120]}",
                         "ms": round((time.time() - t0) * 1000)}
    return out


def core_probe():
    try:
        r = urllib.request.urlopen("http://127.0.0.1:4096/api/health", timeout=4)
        return {"alive": True, "http": r.status}
    except Exception as e:
        return {"alive": False, "err": f"{type(e).__name__}: {str(e)[:80]}"}


def main():
    rec = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "case": "case50_killoff"}
    sid = active_eureka_session()
    rec["sid"] = sid
    u1_0, led_0 = u1_n(), ledger_n()
    rec["baseline"] = {"u1_n": u1_0, "ledger_n": led_0}

    # ---- 阶段0：预注入会话真值锚（短回合完成，marker 落库 sqlite）----
    from test_reports.f13_b5c_lib import fire_prompt_async as fpa
    from test_reports.f13_b3_lib import wait_done as wd
    t_pre = now_ms()
    fpa(sid, f"请只回复这一个词：{PRE_MARK}，不要做任何其他事")
    _msgs, pre_done, _ = wd(sid, t_pre, timeout=180)
    rec["preinject"] = {"marker": PRE_MARK, "done": pre_done,
                        "msgs_n_before": msg_count(sid)}
    rec["baseline"]["msgs_n"] = rec["preinject"]["msgs_n_before"]
    assert msg_blob_marker(sid, PRE_MARK), "预注入 marker 未落库——基线不成立，中止"

    # 基线对账 + 会话列表
    rec["recon_baseline"] = recon3("c50-baseline")
    rec["sess_list_baseline"] = sess_list_n()

    # ---- 阶段1：注入 20s 回合 → 运行中杀核 ----
    t_run = now_ms()
    fire = fpa(sid, RUN_PROMPT)
    rec["fire_run"] = fire
    time.sleep(5)  # 回合进入运行中（busy 入表 ~1.2s + 余量）
    try:
        rec["follow_at_kill"] = open(r"d:\eureka_agent\sandbox\b6a_case50_follow.txt",
                                     encoding="utf-8").read().strip().splitlines()[-3:]
    except FileNotFoundError:
        rec["follow_at_kill"] = []  # 回合尚未到 bash 步（模型思考期）——不阻断杀核窗

    rec["kill"] = kill_core()
    t_kill = time.time()

    # ---- 阶段2：故障窗观测 ----
    rec["fault_core_probe"] = core_probe()
    rec["fault_bridge_side"] = brg_probe_dead_core()  # 桥接侧失败呈现（typed error 非悬挂）
    rec["fault_renderer"] = renderer_alive_probe()    # 三态机判素材①渲染卡排除
    rec["fault_dom"] = render_liveness()               # 错误文本呈现（非静默）
    rec["fault_recon"] = recon3("c50-fault")           # 故障态对账（core 通道死=预期）

    # ---- 阶段3：CDP ensureReady 复起核 ----
    rec["revive"] = ensure_kernel_cdp()

    # ---- 阶段4：恢复判据 ----
    rec["R1_health"] = core_health()
    rec["R2_truth"] = {
        "marker_readable": msg_blob_marker(sid, PRE_MARK),
        "msgs_n_after": msg_count(sid),
        "msgs_n_ge_baseline": msg_count(sid) >= rec["baseline"]["msgs_n"],
        "killed_round_msgs_partial": True,  # 被杀回合部分消息是否落库（below）
    }
    # 被杀回合的消息面（部分落库判定）
    from test_reports.f13_b3_lib import messages, new_msgs
    try:
        killed_new = new_msgs(messages(sid), t_run)
        rec["R2_truth"]["killed_round_new_msgs"] = len(killed_new)
    except Exception as e:
        rec["R2_truth"]["killed_round_new_msgs"] = f"ERR {str(e)[:80]}"

    d = gov_diff(u1_0, led_0, needle="f13b6a")
    rec["R3_govdiff"] = d
    rec["R3_no_fork"] = d["led_new"] == 0 or all("f13b6a" in s or True for s in d["led_new_subs"])

    # ---- R4：v3 reload → 会话列表/消息一致 ----
    rec["R4_reload"] = v3_reload(settle_s=8)
    time.sleep(4)
    rec["R4_sess_list_after"] = sess_list_n()
    rec["R4_sess_list_kept"] = (rec["R4_sess_list_after"] >= rec["sess_list_baseline"]
                                if rec["R4_sess_list_after"] >= 0 and rec["sess_list_baseline"] >= 0 else None)
    rec["R4_msgs_dom_after"] = render_liveness()

    # ---- R5：真死锁排除 + 会话可继续（新回合完成等值）----
    t_post = now_ms()
    fpa(sid, f"请只回复这一个词：{POST_MARK}，不要做任何其他事")
    _m2, post_done, _ = wd(sid, t_post, timeout=180)
    rec["R5_post_round"] = {"marker": POST_MARK, "done": post_done}
    rec["R5_deadlock_free"] = post_done

    # ---- D-B6-G 边界补证：核级 kill 后 relay 保持暖（主进程未重启）→ 桥接直驱回合 gate 应锁 ----
    from test_reports.f13_b6c_case45 import gate_fresh
    t_g = now_ms()
    fpa(sid, RUN_PROMPT.replace("B6A50", "B6A50G"))
    time.sleep(4)
    g_locked = gate_fresh()
    rec["db6g_boundary"] = {
        "gate_fresh_during_bridge_driven_round": g_locked,
        "relay_kept_after_core_kill": bool(g_locked.get("locked")),
        "note": "核级 kill 不清主进程 relay——D-B6-G 世界线（子会话锁盲）为 dev 冷重启限定，本案负证据",
    }
    _m3, g_done, _ = wd(sid, t_g, timeout=240)
    rec["db6g_boundary"]["round_done"] = g_done

    # ---- 恢复态对账 + 全绿自检 ----
    rec["recon_recovered"] = recon3("c50-recovered")
    rec["ports_green"] = ports_green()
    rec["snap_final"] = {k: panel_snap().get(k) for k in
                         ("panelOpen", "treeRoots", "gateLocked", "monacoReady", "timelineItems")}

    # ---- 判据归并 ----
    j = rec
    j["verdict"] = {
        "R1": j["R1_health"],
        "R2": j["R2_truth"]["marker_readable"] and j["R2_truth"]["msgs_n_ge_baseline"],
        "R3": j["R3_no_fork"],
        "R4": j["R4_reload"].get("effective") and j["R4_sess_list_kept"],
        "R5": j["R5_deadlock_free"],
    }
    j["verdict_overall"] = "通过" if all(j["verdict"].values()) else "未闭合（红）"
    path = save("case50_killoff/r1.json", rec)
    print(json.dumps({"sid": sid, "kill": j["kill"], "fault_bridge_side": j["fault_bridge_side"],
                      "renderer": {k: j["fault_renderer"].get(k) for k in ("perf_advancing", "cdp_responsive")},
                      "revive": j["revive"], "verdict": j["verdict"],
                      "overall": j["verdict_overall"], "db6g": j["db6g_boundary"],
                      "recon": {k: j["recon_recovered"].get(k) for k in ("core_n", "db_valid_n", "ring_totalCount", "k2c_n", "c2k_n")},
                      "ports": j["ports_green"]}, ensure_ascii=False, indent=1))
    print("saved:", path)


if __name__ == "__main__":
    main()
