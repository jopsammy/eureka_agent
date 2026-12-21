# -*- coding: utf-8 -*-
"""
E51-b 存量净档独立复算（01c 支撑脚本）——只读分析，零产品代码改动。

读取: test_reports/e51b_live/run_{tag}.json（净档 9 + C21 锁线参考 1）
写出: 本目录 e51b01c_recompute_out.json + e51b01c_tables.md

预注册阈（先标定，禁由结果反推；来源：一轮报告 §5.4 + F14a_61 观察项更正）：
  T1 尖峰确证线 = 近窗 max >= 850 ms；警戒带 [700, 850)；F14a_61 O-4：849 属警戒带
  T2 检出下限 = 臂效应须超臂内极差（本存量 n=2-3/臂）；F14a_61 O-6 重算：30% 效应需 n≈12-14/臂
  T3 (r3 wall) 禁作绿证阈（F14a_61 O-8 红线）——本脚本仅登记，不作任何判定阈
  T5 count 受流式内容量调制——须配对回复体量（completion_tokens / 核侧 chars）核验
"""
import json
import statistics
from math import comb
from pathlib import Path

SRC = Path(r"d:\eureka_agent\test_reports\e51b_live")
OUT = Path(r"d:\eureka_agent\test_reports\e51b_analysis_20261003")
OUT.mkdir(parents=True, exist_ok=True)

RUNS = ["A14", "A15", "A21", "B14", "B15", "B21", "D14", "D15", "D21"]
C_REF = "C21"

T1_CONFIRM = 850.0
T1_WARN = 700.0


def load(tag):
    return json.loads((SRC / f"run_{tag}.json").read_text(encoding="utf-8"))


def median(xs):
    xs = [x for x in xs if x is not None]
    return statistics.median(xs) if xs else None


def fisher_2x2(a, b, c, d):
    """run 级 2x2 Fisher 精确检验（修正一轮 O-3 数值错误口径）。
    表 = [[a, b], [c, d]]；返回 (双侧, 右侧)。"""
    n = a + b + c + d
    r1, c1 = a + b, a + c

    def p(x):
        return comb(r1, x) * comb(n - r1, c1 - x) / comb(n, c1)

    lo = max(0, c1 - (n - r1))
    hi = min(r1, c1)
    p0 = p(a)
    two = sum(p(x) for x in range(lo, hi + 1) if p(x) <= p0 * 1.000001)
    right = sum(p(x) for x in range(a, hi + 1))
    return round(two, 4), round(right, 4)


def run_metrics(tag):
    d = load(tag)
    packs = d["packs"]
    base_rp = packs["baseline"]["rendererProbe"]
    final_rp = packs["final"]["rendererProbe"]
    design = d["design"]
    sub_rounds = set(design.get("subagent_rounds") or [])

    # --- 渲染包序列（count 累计 / max 近窗） ---
    seq = {}
    for i in range(1, design["rounds"] + 1):
        p = packs.get(f"r{i}")
        seq[f"r{i}"] = {"count": p["longTaskCount"], "max": p["max"]} if p else None
    incs = []
    prev = base_rp["longTaskCount"]
    for i in range(1, design["rounds"] + 1):
        if seq[f"r{i}"]:
            incs.append(seq[f"r{i}"]["count"] - prev)
            prev = seq[f"r{i}"]["count"]

    windows = [base_rp["longTaskMaxMs"]] + [seq[f"r{i}"]["max"] for i in range(1, design["rounds"] + 1) if seq[f"r{i}"]] + [final_rp["longTaskMaxMs"]]
    n_ge850 = sum(1 for w in windows if w >= T1_CONFIRM)
    n_band = sum(1 for w in windows if T1_WARN <= w < T1_CONFIRM)
    first850 = None
    for j, i in enumerate(range(1, design["rounds"] + 1)):
        if seq[f"r{i}"] and seq[f"r{i}"]["max"] >= T1_CONFIRM:
            first850 = i
            break

    # --- 逐轮时序 / 锁状态 / 体量 ---
    rounds_out = []
    kernel = (d.get("kernel_side") or {}).get("assistants_in_run") or []
    for r in d["rounds"]:
        t_done_wall = r["t_submit_wall_ms"] + r["t_done_s"] * 1000 if r.get("t_done_s") is not None else None
        pair, lag = None, None
        if t_done_wall is not None:
            cands = [a for a in kernel if a["completed"] <= t_done_wall + 1500]
            if cands:
                best = max(cands, key=lambda a: a["completed"])
                if best["completed"] >= r["t_submit_wall_ms"] - 60000:
                    pair, lag = best["id"], round(t_done_wall - best["completed"])
        es = r.get("end_snap") or {}
        rounds_out.append({
            "i": r["i"],
            "sub": r["i"] in sub_rounds,
            "fb": r.get("t_first_byte_s"),
            "done": r.get("t_done_s"),
            "timeout": r.get("timeout"),
            "sub_seen": r.get("sub_seen"),
            "end_subBlocks": es.get("subBlocks"),
            "end_subWriting": es.get("subWriting"),
            "completion_tokens": (r.get("usage") or {}).get("completion_tokens"),
            "replyChars": r.get("replyChars_final"),
            "kpair": pair,
            "lag_ms": lag,
        })

    # --- 核侧速率（分母 created->completed，含排队/思考——非纯生成速率） ---
    k_recs = []
    for a in kernel:
        dur = (a["completed"] - a["created"]) / 1000.0
        k_recs.append({
            "id": a["id"], "dur_s": round(dur, 1), "chars": a.get("chars"),
            "tokens_out": a.get("tokens_out"),
            "char_s": round(a["chars"] / dur, 1) if dur > 0 and a.get("chars") else None,
            "tok_s": round(a["tokens_out"] / dur, 1) if dur > 0 and a.get("tokens_out") else None,
        })
    steady_k = [k for k in k_recs if k["dur_s"] < 10]

    steady_lags = [r["lag_ms"] for r in rounds_out if r["lag_ms"] is not None and not r["sub"] and not r["timeout"]]
    sub_lags = [r["lag_ms"] for r in rounds_out if r["lag_ms"] is not None and r["sub"]]
    r1_lags = [r["lag_ms"] for r in rounds_out if r["i"] == 1 and r["lag_ms"] is not None]

    non_sub_done = [r["done"] for r in rounds_out if not r["sub"] and r["done"] is not None]
    sub_done = [r["done"] for r in rounds_out if r["sub"] and r["done"] is not None]
    fbs = [r["fb"] for r in rounds_out if r["fb"] is not None]

    res = {
        "tag": tag,
        "arm": tag[0],
        "round": d.get("round"),
        "started_at": d.get("started_at"),
        "code_state": d.get("rerun_context", "round2: E51-c 三修(F14a_62) 后"),
        "rounds_completed": d["asserts"].get("rounds_completed"),
        "window_s": d["asserts"].get("window_s"),
        "visibility": {
            "baseline": base_rp.get("visibility"),
            "final": final_rp.get("visibility"),
            "asserts_hidden": d["asserts"].get("visibility_hidden"),
        },
        "i7": {k: d["asserts"].get(k) for k in
               ("baseline_pack_ok", "final_pack_ok", "polls_nonzero", "event_hook_ok",
                "api_port_aligned", "kernel_probe_found", "onboarding_prepositioned",
                "subagent_block_seen")},
        "sub_rounds": sorted(sub_rounds),
        "lt": {
            "baseline": {"count": base_rp["longTaskCount"], "max": base_rp["longTaskMaxMs"]},
            "final": {"count": final_rp["longTaskCount"], "max": final_rp["longTaskMaxMs"]},
            "final_lt_field": d.get("final_lt"),
            "count_delta": final_rp["longTaskCount"] - base_rp["longTaskCount"],
            "per_round_increments": incs,
            "windows_max": windows,
            "n_windows_ge850": n_ge850,
            "n_windows_700_850": n_band,
            "baseline_ge850": base_rp["longTaskMaxMs"] >= T1_CONFIRM,
            "first_round_ge850": first850,
        },
        "timing": {
            "fb_all_range": [min(fbs), max(fbs)] if fbs else None,
            "non_sub_done_median": round(median(non_sub_done), 2) if non_sub_done else None,
            "non_sub_done_range": [min(non_sub_done), max(non_sub_done)] if non_sub_done else None,
            "sub_done": [round(x, 2) for x in sub_done],
        },
        "lag_ms": {
            "r1": r1_lags,
            "steady_range": [min(steady_lags), max(steady_lags)] if steady_lags else None,
            "steady_median": round(median(steady_lags)) if steady_lags else None,
            "subagent": sub_lags,
        },
        "kernel": {
            "n_in_run": len(kernel),
            "sum_chars": sum(a.get("chars") or 0 for a in kernel),
            "sum_tokens_out": sum(a.get("tokens_out") or 0 for a in kernel),
            "char_s_all_median": round(median([k["char_s"] for k in k_recs if k["char_s"]]), 1),
            "tok_s_all_median": round(median([k["tok_s"] for k in k_recs if k["tok_s"]]), 1),
            "char_s_steady_median(dur<10s)": round(median([k["char_s"] for k in steady_k if k["char_s"]]), 1) if steady_k else None,
            "tok_s_steady_median(dur<10s)": round(median([k["tok_s"] for k in steady_k if k["tok_s"]]), 1) if steady_k else None,
            "dur_s_list": [k["dur_s"] for k in k_recs],
        },
        "render_reply_len": {
            "completion_tokens_rounds": [r["completion_tokens"] for r in rounds_out],
            "replyChars_all_zero": all((r["replyChars"] in (0, None)) for r in rounds_out),
        },
        "end_subWriting_series": [r["end_subWriting"] for r in rounds_out],
        "end_subBlocks_series": [r["end_subBlocks"] for r in rounds_out],
        "rounds_detail": rounds_out,
    }
    return res


def arm_summary(runs, key_fn, label):
    by_arm = {}
    for m in runs:
        by_arm.setdefault(m["arm"], []).append(key_fn(m))
    out = {"label": label, "by_arm": {}}
    for arm, xs in sorted(by_arm.items()):
        xs2 = [x for x in xs if x is not None]
        out["by_arm"][arm] = {
            "values": xs2,
            "median": round(statistics.median(xs2), 1) if xs2 else None,
            "min": min(xs2) if xs2 else None,
            "max": max(xs2) if xs2 else None,
            "range_ratio": round(max(xs2) / min(xs2), 3) if xs2 and min(xs2) > 0 else None,
        }
    return out


def main():
    all_m = {t: run_metrics(t) for t in RUNS}
    clean = list(all_m.values())

    # --- 臂间对照（分轮次 + 合并） ---
    r2 = [m for m in clean if m["round"] == 2]
    r3 = [m for m in clean if m["round"] == 3]

    def cmp_set(ms, label):
        return {
            "final_count": arm_summary(ms, lambda m: m["lt"]["final"]["count"], label),
            "count_delta": arm_summary(ms, lambda m: m["lt"]["count_delta"], label),
            "final_max": arm_summary(ms, lambda m: m["lt"]["final"]["max"], label),
            "baseline_max": arm_summary(ms, lambda m: m["lt"]["baseline"]["max"], label),
            "spike_run(ge850)": arm_summary(ms, lambda m: 1 if m["lt"]["n_windows_ge850"] > 0 else 0, label),
            "kernel_char_s": arm_summary(ms, lambda m: m["kernel"]["char_s_steady_median(dur<10s)"], label),
            "kernel_tok_s": arm_summary(ms, lambda m: m["kernel"]["tok_s_steady_median(dur<10s)"], label),
            "lag_steady_median": arm_summary(ms, lambda m: m["lag_ms"]["steady_median"], label),
            "sum_completion_tokens": arm_summary(ms, lambda m: sum(t or 0 for t in m["render_reply_len"]["completion_tokens_rounds"]), label),
            "sum_kernel_chars": arm_summary(ms, lambda m: m["kernel"]["sum_chars"], label),
        }

    comparisons = {
        "round2_only(n=2/arm)": cmp_set(r2, "round2"),
        "round3_only(n=1/arm)": cmp_set(r3, "round3"),
        "pooled(n=3/arm, 跨代码态+跨可见态, 仅登记)": cmp_set(clean, "pooled"),
    }

    # --- T2 检出下限对照（预注册：臂效应须超臂内极差） ---
    def t2_check(ms, label):
        out = {"label": label}
        fc = {}
        for m in ms:
            fc.setdefault(m["arm"], []).append(m["lt"]["final"]["count"])
        for a, xs in sorted(fc.items()):
            out[f"{a}_min"] = min(xs)
            out[f"{a}_max"] = max(xs)
            out[f"{a}_ratio"] = round(max(xs) / min(xs), 3) if min(xs) > 0 else None
        med = {a: statistics.median(xs) for a, xs in fc.items() if xs}
        if "A" in med and "B" in med and med["A"]:
            out["B_over_A_median_pct"] = round((med["B"] - med["A"]) / med["A"] * 100, 1)
        if "A" in med and "D" in med and med["A"]:
            out["D_over_A_median_pct"] = round((med["D"] - med["A"]) / med["A"] * 100, 1)
        # 臂全域是否分离（B/D 全域是否与 A 全域交织）
        if all(k in fc for k in "ABD"):
            out["ranges_disjoint_A_vs_BD"] = (
                min(fc["B"] + fc["D"]) > max(fc["A"]) or max(fc["B"] + fc["D"]) < min(fc["A"]))
        return out

    t2 = {
        "round2": t2_check(r2, "round2"),
        "pooled": t2_check(clean, "pooled(跨态合并,仅登记)"),
    }

    # --- T1 尖峰臂间 Fisher（run 级；修正一轮 O-3 口径） ---
    def spike_tbl(ms):
        tbl = {}
        for arm in "ABD":
            runs_arm = [m for m in ms if m["arm"] == arm]
            tbl[arm] = {"spike_runs": sum(1 for m in runs_arm if m["lt"]["n_windows_ge850"] > 0),
                        "total": len(runs_arm)}
        return tbl

    fisher = {}
    st2 = spike_tbl(r2)
    # B+D(委派臂) vs A：[[a=委派尖峰, b=委派无尖峰],[c=A尖峰, d=A无尖峰]]
    bd_s = st2["B"]["spike_runs"] + st2["D"]["spike_runs"]
    bd_t = st2["B"]["total"] + st2["D"]["total"]
    fisher["round2_BD_vs_A"] = {"table": st2,
                                "fisher(two,right)": fisher_2x2(bd_s, bd_t - bd_s, st2["A"]["spike_runs"], st2["A"]["total"] - st2["A"]["spike_runs"])}
    st3 = spike_tbl(r3)
    bd_s3 = st3["B"]["spike_runs"] + st3["D"]["spike_runs"]
    bd_t3 = st3["B"]["total"] + st3["D"]["total"]
    fisher["round3_BD_vs_A"] = {"table": st3,
                                "fisher(two,right)": fisher_2x2(bd_s3, bd_t3 - bd_s3, st3["A"]["spike_runs"], st3["A"]["total"] - st3["A"]["spike_runs"])}
    stp = spike_tbl(clean)
    bd_sp = stp["B"]["spike_runs"] + stp["D"]["spike_runs"]
    bd_tp = stp["B"]["total"] + stp["D"]["total"]
    fisher["pooled_BD_vs_A"] = {"table": stp,
                                "fisher(two,right)": fisher_2x2(bd_sp, bd_tp - bd_sp, stp["A"]["spike_runs"], stp["A"]["total"] - stp["A"]["spike_runs"])}

    # --- T3 登记（不作判定阈；O-8） ---
    t3reg = {}
    for label, ms in (("round2", r2), ("round3", r3), ("pooled", clean)):
        a3 = [m for m in ms if m["arm"] == "A"]
        t3reg[label] = {
            "A_r3_done": [round(r["done"], 2) for m in a3 for r in m["rounds_detail"] if r["i"] == 3 and r["done"] is not None],
            "B_r3_done(sub)": [round(r["done"], 2) for m in ms if m["arm"] == "B" for r in m["rounds_detail"] if r["i"] == 3 and r["done"] is not None],
            "D_sub_done": [round(r["done"], 2) for m in ms if m["arm"] == "D" for r in m["rounds_detail"] if r["sub"] and r["done"] is not None],
        }

    # --- C21 锁线参考 ---
    c = load(C_REF)
    c_ref = {
        "tag": C_REF,
        "rounds_completed": c["asserts"].get("rounds_completed"),
        "lock_V_C1_subwriting_cleared_60s": c["asserts"].get("lock_V_C1_subwriting_cleared_60s"),
        "lock_V_C2_r2_submit_not_locked": c["asserts"].get("lock_V_C2_r2_submit_not_locked"),
        "lock_T6_negative": c["asserts"].get("lock_T6_negative"),
        "r1_subStatuses": (c["rounds"][0].get("subStatuses") if c.get("rounds") else None),
        "r1_t_subwriting_zero_s": (c["rounds"][0].get("t_subwriting_zero_s") if c.get("rounds") else None),
        "disease_confirmed": (c["rounds"][0].get("disease_confirmed") if c.get("rounds") else None),
    }

    out = {
        "meta": {
            "script": "e51b01c_recompute.py",
            "source_dir": str(SRC),
            "runs": RUNS,
            "c_ref": C_REF,
            "preregistered_thresholds": {
                "T1_confirm_ms": T1_CONFIRM, "T1_warn_ms": T1_WARN,
                "T2_rule": "臂效应须超臂内极差; 30%效应需n≈12-14/臂(F14a_61 O-6)",
                "T3_rule": "禁作绿证阈(F14a_61 O-8), 仅登记",
                "T5_rule": "count 须配对回复体量核验",
            },
        },
        "runs": {t: all_m[t] for t in RUNS},
        "arm_comparisons": comparisons,
        "t2_detection_check": t2,
        "t1_fisher": fisher,
        "t3_registration_only": t3reg,
        "c21_lock_reference": c_ref,
    }
    (OUT / "e51b01c_recompute_out.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

    # ---------- 人类可读表 ----------
    L = []
    L.append("# E51-b 存量净档独立复算表（脚本生成，数值全部从 run_*.json 直读复算）\n")
    L.append("## 表1 逐档核心量\n")
    L.append("| run | 轮次/代码态 | 可见态 | 完成 | baseline(cnt/max) | final(cnt/max) | Δcount | 近窗max全序 | ≥850窗 | 首现轮 | 稳态滞后中位(ms) | 核char/s(稳) | 核tok/s(稳) | Σ核chars | Σcompletion_tokens |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for t in RUNS:
        m = all_m[t]
        vis = m["visibility"]["final"] or "?"
        code = "r3补全修复" if m["round"] == 3 else "r2三修"
        w = m["lt"]["windows_max"]
        L.append(
            f"| {t} | {m['round']}/{code} | {vis} | {m['rounds_completed']} | "
            f"{m['lt']['baseline']['count']}/{m['lt']['baseline']['max']} | "
            f"{m['lt']['final']['count']}/{m['lt']['final']['max']} | {m['lt']['count_delta']} | "
            f"{min(w)}-{max(w)} | {m['lt']['n_windows_ge850']} | {m['lt']['first_round_ge850']} | "
            f"{m['lag_ms']['steady_median']} | {m['kernel']['char_s_steady_median(dur<10s)']} | "
            f"{m['kernel']['tok_s_steady_median(dur<10s)']} | {m['kernel']['sum_chars']} | "
            f"{sum(x or 0 for x in m['render_reply_len']['completion_tokens_rounds'])} |")

    L.append("\n## 表2 逐轮近窗 max（近窗值口径：非全程累计）\n")
    L.append("| run | base | r1 | r2 | r3 | r4 | r5 | r6 | r7 | r8 | final |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|")
    for t in RUNS:
        m = all_m[t]
        w = m["lt"]["windows_max"]  # 顺序 = base + r1..r8 + final
        L.append(f"| {t} | " + " | ".join(str(x) for x in w) + " |")

    L.append("\n## 表3 逐轮 count 增量\n")
    L.append("| run | " + " | ".join(f"r{i}" for i in range(1, 9)) + " |")
    L.append("|---|" + "---|" * 8)
    for t in RUNS:
        L.append(f"| {t} | " + " | ".join(str(x) for x in all_m[t]["lt"]["per_round_increments"]) + " |")

    L.append("\n## 表4 臂间对照（分轮次）\n")
    for label in ("round2_only(n=2/arm)", "round3_only(n=1/arm)", "pooled(n=3/arm, 跨代码态+跨可见态, 仅登记)"):
        c2 = comparisons[label]
        L.append(f"### {label}\n")
        L.append("| 指标 | A | B | D |")
        L.append("|---|---|---|---|")
        for k in ("final_count", "count_delta", "final_max", "baseline_max",
                  "spike_run(ge850)", "kernel_char_s", "kernel_tok_s", "lag_steady_median",
                  "sum_kernel_chars", "sum_completion_tokens"):
            row = []
            for arm in "ABD":
                v = c2[k]["by_arm"].get(arm)
                if v is None:
                    row.append("—")
                else:
                    row.append(f"中位{v['median']} [{v['min']}~{v['max']}]")
            L.append(f"| {k} | " + " | ".join(row) + " |")

    L.append("\n## 表5 T2 检出下限对照（预注册规则：臂效应须超臂内极差）\n")
    L.append("```json\n" + json.dumps(t2, ensure_ascii=False, indent=1) + "\n```")

    L.append("\n## 表6 T1 尖峰臂间 Fisher（run 级，修正一轮 O-3 口径）\n")
    L.append("```json\n" + json.dumps(fisher, ensure_ascii=False, indent=1) + "\n```")

    L.append("\n## 表7 T3 登记（O-8：禁作绿证阈，仅登记）\n")
    L.append("```json\n" + json.dumps(t3reg, ensure_ascii=False, indent=1) + "\n```")

    L.append("\n## 表8 C21 锁线参考（E51-c 补全修复代码上）\n")
    L.append("```json\n" + json.dumps(c_ref, ensure_ascii=False, indent=1) + "\n```")

    L.append("\n## 表9 逐轮 end_subWriting / end_subBlocks（B/D 委派块在run内是否收敛）\n")
    L.append("| run | r1 | r2 | r3 | r4 | r5 | r6 | r7 | r8 |")
    L.append("|---|---|---|---|---|---|---|---|---|")
    for t in RUNS:
        m = all_m[t]
        L.append(f"| {t}(w/b) | " + " | ".join(
            f"{a}/{b}" for a, b in zip(m["end_subWriting_series"], m["end_subBlocks_series"])) + " |")

    (OUT / "e51b01c_tables.md").write_text("\n".join(L), encoding="utf-8")
    print("OK -> e51b01c_recompute_out.json / e51b01c_tables.md")


if __name__ == "__main__":
    main()
