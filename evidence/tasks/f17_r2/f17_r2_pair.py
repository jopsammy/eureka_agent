# -*- coding: utf-8 -*-
"""F17-R2 G2 配对器 v2：核侧终态 ↔ 渲染侧终态 ↔ 送显末帧，逐轮配对。

v1→v2 修订（实测驱动）：
  1. 轮终态锚改为「该轮最后一个 finish=stop 的 step.ended」（k_turn_end）——
     merged timeline 的 idle 事件跨会话歧义（子会话 idle 会插入父回合中段，
     B5-r7 实证：委派中段 idle ×2 后父回合仍继续 42s）；session 级终态
     k_idle_after_turn = k_turn_end 后首个 idle（补充口径）。
  2. 末轮窗口钳制 hi = min(next_fire, fire + wall*1000 + 15000)——
     B5-r8 实证：轮后自发委派活动（+21s 起，非脚本驱动）污染无界窗口。
  3. kernel 数据缺失与「never-started 分叉」区分：窗口零事件 = data_missing
     （B5 r1/r2：桥时间线起点晚于 fire）；有事件但无 text.started = never_started
     （A5-r4：通道断连）。
  4. trace dataLoss 标记（A5-r3 零帧 / B5-r7 帧尾早止 = 器械丢帧，帧侧不可判定）。

时钟桥（A1 全 8 轮 kernel−fire=2626~3213ms 验证）：
  t0 = finished_at − wall_total_s；fire_epoch = t0 + t_submit；
  epoch(x) = fire_epoch + (trace_ts − fire_mark_ts)

红先证：python f17_r2_pair.py --redfirst GREEN|RED（合成样本两跑制）
"""
import json
import datetime
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
R1 = os.path.normpath(os.path.join(HERE, "..", "f17_r1"))
TAGS = ["A1", "A2", "A3", "A4", "A5", "B1", "B2", "B3", "B4", "B5"]

# 判据常量（标定依据，popper-sword-coding 窗口化标定纪律）：
# BRIDGE band [500, 8000]ms：fire→核 text.started 实测底噪（A1 n=8：2626~3213ms；
#   上界 ≈ 实测max×2.5 容纳网络抖动）。越界不判红，标 bridge_anomaly 供人工判读。
# POLL 粒度 1500ms：SNAP 轮询 0.6s + CDP 往返 + 收敛谓词时序 ⇒ 检出粒度 ≈ 0.6~1.5s；
#   lag 超此值方构成「超出检出底噪」的时序割裂证据。
BRIDGE_MIN_MS = 500
BRIDGE_MAX_MS = 8000
POLL_GRANULARITY_MS = 1500


def load_run(tag):
    with open(os.path.join(R1, f"run_{tag}.json"), encoding="utf-8") as f:
        return json.load(f)


def t0_epoch(d):
    return datetime.datetime.fromisoformat(d["finished_at"]).timestamp() - d["wall_total_s"]


def load_final_timeline(d):
    p = os.path.join(d["packs"]["final"]["exportPath"], "timeline.jsonl")
    evs = []
    with open(p, encoding="utf-8") as f:
        for line in f:
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if isinstance(e, dict) and isinstance(e.get("atMs"), int) and e.get("type"):
                evs.append(e)
    evs.sort(key=lambda e: (e["atMs"], e.get("seq") or 0))
    return evs


def envelope_total(tag, stage):
    base = os.path.join(R1, f"pack_{tag}_{stage}")
    if not os.path.isdir(base):
        return None
    inner = [x for x in os.listdir(base) if x.startswith("blackbox_")]
    if not inner:
        return None
    emp = os.path.join(base, inner[0], "envelope-metrics.json")
    if not os.path.exists(emp):
        return None
    with open(emp, encoding="utf-8") as f:
        em = json.load(f)
    return sum(x.get("count", 0) for x in em.get("byteMetric", {}).get("byType", []))


def pair_round(r, fire_ms, win_lo, win_hi, evs, tl_first_ms):
    win = [e for e in evs if win_lo <= e["atMs"] < win_hi]
    texts = [e["atMs"] for e in win if e["type"] == "session.next.text.started"]
    statuses = [e for e in win if e["type"] == "session.status"]
    idles = [e["atMs"] for e in statuses if "idle" in (e.get("summary") or "")]
    stops = [e["atMs"] for e in win
             if e["type"] == "session.next.step.ended" and "finish=stop" in (e.get("summary") or "")]
    sub_starts = [e["atMs"] for e in win if e["type"] == "subagent-start"]

    pres = r.get("present") or {}
    seq = pres.get("sequence_ts_ms") or []
    fmark = pres.get("fire_mark_ts")
    tmeta = r.get("trace_meta") or {}
    # 轮终态锚：该轮渲染收敛所对应的核回合 ⇒ render_done+500ms 界内最后一个 finish=stop
    # （500ms = 轮询粒度内的事件到达余量；排除 B5-r8 实证的轮后污染回合）。
    # timeout 轮（render_done=None）退化为窗口内最后一个 stop（A5-r4：无 stop ⇒ NEVER）。
    bound = None
    if r.get("t_done_s") is not None:
        bound = fire_ms + r["t_done_s"] * 1000.0 + 500
    eligible = [t for t in stops if bound is None or t <= bound] if stops else []
    turn_end = eligible[-1] if eligible else (stops[-1] if stops else None)
    post_turn_stops = [t for t in stops if turn_end is not None and t > turn_end]
    rec = {
        "round": r["i"],
        "is_sub": bool(r.get("is_subagent_round")),
        "timeout": bool(r.get("timeout")),
        "fire_epoch_ms": fire_ms,
        "k_first_text": texts[0] if texts else None,
        "k_turn_end": turn_end,
        "post_turn_stop_n": len(post_turn_stops),
        "k_subagent_start": sub_starts[0] if sub_starts else None,
        "kernel_data_missing": (not win) and (win_lo < tl_first_ms),
        "kernel_never_started": (bool(win)) and (not texts),
        "bridge_ms": (texts[0] - fire_ms) if texts else None,
        "trace_dataloss": bool(tmeta.get("dataLossOccurred")),
        "render_done": None,
        "last_present": None,
        "first_present": None,
        "frames_n": len(seq),
        "wall_s": r.get("wall_s"),
        "t_done_s": r.get("t_done_s"),
        "end_status": (r.get("end_snap") or {}).get("lastStatus"),
        "sub_seen": bool(r.get("sub_seen")),
        "lt_count": (r.get("lt") or {}).get("round_count"),
        "relayed_events": None,
        "frames_per_event": None,
    }
    if seq and isinstance(fmark, (int, float)):
        rel = [t - fmark for t in seq]
        rec["first_present"] = fire_ms + rel[0]
        rec["last_present"] = fire_ms + rel[-1]
        rec["frames_ordered"] = all(rel[i] <= rel[i + 1] for i in range(len(rel) - 1))
    else:
        rec["frames_ordered"] = None
    if r.get("t_done_s") is not None:
        rec["render_done"] = fire_ms + r["t_done_s"] * 1000.0
    # session 级终态（补充口径）：k_turn_end 后首个 idle
    if rec["k_turn_end"] is not None:
        after = [t for t in idles if t >= rec["k_turn_end"]]
        rec["k_idle_after_turn"] = after[0] if after else None
    # 派生差值
    for anchor_key, lag_key in (("k_turn_end", "lag_vs_turn_end_ms"),
                                ("k_idle_after_turn", "lag_vs_idle_ms")):
        a = rec.get(anchor_key)
        if a is not None and rec["render_done"] is not None:
            rec[lag_key] = rec["render_done"] - a
    if rec["render_done"] is not None and rec["last_present"] is not None:
        rec["D_render_minus_lastframe_ms"] = rec["render_done"] - rec["last_present"]
    if rec["k_turn_end"] is not None and seq and isinstance(fmark, (int, float)):
        after = [t - fmark for t in seq if fire_ms + (t - fmark) > rec["k_turn_end"]]
        rec["frames_after_turn_end_n"] = len(after)
        rec["frames_after_turn_end_span_ms"] = (after[-1] - after[0]) if after else 0
    # 分叉轮量化（NEVER：prompt 未被核处理）。轮询超时 = fire + ROUND_TIMEOUT_S(300s)，
    # 渲染在该点放弃（end_snap error）。两段窗口：
    #   dead_window = [fire, 首个 idle]（通道死/零核知识）
    #   divergence  = [首个 idle, fire+300s]（核 idle 已知 vs 渲染仍 processing）
    if rec["kernel_never_started"] and idles:
        first_idle = idles[0]
        abort_ms = fire_ms + 300_000  # ROUND_TIMEOUT_S=300（run_arm 常量实测）
        rec["dead_window_ms"] = first_idle - fire_ms
        rec["divergence_window_ms"] = max(abort_ms - first_idle, 0)
        if seq and isinstance(fmark, (int, float)):
            after = [t - fmark for t in seq if fire_ms + (t - fmark) > first_idle]
            rec["frames_after_idle_n"] = len(after)
            rec["frames_after_idle_span_ms"] = (after[-1] - after[0]) if after else 0
    return rec


def pair_run(tag, evs_override=None, run_override=None):
    d = run_override if run_override is not None else load_run(tag)
    t0 = t0_epoch(d)
    evs = evs_override if evs_override is not None else load_final_timeline(d)
    tl_first_ms = evs[0]["atMs"] if evs else 0
    rounds = [r for r in d["rounds"] if isinstance(r.get("t_submit"), (int, float))]
    rounds.sort(key=lambda r: r["i"])
    fires = {r["i"]: (t0 + r["t_submit"]) * 1000.0 for r in rounds}
    out = {"tag": tag, "t0_epoch": t0, "rounds": []}
    for idx, r in enumerate(rounds):
        i = r["i"]
        hi = fires[rounds[idx + 1]["i"]] if idx + 1 < len(rounds) else fires[i] + 600_000
        hi = min(hi, fires[i] + (r.get("wall_s") or 600) * 1000 + 15_000)
        rec = pair_round(r, fires[i], fires[i], hi, evs, tl_first_ms)
        prev_stage = ("baseline" if idx == 0 else f"r{rounds[idx-1]['i']}")
        tot_now, tot_prev = envelope_total(tag, f"r{i}"), envelope_total(tag, prev_stage)
        if tot_now is not None and tot_prev is not None and tot_now >= tot_prev:
            rec["relayed_events"] = tot_now - tot_prev
            if rec["relayed_events"] < 30:
                rec["events_delta_lowconf"] = True  # pack 导出时序竞态（实测 21-24 骨架值）
            if rec["frames_n"]:
                rec["frames_per_event"] = round(rec["frames_n"] / max(rec["relayed_events"], 1), 2)
        out["rounds"].append(rec)
    n_txt = sum(1 for x in out["rounds"] if x["k_first_text"] is not None)
    bridges = [x["bridge_ms"] for x in out["rounds"] if x["bridge_ms"] is not None]
    out["i7"] = {
        "rounds_n": len(out["rounds"]),
        "rounds_with_text": n_txt,
        "rounds_missing_kernel_data": sum(1 for x in out["rounds"] if x["kernel_data_missing"]),
        "rounds_never_started": sum(1 for x in out["rounds"] if x["kernel_never_started"]),
        "rounds_trace_dataloss": sum(1 for x in out["rounds"] if x["trace_dataloss"]),
        "bridge_ms_minmax": [min(bridges), max(bridges)] if bridges else None,
        "bridge_band_ok": all(BRIDGE_MIN_MS <= b <= BRIDGE_MAX_MS for b in bridges) if bridges else False,
        "frames_all_ordered": all(x["frames_ordered"] for x in out["rounds"] if x["frames_n"] > 0),
    }
    return out


def main():
    result = {"generated": datetime.datetime.now().isoformat(timespec="seconds"),
              "pairing": [],
              "notes": {"clock_bridge": "t0=finished_at-wall_total_s; A1 8/8 kernel-fire 2626~3213ms",
                        "poll_granularity_ms": POLL_GRANULARITY_MS,
                        "terminal_anchor": "k_turn_end = last step.ended(finish=stop); idle 跨会话歧义已排除"}}
    for tag in TAGS:
        result["pairing"].append(pair_run(tag))
    outp = os.path.join(HERE, "_pair_out.json")
    with open(outp, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print("wrote", outp)
    hdr = "%-3s %-2s %-7s %-8s %-8s | %-8s %-8s %-9s | %-8s %-9s %-6s" % (
        "run", "r", "state", "turn_end", "idle_aft", "lag_turn", "lag_idle", "rend-frme",
        "ev/r", "f/a-turn", "lt")
    print(hdr)
    print("-" * len(hdr))
    for pr in result["pairing"]:
        for x in pr["rounds"]:
            if x["kernel_data_missing"]:
                state = "NODATA"
            elif x["kernel_never_started"]:
                state = "NEVER"
            elif x["timeout"]:
                state = "TMOUT"
            else:
                state = "OK"
            def s(v, sc=1):
                return ("%.1f" % (v / sc)) if isinstance(v, (int, float)) else "-"
            lt1 = x.get("lag_vs_turn_end_ms"); lt2 = x.get("lag_vs_idle_ms")
            d2 = x.get("D_render_minus_lastframe_ms")
            print("%-3s %-2d %-7s %-8s %-8s | %-8s %-8s %-9s | %-8s %-9s %-6s" % (
                pr["tag"], x["round"], state,
                s(x["k_turn_end"] - x["fire_epoch_ms"]) if x["k_turn_end"] else "-",
                s(x["k_idle_after_turn"] - x["fire_epoch_ms"]) if x.get("k_idle_after_turn") else "-",
                s(lt1), s(lt2), s(d2),
                x["relayed_events"] if x["relayed_events"] is not None else "-",
                "%d/%s" % (x.get("frames_after_turn_end_n", 0),
                           "%.1fs" % (x["frames_after_turn_end_span_ms"] / 1e3)
                           if x.get("frames_after_turn_end_span_ms") else "-") if x.get("frames_after_turn_end_n") else "-",
                x["lt_count"]))
    lags_t = sorted(x.get("lag_vs_turn_end_ms") for pr in result["pairing"] for x in pr["rounds"]
                    if x.get("lag_vs_turn_end_ms") is not None)
    lags_i = sorted(x.get("lag_vs_idle_ms") for pr in result["pairing"] for x in pr["rounds"]
                    if x.get("lag_vs_idle_ms") is not None)
    import statistics
    for nm, ls in (("turn_end", lags_t), ("idle", lags_i)):
        if ls:
            print("\nlag(render-%s) ms: n=%d min=%d p50=%d p90=%d max=%d | >%dms: n=%d" % (
                nm, len(ls), ls[0], statistics.median(ls),
                ls[int(len(ls) * 0.9) - 1], ls[-1], POLL_GRANULARITY_MS,
                sum(1 for v in ls if v > POLL_GRANULARITY_MS)))


# ---------------------------------------------------------------- 红先证（合成样本两跑制）
def synth_world():
    """合成 3 轮（含 finish=stop 过滤、子会话 idle 干扰、never-started、data_missing）。

    已知真值：
      r1: fire=T0+10; text@+3000; step.ended(tool-calls)@+5000（中段，须被过滤）;
          子会话 idle ×2 @+5500（干扰，非父终态）; step.ended(stop)@+6000; idle@+6100;
          t_done=8.0s; frames rel=[500,1500,9000]
          ⇒ k_turn_end=+6000, k_idle_after_turn=+6100,
            lag_turn=2000, lag_idle=1900, last_present=+9000,
            D_render_minus_lastframe = 8000-9000 = -1000
      r2: fire=T0+60; text@+2800; step.ended(stop)@+5000; t_done=6.0; frames=[400,7000]
          ⇒ lag_turn=1000; frames_after_turn_end=1
      r3: fire=T0+120; 无 text（never-started）; 重连 idle@+122990; 超时轮 t_done=None
    """
    t0 = 1_700_000_000.0
    fire = {1: t0 + 10.0, 2: t0 + 60.0, 3: t0 + 120.0}
    F = fire[1] * 1000

    def mkround(i, t_submit, t_done, rel_frames, timeout=False, wall=30.0):
        return {"i": i, "is_subagent_round": False, "t_submit": t_submit,
                "t_done_s": t_done, "timeout": timeout, "wall_s": wall,
                "end_snap": {"lastStatus": "error" if timeout else "success"},
                "sub_seen": False, "lt": {"round_count": 0},
                "trace_meta": {"dataLossOccurred": False},
                "present": {"fire_mark_ts": 50000.0,
                            "sequence_ts_ms": [50000.0 + x for x in rel_frames]}}

    rounds = [
        mkround(1, 10.0, 8.0, [500, 1500, 9000]),
        mkround(2, 60.0, 6.0, [400, 7000]),
        # r3 复刻 A5-r4：wall=370 ⇒ 窗口覆盖重连 idle；轮询 300s 超时
        mkround(3, 120.0, None, [900, 302000], timeout=True, wall=370.0),
    ]
    run = {"finished_at": datetime.datetime.fromtimestamp(t0 + 300.0).isoformat(),
           "wall_total_s": 300.0, "rounds": rounds, "packs": {}}

    def ev(at_ms, typ, summ=""):
        return {"atMs": at_ms, "type": typ, "summary": summ, "seq": 0}

    f2, f3 = fire[2] * 1000, fire[3] * 1000
    evs = [
        ev(F + 3000, "session.next.text.started"),
        ev(F + 3100, "session.status", "状态 busy"),
        ev(F + 5000, "session.next.step.ended", "步完成 finish=tool-calls"),
        ev(F + 5500, "session.status", "状态 idle ×2"),          # 子会话干扰 idle
        ev(F + 6000, "session.next.step.ended", "步完成 finish=stop"),
        ev(F + 6100, "session.status", "状态 idle ×2"),
        ev(f2 + 2800, "session.next.text.started"),
        ev(f2 + 5000, "session.next.step.ended", "步完成 finish=stop"),
        ev(f2 + 5100, "session.status", "状态 idle ×2"),
        # r2 轮后污染回合（render_done=+6000 ⇒ 界=6500；+8200 的 stop 须被排除）
        ev(f2 + 8200, "session.next.step.ended", "步完成 finish=stop"),
        ev(f3 + 122980, "server.connected", "通道连接"),
        ev(f3 + 122990, "session.status", "状态 idle ×2"),
    ]
    return run, evs, fire


def redfirst():
    run, evs, fire = synth_world()
    pr = pair_run("SYN", evs_override=evs, run_override=run)
    r1, r2, r3 = pr["rounds"]
    # 先决自检：观测动作发生性（事件都被配到，否则红绿无效）
    assert r1["k_first_text"] is not None, "SYN r1 无 text"
    assert r2["k_turn_end"] is not None, "SYN r2 无 turn_end"
    assert r3["kernel_never_started"] is True, "SYN r3 应 never-started"

    checks = {
        "r1_turn_end_ignores_toolcalls": lambda: r1["k_turn_end"] == fire[1] * 1000 + 6000,
        "r1_idle_skips_child_idle": lambda: r1["k_idle_after_turn"] == fire[1] * 1000 + 6100,
        "r1_lag_turn_2000": lambda: r1["lag_vs_turn_end_ms"] == 2000,
        "r2_lag_turn_1000": lambda: r2["lag_vs_turn_end_ms"] == 1000,
        "r2_postturn_stop_excluded": lambda: r2["post_turn_stop_n"] == 1
            and r2["k_turn_end"] == fire[2] * 1000 + 5000,
        "r2_frames_after_turn_1": lambda: r2["frames_after_turn_end_n"] == 1,
        "r1_D_render_minus_lastframe": lambda: r1["D_render_minus_lastframe_ms"] == -1000,
        "r3_lag_undefined": lambda: r3.get("lag_vs_turn_end_ms") is None,
        "r3_never_with_divergence": lambda: r3["kernel_never_started"] is True
            and r3["dead_window_ms"] == 122990 and r3["divergence_window_ms"] == 177010,
        "r3_frames_after_idle": lambda: r3.get("frames_after_idle_n") == 1,
    }
    mode = sys.argv[2] if len(sys.argv) > 2 else "GREEN"
    if mode == "RED":
        bad = {
            "r1_turn_end_ignores_toolcalls": lambda: r1["k_turn_end"] == fire[1] * 1000 + 5000,
            "r1_idle_skips_child_idle": lambda: r1["k_idle_after_turn"] == fire[1] * 1000 + 5500,
            "r1_lag_turn_2000": lambda: r1["lag_vs_turn_end_ms"] == 5000,
            "r2_lag_turn_1000": lambda: r2["lag_vs_turn_end_ms"] == -3,
            "r2_postturn_stop_excluded": lambda: r2["k_turn_end"] == fire[2] * 1000 + 8200,
            "r2_frames_after_turn_1": lambda: r2["frames_after_turn_end_n"] == 7,
            "r1_D_render_minus_lastframe": lambda: r1["D_render_minus_lastframe_ms"] == 77,
            "r3_lag_undefined": lambda: r3.get("lag_vs_turn_end_ms") is not None,
            "r3_never_with_divergence": lambda: r3.get("divergence_window_ms") == 5,
            "r3_frames_after_idle": lambda: r3.get("frames_after_idle_n") == 42,
        }
        leak = [k for k, fn in bad.items() if fn()]
        assert leak == [], "RED 反常绿（判据恒真）: %s" % leak
        print("RED OK: 10/10 反事实期望全假（判据具备区分力）")
        return 0
    failed = [k for k, fn in checks.items() if not fn()]
    assert failed == [], "GREEN 失败: %s" % failed
    print("GREEN OK: 10/10 正向断言通过")
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--redfirst":
        sys.exit(redfirst())
    main()
