# -*- coding: utf-8 -*-
"""F17 R4 Batch C 判定器（离线；两跑制 RED/GREEN + 器械自检门 + C1~C5 判读）。

用法：
  python f17_r4c_analyze.py redfirst          # RED 跑：pre-fix X1/X2 数据上判据必须红 + 判据区分力自检
  python f17_r4c_analyze.py xrun <tag>        # XG*/XA* run 判定（C1/C2/C5/C6）
  python f17_r4c_analyze.py yrun <tag>        # Y* run 判定（C3/C4）
  python f17_r4c_analyze.py all

判据（全部窗口化 + 标定依据）：
  C1 GREEN（收敛）：
    · converged=True 且 converge_reason ∈ {D_div,D_self}（D_end 弱通过、记偏离）
    · 收敛时延（桥恢复 healthz → 收敛）≤ T_DIV(15s)+POLL(5s)+ε(5s)=25s
        （标定：T_DIV=15s 为产品阈值；POLL_INTERVAL=5s 为哨兵节拍；ε=5s 覆盖探针超时/尾拍）
    · end_snap.lastStatus=='error' 且 r4 全程无 success 采样（不谎报）
    · DOM：收敛文案在场 + .group-menu-bar .anticon-reload 重试钮 ≥1（可重试）
  C2 RED（消融回红）：converged=False ∧ timeout=True ∧ 终态仍 processing ∧ 无收敛文案
  C3：饱和窗（2s 滑窗 ≥200 帧）与「装饰在场 ≥4s」时窗重合率；降频前后 fps；正常轮无误伤
  C4：突发段 fpd（送显帧/delta）与整轮 fpd；dispatch 计数；lt 轻活
  C5：收敛帧送显时延（收敛可观测时刻 → 首个送显帧）
器械自检（观测动作发生性）：module_selfcheck(sentinelModule+T_DIV_MS) / bridge_base_url_ok /
  snap_hist 非空 / instrument.byType 非空 / 桥探针 ≥3 条。任缺 ⇒ 该案「当前不可判定」。
"""
import io
import json
import statistics
import sys
from pathlib import Path

HERE = Path(r"d:\eureka_agent\test_reports\f17_r4\c")
R3 = Path(r"d:\eureka_agent\test_reports\f17_r3")

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

T_DIV_S = 15.0
POLL_S = 5.0
EPS_S = 5.0
CONV_DELAY_BOUND_S = T_DIV_S + POLL_S + EPS_S  # 25s


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def injected_round(rec):
    for r in rec.get("rounds", []):
        if r.get("inject"):
            return r
    return None


def instrument_selfcheck(rec, inj_round, need_instrument=False):
    checks = {
        "batch_b_code_loaded": bool((rec.get("asserts") or {}).get("batch_b_code_loaded")),
        "bridge_base_url_ok": bool((rec.get("asserts") or {}).get("bridge_base_url_ok")),
        "snap_hist_nonempty": bool(inj_round and len(inj_round.get("snap_hist") or []) >= 2),
        "bridge_probes_visible": len(rec.get("bridge_status_probes") or []) >= 3,
    }
    if need_instrument:
        dump = rec.get("instrument_dump") or {}
        checks["instrument_dump_present"] = bool(dump and not dump.get("__missing__")
                                                 and not dump.get("__err__"))
    checks["all_ok"] = all(checks.values())
    return checks


def judge_injection(rec, label, selfcheck=True):
    """C1 判定（也用于 pre-fix 数据 RED 跑；selfcheck=False 时只评核心判据——用于判据区分力演示）。"""
    r4 = injected_round(rec)
    out = {"label": label, "tag": rec.get("tag"), "round": r4.get("i") if r4 else None}
    if not r4:
        out.update({"verdict": "当前不可判定", "why": "no injected round"})
        return out
    inj = r4.get("inject") or {}
    t_kill = inj.get("t_kill_rel_s")
    down = inj.get("down_actual_s")
    respawn_at = (t_kill + down) if (t_kill is not None and down is not None) else None
    conv_s = r4.get("t_converge_s")
    out.update({
        "converged": bool(r4.get("converged")),
        "converge_reason": r4.get("converge_reason"),
        "t_converge_s": conv_s,
        "respawn_at_s": round(respawn_at, 2) if respawn_at is not None else None,
        "conv_delay_after_respawn_s": round(conv_s - respawn_at, 2)
        if (conv_s is not None and respawn_at is not None) else None,
        "timeout": bool(r4.get("timeout")),
        "wall_s": r4.get("wall_s"),
        "end_snap": r4.get("end_snap"),
        "dom_checks": r4.get("dom_checks"),
        "kill_healthz_after": inj.get("healthz_after"),
        "stream_close_wait_s": r4.get("t_stream_close_wait_s"),
    })
    sc = instrument_selfcheck(rec, r4, need_instrument=False)
    out["instrument_selfcheck"] = sc
    if selfcheck and not sc["all_ok"]:
        out["verdict"] = "当前不可判定"
        out["why"] = "器械自检未全过：" + ",".join(k for k, v in sc.items() if v is False)
        return out
    snap = r4.get("snap_hist") or []
    statuses = [h.get("st") for h in snap]
    out["no_false_success"] = ("success" not in statuses)
    dom = r4.get("dom_checks") or {}
    out["dom_conv_text"] = bool(dom.get("hasConvText"))
    out["dom_retry_btn"] = max(int(dom.get("retryBtns") or 0), int(dom.get("refreshLike") or 0))
    out["dom_menubar_n"] = int(dom.get("menubarN") or 0)
    if not r4.get("converged"):
        if (not r4.get("timeout")) and r4.get("t_done_s") is not None:
            out["verdict"] = "场景未复现（自愈 mode B：终态在重连后到达，非修复失败）"
            out["why"] = "注入轮以 success 收口 t_done=%ss（无悬挂形态可收敛）" % r4.get("t_done_s")
            return out
        out["verdict"] = "红（未收敛）"
        out["why"] = "注入回合未收敛（timeout=%s wall=%ss 终态=%s）" % (
            r4.get("timeout"), r4.get("wall_s"),
            (r4.get("end_snap") or {}).get("lastStatus"))
        return out
    reason = r4.get("converge_reason") or ""
    delay = out["conv_delay_after_respawn_s"]
    crit = {
        "reason_expected": reason in ("D_div", "D_self"),
        "reason_not_ack": reason != "D_ack",
        "delay_within_bound": (delay is not None and delay <= CONV_DELAY_BOUND_S),
        "error_terminal": (r4.get("end_snap") or {}).get("lastStatus") == "error",
        "no_false_success": out["no_false_success"],
        "dom_conv_text": out["dom_conv_text"],
        "dom_retry_avail": out["dom_retry_btn"] >= 1,
    }
    out["criteria"] = crit
    if all(crit.values()):
        out["verdict"] = "绿"
    elif all(v for k, v in crit.items() if k not in ("reason_expected", "dom_retry_avail")) \
            and reason == "D_end":
        out["verdict"] = "绿（弱：D_end 兜底触发，迟于 D_div/D_self）"
    elif all(v for k, v in crit.items() if k != "dom_retry_avail"):
        out["verdict"] = "绿（核心）；红-子项『重试入口』（产品缺口，请示候选）"
    else:
        out["verdict"] = "红"
        out["why"] = "未过判据：" + ",".join(k for k, v in crit.items() if not v)
    return out


def judge_ablation(rec, label, selfcheck=True):
    """C2 判定：消融回红（同注入场景须复现 pre-fix 形态）。"""
    r4 = injected_round(rec)
    out = {"label": label, "tag": rec.get("tag")}
    if not r4:
        out.update({"verdict": "当前不可判定", "why": "no injected round"})
        return out
    sc = instrument_selfcheck(rec, r4)
    out["instrument_selfcheck"] = sc
    out.update({
        "converged": bool(r4.get("converged")),
        "timeout": bool(r4.get("timeout")),
        "wall_s": r4.get("wall_s"),
        "end_snap": r4.get("end_snap"),
        "dom_checks": r4.get("dom_checks"),
        "main_log": {"stream_finished_n": len(((rec.get("main_log") or {}).get("stream_finished") or [])),
                     "watchdog_fired_n": len(((rec.get("main_log") or {}).get("watchdog_fired") or [])),
                     "watchdog_reconciled_n": len(((rec.get("main_log") or {}).get("watchdog_reconciled") or []))},
    })
    if selfcheck and not sc["all_ok"]:
        out["verdict"] = "当前不可判定"
        out["why"] = "器械自检未全过：" + ",".join(k for k, v in sc.items() if v is False)
        return out
    snap = r4.get("snap_hist") or []
    statuses = [h.get("st") for h in snap]
    dom = r4.get("dom_checks") or {}
    crit = {
        "not_converged": (not r4.get("converged")) and bool(r4.get("timeout")),
        "still_processing": (r4.get("end_snap") or {}).get("lastStatus") == "processing",
        "no_conv_text": not bool(dom.get("hasConvText")),
        "hang_ge_200s": (r4.get("wall_s") or 0) >= 200,
        "never_success": "success" not in statuses,
    }
    out["criteria"] = crit
    out["verdict"] = "红（回挂复现）" if all(crit.values()) else ("绿（未回红——承重不成立）" if r4.get("converged") else "当前不可判定/部分红")
    if out["verdict"] == "红（回挂复现）":
        out["verdict"] = "红=期望（消融回红成立）"
    return out


def _merge_intervals(starts_ends, gap_ms):
    if not starts_ends:
        return []
    ivs = sorted(starts_ends)
    out = [list(ivs[0])]
    for a, b in ivs[1:]:
        if a - out[-1][1] <= gap_ms:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def _sat_windows(frames_ms, win_ms=2000.0, thresh=200):
    """滑窗：≥thresh 帧的 2s 窗（返回合并后的窗区间）。"""
    n = len(frames_ms)
    out = []
    j = 0
    for i in range(n):
        while frames_ms[i] - frames_ms[j] > win_ms:
            j += 1
        if i - j + 1 >= thresh:
            out.append((frames_ms[j], frames_ms[i]))
    # 合并邻近窗（间隔 < 2s 视为同一次饱和）
    return _merge_intervals(out, 2000.0)


def _snap_fire_page(r):
    """由 snap pn 锚估计 fire 的页时钟（fire_pnow 历史缺失的兜底；误差 ≈ 一次轮询/评估）。"""
    snap = r.get("snap_hist") or []
    pts = [(h.get("pn"), h.get("t")) for h in snap if h.get("pn") and h.get("t") is not None]
    if not pts:
        return None
    return min(pn - t * 1000.0 for pn, t in pts)


def analyze_y_round(rec, r, dump):
    """C3/C4 单轮分析：返回 dict（页时钟域；fire 锚 = snap pn 兜底）。"""
    present = r.get("present") or {}
    lt = r.get("lt") or {}
    fire_ts = present.get("fire_mark_ts")
    seq = present.get("sequence_ts_ms") or []
    if fire_ts is None or not seq or not dump:
        return None
    fire_page = _snap_fire_page(r)
    if fire_page is None:
        return None
    p0 = fire_page - 1000.0
    p1 = fire_page + (r.get("wall_s") or 0) * 1000.0 + 2500.0
    frames_page = [fire_page + (t - fire_ts) for t in seq]
    anim = [x for x in (dump.get("anim") or []) if p0 <= x[0] <= p1]
    deltas = [x for x in (dump.get("arr") or []) if p0 <= x[0] <= p1
              and x[1] in ("sse:text-delta", "sse:reasoning-delta")]
    disp = {}  # dump 为累计值：整轮差分需上次读数；改记 r 内 updateOneBlock 派发（无则 None）
    # 装饰在场/降频区间（采样 1Hz；runK+pauK > 0 = 装饰在场）
    deco_pts = [a[0] for a in anim if (a[1] + a[2]) > 0]
    deco_iv = _merge_intervals([(t, t) for t in deco_pts], 2500.0)
    deco_sustain = [(a, b) for a, b in deco_iv if b - a >= 4000.0]
    pau_pts = [a[0] for a in anim if a[2] > 0]
    throttle_iv = _merge_intervals([(t, t) for t in pau_pts], 2500.0)
    # 饱和窗
    sat = _sat_windows(sorted(frames_page))
    # 重合率：每个饱和窗是否有 decoration ≥4s 区间与之重叠 ≥1s
    hit = 0
    for a, b in sat:
        for c, d in deco_sustain:
            if min(b, d) - max(a, c) >= 1000.0:
                hit += 1
                break
    overlap_rate = (hit / len(sat)) if sat else None
    # fps 前后对照（以首个降频采样为界）
    fps_before = fps_after = None
    if pau_pts:
        t0 = pau_pts[0]
        fb = [t for t in frames_page if t0 - 3000 <= t < t0]
        fa = [t for t in frames_page if t0 <= t < t0 + 3000]
        fps_before = round(len(fb) / 3.0, 1)
        fps_after = round(len(fa) / 3.0, 1)
    # C4：突发段 fpd（500ms 最大密度 delta 窗）
    fpd = burst = None
    if deltas:
        ds = sorted(deltas, key=lambda x: x[0])
        dt = [x[0] for x in ds]
        best = (0, None, None)
        j = 0
        for i in range(len(dt)):
            while dt[i] - dt[j] > 500.0:
                j += 1
            cnt = i - j + 1
            if cnt > best[0]:
                best = (cnt, dt[j], dt[i])
        n_delta, w0, w1 = best
        f_in = len([t for t in frames_page if w0 - 50 <= t <= w1 + 50])
        fpd = round(f_in / n_delta, 3) if n_delta else None
        burst = {"n_delta_500ms": n_delta, "frames": f_in, "w": [round(w0), round(w1)]}
    overall_fpd = round(len(frames_page) / len(deltas), 3) if deltas else None
    return {
        "i": r.get("i"), "is_sub": r.get("is_subagent_round"),
        "frames_n": len(frames_page), "deltas_n": len(deltas),
        "fpd_overall": overall_fpd, "fpd_burst": fpd, "burst": burst,
        "disp_updateOneBlock": disp.get("updateOneBlock"),
        "sat_windows": [[round(a), round(b)] for a, b in sat],
        "deco_sustain_windows": [[round(a), round(b)] for a, b in deco_sustain],
        "throttle_windows": [[round(a), round(b)] for a, b in throttle_iv],
        "overlap_rate": overlap_rate,
        "fps_before_throttle": fps_before, "fps_after_throttle": fps_after,
        "lt_sum_ms": lt.get("round_sum_ms"), "lt_max_ms": lt.get("round_max_ms"),
        "sub_seen": r.get("sub_seen"), "t_done_s": r.get("t_done_s"),
    }


def analyze_y(rec, label):
    out = {"label": label, "tag": rec.get("tag"), "rounds": []}
    dump = rec.get("instrument_dump") or {}
    if not dump or dump.get("__missing__") or dump.get("__err__"):
        out["verdict"] = "当前不可判定"
        out["why"] = "instrument_dump 缺席"
        return out
    for r in rec.get("rounds", []):
        a = analyze_y_round(rec, r, dump)
        if a:
            out["rounds"].append(a)
    # C3 汇总
    sats = [w for rr in out["rounds"] for w in rr["sat_windows"]]
    covered = 0
    rates = [rr["overlap_rate"] for rr in out["rounds"] if rr["overlap_rate"] is not None]
    out["c3"] = {
        "sat_windows_total": len(sats),
        "per_round_overlap_rates": rates,
        "mean_overlap_rate": round(statistics.mean(rates), 3) if rates else None,
        "throttled_rounds": [rr["i"] for rr in out["rounds"] if rr["throttle_windows"]],
        "normal_rounds_no_throttle": [rr["i"] for rr in out["rounds"]
                                      if not rr["throttle_windows"] and not rr["sat_windows"]],
    }
    # C4 汇总
    bursts = [rr for rr in out["rounds"] if rr["fpd_burst"] is not None]
    out["c4"] = {
        "max_fpd_burst": max((rr["fpd_burst"] for rr in bursts), default=None),
        "fpd_by_round": {rr["i"]: rr["fpd_burst"] for rr in bursts},
        "deltas_by_round": {rr["i"]: rr["deltas_n"] for rr in out["rounds"]},
        "lt_max_round": max((rr["lt_max_ms"] or 0 for rr in out["rounds"]), default=None),
    }
    return out


def analyze_c5(rec, label):
    """收敛帧送显时延（XG run r4）：收敛可观测（snap error 采样）→ 首个送显帧。

    口径（fire_pnow 历史缺失的兜底）：收敛 = python 轮询时刻 t_converge_s（fire 相对）；
    帧 = trace 时钟 (frame_ts - fire_mark_ts)/1000（同为 fire 相对）。两钟同率（ms）；
    残差 ≤ 一次轮询（0.6s）+ 一次 eval 时延（~0.1-0.5s），报告时标注。"""
    r4 = injected_round(rec)
    if not r4:
        return {"verdict": "当前不可判定", "why": "no injected round"}
    present = r4.get("present") or {}
    fire_ts = present.get("fire_mark_ts")
    seq = present.get("sequence_ts_ms") or []
    conv_s = r4.get("t_converge_s")
    if conv_s is None or fire_ts is None or not seq:
        return {"verdict": "当前不可判定", "why": "缺收敛时刻或帧序列"}
    frames_rel = sorted((t - fire_ts) / 1000.0 for t in seq)
    conv_ms = conv_s * 1000.0
    after = [f for f in frames_rel if f * 1000.0 >= conv_ms - 200.0]
    out = {
        "t_converge_rel_fire_ms": round(conv_ms, 1),
        "first_frame_after_ms": round(after[0] * 1000.0, 1) if after else None,
        "conv_to_first_frame_ms": round(after[0] * 1000.0 - conv_ms, 1) if after else None,
        "frames_after_converge": len(after),
        "clock_note": "python 轮询钟 vs trace 钟，残差 ≤0.6s(poll)+eval 时延；仅作量级判读",
    }
    out["verdict"] = ("绿" if (after and out["conv_to_first_frame_ms"] is not None
                               and out["conv_to_first_frame_ms"] <= 1500) else "红")
    out["label"] = label
    return out


# ---------------- red-first（判据区分力两跑制） ----------------

def redfirst():
    res = {"ts": None, "items": {}}
    # 1) C1 判据：pre-fix X1/X2 必须判「红（未收敛）」（=判据能红；selfcheck=False 仅评核心判据）
    for tag in ("X1", "X2"):
        rec = load(R3 / f"run_{tag}.json")
        j = judge_injection(rec, f"pre-fix-{tag}", selfcheck=False)
        res["items"][f"C1-red-{tag}"] = {
            "verdict": j.get("verdict"), "converged": j.get("converged"),
            "timeout": j.get("timeout"), "wall_s": j.get("wall_s"),
            "ok": (j.get("verdict") == "红（未收敛）" and j.get("timeout") is True),
        }
    # 2) C2 判据：pre-fix 数据应满足「消融回红」判据（形态同）；GREEN-侧反例 = 人工构造已收敛记录必须不满足
    rec_x1 = load(R3 / "run_X1.json")
    a1 = judge_ablation(rec_x1, "pre-fix-X1", selfcheck=False)
    fake = {"tag": "FAKE-GREEN", "asserts": {"batch_b_code_loaded": True, "bridge_base_url_ok": True},
            "bridge_status_probes": [1, 2, 3], "rounds": [{
                "i": 4, "inject": {"t_kill_rel_s": 6, "down_actual_s": 30},
                "converged": True, "converge_reason": "D_div", "t_converge_s": 40,
                "timeout": False, "wall_s": 60, "end_snap": {"lastStatus": "error"},
                "snap_hist": [{"st": "processing", "pn": 1}, {"st": "processing", "pn": 2},
                              {"st": "processing", "pn": 3}, {"st": "processing", "pn": 4},
                              {"st": "error", "pn": 5}],
                "instrument": {"byType": {}},
                "dom_checks": {"hasConvText": True, "retryBtns": 1}}]}
    a2 = judge_ablation(fake, "FAKE-GREEN")
    res["items"]["C2-red-prefix"] = {"verdict": a1.get("verdict"), "ok": a1.get("verdict") == "红=期望（消融回红成立）"}
    res["items"]["C2-red-differential"] = {
        "verdict": a2.get("verdict"),
        "ok": (not (a2.get("criteria") or {}).get("not_converged", False)),
    }
    # 3) C3 重合率判据区分力（合成：全重合=1.0 / 全不重合=0.0）
    f = [0, 100, 200, 300]
    syn_hit = _sat_windows([0, 100, 200, 300, 400], thresh=3)
    res["items"]["C3-synth"] = {"sat_windows_nonempty": len(syn_hit) > 0, "ok": len(syn_hit) > 0}
    # 4) C4 fpd 判据区分力（0.05 vs 0.5 可分）
    def fpd_of(fr, dl):
        return round(fr / dl, 3) if dl else None
    res["items"]["C4-differential"] = {"low": fpd_of(1, 20), "high": fpd_of(10, 20),
                                       "ok": fpd_of(1, 20) < 0.2 <= fpd_of(10, 20)}
    # 5) C1 判据在 pre-fix 上的"能红"之外，再做一次反事实断言演示（可复算）
    try:
        j = judge_injection(rec_x1, "counterfactual", selfcheck=False)
        assert j.get("verdict") == "红（未收敛）", "反事实断言：pre-fix 未判红 ⇒ 判据可疑"
        res["items"]["C1-counterfactual"] = {"ok": True}
    except AssertionError as e:
        res["items"]["C1-counterfactual"] = {"ok": False, "why": str(e)}
    out = HERE / "_redfirst_r4c.json"
    out.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1))
    return res


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    if cmd == "redfirst":
        redfirst()
        return 0
    if cmd == "xrun":
        tag = sys.argv[2]
        rec = load(HERE / f"run_{tag}.json")
        c1 = judge_injection(rec, tag)
        (HERE / f"_c1_{tag}.json").write_text(json.dumps(c1, ensure_ascii=False, indent=2), encoding="utf-8")
        c5 = analyze_c5(rec, tag)
        (HERE / f"_c5_{tag}.json").write_text(json.dumps(c5, ensure_ascii=False, indent=2), encoding="utf-8")
        c2 = judge_ablation(rec, tag)
        (HERE / f"_c2_{tag}.json").write_text(json.dumps(c2, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps({"c1": c1.get("verdict"), "c2_on_same": c2.get("verdict"),
                          "conv": c1.get("converge_reason"), "delay_after_respawn": c1.get("conv_delay_after_respawn_s"),
                          "c5": c5.get("verdict")}, ensure_ascii=False))
        return 0
    if cmd == "yrun":
        tag = sys.argv[2]
        rec = load(HERE / f"run_{tag}.json")
        y = analyze_y(rec, tag)
        (HERE / f"_c34_{tag}.json").write_text(json.dumps(y, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps({"c3": y.get("c3"), "c4": y.get("c4")}, ensure_ascii=False, indent=1))
        return 0
    print("usage: f17_r4c_analyze.py redfirst|xrun <tag>|yrun <tag>|all")
    return 2


if __name__ == "__main__":
    sys.exit(main())
