# -*- coding: utf-8 -*-
"""F17-R2 段C：B 臂委派轮「核知道有 subagent → 渲染画出它」时距配对（Task 3.5）。

数据面（全部既有，零新探针）：
  核/桥侧：final timeline 的 subagent-start / 子 session.created / subagent-finish /
           tool ✓ task（summary 含时长） / 父回合 finish=stop
  渲染侧：run json rounds[].present.sequence_ts_ms（DrawAndSwap 全序列，trace 域），
          经 fire_mark_ts 桥到 epoch；帧密度用 250ms 桶。

判据口径（诚实边界声明）：
  - 「渲染画出它」的内容级落点在帧时间轴上不可直接观测（饱和期所有帧同节律 8.33ms，
    帧时刻不含内容信息；R1 未布 SubagentBlock 级 DOM/element-timing 探针 = G3 缺口）。
  - 可观测三件：
    ① surge_onset（帧密度突变点）vs subagent_start —— 检验「突变是否由委派驱动」；
    ② [sub_start, sub_start+2s] 窗内最大帧间隙（应用阻塞代理：REPLACE/投影应用若阻塞
       主线程 ⇒ 宏观间隙；无间隙 ⇒ 应用未阻塞主线程）；
    ③ first_frame_after_sub_start（饱和期 ≤1 vsync 的送显可用性下界）。
  - SNAP 轮询 sub_seen 仅有终值（翻转时刻未记录）⇒ 内容级时距只能给 [sub_start,
    下一次 poll] 的 0.6s 粒度括界（declared granularity）。

红先证：python f17_r2_segc.py --redfirst GREEN|RED（合成帧序两跑制）
"""
import json
import datetime
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from f17_r2_pair import (load_run, t0_epoch, load_final_timeline, TAGS,  # noqa: E402
                         pair_run, envelope_total)

BIN_MS = 250          # 密度桶宽（标定：委派轮饱和 30 帧/桶@120Hz，桶宽 250ms 分辨足够）
SAT_FRAMES_PER_BIN = 30   # 120Hz × 0.25s = 30（刷新率实值 e1_refreshrate 120Hz）
SURGE_TH_BIN = 18     # 突变阈值 = 60% 饱和（标定：B2-r3 实测基线 0-19、饱和恒 30）
SURGE_SUSTAIN = 4     # 连续 5 桶中 ≥4 桶超阈值方认突变（单桶尖峰不算，防轮询伪影）


def frame_offsets(r):
    pres = r.get("present") or {}
    seq = pres.get("sequence_ts_ms") or []
    fmark = pres.get("fire_mark_ts")
    if not seq or fmark is None:
        return None
    return [t - fmark for t in seq]


def surge_onset(rel, start_ms=0, end_ms=None):
    """帧密度突变点：首个「连续 5 桶中 ≥4 桶 ≥ 阈值」的合格窗内、首个饱和桶的时刻。

    窗必须落在连续整数桶上（空桶计 0），不得跳过无帧桶——否则稀疏键序列会把
    相隔甚远的两段误连为一个窗（红先证 RED 案例即此）。
    """
    end_ms = end_ms if end_ms is not None else (rel[-1] if rel else 0)
    bins = {}
    for t in rel:
        if start_ms <= t < end_ms:
            b = int(t // BIN_MS)
            bins[b] = bins.get(b, 0) + 1
    if not bins:
        return None, None
    for b in range(min(bins), max(bins) - SURGE_SUSTAIN + 1):
        window = range(b, b + SURGE_SUSTAIN + 1)
        if sum(1 for w in window if bins.get(w, 0) >= SURGE_TH_BIN) >= SURGE_SUSTAIN:
            first_sat = next(w for w in window if bins.get(w, 0) >= SURGE_TH_BIN)
            return first_sat * BIN_MS, bins
    return None, bins


def max_gap_in(rel, lo, hi):
    """[lo, hi) 窗内最大帧间隙：返回 (gap_ms, gap_end_off, next_frame_off)。"""
    best = (0, None, None)
    for i in range(len(rel) - 1):
        if lo <= rel[i] < hi:
            g = rel[i + 1] - rel[i]
            if g > best[0]:
                best = (g, rel[i + 1], rel[i])
    return best


def segc_for_round(tag, d, evs, r, pair_rec):
    """单个委派轮的段C记录。"""
    fire = pair_rec["fire_epoch_ms"]
    win_lo, win_hi = fire, fire + (r.get("wall_s") or 600) * 1000 + 15_000
    win = [e for e in evs if win_lo <= e["atMs"] < win_hi]
    sub = [e for e in win if e["type"] == "subagent-start"]
    subfin = [e for e in win if e["type"] == "subagent-finish"]
    child = [e for e in win if e["type"] == "session.created" and e["atMs"] >= (sub[0]["atMs"] if sub else 0)]
    tools = [e for e in win if e["type"] == "tool" and "task" in (e.get("summary") or "")]
    rel = frame_offsets(r) or []
    out = {"tag": tag, "round": r["i"], "is_sub_round": bool(r.get("is_subagent_round")),
           "frames_n": len(rel), "wall_s": r.get("wall_s")}
    if not sub:
        out["note"] = "窗口内无 subagent-start"
        return out
    sub_off = sub[0]["atMs"] - fire
    out["subagent_start_off_ms"] = sub_off
    out["child_created_off_ms"] = (child[0]["atMs"] - fire) if child else None
    out["subagent_finish_off_ms"] = (subfin[0]["atMs"] - fire) if subfin else None
    out["turn_end_off_ms"] = (pair_rec["k_turn_end"] - fire) if pair_rec.get("k_turn_end") else None
    # task 工具调用起点（tool 完成事件 − summary 时长）
    if tools:
        t = tools[0]
        dur_s = 0.0
        try:
            seg = (t.get("summary") or "").split("·")[-1].strip().rstrip("s")
            dur_s = float(seg)
        except ValueError:
            dur_s = 0.0
        out["task_call_off_ms"] = (t["atMs"] - fire) - dur_s * 1000
        out["task_done_off_ms"] = t["atMs"] - fire
    # 桥侧 spawnLatency（envelope 基 basis=task_tool_to_subagent_start）
    em_tot = None
    pdir = os.path.normpath(os.path.join(HERE, "..", "f17_r1", f"pack_{tag}_r{r['i']}"))
    inner = [x for x in os.listdir(pdir) if x.startswith("blackbox_")] if os.path.isdir(pdir) else []
    if inner:
        emp = os.path.join(pdir, inner[0], "envelope-metrics.json")
        if os.path.exists(emp):
            sl = json.load(open(emp, encoding="utf-8")).get("spawnLatency") or {}
            out["spawn_latency_ms_env"] = sl.get("p50Ms")
    # 渲染侧三件
    if rel:
        on, bins = surge_onset(rel)
        out["surge_onset_off_ms"] = on
        out["surge_precedes_sub"] = (on is not None and on < sub_off)
        first_after = [t for t in rel if t >= sub_off]
        out["first_frame_after_sub_delta_ms"] = (first_after[0] - sub_off) if first_after else None
        g, gend, _ = max_gap_in(rel, sub_off, sub_off + 2000)
        in_win = [t for t in rel if sub_off <= t < sub_off + 2000]
        if len(in_win) < 2:
            out["max_gap_after_sub_ms"] = None
            out["max_gap_note"] = "窗内帧不足（trace 早止/数据缺）——B5-r8 实证：trace 末帧早于 subagent-start"
        else:
            out["max_gap_after_sub_ms"] = g
            out["max_gap_recovery_off_ms"] = gend
        # 饱和度：[sub, subfin] 期间符合 ≤8.33+1ms 预算的间隙占比
        hi = out.get("subagent_finish_off_ms") or (sub_off + 5000)
        sat = [rel[i + 1] - rel[i] for i in range(len(rel) - 1)
               if sub_off <= rel[i] < hi]
        out["sat_ratio_sub_to_finish"] = round(sum(1 for g2 in sat if g2 <= 9.4) / len(sat), 3) if sat else None
        out["n_gaps_sub_to_finish"] = len(sat)
    out["relayed_events"] = pair_rec.get("relayed_events")
    out["frames_per_event"] = pair_rec.get("frames_per_event")
    out["sub_seen"] = pair_rec.get("sub_seen")
    return out


def main():
    result = {"generated": datetime.datetime.now().isoformat(timespec="seconds"),
              "bin_ms": BIN_MS, "surge_th": SURGE_TH_BIN, "segc": []}
    pair_by_tag = {}
    for tag in TAGS:
        d = load_run(tag)
        evs = load_final_timeline(d)
        pr = pair_run(tag, evs_override=evs, run_override=d)
        pair_by_tag[tag] = (d, evs, pr)
        for r, rec in zip(d["rounds"], pr["rounds"]):
            # 计划样本 = B 臂 r3；附送 = 窗口内真实出现 subagent-start 的其他轮（B5-r7 实证）
            if rec.get("k_subagent_start") or (tag.startswith("B") and r["i"] == 3):
                if rec.get("kernel_data_missing"):
                    continue
                result["segc"].append(seg_c_safe(tag, d, evs, r, rec))
    outp = os.path.join(HERE, "_segc_out.json")
    with open(outp, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print("wrote", outp)
    hdr = "%-3s %-2s %-6s %-9s %-9s %-9s | %-9s %-9s %-8s %-7s %-6s" % (
        "run", "r", "sub?", "task@off", "substart", "subfin",
        "surge@off", "surge<sub", "1stF-sub", "maxgap", "sat%")
    print(hdr); print("-" * len(hdr))
    for s in result["segc"]:
        if "subagent_start_off_ms" not in s:
            print("%-3s %-2d %-6s %s" % (s["tag"], s["round"], s.get("is_sub_round"), s.get("note")))
            continue
        def f2(v, sc=0.001):
            return ("%.2fs" % (v * sc)) if isinstance(v, (int, float)) else "-"
        print("%-3s %-2d %-6s %-9s %-9s %-9s | %-9s %-9s %-8s %-7s %-6s" % (
            s["tag"], s["round"], "Y" if s["is_sub_round"] else "model",
            f2(s.get("task_call_off_ms")), f2(s.get("subagent_start_off_ms")),
            f2(s.get("subagent_finish_off_ms")),
            f2(s.get("surge_onset_off_ms")), str(s.get("surge_precedes_sub")),
            ("%.1fms" % s["first_frame_after_sub_delta_ms"]) if s.get("first_frame_after_sub_delta_ms") is not None else "-",
            ("%.0fms" % s["max_gap_after_sub_ms"]) if s.get("max_gap_after_sub_ms") is not None else "-",
            s.get("sat_ratio_sub_to_finish")))


def seg_c_safe(*a, **kw):
    try:
        return segc_for_round(*a, **kw)
    except Exception as e:  # noqa: BLE001
        return {"tag": a[0], "round": a[1]["i"], "error": repr(e)}


# ---------------------------------------------------------------- 红先证
def redfirst():
    rel = list(range(0, 30000, 200))          # 基线 4-5 帧/桶（< 阈值 18）
    rel += list(range(40000, 80000, 8))       # 饱和段从 40.0s 起（30 帧/桶）
    on, bins = surge_onset(rel)
    checks = {
        "onset_40000": lambda: on == 40000,
        "onset_not_39750": lambda: on != 39750,
        "gap_in_sat_8": lambda: max_gap_in(rel, 41000, 43000)[0] == 8,
        "first_after": lambda: min(t for t in rel if t >= 45000) - 45000 == 0,
    }
    mode = sys.argv[2] if len(sys.argv) > 2 else "GREEN"
    if mode == "RED":
        bad = {
            "onset_40000": lambda: on == 250,
            "onset_not_39750": lambda: on is None,
            "gap_in_sat_8": lambda: max_gap_in(rel, 41000, 43000)[0] == 8000,
            "first_after": lambda: min(t for t in rel if t >= 45000) - 45000 == 8,
        }
        leak = [k for k, fn in bad.items() if fn()]
        assert leak == [], "RED 反常绿: %s" % leak
        print("RED OK: 4/4 反事实期望全假")
        return 0
    failed = [k for k, fn in checks.items() if not fn()]
    assert failed == [], "GREEN 失败: %s" % failed
    print("GREEN OK: 4/4 正向断言通过")
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--redfirst":
        sys.exit(redfirst())
    main()
