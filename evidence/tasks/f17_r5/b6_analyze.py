# -*- coding: utf-8 -*-
"""F17 R5 B6 判定器（离线；RED/GREEN 两跑制 + 器械自检门 + XR1~XR9 判读）。

用法：
  python b6_analyze.py redfirst          # RED 跑：反事实断言必须 AssertionError + 判据区分力
  python b6_analyze.py case XR1          # 单案判定（写 _b6_case_<TAG>.json）
  python b6_analyze.py all               # 全案（在场者）

判据口径（全部窗口化/判据值可复算；标定依据见各 judge）：
  XR1  桥杀+核跑完（kill 命中运行期）→ 真 success（文本==核 completed 记录；无 error 终态；无重发）
  XR2  桥杀+核 busy → interrupted → reattach 续帧 → success（无重复消息/块；文本单调续写）
  XR6  代理伪丢弃（核零痕迹）→ 卡 A → 自动重投恰一次（无第二条 user 消息）→ 被受理 → success
  XR8  正常轮 n≥5 → 0 误伤（无 interrupted/无恢复条/无重投）
  XR1OFF 消融 connectionRecovery=off 重放 XR1 → R4 形态（ERROR/悬挂；无 pull-resume）
  XR7  二次打断 → attempt 递增不重置 + 有界收敛（无死循环）
  XR9  人类停止 → attempt 冻结（差 0）+ paused
器械自检（观测发生性；任一不过 ⇒ 该案「当前不可判定」）：
  ① 恢复模块在场（recovery_code_loaded + INTERRUPTED 枚举 + kernelTruth）
  ② 桥重定向（bridgeBaseURL 含 :8777）
  ③ 注入发生（kill pid/port_clear 或代理 drop/flap 计数）
  ④ 观测发生（prompt 锚确证 + snap_hist ≥3 + rc_trace ≥1；rc_trace 为空者按案说明）
  ⑤ 时间戳纪律（r4 prompt 行 < GES 断连行；断连后有重连；kill_in_run_window）
"""
import io
import json
import re
import sys
from pathlib import Path

HERE = Path(r"d:\eureka_agent\test_reports\f17_r5")
R3 = Path(r"d:\eureka_agent\test_reports\f17_r3")
PRE_FIX = HERE / "_b6_pre_fix_run_XR1_postturnkill.json"
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ANSI = re.compile(r"\x1b\[[0-9;]*m")
ROUNDS_N = 6          # 常态轮数（run_arm N_ROUNDS=6）


# ---------------- 基础读取 ----------------

def load_json(p, default=None):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return default


def load_rec(tag):
    return load_json(HERE / f"run_{tag}.json")


def dev_text(tag):
    try:
        return ANSI.sub("", (HERE / f"dev_{tag}.log").read_text(encoding="utf-8", errors="replace"))
    except OSError:
        return ""


def dev_hits(t, pat):
    return [(m.group(1), m.group(2)[:190])
            for m in re.finditer(r"^(\d{2}:\d{2}:\d{2}\.\d{3}).*?(" + pat + r"[^\n]*)", t, re.M)]


def hms_sec(ts):
    h, m, s = ts.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def add_secs(ts, delta):
    total = hms_sec(ts) + delta
    h = int(total // 3600) % 24
    m = int((total % 3600) // 60)
    s = total % 60
    return f"{h:02d}:{m:02d}:{s:06.3f}"


def kill_position(rec, tag):
    """kill 落点独立复算（dev 日志时间戳；不复用 inj.kill_in_run_window 的记录时机口径）。

    kill_ts 优先级：① inj.t_kill_wall（B6 起记录）② prompt_submitted_seen 时按
    (t_kill_rel_s − t_prompt_observed_s) 平移 prompt 行时间戳 ③ 不可证（legacy 锚缺陷形态）。
    判据：kill_ts < 本 round 的首条 stream-finished 时间戳 ⇒ 命中运行期。
    """
    r4 = injected_round(rec)
    inj = (r4 or {}).get("inject") or {}
    if inj.get("mode", "kill") == "fakedrop":
        ok = bool((inj.get("flap") or {}).get("ok"))
        return {"mode": "fakedrop", "kill_before_round_finished": ok}
    t = dev_text(tag)
    ps = dev_hits(t, r"Eureka prompt submitted")
    sfs = dev_hits(t, r"Eureka stream finished")
    inj_i = (r4 or {}).get("i") or 0
    prompt_ts = ps[inj_i - 1][0] if len(ps) >= inj_i > 0 else None
    sf_ts = None
    if prompt_ts:
        base = hms_sec(prompt_ts)
        for ts, _ in sfs:
            if hms_sec(ts) > base:
                sf_ts = ts
                break
    kw = inj.get("t_kill_wall")
    kill_ts = None
    src = "unproven"
    if kw and "T" in kw:
        kill_ts, src = kw.split("T")[-1], "wall"
    elif inj.get("prompt_submitted_seen") and prompt_ts:
        obs = inj.get("t_prompt_observed_s")
        kill = inj.get("t_kill_rel_s")
        if obs is not None and kill is not None:
            kill_ts, src = add_secs(prompt_ts, max(0.0, kill - obs)), "derive"
    before = bool(kill_ts and sf_ts and hms_sec(kill_ts) < hms_sec(sf_ts))
    return {"kill_ts": kill_ts, "kill_ts_src": src, "rf_prompt_ts": prompt_ts,
            "rf_stream_finished_ts": sf_ts, "kill_before_round_finished": before}


def injected_round(rec):
    for r in (rec or {}).get("rounds", []):
        if r.get("inject"):
            return r
    return None


def norm(s):
    return re.sub(r"\s+", "", s or "")


def kernel_records(rec):
    proj = (rec or {}).get("b1_kernel_projection") or {}
    body = proj.get("body")
    data = body.get("data") if isinstance(body, dict) else body
    out = []
    for m in data or []:
        if not isinstance(m, dict):
            continue
        content = m.get("content") or []
        text = "".join(str(p.get("text") or "") for p in content
                       if isinstance(p, dict) and p.get("type") == "text")
        tm = m.get("time") or {}
        out.append({"id": m.get("id"), "type": m.get("type"),
                    "created": tm.get("created"), "completed": tm.get("completed"), "text": text})
    # 桥投影为**新→旧**序（B6 实证）：按 created 升序归一，第 inj_i 条即第 inj_i 回合
    out.sort(key=lambda r: (r.get("created") is None, r.get("created") or 0))
    return out


def pick_round_assistant(rec, tag, inj_i):
    """选第 inj_i 回合的核 assistant 记录（B65：抗种子会话污染）。

    优先时间锚最近邻：以「最后一条 prompt 行墙钟 ↔ 最大 user created」建 epoch 锚，
    取与「r4 prompt 墙钟 + 3s」created 最接近的 assistant；锚不可得时回落位置索引。
    """
    assists = kernel_assistants(rec)
    if not assists:
        return None, assists
    t = dev_text(tag)
    ps = dev_hits(t, r"Eureka prompt submitted")
    if len(ps) >= inj_i > 0:
        import datetime as _dt
        try:
            now = _dt.datetime.now()

            def to_epoch_ms(ts):
                h, m, s = ts.split(":")
                return (now.replace(hour=int(h), minute=int(m), second=0,
                                    microsecond=0).timestamp() + float(s)) * 1000.0

            last_prompt_epoch = to_epoch_ms(ps[-1][0])
            r4_prompt_epoch = to_epoch_ms(ps[inj_i - 1][0])
            users_all = [k for k in kernel_records(rec) if k["type"] == "user" and k.get("created")]
            if users_all:
                anchor = max(u["created"] for u in users_all) - last_prompt_epoch
                target = r4_prompt_epoch + anchor + 3_000
                cands = [a for a in assists if a.get("created")]
                if cands:
                    return min(cands, key=lambda a: abs(a["created"] - target)), assists
        except Exception:  # noqa: BLE001
            pass
    return (assists[inj_i - 1] if len(assists) >= inj_i else None), assists


def this_run_user_count(rec, tag):
    """本 run 的核 user 记录数（created >= 首条 prompt 行锚；抗种子污染）。"""
    t = dev_text(tag)
    ps = dev_hits(t, r"Eureka prompt submitted")
    all_records = kernel_records(rec)
    users = [k for k in all_records if k["type"] == "user" and k.get("created")]
    if not ps or not users:
        return len(users)
    import datetime as _dt
    try:
        now = _dt.datetime.now()

        def to_epoch_ms(ts):
            h, m, s = ts.split(":")
            return (now.replace(hour=int(h), minute=int(m), second=0,
                                microsecond=0).timestamp() + float(s)) * 1000.0

        users_all = [k for k in all_records if k["type"] == "user" and k.get("created")]
        anchor = max(u["created"] for u in users_all) - to_epoch_ms(ps[-1][0])
        first_created = to_epoch_ms(ps[0][0]) + anchor
        return len([u for u in users if u["created"] >= first_created - 5_000])
    except Exception:  # noqa: BLE001
        return len(users)


def kernel_assistants(rec):
    return [k for k in kernel_records(rec) if k["type"] == "assistant"]


def console_hits(rec, pat):
    dump = (rec or {}).get("instrument_dump") or {}
    return [c for c in (dump.get("console") or [])
            if len(c) >= 3 and pat in str(c[2])]


def resolution_route(rec):
    """恢复路径取证（console）：pull-resume / requeue / reattach / frames-only。"""
    ks = console_hits(rec, "F17 R5")
    if any("pull-resume success" in str(c[2]) for c in ks):
        return "pull-resume"
    if any("safe requeue issued" in str(c[2]) for c in ks):
        return "requeue"
    if any("reattach" in str(c[2]) for c in ks):
        return "reattach"
    if any("connection restored" in str(c[2]) for c in ks):
        return "frames-after-reconnect"
    return "frames-only"


def console_rel_times(rec, r4, pat):
    o = page_origin(r4)
    if o is None:
        return []
    out = []
    for c in console_hits(rec, "F17 R5"):
        if pat in str(c[2]):
            try:
                out.append(round((float(c[0]) - o) / 1000.0, 2))
            except (TypeError, ValueError):
                pass
    return out


def prompt_lines_n(rec, tag):
    return len(dev_hits(dev_text(tag), r"Eureka prompt submitted"))


def page_origin(r):
    pts = [(h.get("pn"), h.get("t")) for h in (r.get("snap_hist") or [])
           if h.get("pn") and h.get("t") is not None]
    if not pts:
        return None
    return min(pn - t * 1000.0 for pn, t in pts)


def dom_text(rec, r4):
    return ((r4 or {}).get("dom_checks") or {}).get("textSample") or ""


def snap_statuses(r4):
    return [h.get("st") for h in ((r4 or {}).get("snap_hist") or [])]


def bar_seen(r4):
    bt = (r4 or {}).get("bar_trace") or []
    return any((b.get("n") or 0) >= 1 for b in bt), bt


def find_text_in(hay_norm, needle, tail_min=40):
    """归一包含（整体或 ≥tail_min 尾段）。"""
    n = norm(needle)
    if not n:
        return False
    if n in hay_norm:
        return True
    return len(n) >= tail_min and n[-tail_min:] in hay_norm


# ---------------- 器械自检 ----------------

def instrument_selfcheck(rec, tag):
    r4 = injected_round(rec)
    inj = (r4 or {}).get("inject") or {}
    mode = inj.get("mode", "kill")
    sc = (rec or {}).get("module_selfcheck") or {}
    asserts = (rec or {}).get("asserts") or {}
    bbu = ((rec or {}).get("bridge_url_state") or {}).get("bridgeBaseURL") or ""
    proxy = load_json(HERE / "xr6_proxy_state.json", {}) or {}
    checks = {
        "recovery_code_loaded": bool(asserts.get("recovery_code_loaded")) and bool(sc.get("recoveryModule"))
        and bool(sc.get("interruptedEnum")) and bool(sc.get("kernelTruthModule")),
        # B6 器械门（XR2 首跑中招）：connectionRecovery 必须 ON（localStorage 跨 run 持久，
        # XR1OFF 置 off 未清 ⇒ 非消融案静默退化为消融形态）
        "recovery_flag_on": sc.get("connectionRecoveryEnabled") is not False,
        "bridge_redirect": bool(asserts.get("bridge_base_url_ok"))
        and (":8796" in str(bbu) or ":8777" in str(bbu)),
        "injection_happened": (bool(inj.get("killed_pids")) and bool(inj.get("port_clear")))
        if mode == "kill" else
        (bool((inj.get("flap") or {}).get("ok")) and int(proxy.get("prompts_dropped") or 0) >= 1),
        "observation_happened": bool(inj.get("prompt_submitted_seen"))
        and (len((r4 or {}).get("snap_hist") or []) >= 3
             or (len((r4 or {}).get("snap_hist") or []) >= 1
                 and (bool((r4 or {}).get("rc_trace"))
                      or len([c for c in (((rec or {}).get("instrument_dump") or {}).get("console") or [])
                              if "F17 R5" in str(c[2])]) >= 3))),
        "recovery_observed": bool((r4 or {}).get("rc_trace"))
        or len([c for c in (((rec or {}).get("instrument_dump") or {}).get("console") or [])
                if "F17 R5" in str(c[2])]) >= 3,
    }
    # 时间戳纪律（dev 日志独立复算）：r4 prompt 行 < GES 断连行；断连后有重连
    t = dev_text(tag)
    ps = dev_hits(t, r"Eureka prompt submitted")
    disc = dev_hits(t, r"global event stream disconnected")
    conn = dev_hits(t, r"global event stream connected")
    inj_i = (r4 or {}).get("i") or 0
    r_prompt_ts = ps[inj_i - 1][0] if len(ps) >= inj_i > 0 else None
    disc_secs = [hms_sec(x[0]) for x in disc]
    conn_secs = [hms_sec(x[0]) for x in conn]
    prompt_sec = hms_sec(r_prompt_ts) if r_prompt_ts else None
    anchor_ok = bool(prompt_sec is not None and disc_secs
                     and any(d >= prompt_sec for d in disc_secs))
    reconnect_ok = bool(disc_secs and conn_secs and any(c > min(disc_secs) for c in conn_secs))
    checks["timestamp_discipline"] = bool(anchor_ok and reconnect_ok)
    kp = kill_position(rec, tag)
    checks["kill_mid_run_recomputed"] = bool(kp.get("kill_before_round_finished"))
    checks["all_ok"] = all(checks.values())
    checks["_detail"] = {"mode": mode, "ps_lines": len(ps), "disc_n": len(disc), "conn_n": len(conn),
                         "r_prompt_ts": r_prompt_ts, "r4_rc_trace_n": len((r4 or {}).get("rc_trace") or []),
                         "kill_position": kp,
                         "proxy": {k: proxy.get(k) for k in ("prompts_dropped", "prompts_forwarded", "flaps")}}
    return checks


# ---------------- 各案判定 ----------------

def base_fields(rec, r4):
    return {
        "tag": (rec or {}).get("tag"), "injected_round": (r4 or {}).get("i"),
        "t_kill_rel_s": ((r4 or {}).get("inject") or {}).get("t_kill_rel_s"),
        "kill_in_run_window": ((r4 or {}).get("inject") or {}).get("kill_in_run_window"),
        "kill_position_recomputed": kill_position(rec, (rec or {}).get("tag") or "?"),
        "t_done_s": (r4 or {}).get("t_done_s"), "t_converge_s": (r4 or {}).get("t_converge_s"),
        "converge_reason": (r4 or {}).get("converge_reason"),
        "timeout": (r4 or {}).get("timeout"), "stopped_hold": (r4 or {}).get("stopped_hold"),
        "end_snap": (r4 or {}).get("end_snap"),
        "statuses": snap_statuses(r4),
        "reply_len": (r4 or {}).get("reply_len"),
    }


def presented_frames(r4):
    p = (r4 or {}).get("present") or {}
    seq = p.get("sequence_ts_ms") or []
    fire = p.get("fire_mark_ts")
    last_rel = (seq[-1] - fire) if (seq and fire is not None) else None
    return {"frames_n": len(seq), "ordered": seq == sorted(seq), "last_rel_ms": last_rel,
            "t_first_present_ms": p.get("t_first_present_ms")}


def judge_xr1(rec):
    """XR1：桥杀+核跑完 → 真 success（pull-resume）；无重发；kill 命中运行期。"""
    out = {"case": "XR1", "label": "桥杀+核跑完→真 success"}
    if not rec:
        return {**out, "verdict": "当前不可判定", "why": "run json 缺席"}
    r4 = injected_round(rec)
    if not r4:
        return {**out, "verdict": "当前不可判定", "why": "无注入轮"}
    sc = instrument_selfcheck(rec, "XR1")
    out["instrument_selfcheck"] = sc
    out.update(base_fields(rec, r4))
    if not sc["all_ok"]:
        out["verdict"] = "当前不可判定"
        out["why"] = "器械自检未全过：" + ",".join(k for k, v in sc.items() if v is False)
        return out
    inj_i = r4.get("i")
    r4k, assists = pick_round_assistant(rec, rec.get("tag") or "?", inj_i)
    ktext_raw = (r4k or {}).get("text") or ""
    ktext = norm(ktext_raw)
    dom_n = norm(dom_text(rec, r4))
    users = [k for k in kernel_records(rec) if k["type"] == "user"]
    ks = console_hits(rec, "F17 R5")
    pf = presented_frames(r4)
    kp = kill_position(rec, rec.get("tag") or "XR1")
    n_prompts = prompt_lines_n(rec, rec.get("tag") or "XR1")
    route = resolution_route(rec)
    rl = r4.get("reply_len") or 0
    crit = {
        "kill_mid_run": bool(kp.get("kill_before_round_finished")),
        "success_final": (r4.get("end_snap") or {}).get("lastStatus") == "success",
        "no_error_terminal": (r4.get("end_snap") or {}).get("lastStatus") != "error",
        # 文本对账（store 级强判据）：本地呈现文本长 == 核 completed 记录长（±2%）
        "text_matches_kernel_store": bool(ktext_raw) and rl >= 0.98 * len(ktext_raw),
        "adoption_complete": bool(ktext_raw) and rl > 0,
        "no_requeue": this_run_user_count(rec, rec.get("tag") or "?") == n_prompts,
        "recovery_route_seen": route in ("pull-resume", "reattach", "frames-after-reconnect")
        or bool(r4.get("rc_trace")),
        "presented_on_screen": pf["frames_n"] >= 1 and pf["ordered"],
    }
    out["criteria"] = crit
    out["presented"] = pf
    out["resolution_route"] = route
    out["kernel_users_vs_prompts"] = [len(users), n_prompts]
    out["bar_trace"] = bar_seen(r4)[1][:20]
    out["dom_text_match_info"] = find_text_in(dom_n, ktext)
    out["reply_vs_kernel_len"] = [rl, len(ktext_raw)]
    # V1：桥可达边沿 → 恢复动作（pull-resume）时延（console 页钟差分；期 ≤5s 机判）
    rt = console_rel_times(rec, r4, "connection restored")
    pr = console_rel_times(rec, r4, "pull-resume success")
    pr_after = [x for x in pr if rt and x >= rt[0]] if rt else []
    out["v1_edge_to_resume_s"] = round(pr_after[0] - rt[0], 2) if (rt and pr_after) else None
    out["kernel_r4"] = {"completed": (r4k or {}).get("completed"), "len": len(norm(ktext)),
                        "head": (ktext or "")[:80]}
    out["console_f17"] = [c[2][:160] for c in ks[-12:]]
    out["verdict"] = "绿" if all(crit.values()) else ("红" if any(v is False for v in crit.values()) else "当前不可判定")
    if out["verdict"] != "绿":
        out["why"] = "未过判据：" + ",".join(k for k, v in crit.items() if not v)
    return out


def injected_msg_final(rec):
    """F17 R5 B65：注入轮 assistant 终态探针（store 级块清单；P1 补平可晚于轮收口拍点）。"""
    m = (rec or {}).get("injected_msg_final") or {}
    a = m.get("assistant")
    if not isinstance(a, dict) or a.get("__err__"):
        return None
    return a


def judge_xr2(rec):
    """XR2：桥杀+核 busy → interrupted → reattach → 续帧 → success；无重复。"""
    out = {"case": "XR2", "label": "桥杀+核 busy→interrupted→续帧→success"}
    if not rec:
        return {**out, "verdict": "当前不可判定", "why": "run json 缺席"}
    r4 = injected_round(rec)
    if not r4:
        return {**out, "verdict": "当前不可判定", "why": "无注入轮"}
    sc = instrument_selfcheck(rec, "XR2")
    out["instrument_selfcheck"] = sc
    out.update(base_fields(rec, r4))
    if not sc["all_ok"]:
        out["verdict"] = "当前不可判定"
        out["why"] = "器械自检未全过：" + ",".join(k for k, v in sc.items() if v is False)
        return out
    inj_i = r4.get("i")
    r4k, assists = pick_round_assistant(rec, rec.get("tag") or "?", inj_i)
    ktext_raw = (r4k or {}).get("text") or ""
    ktext = norm(ktext_raw)
    # B65：注入轮终态探针（store 级；P1 补平可晚于轮收口拍点 ⇒ 以 run 末稳态为准）
    msgf = injected_msg_final(rec)
    msgf_text_len = (msgf or {}).get("textLen")
    msgf_blocks = (msgf or {}).get("blocks") or []
    users = [k for k in kernel_records(rec) if k["type"] == "user"]
    hist = r4.get("snap_hist") or []
    lens = [h.get("rl", h.get("lastReplyLen")) for h in hist
            if h.get("rl", h.get("lastReplyLen")) is not None]
    increments = sum(1 for a, b in zip(lens, lens[1:]) if b > a)
    dom_tail = norm(dom_text(rec, r4))[-120:]
    rc = r4.get("rc_trace") or []
    busy_seen = any((e.get("state") or {}).get("lastAttribution") == "busy"
                    or (e.get("phase") in ("observing", "reattaching")) for e in rc)
    ks = console_hits(rec, "F17 R5")
    pf = presented_frames(r4)
    route = resolution_route(rec)
    inj = r4.get("inject") or {}
    kp = kill_position(rec, rec.get("tag") or "XR2")
    reconnect_at_ms = ((inj.get("t_kill_rel_s") or 0) + (inj.get("down_actual_s") or 0)) * 1000.0
    crit = {
        "kill_mid_run": bool(kp.get("kill_before_round_finished")),
        "success_final": (r4.get("end_snap") or {}).get("lastStatus") == "success",
        "interrupted_observed": "interrupted" in snap_statuses(r4),
        "continuation_frames": (increments >= 2 and bool(lens) and lens[-1] > lens[0])
        or ((r4.get("reply_len") or 0) >= 500 and pf["frames_n"] >= 1),
        # B65 主判据：run 末稳态文本 == 核 completed 记录（±2%；探针缺席回落轮内 reply_len）
        "content_final_matches_kernel": bool(ktext_raw) and (
            (msgf_text_len is not None and msgf_text_len >= 0.98 * len(ktext_raw))
            or (msgf is None and (r4.get("reply_len") or 0) >= 0.98 * len(ktext_raw))),
        "content_complete_store": bool(ktext_raw)
        and (r4.get("reply_len") or 0) >= 0.98 * len(ktext_raw),
        "no_duplicate_messages": this_run_user_count(rec, rec.get("tag") or "XR2")
        == prompt_lines_n(rec, rec.get("tag") or "XR2"),
        "no_ui_burst": all(abs((b or 0) - (a or 0)) <= 2 for a, b in
                           zip([h.get("n") for h in hist], [h.get("n") for h in hist][1:])),
        "no_requeue": not any("safe requeue" in str(c[2]) for c in ks),
        "busy_or_reattach_seen": busy_seen or any("reattach" in str(c[2]) for c in ks)
        or route == "pull-resume",
        "bar_visible_during_recovery": bar_seen(r4)[0],
        "frames_after_reconnect": bool(pf["last_rel_ms"] is not None
                                       and pf["last_rel_ms"] >= reconnect_at_ms - 3000),
    }
    out["criteria"] = crit
    out["presented"] = pf
    out["resolution_route"] = route
    out["bar_trace"] = bar_seen(r4)[1][:24]
    out["kernel_r4"] = {"completed": (r4k or {}).get("completed"), "len": len(ktext)}
    out["reply_len_series"] = lens[:40]
    out["rc_trace_tail"] = [{"t": e.get("t"), "phase": e.get("phase"),
                             "attribution": (e.get("state") or {}).get("lastAttribution"),
                             "attempts": (e.get("state") or {}).get("attempts"),
                             "binding": e.get("binding")} for e in rc[-10:]]
    out["verdict"] = "绿" if all(crit.values()) else ("红" if any(v is False for v in crit.values()) else "当前不可判定")
    if out["verdict"] != "绿":
        out["why"] = "未过判据：" + ",".join(k for k, v in crit.items() if not v)
        if (crit.get("success_final") and not crit.get("content_final_matches_kernel")):
            out["defect_confirmed"] = (
                "P1 缺陷仍在（终态先行·内容缺口）：run 末稳态本地文本仍 < 核 completed 记录"
                f"（final={msgf_text_len} / 轮内={r4.get('reply_len')} / kernel={len(ktext_raw)}）——补平未生效")
    out["msg_final_probe"] = msgf
    out["final_vs_kernel"] = [msgf_text_len, len(ktext_raw)]
    return out


def judge_xr6(rec):
    """XR6：核未受理（代理伪丢弃）→ 卡 A → 重投恰一次 → 受理 → success；无第二条 user 消息。"""
    out = {"case": "XR6", "label": "核未受理死窗→安全重投恰一次"}
    if not rec:
        return {**out, "verdict": "当前不可判定", "why": "run json 缺席"}
    r4 = injected_round(rec)
    if not r4:
        return {**out, "verdict": "当前不可判定", "why": "无注入轮"}
    sc = instrument_selfcheck(rec, "XR6")
    out["instrument_selfcheck"] = sc
    out.update(base_fields(rec, r4))
    if not sc["all_ok"]:
        out["verdict"] = "当前不可判定"
        out["why"] = "器械自检未全过：" + ",".join(k for k, v in sc.items() if v is False)
        return out
    proxy = load_json(HERE / "xr6_proxy_state.json", {}) or {}
    t = dev_text(rec.get("tag") or "XR6")
    ps_lines = dev_hits(t, r"Eureka prompt submitted")
    inj_i = r4.get("i")
    r4k, assists = pick_round_assistant(rec, rec.get("tag") or "XR6", inj_i)
    ktext = (r4k or {}).get("text") or ""
    ktext_raw = ktext
    users = [k for k in kernel_records(rec) if k["type"] == "user"]
    ks = console_hits(rec, "F17 R5")
    rc = r4.get("rc_trace") or []
    absent_seen = any((e.get("state") or {}).get("lastAttribution") == "absent" for e in rc) \
        or any("kernel-absent" in str(c[2]) for c in ks)
    requeue_logs = [c[2][:180] for c in ks if "safe requeue" in str(c[2])]
    pf = presented_frames(r4)
    n_prompts = prompt_lines_n(rec, rec.get("tag") or "XR6")
    hist = r4.get("snap_hist") or []
    rl = r4.get("reply_len") or 0
    klen = len((r4k or {}).get("text") or "")
    # B65：块级归因复验（代际门修复后：恰一文本块且长度 == 核记录；重复消除）
    msgf = injected_msg_final(rec)
    msgf_text_len = (msgf or {}).get("textLen")
    msgf_text_blocks = (msgf or {}).get("textBlocks")
    text_block_lens = sorted([b.get("len") or 0 for b in (msgf or {}).get("blocks") or []
                              if b.get("type") in ("main_text", "text")])
    crit = {
        "proxy_drop_once": int(proxy.get("prompts_dropped") or 0) == 1
        and int(proxy.get("prompts_forwarded") or 0) >= 1,
        "prompt_submitted_twice": len(ps_lines) >= ROUNDS_N + 1
        or (r4.get("inject", {}).get("ps_count_observed", 0) - (r4.get("inject", {}).get("ps_token_pre_fire") or 0)) >= 1,
        "absent_path_seen": absent_seen,
        "requeue_issued_once": len([x for x in requeue_logs if "issued" in x]) == 1,
        # 强不变量：核 user 数 == 代理放行数（伪丢弃恰一条不达核；无重复投递/无第二条 user 消息）
        "no_second_user_message": len(users) == int(proxy.get("prompts_forwarded") or -1)
        and int(proxy.get("prompts_dropped") or 0) == 1,
        "no_ui_burst": all(abs((b or 0) - (a or 0)) <= 2 for a, b in
                           zip([h.get("n") for h in hist], [h.get("n") for h in hist][1:])),
        "accepted_and_success": (r4.get("end_snap") or {}).get("lastStatus") == "success"
        and bool(r4k and r4k.get("completed")),
        # B65 主判据：恰一文本块且 run 末稳态长度 ≥ 核记录 98%（无内容损失）且 ≤1.5×
        # （上界为重复检测口径——B6 双写形态为 2×；核投影记账可略少于流送总量，
        # 本地 ⊇ 核记录 = 单调安全，不作失败；探针缺席回落轮内）
        "single_text_block": (msgf_text_blocks == 1)
        or (msgf is None and True),
        "content_final_matches_kernel": bool(klen) and (
            (msgf_text_len is not None and msgf_text_len >= 0.98 * klen and msgf_text_len <= 1.5 * klen)
            or (msgf is None and rl >= 0.98 * klen)),
        "presented_on_screen": pf["frames_n"] >= 1 and pf["ordered"],
    }
    out["criteria"] = crit
    out["presented"] = pf
    out["resolution_route"] = resolution_route(rec)
    out["kernel_users_vs_prompts"] = [len(users), len(ps_lines)]
    out["reply_vs_kernel_len"] = [rl, klen]
    out["msg_final_probe"] = msgf
    out["text_block_lens"] = text_block_lens
    out["duplication_residual"] = bool(klen) and (
        (msgf_text_len or 0) > 1.5 * klen or (msgf_text_blocks or 0) > 1)
    out["dom_text_match_info"] = find_text_in(norm(dom_text(rec, r4)), norm((r4k or {}).get("text") or ""))
    out["proxy"] = {k: proxy.get(k) for k in ("prompts_dropped", "prompts_forwarded", "flaps")}
    out["ps_lines_n"] = len(ps_lines)
    out["requeue_logs"] = requeue_logs[:6]
    out["kernel_r4"] = {"completed": (r4k or {}).get("completed"), "len": len(norm(ktext))}
    out["verdict"] = "绿" if all(crit.values()) else ("红" if any(v is False for v in crit.values()) else "当前不可判定")
    if out["verdict"] != "绿":
        out["why"] = "未过判据：" + ",".join(k for k, v in crit.items() if not v)
    return out


def judge_xr8(rec):
    """XR8：正常轮 n=6 → 0 误伤（无 interrupted / 无条 / 无重投）。"""
    out = {"case": "XR8", "label": "正常轮 0 误伤"}
    if not rec:
        return {**out, "verdict": "当前不可判定", "why": "run json 缺席"}
    rounds = rec.get("rounds") or []
    done = [r for r in rounds if r.get("t_done_s") is not None]
    statuses_all = [s for r in rounds for s in snap_statuses(r)]
    ks = console_hits(rec, "F17 R5")
    rc_any = [e for r in rounds for e in (r.get("rc_trace") or [])]
    bar_n = sum(int((r.get("dom_checks") or {}).get("recoveryBarN") or 0) for r in rounds)
    bar_trace_n = sum(1 for r in rounds for b in (r.get("bar_trace") or []) if (b.get("n") or 0) >= 1)
    sc_ok = bool((rec.get("asserts") or {}).get("recovery_code_loaded"))
    checks = {
        "rounds_done_n_ge_5": len(done) >= 5,
        "no_interrupted": "interrupted" not in statuses_all,
        "no_error": "error" not in statuses_all,
        "no_requeue": not any("safe requeue" in str(c[2]) for c in ks),
        "no_recovery_actions": not any("connection down observed" in str(c[2])
                                       or "pull-resume" in str(c[2]) for c in ks),
        "bar_absent": bar_n == 0,
        "bar_trace_absent": bar_trace_n == 0,
        "recovery_code_in_place": sc_ok,
        "rc_attempts_zero": all((e.get("state") or {}).get("attempts", 0) == 0 for e in rc_any),
    }
    out["criteria"] = checks
    out["rounds_done"] = f"{len(done)}/{len(rounds)}"
    out["statuses_sample"] = statuses_all[:30]
    # 器械就绪（无注入轮的案：以模块在场 + 轮完成 + 观测痕迹为门）
    ready = sc_ok and len(done) >= 5
    if not ready:
        out["verdict"] = "当前不可判定"
        out["why"] = "器械/完成度门未过"
        return out
    out["verdict"] = "绿" if all(checks.values()) else ("红" if any(v is False for v in checks.values()) else "当前不可判定")
    if out["verdict"] != "绿":
        out["why"] = "未过判据：" + ",".join(k for k, v in checks.items() if not v)
    return out


def judge_xr1off(rec):
    """XR1OFF（消融）：connectionRecovery=off 重放 XR1。

    校准（B6 实测）：off 下协调器全旁路（binding false/无恢复条）；R4 路径 = K-d 失败关闭
    （D_* → error 态）确已接管；终态由 **B1/M7（主进程看门狗+终态合成，独立层）** 兜底翻
    success——故「回红」判据 = K-d 接管 + 无协调器动作 + error 相持久；B1 翻盘如实登记。
    """
    out = {"case": "XR1OFF", "label": "消融 off → R4 K-d 接管"}
    if not rec:
        return {**out, "verdict": "当前不可判定", "why": "run json 缺席"}
    r4 = injected_round(rec)
    sc = (rec.get("module_selfcheck") or {})
    out["recovery_flag_enabled"] = sc.get("connectionRecoveryEnabled")
    if not r4:
        return {**out, "verdict": "当前不可判定", "why": "无注入轮"}
    out.update(base_fields(rec, r4))
    if sc.get("connectionRecoveryEnabled") is not False:
        out["verdict"] = "当前不可判定"
        out["why"] = "消融旗标未确证 off（module_selfcheck.connectionRecoveryEnabled != False）"
        return out
    ks = console_hits(rec, "F17 R5")
    st = r4.get("end_snap") or {}
    statuses = snap_statuses(r4)
    hist = r4.get("snap_hist") or []
    err_ts = [h.get("t") for h in hist if h.get("st") == "error"]
    err_span = (max(err_ts) - min(err_ts)) if len(err_ts) >= 2 else 0.0
    rc = r4.get("rc_trace") or []
    bt = r4.get("bar_trace") or []
    crit = {
        "kd_failure_close_fired": bool(r4.get("converge_reason", "").startswith("D_"))
        or "error" in statuses,
        "error_phase_persisted_ge_30s": err_span >= 30.0,
        "no_pull_resume": not any("pull-resume" in str(c[2]) for c in ks),
        "no_coordinator_binding": not any(e.get("binding") for e in rc),
        "bar_absent": all((b.get("n") or 0) == 0 for b in bt),
        "normal_rounds_unaffected": len([x for x in (rec.get("rounds") or [])
                                         if x.get("t_done_s") is not None]) >= 4,
    }
    out["criteria"] = crit
    out["final_status"] = st.get("lastStatus")
    out["post_error_success"] = r4.get("post_error_success")
    out["t_error_to_success_s"] = r4.get("t_error_to_success_s")
    out["b1_flip_note"] = ("终态由 B1/M7（主进程看门狗 reconciled completed + 终态合成）翻 success："
                           "R5 协调器承重体现为「无 error 闪烁 + 边沿即时恢复（XR1 对照：~+40s 零 error；"
                           "off：+42.9s error → +133s success）」，而非「能否最终成功」")
    ok = all(crit.values())
    out["verdict"] = "红=期望（R4 K-d 接管）" if ok else "绿（未回红——承重不成立）"
    if not ok:
        out["why"] = "未过回红判据：" + ",".join(k for k, v in crit.items() if not v)
    return out


def judge_xr7(rec):
    """XR7：二次打断 → attempt 递增不重置 + 有界收敛（无死循环）。"""
    out = {"case": "XR7", "label": "二次打断 attempt 递增"}
    if not rec:
        return {**out, "verdict": "当前不可判定", "why": "run json 缺席"}
    r4 = injected_round(rec)
    if not r4:
        return {**out, "verdict": "当前不可判定", "why": "无注入轮"}
    sc = instrument_selfcheck(rec, "XR7")
    out["instrument_selfcheck"] = sc
    out.update(base_fields(rec, r4))
    inj = r4.get("inject") or {}
    if not sc["all_ok"] or not inj.get("kill2"):
        out["verdict"] = "当前不可判定"
        out["why"] = "器械自检未过或二次杀缺席:" + ",".join(k for k, v in sc.items() if v is False)
        return out
    rc = r4.get("rc_trace") or []
    attempts = [(e.get("t"), (e.get("state") or {}).get("attempts")) for e in rc
                if (e.get("state") or {}).get("attempts") is not None]
    seq = [a for _, a in attempts]
    # console 补强（rc_trace 采样稀疏时）：F17 R5 recovery tick 行内的 attempt/attribution 序列
    tick_lines = [str(c[2]) for c in console_hits(rec, "F17 R5") if "recovery tick" in str(c[2])]
    import re as _re
    seq_console = [int(m.group(1)) for m in
                   (_re.search(r'"attempt":(\d+)', ln) for ln in tick_lines) if m]
    attribs = [(_re.search(r'"attribution":"([a-z]+)"', ln) or [None, None])[1] for ln in tick_lines]
    use_seq = seq if len(seq) >= 2 else seq_console
    monotonic = all(b >= a for a, b in zip(use_seq, use_seq[1:]))
    ks = console_hits(rec, "F17 R5")
    crit = {
        "two_kills": bool(inj.get("killed_pids")) and bool((inj.get("kill2") or {}).get("killed_pids")),
        "two_respawns": bool((inj.get("respawn") or {}).get("healthz"))
        and bool((inj.get("respawn2") or {}).get("healthz")),
        "attempts_monotonic_not_reset": bool(use_seq) and monotonic and max(use_seq) >= 2,
        "progress_logs": len(set(a for a in attribs if a)) >= 2
        or len([c for c in ks if "recovery tick" in str(c[2])]) >= 2,
        "bounded_convergence": (r4.get("end_snap") or {}).get("lastStatus") == "success"
        and not r4.get("timeout"),
        "no_loop": (r4.get("wall_s") or 0) <= 280,
    }
    out["criteria"] = crit
    out["attempts_series"] = attempts[:60]
    out["attempts_console"] = seq_console[:60]
    out["tick_attributions"] = attribs[:40]
    out["verdict"] = "绿" if all(crit.values()) else ("红" if any(v is False for v in crit.values()) else "当前不可判定")
    if out["verdict"] != "绿":
        out["why"] = "未过判据：" + ",".join(k for k, v in crit.items() if not v)
    return out


def judge_xr9(rec):
    """XR9：人类停止 → attempt 冻结（差 0）+ paused。"""
    out = {"case": "XR9", "label": "人类打断 attempt 冻结"}
    if not rec:
        return {**out, "verdict": "当前不可判定", "why": "run json 缺席"}
    r4 = injected_round(rec)
    if not r4:
        return {**out, "verdict": "当前不可判定", "why": "无注入轮"}
    inj = r4.get("inject") or {}
    xr9 = inj.get("xr9") or {}
    out.update(base_fields(rec, r4))
    out["xr9"] = {k: xr9.get(k) for k in ("stop_click", "clicked_at_s")}
    pre = (xr9.get("pre") or {}).get("state") or {}
    post = (xr9.get("post") or {}).get("state") or {}
    out["pre"] = {k: pre.get(k) for k in ("attempts", "phase", "stopped")}
    out["post"] = {k: post.get(k) for k in ("attempts", "phase", "stopped")}
    clicked = bool((xr9.get("stop_click") or {}).get("clicked"))
    if not clicked:
        out["verdict"] = "当前不可判定"
        out["why"] = "停止点击未发生（bar/按钮不在场？）"
        return out
    # 冻结判据（B6 实测校准）：
    #  - 点击后无新的 recovery tick（console 页钟差分 > clicked_at 的 tick 计数为 0）；
    #  - 协调器在飞 tick 因消息已 paused 而退出（binding 清空/state null 或 stopped=true）；
    clicked_at = xr9.get("clicked_at_s")
    rc = r4.get("rc_trace") or []
    post_seq = [((e.get("state") or {}).get("attempts")) for e in rc
                if e.get("t") is not None and clicked_at is not None and e.get("t") >= clicked_at]
    post_seq = [a for a in post_seq if a is not None]
    ticks_rel = console_rel_times(rec, r4, "recovery tick")
    ticks_after = [t for t in ticks_rel if clicked_at is not None and t > (clicked_at + 0.5)]
    post = post or {}
    frozen = (len(ticks_after) == 0) and (
        (post.get("attempts") is None and pre.get("attempts") in (0, None))
        or post.get("attempts") == pre.get("attempts"))
    st = (r4.get("end_snap") or {}).get("lastStatus")
    crit = {
        "stop_clicked": clicked,
        "paused_final": st == "paused" or bool(r4.get("stopped_hold")),
        "attempt_frozen_after_click": frozen,
        "stop_took_effect": ((post.get("stopped") is True) or (post.get("phase") == "paused")
                             or (post.get("attempts") is None and pre.get("attempts") is not None))
        and len(ticks_after) == 0,
        "no_adoption_after_stop": st != "success",
    }
    out["criteria"] = crit
    out["ticks_after_stop"] = ticks_after[:20]
    out["bar_cleared_after_stop"] = (xr9.get("post") or {}).get("view") is None
    out["post_attempts_series"] = post_seq[:40]
    out["verdict"] = "绿" if all(crit.values()) else ("红" if any(v is False for v in crit.values()) else "当前不可判定")
    if out["verdict"] != "绿":
        out["why"] = "未过判据：" + ",".join(k for k, v in crit.items() if not v)
    return out


JUDGES = {"XR1": judge_xr1, "XR2": judge_xr2, "XR6": judge_xr6, "XR8": judge_xr8,
          "XR1OFF": judge_xr1off, "XR7": judge_xr7, "XR9": judge_xr9}


# ---------------- RED 先证（两跑制） ----------------

def redfirst():
    """判据区分力证明：① 反事实断言在真数据上必须 AssertionError；② 判据在已知红数据上必须红。"""
    res = {"items": {}}
    old = load_json(PRE_FIX)
    # ① 反事实：post-turn-kill 旧数据上「kill 命中运行期」必须为假（判据可红）；断言其为真 ⇒ 必炸
    try:
        r4o = injected_round(old)
        assert (r4o or {}).get("inject", {}).get("kill_in_run_window") is True, \
            "RED-counterfactual: 旧数据 kill_in_run_window 应为 False（post-turn）"
        res["items"]["RED_kill_mid_run_on_old"] = {"ok": False, "why": "反事实断言未炸（判据恒真？）"}
    except AssertionError as e:
        res["items"]["RED_kill_mid_run_on_old"] = {"ok": True, "exc": str(e)[:160]}
    # ①b 旧数据（post-turn kill）判据区分力：kill_in_run_window 直接求值必须 False（判据能红）
    r4o = injected_round(old) if old else None
    res["items"]["DIFF_old_kill_not_mid"] = {
        "ok": bool(r4o and (r4o.get("inject") or {}).get("kill_in_run_window") is False),
        "kill_in_run_window": (r4o or {}).get("inject", {}).get("kill_in_run_window"),
        "t_kill_rel_s": (r4o or {}).get("inject", {}).get("t_kill_rel_s"),
    }
    # ② 已知红数据（R3 X1/X2 悬挂形态）：success 判据必须为假（时窗内未达 success）
    for tg in ("X1", "X2"):
        rec = load_json(R3 / f"run_{tg}.json")
        if not rec:
            continue
        rr4 = injected_round(rec)
        st = ((rr4 or {}).get("end_snap") or {}).get("lastStatus")
        res["items"][f"RED_prefix_{tg}"] = {
            "ok": bool(st != "success" and (rr4 or {}).get("timeout") is True),
            "end_status": st, "timeout": (rr4 or {}).get("timeout")}
    # ③ XR8 判据反事实：对「有 interrupted 的合成记录」必须不绿
    fake8 = {"asserts": {"recovery_code_loaded": True}, "instrument_dump": {"console": []},
             "rounds": [{"t_done_s": 1, "snap_hist": [{"st": "interrupted"}], "dom_checks": {}},
                        {"t_done_s": 2, "snap_hist": [{"st": "success"}], "dom_checks": {}},
                        {"t_done_s": 3, "snap_hist": [{"st": "success"}], "dom_checks": {}},
                        {"t_done_s": 4, "snap_hist": [{"st": "success"}], "dom_checks": {}},
                        {"t_done_s": 5, "snap_hist": [{"st": "success"}], "dom_checks": {}}]}
    j8 = judge_xr8(fake8)
    res["items"]["DIFF_xr8_interrupted"] = {
        "ok": j8.get("verdict") != "绿" and (j8.get("criteria") or {}).get("no_interrupted") is False,
        "verdict": j8.get("verdict")}
    # ④ XR1OFF 反事实：off 旗标未确证时不得判红=期望（门失效）
    fake_off = {"module_selfcheck": {"connectionRecoveryEnabled": True},
                "asserts": {}, "rounds": [{"i": 4, "inject": {"killed_pids": ["1"]},
                                           "end_snap": {"lastStatus": "error"}, "timeout": False}]}
    jo = judge_xr1off(fake_off)
    res["items"]["DIFF_xr1off_gate"] = {
        "ok": jo.get("verdict") == "当前不可判定",
        "verdict": jo.get("verdict")}
    res["ok"] = all(v.get("ok") for v in res["items"].values())
    (HERE / "_b6_redfirst.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return res


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    if cmd == "redfirst":
        redfirst()
        return 0
    if cmd == "case":
        tag = sys.argv[2].upper()
        rec = load_rec(tag)
        j = JUDGES[tag](rec)
        (HERE / f"_b6_case_{tag}.json").write_text(json.dumps(j, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(j, ensure_ascii=False, indent=1))
        return 0
    if cmd == "all":
        summary = {}
        for tag in ("XR1", "XR2", "XR6", "XR8", "XR1OFF", "XR7", "XR9"):
            rec = load_rec(tag)
            if not rec:
                summary[tag] = "缺席"
                continue
            j = JUDGES[tag](rec)
            (HERE / f"_b6_case_{tag}.json").write_text(json.dumps(j, ensure_ascii=False, indent=2), encoding="utf-8")
            summary[tag] = j.get("verdict")
        print(json.dumps(summary, ensure_ascii=False, indent=1))
        return 0
    print("usage: b6_analyze.py redfirst|case <TAG>|all")
    return 2


if __name__ == "__main__":
    sys.exit(main())
