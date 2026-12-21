# -*- coding: utf-8 -*-
"""F17-R2 jank 时间线归属：gap>8.33ms 的帧间隔落在核回合资位的哪一段（Task 2.4 证据①）。

相位定义（ms since fire，核侧事件经配对器桥到 epoch）：
  P0 pre-receipt   [0, k_first_text)        —— prompt 已发、核未受理
  P1 kernel-busy   [k_first_text, k_turn_end] —— 核回合执行（流式事件到达渲染侧）
  P2 post-terminal (k_turn_end, trace_end]   —— 核回合已终态（渲染尾帧/收敛带）
归属问题（R1 遗留）：jank_ratio 0.53-0.69 @120Hz 两臂同高——「哪段时间线贡献 gap>8.33」。
若 gap 主要落 P1 ⇒ 过程期停顿（节流/管线损失候选）；若主要落 P2 ⇒ 无事可画的空闲隙
（no-damage ≠ dropped frame，jank 基线形态 = 空闲）。

macro 阈值双档：33.3ms（4 刷新周期）/ 100ms（12 周期，人眼明确停顿）。
红先证：python f17_r2_jank.py --redfirst GREEN|RED
"""
import json
import datetime
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from f17_r2_pair import load_run, t0_epoch, load_final_timeline, pair_run, TAGS  # noqa: E402

BUDGET_MS = 8.33          # 120Hz 预算（e1_refreshrate 实值）
MACRO1_MS = 33.3          # 4 刷新周期
MACRO2_MS = 100.0         # 12 刷新周期（人眼明确停顿档）


def round_phases(rec, rel):
    """返回 [(phase, t0, t1), ...] 与 trace_end。缺锚的轮返回 None。"""
    fire = rec["fire_epoch_ms"]
    kt = rec.get("k_first_text")
    te = rec.get("k_turn_end")
    if kt is None or te is None or not rel:
        return None
    trace_end = rel[-1]
    return [
        ("P0", 0, kt - fire),
        ("P1", kt - fire, te - fire),
        ("P2", te - fire, trace_end),
    ], trace_end


def census_round(rec):
    r_rel = None
    d = rec.get("_rel")
    if d is None:
        return None
    rel = d
    ph = round_phases(rec, rel)
    if ph is None:
        return None
    phases, trace_end = ph
    out = {"round": rec["round"], "trace_end_ms": trace_end,
           "phase_span_ms": {p: (hi - lo) for p, lo, hi in phases}}
    gaps = [(rel[i + 1] - rel[i], rel[i]) for i in range(len(rel) - 1)]
    for th_name, th in (("micro8", BUDGET_MS), ("m33", MACRO1_MS), ("m100", MACRO2_MS)):
        stat = {}
        for p, lo, hi in phases:
            sel = [g for g, at in gaps if lo <= at < hi and g > th]
            # 相位内占比 = 超阈间隙总时长 / 相位时长
            span = max(hi - lo, 1)
            stat[p] = {"n": len(sel), "sum_ms": round(sum(sel), 1),
                       "occupancy": round(sum(sel) / span, 3)}
        out[th_name] = stat
    # 相位内有效帧率（有损坏才送显 ⇒ 帧率≈更新率）
    for p, lo, hi in phases:
        n = sum(1 for t in rel if lo <= t < hi)
        span = max(hi - lo, 1)
        out.setdefault("fps", {})[p] = round(n / (span / 1000), 1)
    return out


def parse_bursts(evs, win_lo, win_hi, fire_ms):
    """解析 stream 事件（summary '▪ 生成 ×41 · 2.6s'，atMs=突发终点）→ [(start_off_fire, end_off_fire, n_deltas, kind)]。

    偏移基准 = fire_ms（与帧序列 rel 同基）——器械自检 2026-10-05：曾以 win_lo 为基
    与 rel 比较致系统性错位 p1_lo（3~6.6s），已修；两跑制红先证同步覆盖此对齐。
    """
    out = []
    for e in evs:
        if e.get("type") != "stream" or not (win_lo <= e["atMs"] < win_hi):
            continue
        summ = e.get("summary") or ""
        try:
            body = summ.split("▪")[-1]           # "生成 ×41 · 2.6s"
            kind = body.split("×")[0].strip()
            n = int(body.split("×")[1].split("·")[0].strip())
            dur = float(body.split("·")[1].strip().rstrip("s"))
        except (ValueError, IndexError):
            continue
        out.append((e["atMs"] - dur * 1000 - fire_ms, e["atMs"] - fire_ms, n, kind))
    return out


def burst_align(tag, d, evs, r, rec):
    """P1 内：核发射突发窗 vs 突发窗外 的帧密度对比（判定「核没发」vs「渲染没画」）。"""
    fire = rec["fire_epoch_ms"]
    rel = rec.get("_rel")
    if not rel or rec.get("k_first_text") is None or rec.get("k_turn_end") is None:
        return None
    p1_lo = rec["k_first_text"] - fire
    p1_hi = rec["k_turn_end"] - fire
    bursts = parse_bursts(evs, fire + p1_lo, fire + p1_hi, fire)
    if not bursts:
        return None
    in_frames, out_frames = [], []
    for t in rel:
        if not (p1_lo <= t < p1_hi):
            continue
        if any(bs <= t < be for bs, be, _, _ in bursts):
            in_frames.append(t)
        else:
            out_frames.append(t)
    # 按突发种类拆分：生成（可见文本 delta）vs 思考（reasoning delta，UI 或折叠不渲染）
    gen_bursts = [b for b in bursts if b[3] == "生成"]
    think_bursts = [b for b in bursts if b[3] != "生成"]

    def kind_stats(bs):
        if not bs:
            return None
        frames = sum(1 for t in rel if any(s <= t < e for s, e, _, _ in bs))
        total = sum(e - s for s, e, _, _ in bs)
        deltas = sum(n for _, _, n, _ in bs)
        return {"bursts_n": len(bs), "delta_n": deltas, "span_ms": round(total, 0),
                "frames": frames,
                "fps": round(frames / (total / 1000), 1) if total else None,
                "frames_per_delta": round(frames / max(deltas, 1), 2)}

    in_total = sum(be - bs for bs, be, _, _ in bursts)
    out_total = max((p1_hi - p1_lo) - in_total, 1)
    fps_in = len(in_frames) / (in_total / 1000) if in_total else None
    fps_out = len(out_frames) / (out_total / 1000)
    deltas = sum(n for _, _, n, _ in bursts)
    return {"tag": tag, "round": rec["round"], "bursts_n": len(bursts),
            "delta_n": deltas, "burst_total_ms": round(in_total, 0),
            "p1_span_ms": round(p1_hi - p1_lo, 0),
            "fps_in_burst": round(fps_in, 1) if fps_in else None,
            "fps_out_burst": round(fps_out, 1),
            "frames_per_delta": round(len(in_frames) / max(deltas, 1), 2),
            "gen": kind_stats(gen_bursts), "think": kind_stats(think_bursts),
            "frames_in": len(in_frames), "frames_out": len(out_frames)}


def main():
    result = {"generated": datetime.datetime.now().isoformat(timespec="seconds"),
              "budget_ms": BUDGET_MS, "rounds": [], "burst_align": []}

    for tag in TAGS:
        d = load_run(tag)
        evs = load_final_timeline(d)
        pr = pair_run(tag, evs_override=evs, run_override=d)
        for r, rec in zip(d["rounds"], pr["rounds"]):
            pres = r.get("present") or {}
            seq = pres.get("sequence_ts_ms") or []
            fmark = pres.get("fire_mark_ts")
            rec["_rel"] = [t - fmark for t in seq] if (seq and fmark is not None) else None
            c = census_round(rec)
            if c:
                c["tag"] = tag
                c["timeout"] = rec["timeout"]
                c["never"] = rec["kernel_never_started"]
                c["trace_dataloss"] = rec["trace_dataloss"]
                c["lt_count"] = rec.get("lt_count")
                result["rounds"].append(c)
            ba = burst_align(tag, d, evs, r, rec)
            if ba and not (rec["timeout"] or rec["kernel_never_started"] or rec["trace_dataloss"]):
                result["burst_align"].append(ba)
    outp = os.path.join(HERE, "_jank_out.json")
    with open(outp, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print("wrote", outp, "rounds:", len(result["rounds"]))
    # 聚合：三相位 micro8/m100 占用率（正常轮 = 非 timeout、非 never、无 dataloss）
    agg = {}
    for c in result["rounds"]:
        if c["timeout"] or c["never"] or c["trace_dataloss"]:
            continue
        for th in ("micro8", "m100"):
            for p in ("P0", "P1", "P2"):
                agg.setdefault(th, {}).setdefault(p, []).append(c[th][p]["occupancy"])
    import statistics
    print("\n相位占用率（超阈 gap 总时长/相位时长，正常轮 n=%d）" % len(agg["micro8"]["P1"]))
    for th in ("micro8", "m100"):
        print(" %-7s" % th, end="")
        for p in ("P0", "P1", "P2"):
            v = agg[th][p]
            print(" %s: p50=%.2f max=%.2f" % (p, statistics.median(v), max(v)), end="  |")
        print()
    # 聚合：相位有效帧率
    fps = {"P0": [], "P1": [], "P2": []}
    for c in result["rounds"]:
        if c["timeout"] or c["never"] or c["trace_dataloss"]:
            continue
        for p in fps:
            fps[p].append(c["fps"][p])
    print("\n相位有效帧率 fps（正常轮）：", end="")
    for p in ("P0", "P1", "P2"):
        print(" %s p50=%.1f" % (p, statistics.median(fps[p])), end="  |")
    print()
    # macro100 全景列表
    print("\nm100（gap>100ms）轮级计数（正常轮，n>0 才列）：")
    for c in result["rounds"]:
        if c["timeout"] or c["never"] or c["trace_dataloss"]:
            continue
        tot = sum(c["m100"][p]["n"] for p in ("P0", "P1", "P2"))
        if tot:
            print("  %s r%d: P0=%d P1=%d P2=%d (span P1=%.1fs P2=%.1fs)" % (
                c["tag"], c["round"], c["m100"]["P0"]["n"], c["m100"]["P1"]["n"],
                c["m100"]["P2"]["n"], c["phase_span_ms"]["P1"] / 1e3, c["phase_span_ms"]["P2"] / 1e3))
    # lt 交叉：全部轮 lt 计数
    lts = [(c["tag"], c["round"], c["lt_count"]) for c in result["rounds"] if (c.get("lt_count") or 0) > 0]
    print("\nlt.round_count>0 的轮：", lts if lts else "无（SP4 长任务在本批 79 轮中零出现）")
    # 突发对齐（判定性证据：核发射节奏 vs 帧密度，按种类拆分）
    if result["burst_align"]:
        import statistics
        fins = [b["fps_in_burst"] for b in result["burst_align"] if b["fps_in_burst"]]
        fouts = [b["fps_out_burst"] for b in result["burst_align"]]
        fpd = [b["frames_per_delta"] for b in result["burst_align"]]
        print("\n突发对齐（P1 内，n=%d 轮）：" % len(result["burst_align"]))
        print("  fps_in_burst  p50=%.1f (min=%.1f max=%.1f)" % (
            statistics.median(fins), min(fins), max(fins)))
        print("  fps_out_burst p50=%.1f" % statistics.median(fouts))
        print("  frames_per_delta p50=%.2f（合计口径）" % statistics.median(fpd))
        for kind in ("gen", "think"):
            vals = [b[kind]["frames_per_delta"] for b in result["burst_align"] if b[kind]]
            fpsk = [b[kind]["fps"] for b in result["burst_align"] if b[kind] and b[kind]["fps"]]
            if vals:
                print("  %s: frames_per_delta p50=%.2f min=%.2f max=%.2f | fps p50=%.1f" % (
                    kind, statistics.median(vals), min(vals), max(vals),
                    statistics.median(fpsk) if fpsk else -1))


def redfirst():
    # 合成：P0 [0,3000) 2 帧（gap 2999）；P1 [3000,8000) 饱和帧 8ms 步进 + 1 个 500ms 大隙@6000；
    # P2 (8000,10000] 每 1000ms 一帧（空闲隙）
    rel = [0.0, 2999.0]
    rel += [float(x) for x in range(3000, 6000, 8)]
    rel += [6500.0] + [float(x) for x in range(6508, 8000, 8)]
    rel += [9000.0, 10000.0]
    rec = {"round": 1, "fire_epoch_ms": 0.0, "k_first_text": 3000, "k_turn_end": 8000, "_rel": rel}
    c = census_round(rec)
    # burst 对齐合成：P1=[3000,8000]，生成 ×10 · 1s 终点 4000 ⇒ 窗 [3000,4000)（fire 基）；
    # 帧 = 3000..3900 步 100（10 帧）⇒ frames_per_delta=1.0；窗外 [4000,8000) 0 帧
    evs = [{"atMs": 4000, "type": "stream", "summary": "▪ 生成 ×10 · 1s"}]
    brec = {"round": 2, "fire_epoch_ms": 0.0, "k_first_text": 3000, "k_turn_end": 8000,
            "_rel": [float(t) for t in range(3000, 4000, 100)]}
    ba = burst_align("SYN", None, evs, None, brec)
    checks = {
        "p0_micro_n": lambda: c["micro8"]["P0"]["n"] == 1,          # 2999ms 隙
        "p1_macro_in_m100": lambda: c["m100"]["P1"]["n"] == 2,      # 508ms@5992 + 1008ms@7992（起点归属 P1）
        "p1_macro_not_in_m33_else": lambda: c["m33"]["P1"]["n"] == 2,
        "p2_gaps_counted": lambda: c["m100"]["P2"]["n"] == 1,       # 9000→10000
        "fps_p1_high": lambda: c["fps"]["P1"] > 100,
        "burst_win_fire_based": lambda: ba["gen"]["frames_per_delta"] == 1.0
            and ba["gen"]["span_ms"] == 1000,
        "burst_out_zero": lambda: ba["frames_out"] == 0 and ba["fps_out_burst"] == 0.0,
    }
    mode = sys.argv[2] if len(sys.argv) > 2 else "GREEN"
    if mode == "RED":
        bad = {
            "p0_micro_n": lambda: c["micro8"]["P0"]["n"] == 0,
            "p1_macro_in_m100": lambda: c["m100"]["P1"]["n"] == 0,
            "p1_macro_not_in_m33_else": lambda: c["m33"]["P1"]["n"] == 7,
            "p2_gaps_counted": lambda: c["m100"]["P2"]["n"] == 0,
            "fps_p1_high": lambda: c["fps"]["P1"] < 10,
            "burst_win_fire_based": lambda: ba["gen"]["frames_per_delta"] == 0.5
                or ba["gen"]["span_ms"] == 4000,   # win_lo 基错位复现值
            "burst_out_zero": lambda: ba["frames_out"] > 0,
        }
        leak = [k for k, fn in bad.items() if fn()]
        assert leak == [], "RED 反常绿: %s" % leak
        print("RED OK: 7/7 反事实期望全假")
        return 0
    failed = [k for k, fn in checks.items() if not fn()]
    assert failed == [], "GREEN 失败: %s" % failed
    print("GREEN OK: 7/7 正向断言通过")
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--redfirst":
        sys.exit(redfirst())
    main()
