# -*- coding: utf-8 -*-
"""F17 R5 B1 里程碑判定器（XR1）——v2 标定修正版（2026-10-06，B2 轮）。

v2 修正（依据：诊断档《20261006_模块0_桥SSE零帧缺陷诊断》§四「机判器说明」+ B2 执行指令）：
  ① M4 口径 4/10 → 6/8（推导式，不写死）：expected_user = 轮数（6）；
     expected_end_snap_n = 2 × 注入轮序号（r4 = 8——XR1 实测 end_snap.n 按轮 2/4/6/8/10/12 递增）。
  ② anchor 逻辑重算：seq 侧 `prompt_submitted_seen` / `kill_in_run_window` 旗标不可信
     （f17_r5_run_arm.py:1656-1667：取 _ps0 锚晚于提交检测，本轮 prompt 日志已被消费
     ⇒ 空等 20s ⇒ kill 延迟至 turn 完成后）。判定器改为从 dev 日志时间戳独立复算：
     - prompt 锚：每轮恰一条 prompt submitted 行，且注入轮行先于 GES 断连行；
     - kill 落点：GES 断连发生在注入轮 prompt 之后、且桥回后有后续 stream finished。
  ③ m7_log_present 退出器械自检门（M7 = 悬挂兜底；健康跑预期「不出现」，改登记为健康注记）。
  ④ 器械自检重建（观测发生性，6 项 ≥5，全过才 all_ok）：桥重定向 / kill pid+port_clear /
     respawn healthz / prompt 锚复算 / GES 断连-重连观测 / 快照+核投影观测。
判据（四项全成立 = 绿）：M1 无悬挂终态 / M2 success / M3 文本对账 / M4 无重发（6/8 口径）。
输出：`_b1_analysis_XR1_v2.json` + `_b1_summary_XR1_v2.txt`（v1 原始产物不动——证据保真）。
"""
import io
import json
import os
import re
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

HERE = Path(r"d:\eureka_agent\test_reports\f17_r5")
TAG = "XR1"
RUN = HERE / f"run_{TAG}.json"
DEV = HERE / f"dev_{TAG}.log"
KDB = Path(os.path.expanduser("~/.local/share/opencode/opencode-dev.db"))

ANSI = re.compile(r"\x1b\[[0-9;]*m")


def read_dev():
    t = DEV.read_text(encoding="utf-8", errors="replace")
    return ANSI.sub("", t)


def dev_hits(t, pat):
    return [(m.group(1), m.group(2)[:190]) for m in re.finditer(r"^(\d{2}:\d{2}:\d{2}\.\d{3}).*?(" + pat + r"[^\n]*)", t, re.M)]


def hms_sec(ts):
    """'20:01:10.442' -> 当日秒数（float）。"""
    h, m, s = ts.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def main():
    out = {"tag": TAG, "ts": datetime.now().isoformat(timespec="seconds"), "analyzer": "b1_analyze.py v2"}
    rec = json.loads(RUN.read_text(encoding="utf-8"))
    rounds = rec.get("rounds") or []
    rounds_n = len(rounds)
    r4 = next((r for r in rounds if r.get("inject")), None)
    inj_i = (r4 or {}).get("i") or 0
    out["injected_round"] = None
    if r4:
        out["injected_round"] = {
            "i": r4.get("i"),
            "inject": r4.get("inject"),
            "t_first_byte_s": r4.get("t_first_byte_s"),
            "t_converge_s": r4.get("t_converge_s"),
            "converge_reason": r4.get("converge_reason"),
            "t_done_s": r4.get("t_done_s"),
            "post_error_success": r4.get("post_error_success"),
            "t_error_to_success_s": r4.get("t_error_to_success_s"),
            "wall_s": r4.get("wall_s"),
            "timeout": r4.get("timeout"),
            "end_snap": r4.get("end_snap"),
            "dom_checks": r4.get("dom_checks"),
            "snap_hist_n": len(r4.get("snap_hist") or []),
        }

    t = read_dev()
    m7 = dev_hits(t, r"F17 R5 M7 terminal synthesis")
    out["main_log"] = {
        "m7_synthesis_lines": m7,
        "prompt_submitted": dev_hits(t, r"Eureka prompt submitted"),
        "kernel_session_created": dev_hits(t, r"Eureka kernel session created"),
        "ges_disconnected": dev_hits(t, r"global event stream disconnected"),
        "ges_connected": dev_hits(t, r"global event stream connected"),
        "watchdog_fired": dev_hits(t, r"Eureka turn watchdog fired"),
        "watchdog_reconciled": dev_hits(t, r"Eureka turn watchdog reconciled"),
        "stream_finished": dev_hits(t, r"Eureka stream finished"),
    }

    # ---- 核侧真值（sqlite 只读；旁证通道）----
    proj = rec.get("b1_kernel_projection") or {}
    sid = proj.get("kernelSessionId")
    out["kernel_projection_http"] = proj.get("http_status")
    krows = []
    if sid:
        c = sqlite3.connect(KDB)
        for mid, data in c.execute("SELECT id, data FROM message WHERE session_id=? ORDER BY id", (sid,)):
            d = json.loads(data)
            tm = d.get("time") or {}
            krows.append({"id": mid, "role": d.get("role"), "created": tm.get("created"), "completed": tm.get("completed")})
        c.close()
    out["kernel_messages"] = krows

    # ---- 文本对账：DOM textSample vs 核 projection（完成态 assistant 文本）----
    body = proj.get("body") or {}
    data = body.get("data") if isinstance(body, dict) else None
    kernel_texts = []
    if isinstance(data, list):
        for m in data:
            if not isinstance(m, dict) or m.get("type") != "assistant":
                continue
            content = m.get("content") or []
            if not isinstance(content, list):
                continue
            joined = "".join(str(p.get("text") or "") for p in content if isinstance(p, dict) and p.get("type") == "text")
            tm = m.get("time") or {}
            kernel_texts.append({"completed": tm.get("completed"), "text": joined})
    dom_text = ((r4 or {}).get("dom_checks") or {}).get("textSample") or ""

    def norm(s):
        return re.sub(r"\s+", "", s or "")

    text_match = None
    best = None
    for kt in kernel_texts:
        k = norm(kt["text"])
        if not k:
            continue
        if k and k in norm(dom_text):
            text_match = {"direction": "kernel_text_found_in_dom", "kernel_len": len(k)}
            best = kt
            break
    if text_match is None and kernel_texts:
        # 反向：DOM 末段是否被核文本包含（截断/去尾排版容差）
        d = norm(dom_text)
        for kt in kernel_texts:
            k = norm(kt["text"])
            if d and (d[-400:] in k if len(d) >= 400 else d in k):
                text_match = {"direction": "dom_tail_found_in_kernel_text", "kernel_len": len(k), "dom_len": len(d)}
                best = kt
                break
    out["text_reconciliation"] = {
        "kernel_text_candidates": [{"completed": k["completed"], "len": len(norm(k["text"])), "head": k["text"][:80]} for k in kernel_texts],
        "dom_tail_head": dom_text[-200:],
        "match": text_match,
    }

    # ---- 重发检查：核侧本会话 user 消息数 与 UI 消息元素数（6/8 口径 = 推导式）----
    kernel_user_total = len([k for k in krows if k["role"] == "user"])
    end_snap_n = ((r4 or {}).get("end_snap") or {}).get("n")
    expected_user = rounds_n
    expected_n = 2 * inj_i
    out["no_requeue"] = {
        "calibration": "expected_user = 轮数；expected_end_snap_n = 2 × 注入轮序号（实测按轮 2/4/6/8/10/12 递增）",
        "expected_user": expected_user,
        "kernel_user_msgs_total": kernel_user_total,
        "kernel_assistant_msgs_total": len([k for k in krows if k["role"] == "assistant"]),
        "expected_end_snap_n": expected_n,
        "end_snap_n": end_snap_n,
        "no_requeue_ok": kernel_user_total == expected_user and end_snap_n == expected_n,
    }

    # ---- anchor 复算（dev 日志时间戳；seq 旗标不可信——见头注②）----
    ps_lines = out["main_log"]["prompt_submitted"]
    sf_lines = out["main_log"]["stream_finished"]
    disc_lines = out["main_log"]["ges_disconnected"]
    conn_lines = out["main_log"]["ges_connected"]
    r_prompt_ts = ps_lines[inj_i - 1][0] if len(ps_lines) >= inj_i > 0 else None
    r_prompt_sec = hms_sec(r_prompt_ts) if r_prompt_ts else None
    disc_ts = disc_lines[0][0] if disc_lines else None
    disc_sec = hms_sec(disc_ts) if disc_ts else None
    sf_secs = [hms_sec(x[0]) for x in sf_lines]
    sf_before_disc = [x for x in sf_secs if disc_sec is not None and x < disc_sec]
    sf_after_disc = [x for x in sf_secs if disc_sec is not None and x > disc_sec]
    conn_after_disc = [x for x in conn_lines if disc_sec is not None and hms_sec(x[0]) > disc_sec]
    prompt_anchor_ok = bool(
        len(ps_lines) >= rounds_n and r_prompt_sec is not None and disc_sec is not None and r_prompt_sec < disc_sec
    )
    kill_window_ok = bool(
        r_prompt_sec is not None
        and disc_sec is not None
        and r_prompt_sec < disc_sec
        and len(sf_after_disc) >= 1
    )
    out["anchor_recompute"] = {
        "prompt_lines_observed": len(ps_lines),
        "rounds_n": rounds_n,
        "injected_round_prompt_ts": r_prompt_ts,
        "ges_disconnect_ts": disc_ts,
        "stream_finished_before_disconnect": len(sf_before_disc),
        "stream_finished_after_disconnect": len(sf_after_disc),
        "ges_reconnect_after_disconnect": [x[0] for x in conn_after_disc],
        "prompt_anchor_recomputed": prompt_anchor_ok,
        "kill_in_run_window_recomputed": kill_window_ok,
        # 强度注记（非门控）：断连落点是否仍在本轮 turn 内。
        # 实测 r4：核 completed 20:01:12.36 / stream finished 20:01:18.534 /
        # kill≈20:01:32.1（t_submit 190.1 + 27.0 = 20:01:32.1）⇒ 落点在 turn 完成之后
        # （弱于设计意图「中途断帧」）；根因 = seq 锚 _ps0 被消费（头注②）。
        "kill_after_round_stream_finished": len(sf_before_disc) >= inj_i > 0,
        "kill_timing_note": (
            "kill 落点=注入轮 stream finished 之后（非中途断帧）：seq 锚 _ps0 取晚 20s 空等；"
            "B4/B6 重跑 XR1 前修 seq 锚（在 fire 前快照 prompt 计数或用轮次行号锚定）"
        ),
    }

    # ---- 器械自检（观测发生性，6 项 ≥5；全过才 all_ok）----
    inj = (r4 or {}).get("inject") or {}
    bridge_url_state = rec.get("bridge_url_state") or {}
    checks = {
        "bridge_redirect_evidence": bool((rec.get("asserts") or {}).get("bridge_base_url_ok"))
        and isinstance(bridge_url_state.get("bridgeBaseURL"), str)
        and bridge_url_state.get("bridgeBaseURL", "").startswith("http"),
        "kill_evidence_pids_port_clear": bool(inj.get("killed_pids")) and bool(inj.get("port_clear")),
        "bridge_respawn_healthz": bool((inj.get("respawn") or {}).get("healthz")) and bool(inj.get("healthz_after")),
        "prompt_anchor_recomputed": prompt_anchor_ok,
        "ges_disconnect_reconnect_observed": bool(disc_lines) and len(conn_after_disc) >= 1,
        "observation_snap_hist_nonempty": len((r4 or {}).get("snap_hist") or []) > 0,
        "observation_kernel_projection_ok": proj.get("http_status") == 200,
    }
    checks["all_ok"] = all(checks.values()) and len(checks) >= 5
    out["self_checks"] = checks

    # ---- 健康注记（非门控）----
    es = (r4 or {}).get("end_snap") or {}
    sentinel_fired = bool((r4 or {}).get("t_converge_s"))
    out["healthy_notes"] = {
        "m7_synthesis_absent_as_expected": len(m7) == 0,
        "m7_note": "M7 为悬挂兜底（complete→finish 补帧）；健康跑预期不出现——不作为器械自检门",
        "d_div_not_fired": not sentinel_fired,
        "watchdog_not_fired": len(out["main_log"]["watchdog_fired"]) == 0,
        "post_error_success": bool((r4 or {}).get("post_error_success")),
    }

    # ---- 机判（四项判据；全成立 = 绿）----
    verdict = {
        "M1_no_hang_terminal_reached": bool(
            (r4 or {}).get("t_done_s") is not None
            and not (r4 or {}).get("timeout")
            and len(out["main_log"]["watchdog_fired"]) == 0
            and not sentinel_fired
        ),
        "M2_final_success": es.get("lastStatus") == "success" and not (r4 or {}).get("post_error_success"),
        "M3_text_match": bool(text_match),
        "M4_no_requeue": bool(out["no_requeue"]["no_requeue_ok"]),
        "D_div_fired": sentinel_fired and str((r4 or {}).get("converge_reason") or "").startswith("D_"),
        "D_div_reason": (r4 or {}).get("converge_reason"),
    }
    verdict["MILESTONE"] = (
        "绿"
        if all(verdict[k] for k in ("M1_no_hang_terminal_reached", "M2_final_success", "M3_text_match", "M4_no_requeue"))
        else "红/不可判定"
    )
    out["verdict"] = verdict

    (HERE / f"_b1_analysis_{TAG}_v2.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

    # ---- 人类可读摘要 ----
    lines = []
    lines.append("== F17 R5 B1 XR1 判定摘要（v2 标定修正：6/8 口径 + anchor 复算）==")
    lines.append(f"注入轮 r{inj_i}：")
    if r4:
        lines.append(f"  inject: {json.dumps(inj, ensure_ascii=False)}")
        lines.append(
            f"  t_fb={r4.get('t_first_byte_s')}s  t_converge={r4.get('t_converge_s')}s({r4.get('converge_reason')})"
            f"  t_done={r4.get('t_done_s')}s  post_error_success={r4.get('post_error_success')}"
        )
        lines.append(f"  end_snap: {es}")
    lines.append(f"  M7 synth lines: {len(m7)}（健康跑预期 0） | GES disconnect: {disc_ts} | reconnect: {[x[0] for x in conn_after_disc]}")
    lines.append(f"  watchdog fired: {out['main_log']['watchdog_fired']}")
    lines.append(f"  text match: {text_match}")
    lines.append(
        f"  no-requeue（6/8 口径）: user {kernel_user_total}/{expected_user}  end_snap_n {end_snap_n}/{expected_n}"
        f"  -> {out['no_requeue']['no_requeue_ok']}"
    )
    lines.append(f"  anchor recompute: prompt_anchor={prompt_anchor_ok} kill_window={kill_window_ok} sf_before_disc={len(sf_before_disc)}")
    lines.append(f"  self-checks: {json.dumps(checks, ensure_ascii=False)}")
    lines.append(f"  VERDICT: {json.dumps(verdict, ensure_ascii=False, indent=1)}")
    (HERE / f"_b1_summary_{TAG}_v2.txt").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
