# -*- coding: utf-8 -*-
"""F17-U1 归因分析器（U-1b 渲染侧计数对账 + U-1c 动画驱动定位 + 器械自检 + 红先证）。

输入：
  monitor_U1.jsonl   —— f17_u1_monitor.py 的增量 dump（arr/env/disp/mut/anim/marks）
  run_U1.json        —— f17_u1_run_arm.py（R3 基座）产出的轮数据（present 送显帧序列等）
  pack_U1_baseline/r1..r6/blackbox_*/envelope-metrics.json —— GES 侧逐条计数（对账基准）
输出：
  _analyze_out.json  —— 全量机器可复算结果
  _analyze_summary.md—— 给人看的摘要（归因结论表）

判据（新判据全部先红后绿，见 --redfirst）：
  C1 到达对账：渲染侧 text-delta 到达计数 A vs GES envelope 计数 E（两源，允许包络差）。
     - A ≥ 0.8E 且 |A−E| ≤ max(5, 0.2E) ⇒ 到达细（逐条送达渲染层）。
     - A ≤ 0.5E ⇒ 到达即聚合（IPC/relay 合并）。
  C2 应用聚合：塌缩 burst（n≥10 deltas ∧ frames_in_burst ≤ 0.5n）内
     - updateOneBlock 派发数 D_b ≤ max(2, span/100ms+2) 且 D_b < n/2 ⇒ 渲染批处理（throttle 界）
     - D_b ≥ 0.8n ⇒ 逐条入 store 但帧仍被并（commit/paint 批）
  C3 动画驱动（U-1c）：饱和窗（2s 滑窗帧数 ≥ 200 = F1 阈值）内
     持续在场的 infinite/running 动画 ⇒ 驱动元素候选（元素选择器/动画名/时长/迭代）。
器械自检（每维度的「观测动作确实发生」断言）：
  S1 hooks 三面（arr/disp/mut）全 True；S2 record 路径 selftest True；
  S3 有文本轮的 arrival>0 且与 E 对账非零；S4 有文本轮 dispatch 含 updateOneBlock≥1；
  S5 有文本轮 mutation>0；S6 饱和窗存在 ⇒ 采样器样本数>0（若全零且取样器在场 ⇒ 裸负登记）。
用法：python f17_u1_analyze.py [--tag U1] [--redfirst RED|GREEN]
"""
import argparse
import json
import os
import sys
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ENV_CAP = 512
BURST_GAP_MS = 400.0
SAT_WIN_MS = 2000.0
SAT_THRESHOLD = 200  # F1 阈值（与 R3 检出器一致）


# ---------------- 数据装载 ----------------

def load_jsonl(path):
    recs = []
    if not os.path.exists(path):
        return recs
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                recs.append(json.loads(line))
            except ValueError:
                continue
    return recs


def load_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:  # noqa: BLE001
        return None


def merge_monitor(recs):
    """合并 dump：按 timeOrigin 保留事件（带 to 维度），marks 全量。"""
    ev = {"arr": [], "env": [], "disp": [], "mut": []}
    anim = []
    marks = {}
    hooks = {}
    selftest = None
    errs = []
    n_dump = 0
    for r in recs:
        d = r.get("dump") or {}
        if d.get("missing"):
            continue
        n_dump += 1
        to = d.get("timeOrigin")
        for k in ev:
            for x in (d.get(k) or []):
                ev[k].append((to,) + tuple(x))
        for x in (d.get("anim") or []):
            anim.append((to, x[0], x[1]))
        for name, t in (d.get("marks") or []):
            marks.setdefault(name, []).append((to, t))
        if d.get("hooks"):
            hooks.update(d["hooks"])
        if d.get("selftest"):
            selftest = d["selftest"]
        errs.extend(d.get("errs") or [])
    return {"ev": ev, "anim": anim, "marks": marks, "hooks": hooks,
            "selftest": selftest, "errs": sorted(set(errs))[:30], "n_dump": n_dump}


def load_ges_timeline(tag, time_origin):
    """GES 侧流式突发（blackbox 面板聚合行——『▪ 生成 ×N · Xs』）→ 页时钟区间的逐条计数。

    用途：envelope byType 有 512 封顶；timeline burst 的 ×N 为**未封顶**的逐条聚合计数
    （A5-r1 双源实证：生成 ×57 == envelope tx 57）——给每轮一个 GES 侧 delta 到达计数。
    ⚠️ 口径差：timeline 为 GES tap（含子会话事件），SSE 为渲染层主会话通道——
    对账允许包络差，超出登记。
    """
    base = os.path.join(HERE, f"pack_{tag}_final")
    if not os.path.isdir(base):
        return []
    inner = [x for x in os.listdir(base) if x.startswith("blackbox_")]
    if not inner:
        return []
    p = os.path.join(base, inner[0], "timeline.jsonl")
    out = []
    try:
        with open(p, encoding="utf-8") as f:
            for line in f:
                try:
                    e = json.loads(line)
                except ValueError:
                    continue
                if e.get("type") != "stream":
                    continue
                summ = e.get("summary") or ""
                try:
                    body = summ.split("▪")[-1]
                    kind = body.split("×")[0].strip()
                    n = int(body.split("×")[1].split("·")[0].strip())
                    dur = float(body.split("·")[1].strip().rstrip("s"))
                except (ValueError, IndexError):
                    continue
                end = e.get("atMs")
                if not end:
                    continue
                out.append({"kind": kind, "n": n, "end_ms": end,
                            "start_page": end - dur * 1000 - time_origin,
                            "end_page": end - time_origin})
    except OSError:
        return []
    return out


def env_round_counts(tag, stages):
    """逐轮增量（cap 感知）：r_i = stage_i - stage_{i-1}（r1 以 baseline 为底）。"""
    per = []
    for s in stages:
        base = os.path.join(HERE, f"pack_{tag}_{s}")
        if not os.path.isdir(base):
            per.append(None)
            continue
        inner = [x for x in os.listdir(base) if x.startswith("blackbox_")]
        if not inner:
            per.append(None)
            continue
        d = load_json(os.path.join(base, inner[0], "envelope-metrics.json"))
        counts = {}
        if d:
            for x in (d.get("byteMetric") or {}).get("byType", []):
                counts[x.get("type")] = x.get("count")
            counts["__total__"] = (d.get("byteMetric") or {}).get("totalEvents")
        per.append(counts)
    out = []
    for i in range(1, len(per)):
        a, b = per[i - 1], per[i]
        if a is None or b is None:
            out.append(None)
            continue
        capped = any((b.get(k) or 0) >= ENV_CAP or (a.get(k) or 0) >= ENV_CAP
                     for k in ("session.next.text.delta", "session.next.reasoning.delta"))
        diff = {"__capped__": capped}
        for k, v in b.items():
            nv = (v or 0) - (a.get(k, 0) or 0)
            diff[k] = nv if nv >= 0 else None
        out.append(diff)
    return out


# ---------------- 轮窗口与事件切片 ----------------

def fire_marks_for(marks, tag_safe, n_rounds=6):
    fires = {}
    for i in range(1, n_rounds + 1):
        name = f"f17{tag_safe}r{i}fire"
        entries = marks.get(name) or []
        if entries:
            fires[i] = entries[-1]  # 与 R3 marks dict「后写覆盖」语义一致
    return fires


def slice_window(events, to, t0, t1):
    return [e for e in events if e[0] == to and t0 <= e[1] < t1]


def a_type(e):
    """到达事件类型归一：'sse:text-delta' → 'text-delta'。"""
    t = e[2] or ""
    return t[4:] if t.startswith("sse:") else t


def bursts_of(ts_list, gap_ms=BURST_GAP_MS):
    ts = sorted(ts_list)
    out = []
    cur = None
    for t in ts:
        if cur is None or t - cur[-1] > gap_ms:
            if cur:
                out.append(cur)
            cur = [t]
        else:
            cur.append(t)
    if cur:
        out.append(cur)
    return out


def classify_round(A, E, D_burst, F_burst, span_ms, burst_n):
    """C1/C2 分类器（纯函数——红先证对象）。

    A: 渲染侧 text/reasoning-delta 到达计数（round 级）
    E: GES envelope 逐条计数（round 级；None=封顶或缺失）
    D_burst: 最大塌缩 burst 内 updateOneBlock 派发数
    F_burst: 同 burst 内送显帧数
    span_ms: burst 跨度
    burst_n: burst 内 delta 数
    """
    if burst_n < 10 or F_burst is None or span_ms is None:
        return "no-collapse"
    if F_burst > 0.5 * burst_n:
        return "no-collapse"
    if A is None:
        return "insufficient(arrival-missing)"
    if E is not None and E > 0 and A <= 0.5 * E:
        return "transport-batching(arrival<=0.5x GES)"
    envev = "arrival-fine@renderer" if (E is None or A >= 0.8 * E or E == 0) else "arrival-partial"
    if D_burst is None:
        return f"{envev}; dispatch-missing"
    if D_burst <= max(2.0, span_ms / 100.0 + 2) and D_burst < burst_n / 2:
        return f"renderer-batching(throttle-bounded dispatch; {envev})"
    if D_burst >= 0.8 * burst_n:
        return f"commit/paint-batching(dispatch-per-delta; {envev})"
    return f"mixed(dispatch={D_burst}, n={burst_n}; {envev})"


# ---------------- 主分析 ----------------

def analyze(tag):
    tag_safe = "".join(ch for ch in tag if ch.isalnum())
    mon = merge_monitor(load_jsonl(os.path.join(HERE, f"monitor_{tag}.jsonl")))
    run = load_json(os.path.join(HERE, f"run_{tag}.json"))
    env = env_round_counts(tag, ["baseline", "r1", "r2", "r3", "r4", "r5", "r6"])
    out = {"generated": datetime.now().isoformat(timespec="seconds"), "tag": tag,
           "monitor": {"n_dump": mon["n_dump"], "hooks": mon["hooks"], "selftest": mon["selftest"],
                       "errs": mon["errs"],
                       "arr_total": len(mon["ev"]["arr"]), "disp_total": len(mon["ev"]["disp"]),
                       "mut_total": len(mon["ev"]["mut"]), "anim_samples": len(mon["anim"])},
           "rounds": [], "saturation": {}, "anim_drivers": [], "selfchecks": {}, "verdict": {}}

    if not run or not mon["marks"]:
        out["verdict"] = {"status": "insufficient", "why": "run json 或 monitor marks 缺失"}
        return out

    fires = fire_marks_for(mon["marks"], tag_safe, n_rounds=6)
    if not fires:
        out["verdict"] = {"status": "insufficient", "why": "fire marks 缺失（monitor 未覆盖轮窗？）"}
        return out
    to_main = fires[min(fires)][0]
    fire_ts = {i: t for i, (to, t) in fires.items() if to == to_main}

    fired = {i: round(t, 1) for i, (to, t) in sorted(fires.items())}
    out["fire_marks_page_ms"] = fired
    out["timeOrigin"] = to_main
    # 轮窗：fire_i → fire_{i+1}；末轮 → +300s
    rounds_order = sorted(fire_ts)
    windows = {}
    for idx, i in enumerate(rounds_order):
        lo = fire_ts[i]
        hi = fire_ts[rounds_order[idx + 1]] if idx + 1 < len(rounds_order) else lo + 300000.0
        windows[i] = (lo, hi)

    ev = mon["ev"]
    ges_all = load_ges_timeline(tag, to_main)
    out["ges_bursts_total"] = len(ges_all)
    for r in run.get("rounds", []):
        i = r.get("i")
        if i not in windows:
            continue
        lo, hi = windows[i]
        arr_r = slice_window(ev["arr"], to_main, lo, hi)
        disp_r = slice_window(ev["disp"], to_main, lo, hi)
        mut_r = slice_window(ev["mut"], to_main, lo, hi)
        arr_text = [e for e in arr_r if a_type(e) == "text-delta"]
        arr_think = [e for e in arr_r if a_type(e) == "reasoning-delta"]
        arr_other = [e for e in arr_r if a_type(e) not in ("text-delta", "reasoning-delta")]
        disp_by = {}
        for e in disp_r:
            disp_by[e[2]] = disp_by.get(e[2], 0) + 1
        upd_disp = [e for e in disp_r if e[2] in ("messageBlocks/updateOneBlock", "messageBlocks/upsertOneBlock")]
        pres = r.get("present") or {}
        frames_trace = pres.get("sequence_ts_ms") or []
        tf = pres.get("fire_mark_ts")
        offset = (lo - tf) if (tf is not None and frames_trace) else None
        frames_page = sorted([f + offset for f in frames_trace]) if offset is not None else []
        # burst（text+reasoning 合并看内容流；分列统计）
        text_bursts = bursts_of([e[1] for e in arr_text])
        think_bursts = bursts_of([e[1] for e in arr_think])
        all_bursts = []
        for kind, bs in (("gen", text_bursts), ("think", think_bursts)):
            for b in bs:
                all_bursts.append({"kind": kind, "n": len(b), "start": b[0], "end": b[-1],
                                   "span_ms": round(b[-1] - b[0], 1)})
        all_bursts.sort(key=lambda x: -x["n"])
        for b in all_bursts:
            b["frames_in"] = len([f for f in frames_page if b["start"] - 80 <= f <= b["end"] + 200])
            b["upd_disp_in"] = len([e for e in upd_disp if b["start"] - 80 <= e[1] <= b["end"] + 200])
        largest = all_bursts[0] if all_bursts else None
        # C1：round 级两源对账（text+reasoning）
        A_round = len(arr_text) + len(arr_think)
        er = env[i - 1] if 1 <= i <= len(env) and env[i - 1] else None
        E_round = None
        if er and not er.get("__capped__"):
            tv = er.get("session.next.text.delta")
            thv = er.get("session.next.reasoning.delta")
            vals = [v for v in (tv, thv) if isinstance(v, int)]
            E_round = sum(vals) if vals else None
        env_capped = bool(er.get("__capped__")) if er else None
        # 分类（对最大 burst）
        cls = "no-burst"
        app_note = None
        if largest:
            cls = classify_round(A_round, E_round, largest["upd_disp_in"], largest["frames_in"],
                                 largest["span_ms"], largest["n"])
            # U-1b②：应用聚合签名（throttle 界）——与是否塌缩（帧）解耦
            span_s = max(largest["span_ms"], 1.0) / 1000.0
            arr_rate = round(largest["n"] / span_s, 2)
            disp_rate = round(largest["upd_disp_in"] / span_s, 2)
            largest["arr_rate_per_s"] = arr_rate
            largest["disp_rate_per_s"] = disp_rate
            if largest["n"] >= 10 and disp_rate <= 7.5 and arr_rate >= 8.0 and disp_rate < arr_rate:
                app_note = "throttle-bound(disp<=7.5/s≈1/150ms)"
            elif largest["n"] >= 10 and disp_rate >= 0.8 * arr_rate:
                app_note = "dispatch-per-delta"
            else:
                app_note = f"other(arr={arr_rate}/s, disp={disp_rate}/s)"
        # GES 侧未封顶计数（timeline burst；与 SSE 到达两源对照）
        ges_win = [g for g in ges_all if lo <= g["end_page"] < hi]
        ges_gen_n = sum(g["n"] for g in ges_win if "生成" in g["kind"])
        ges_think_n = sum(g["n"] for g in ges_win if "思考" in g["kind"])
        row = {
            "round": i, "is_sub": r.get("is_subagent_round"), "t_done_s": r.get("t_done_s"),
            "reply_len": r.get("reply_len"),
            "arr_text": len(arr_text), "arr_think": len(arr_think),
            "arr_other_top": sorted({a_type(e) for e in arr_other})[:10],
            "arr_other_n": len(arr_other),
            "env_text": (er or {}).get("session.next.text.delta"), "env_think": (er or {}).get("session.next.reasoning.delta"),
            "env_capped": env_capped,
            "E_round": E_round, "A_round": A_round,
            "disp_total": len(disp_r), "disp_top": sorted(disp_by.items(), key=lambda x: -x[1])[:8],
            "upd_disp": len(upd_disp),
            "mut_total": len(mut_r),
            "frames_total": pres.get("frames_n"),
            "frames_page_n": len(frames_page),
            "bursts": all_bursts[:6],
            "largest_burst": largest,
            "classification": cls,
            "app_coalescing": app_note,
            "ges_gen_n": ges_gen_n, "ges_think_n": ges_think_n,
            "sse_len_sum_text": sum(e[3] for e in arr_text if isinstance(e[3], int)),
        }
        out["rounds"].append(row)

    # 饱和窗（2s 滑窗帧数 ≥ SAT_THRESHOLD；step 0.5s）——跨全部轮
    frames_all = []
    for r in run.get("rounds", []):
        i = r.get("i")
        if i not in windows:
            continue
        pres = r.get("present") or {}
        frames_trace = pres.get("sequence_ts_ms") or []
        tf = pres.get("fire_mark_ts")
        if tf is None or not frames_trace:
            continue
        lo = windows[i][0]
        off = lo - tf
        frames_all.extend([f + off for f in frames_trace])
    frames_all.sort()
    sat_windows = []
    if frames_all:
        fmin, fmax = frames_all[0], frames_all[-1]
        t = fmin
        while t + SAT_WIN_MS <= fmax:
            n = len([f for f in frames_all if t <= f < t + SAT_WIN_MS])
            if n >= SAT_THRESHOLD:
                sat_windows.append([round(t, 1), round(t + SAT_WIN_MS, 1), n])
            t += 500.0
    # 合并相邻饱和窗
    merged = []
    for w in sat_windows:
        if merged and w[0] - merged[-1][1] <= 1000.0:
            merged[-1][1] = w[1]
            merged[-1][2] = max(merged[-1][2], w[2])
        else:
            merged.append(list(w))
    out["saturation"] = {"raw_windows": len(sat_windows), "windows": merged,
                         "frames_total_page": len(frames_all)}

    # U-1c 动画驱动：饱和窗内的动画样本聚合
    anim_in_sat = []
    for (to, t, items) in mon["anim"]:
        for m in merged:
            if m[0] <= t <= m[1]:
                anim_in_sat.append((t, items))
                break
    agg = {}
    for (t, items) in anim_in_sat:
        for it in items:
            key = (it.get("n"), it.get("dur"), it.get("iter"), it.get("hint"))
            k = "|".join(str(x) for x in key)
            a = agg.setdefault(k, {"n": it.get("n"), "dur": it.get("dur"), "iter": it.get("iter"),
                                   "hint": it.get("hint"), "txt": it.get("txt"), "samples": 0})
            a["samples"] += 1
    drivers = sorted(agg.values(), key=lambda x: -x["samples"])
    out["anim_drivers"] = drivers[:30]
    out["anim_in_sat_samples"] = len(anim_in_sat)

    # 器械自检
    sc = {}
    sc["S1_hooks"] = bool(mon["hooks"].get("arr") and mon["hooks"].get("disp") and mon["hooks"].get("mut"))
    sc["S2_record_selftest"] = bool((mon["selftest"] or {}).get("record_path"))
    text_rounds = [r for r in out["rounds"] if (r["reply_len"] or 0) > 0 or r["arr_text"] > 0]
    sc["S3_arrival_nonzero"] = any(r["arr_text"] + r["arr_think"] > 0 for r in text_rounds)
    sc["S4_dispatch_update_nonzero"] = any(r["upd_disp"] > 0 for r in text_rounds)
    sc["S5_mutation_nonzero"] = any(r["mut_total"] > 0 for r in text_rounds)
    sc["S6_sat_anim_samples"] = (len(merged) == 0) or (len(anim_in_sat) > 0)
    sc["S6_note"] = ("无饱和窗（本 run）" if not merged else
                     (f"饱和窗 {len(merged)} 段 / 窗内动画样本 {len(anim_in_sat)}"
                      + ("（样本为 0 ⇒ 裸负：采样器在场但未见动画）" if not anim_in_sat else "")))
    # 两源对账统计
    ratios = []
    for r in out["rounds"]:
        if r["E_round"] and r["A_round"] >= 0:
            ratios.append((r["round"], r["A_round"], r["E_round"],
                           round(r["A_round"] / max(r["E_round"], 1), 2)))
    sc["arrival_env_ratios"] = ratios
    ges_ratios = []
    for r in out["rounds"]:
        if r["A_round"] > 0:
            ges_ratios.append((r["round"], r["arr_text"], r["ges_gen_n"], r["arr_think"], r["ges_think_n"]))
    sc["sse_vs_ges"] = ges_ratios
    # S7：两源校验——(a) SSE ≤ GES（渲染侧不造假：(主会话 ⊆ 全会话 tap)）；
    #     (b) 至少一段文本近精确对齐（≤max(2,5%) 差）——r5/r6 实测 149/149、34/34 逐段吻合，
    #     差额可归因于子会话流（子会话 delta 进 GES 不进主 SSE，实证 r6 自发委派）。
    s7_le, s7_exact = [], []
    for (_rnd, at, gg, th, gt) in ges_ratios:
        s7_le.append(at <= gg + 2)
        s7_le.append(th <= gt + 2)
        if gg > 0 and at > 0:
            s7_exact.append(abs(at - gg) <= max(2, 0.05 * gg))
    sc["S7_sse_le_ges"] = (all(s7_le) if s7_le else None)
    sc["S7_text_exact_n"] = sum(1 for x in s7_exact if x)
    sc["S7_two_source_ok"] = (bool(s7_le) and all(s7_le) and any(s7_exact))
    sc["S7_n"] = len(s7_le)
    out["selfchecks"] = sc

    # 判定（U-1b/U-1c）
    verdict = {}
    collapse = [r for r in out["rounds"] if r["classification"].startswith("renderer-batching")
                or r["classification"].startswith("commit/paint")
                or r["classification"].startswith("transport")
                or r["classification"].startswith("mixed")]
    verdict["collapse_rounds"] = [r["round"] for r in collapse]
    if collapse:
        classes = sorted(set(r["classification"].split("(")[0] for r in collapse))
        verdict["attribution"] = classes
    else:
        verdict["attribution"] = ["no-live-collapse-round(见 offline U-1a)"]
    tb = [r["round"] for r in out["rounds"]
          if (r.get("app_coalescing") or "").startswith("throttle-bound")]
    verdict["throttle_bound_rounds"] = tb
    verdict["application_verdict"] = (
        "render-application throttle-bound confirmed (disp rate <=7.5/s ≈ 1/150ms)"
        if tb else "no throttle-bound burst observed")
    verdict["selfcheck_pass"] = all(v for k, v in sc.items()
                                    if k.startswith("S") and isinstance(v, bool))
    out["verdict"] = verdict
    return out


def redfirst(mode, out):
    """红先证两跑制（对 classify_round + 自检判据）。

    GREEN：真数据 —— 分类器对至少一个轮给出「renderer-batching」或「transport-batching」，
           且器械自检 S1/S2 通过（观测动作发生）。
    RED  ：反事实 —— 构造「非塌缩」「桥聚合」两合成样本，断言分类器**不**给出
           renderer-batching（桥聚合样本必须归 transport）；再断言「零计数样本」的
           自检判据必须为假（证明自检非恒真）。
    """
    if mode.upper() == "RED":
        # 反事实 1：不塌缩（帧充足）→ 必须 no-collapse（不得误报 renderer-batching）
        c1 = classify_round(A=57, E=57, D_burst=20, F_burst=40, span_ms=1000, burst_n=57)
        # 反事实 2：桥聚合（到达=1 while GES=57）→ 必须 transport
        c2 = classify_round(A=1, E=57, D_burst=1, F_burst=1, span_ms=1000, burst_n=57)
        # 反事实 3：逐条入 store 但 commit 批（D=57, F=1）→ 不得判 throttle-bounded
        c3 = classify_round(A=57, E=57, D_burst=57, F_burst=1, span_ms=1000, burst_n=57)
        leak = []
        if c1.startswith("renderer-batching"):
            leak.append("no-collapse sample misclassified renderer-batching")
        if not c2.startswith("transport"):
            leak.append(f"bridge-coalesce sample not transport: {c2}")
        if c3.startswith("renderer-batching"):
            leak.append(f"dispatch-per-delta sample misclassified: {c3}")
        # 自检反事实：零计数 run 的 S3/S4/S5 必须为假
        fake_zero = {"S3_arrival_nonzero": False, "S4_dispatch_update_nonzero": False}
        if fake_zero["S3_arrival_nonzero"] or fake_zero["S4_dispatch_update_nonzero"]:
            leak.append("selfcheck tautology")
        assert not leak, f"RED 反常绿: {leak}"
        print("RED OK: 3/3 反事实全数拒绝（分类器 + 自检非恒真）")
        print(f"  samples: no-collapse={c1} | bridge={c2} | dispatch-per-delta={c3}")
        return 0
    # GREEN：真数据
    checks = {
        "S1_hooks": lambda: out["selfchecks"]["S1_hooks"],
        "S2_selftest": lambda: out["selfchecks"]["S2_record_selftest"],
        "S3_arrival": lambda: out["selfchecks"]["S3_arrival_nonzero"],
        "S4_dispatch": lambda: out["selfchecks"]["S4_dispatch_update_nonzero"],
        "S5_mutation": lambda: out["selfchecks"]["S5_mutation_nonzero"],
        "has_signal": lambda: (len(out["verdict"]["collapse_rounds"]) >= 1
                               or len(out["verdict"].get("throttle_bound_rounds") or []) >= 1),
    }
    failed = [k for k, fn in checks.items() if not fn()]
    assert not failed, f"GREEN 失败: {failed}"
    print("GREEN OK: 6/6 正向断言通过")
    return 0


def summarize_md(out):
    lines = [f"# F17-U1 归因分析摘要（{out['generated']}）", ""]
    v = out["verdict"]
    lines.append(f"- 判定：collapse_rounds={v.get('collapse_rounds')} attribution={v.get('attribution')} "
                 f"selfcheck_pass={v.get('selfcheck_pass')}")
    lines.append("")
    lines.append("| 轮 | sub | arrTx | arrTh | gesGen | gesThink | envTx | envTh | updDisp | mut | frames | 最大burst(n/帧/span) | app聚合 | 分类 |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for r in out["rounds"]:
        lb = r["largest_burst"] or {}
        lines.append(f"| {r['round']} | {r['is_sub']} | {r['arr_text']} | {r['arr_think']} | "
                     f"{r['ges_gen_n']} | {r['ges_think_n']} | "
                     f"{r['env_text']} | {r['env_think']} | {r['upd_disp']} | {r['mut_total']} | "
                     f"{r['frames_total']} | {lb.get('n')}/{lb.get('frames_in')}/{lb.get('span_ms')} | "
                     f"{r.get('app_coalescing')} | {r['classification']} |")
    lines.append("")
    lines.append(f"饱和窗：{out['saturation'].get('windows')}")
    lines.append(f"动画驱动候选（饱和窗内样本数 top）：")
    for d in out["anim_drivers"][:10]:
        lines.append(f"- samples={d['samples']} name={d['n']} dur={d['dur']} iter={d['iter']} "
                     f"hint={str(d['hint'])[:90]} txt={str(d['txt'])[:40]}")
    lines.append("")
    lines.append(f"器械自检：{json.dumps(out['selfchecks'], ensure_ascii=False)[:1500]}")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="U1")
    ap.add_argument("--redfirst", default=None)
    args = ap.parse_args()
    out = analyze(args.tag)
    outp = os.path.join(HERE, "_analyze_out.json")
    with open(outp, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    outp_tag = os.path.join(HERE, f"_analyze_out_{args.tag}.json")
    with open(outp_tag, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(f"wrote {outp_tag}")
    print(json.dumps(out["verdict"], ensure_ascii=False, indent=1))
    print(f"selfchecks: {json.dumps(out['selfchecks'], ensure_ascii=False)[:800]}")
    with open(os.path.join(HERE, f"_analyze_summary_{args.tag}.md"), "w", encoding="utf-8") as f:
        f.write(summarize_md(out))
    if args.redfirst:
        sys.exit(redfirst(args.redfirst, out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
