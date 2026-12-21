# -*- coding: utf-8 -*-
"""E51-c 第五轮（三批修复 c_fix4 后）四臂 raw 独立复算——对抗性绿证复核用。

原则（popper-sword-coding ③证据勘察 / ⑥收口）：
  - 只读直读 4 个第五轮 run json（A23/B23/C23/D23）+ 跨轮对照件（C21/C22 及 A/B/D 21/22/23），
    从**原始字段**重算断言，**不采信 run json 内已存的 asserts 字典**（防转抄/防假绿）。
  - 复算 core 断言 / C 臂三锁 / C 臂逐轮 subStatuses 与收敛时序 / B 臂 G1 面 /
    D 臂 r2 异常性质 / 跨轮红绿对照；顺带复算**器械 diff**（rerun3 vs rerun2）。
  - 输出：_out.json（结构化）+ _tables.md（人读表）。
用法：python e51c_rerun3_recompute.py
"""
import difflib
import json
import re
from collections import Counter
from pathlib import Path

LIVE = Path(r"d:\eureka_agent\test_reports\e51b_live")
OUT = Path(r"d:\eureka_agent\test_reports\e51b_analysis_20261003")
OUT.mkdir(parents=True, exist_ok=True)


def load(tag):
    p = LIVE / f"run_{tag}.json"
    return json.loads(p.read_text(encoding="utf-8"))


def recount_statuses(statuses):
    """把 subStatuses 列表压成 {状态: 计数}。"""
    c = Counter(s if s is not None else "<None>" for s in (statuses or []))
    return dict(c)


def recompute_core(rec):
    """从原始字段重算 I7/core 断言（不读 rec['asserts']）。"""
    rounds = rec.get("rounds") or []
    packs = rec.get("packs") or {}
    design = rec.get("design") or {}
    n_rounds = design.get("rounds")
    done = [r for r in rounds if r.get("t_done_s") is not None]

    baseline_probe = ((packs.get("baseline") or {}).get("rendererProbe")) or {}
    final_probe = ((packs.get("final") or {}).get("rendererProbe")) or {}

    core = {
        "baseline_pack_ok": bool((packs.get("baseline") or {}).get("exportPath"))
                            and isinstance(baseline_probe.get("longTaskCount"), int),
        "final_pack_ok": bool((packs.get("final") or {}).get("exportPath"))
                         and isinstance(final_probe.get("longTaskCount"), int),
        "all_done_rounds_have_timing": all(
            r.get("t_first_byte_s") is not None and r.get("t_done_s") is not None for r in done),
        "polls_nonzero": all((r.get("polls") or 0) > 0 for r in rounds if r.get("fire")),
        "event_hook_ok": bool(rec.get("event_hook")),
        "api_port_aligned": bool((rec.get("actual_port_align") or {}).get("readback")),
        "kernel_probe_found": bool((rec.get("kernel_side") or {}).get("found")),
        "onboarding_prepositioned": (rec.get("onboarding_state_after") or {}).get("flag") == "true",
        "visibility_hidden": (rec.get("visibility_align") or {}).get("vis") == "hidden",
        "rounds_completed": f"{len(done)}/{n_rounds}",
    }
    arm = rec.get("arm")
    if arm in ("B", "D"):
        core["subagent_block_seen"] = any(r.get("sub_seen") for r in rounds)
    if arm == "C":
        r1 = rounds[0] if rounds else {}
        r2 = rounds[1] if len(rounds) > 1 else {}
        first = r1.get("t_subblocks_first_s")
        zero = r1.get("t_subwriting_zero_s")
        v_c1 = first is not None and zero is not None and (zero - first) <= 60.0
        v_c2 = bool(r2) and not r2.get("submit_locked")
        core["lock_V_C1_subwriting_cleared_60s"] = bool(v_c1)
        core["lock_V_C2_r2_submit_not_locked"] = bool(v_c2)
        core["lock_T6_negative"] = bool(v_c1 and v_c2)
    return core


def armed(rec):
    """C 臂逐轮：subStatuses 计数 / subWriting / 收敛时序 / 快照。"""
    rows = []
    for r in rec.get("rounds") or []:
        sf = r.get("end_snap") or {}
        rows.append({
            "i": r.get("i"),
            "sub_seen": r.get("sub_seen"),
            "timeout": r.get("timeout"),
            "submit_locked": r.get("submit_locked"),
            "t_subblocks_first_s": r.get("t_subblocks_first_s"),
            "t_subwriting_zero_s": r.get("t_subwriting_zero_s"),
            "wall_s": r.get("wall_s"),
            "subBlocks": sf.get("subBlocks"),
            "subWriting": sf.get("subWriting"),
            "subStatuses_counts": recount_statuses(r.get("subStatuses")),
            "subStatuses_len": len(r.get("subStatuses") or []),
            "snap_when_locked_present": "snap_when_locked" in r,
        })
    return rows


def compare_asserts(rec):
    """存储 asserts vs 复算 asserts 的差异（防假绿）。"""
    stored = rec.get("asserts") or {}
    recalc = recompute_core(rec)
    diff = {}
    for k, v in recalc.items():
        if k in stored and stored[k] != v:
            diff[k] = {"stored": stored[k], "recalc": v}
    return {"stored": stored, "recalc": recalc, "mismatch": diff}


def script_diff():
    """器械 diff：rerun3 vs rerun2 的 arm/sequence 脚本逐行比对（归一化标签后）。"""
    def norm(p):
        lines = Path(p).read_text(encoding="utf-8").splitlines()
        out = []
        for ln in lines:
            s = ln
            s = re.sub(r'run_no",\s*\d+', 'run_no", N', s)
            s = re.sub(r'"run",\s*type=int,\s*default=\d+', '"run", default=N', s)
            s = re.sub(r'run 2[123]→2[12]', 'run X→Y', s)
            s = re.sub(r'round 标记 \d+→\d+', 'round 标记 A→B', s)
            s = re.sub(r'round 标记 \d+、run 代号', 'round 标记 A、run 代号', s)
            s = re.sub(r'run 代号 2[123]→2[12]', 'run 代号 X→Y', s)
            s = re.sub(r'"round": [45],', '"round": R,', s)
            s = re.sub(r'--run 2[123]', '--run N', s)
            out.append(s)
        return out

    def one(a, b):
        la, lb = norm(a), norm(b)
        diff = [d for d in difflib.unified_diff(la, lb, lineterm="", n=0)
                if d.startswith(("+", "-")) and not d.startswith(("+++", "---"))]
        return diff

    return {
        "arm": one(LIVE / "e51c_rerun2_arm.py", LIVE / "e51c_rerun3_arm.py"),
        "sequence": one(LIVE / "e51c_rerun2_sequence.py", LIVE / "e51c_rerun3_sequence.py"),
    }


def main():
    tags5 = ["A23", "B23", "C23", "D23"]
    recs = {t: load(t) for t in tags5}

    out = {"round5": {}, "compare_asserts": {}, "cross_round_C": {}, "script_diff": {},
           "dev_log_scan": {}}

    for t in tags5:
        rec = recs[t]
        out["round5"][t] = {
            "arm": rec.get("arm"),
            "started_at": rec.get("started_at"),
            "finished_at": rec.get("finished_at"),
            "design": rec.get("design"),
            "recalc_core": recompute_core(rec),
            "rounds": armed(rec),
            "anomalies": rec.get("anomalies"),
            "kernel_assistants_in_run": len(((rec.get("kernel_side") or {}).get("assistants_in_run")) or []),
            "end_snap": {k: (rec.get("end_snap") or {}).get(k)
                         for k in ("n", "lastStatus", "subBlocks", "subWriting", "loading")},
        }
        out["compare_asserts"][t] = compare_asserts(rec)

    # 跨轮红绿对照：C21（第三轮，二批前）/ C22（第四轮，二批后）/ C23（第五轮，三批后）
    for t in ["C21", "C22", "C23"]:
        try:
            rec = load(t)
        except FileNotFoundError:
            out["cross_round_C"][t] = {"__missing__": True}
            continue
        ca = compare_asserts(rec)
        r1 = (rec.get("rounds") or [{}])[0]
        r2 = (rec.get("rounds") or [{}, {}])[1] if len(rec.get("rounds") or []) > 1 else {}
        out["cross_round_C"][t] = {
            "stored_asserts": ca["stored"],
            "recalc_core": ca["recalc"],
            "r1_end_snap": r1.get("end_snap"),
            "r1_subStatuses_counts": recount_statuses(r1.get("subStatuses")),
            "r1_t_subblocks_first_s": r1.get("t_subblocks_first_s"),
            "r1_t_subwriting_zero_s": r1.get("t_subwriting_zero_s"),
            "r1_disease_confirmed": r1.get("disease_confirmed"),
            "r2_submit_locked": r2.get("submit_locked"),
            "r2_snap_when_locked": r2.get("snap_when_locked"),
            "anomalies": rec.get("anomalies"),
            "round": rec.get("round"),
        }

    # D 臂 r2 异常性质：跨轮 D21/D22/D23 r2
    for t in ["D21", "D22", "D23"]:
        try:
            rec = load(t)
        except FileNotFoundError:
            continue
        r2 = (rec.get("rounds") or [{}, {}])[1] if len(rec.get("rounds") or []) > 1 else {}
        out.setdefault("cross_round_D_r2", {})[t] = {
            "timeout": r2.get("timeout"),
            "wall_s": r2.get("wall_s"),
            "submit_locked": r2.get("submit_locked"),
            "end_snap": r2.get("end_snap"),
            "subStatuses_counts": recount_statuses(r2.get("subStatuses")),
        }

    out["script_diff"] = script_diff()

    # dev_C23.log 扫描：backfill 执行 / subagent-start 命中 / turn-listener probe
    log = (LIVE / "dev_C23.log").read_text(encoding="utf-8", errors="replace")
    log = re.sub(r"\x1b\[[0-9;]*m", "", log)  # 去 ANSI 颜色码（否则跨行正则失配）
    out["dev_log_scan"]["C23"] = {
        "backfill_started": len(re.findall(r"delegation presentation backfill started", log)),
        "backfill_done_lines": re.findall(r"delegation presentation backfill done \{[^}]*backfilled: \d+", log, re.S),
        "backfill_done_backfilled": re.findall(r"backfilled: (\d+)", log),
        "backfill_fail_closed": len(re.findall(r"list source unreachable", log)),
        "subagent_start_hits": len(re.findall(r"subagent-start", log)),
        "turn_listener_probe_hits": len(re.findall(r"consumer: 'turn-listener'", log)),
        "stream_finished": len(re.findall(r"Eureka stream finished", log)),
        "probe_delivered_types": re.findall(r"consumer: 'turn-listener',\s*\n\s*type: '([^']+)'", log),
    }

    (OUT / "_out.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    # ---- 人读表 ----
    L = []
    L.append("# E51-c 第五轮四臂 raw 独立复算（不采信 stored asserts）\n")
    L.append("> 直读 run_{A23,B23,C23,D23}.json；core 断言由原始字段重算，与 stored asserts 逐项对照。\n")

    L.append("\n## 一、core 断言复算对照（stored vs recalc）\n")
    L.append("| 臂 | stored==recalc | mismatch | rounds_completed(recalc) |")
    L.append("|---|---|---|---|")
    for t in tags5:
        ca = out["compare_asserts"][t]
        L.append(f"| {t} | {'✅ 一致' if not ca['mismatch'] else '❌ 有差异'} | "
                 f"{ca['mismatch'] if ca['mismatch'] else '—'} | {ca['recalc'].get('rounds_completed')} |")

    L.append("\n## 二、五轮四臂逐轮观测\n")
    for t in tags5:
        r = out["round5"][t]
        L.append(f"\n### {t}（arm {r['arm']}，{r['started_at']} → {r['finished_at']}）")
        L.append(f"- design: `{json.dumps(r['design'], ensure_ascii=False)}`")
        L.append(f"- kernel assistants_in_run = {r['kernel_assistants_in_run']}；anomalies = {r['anomalies']}")
        L.append("")
        L.append("| 轮 | sub_seen | timeout | submit_locked | subBlocks | subWriting | subStatuses | t_first | t_zero |")
        L.append("|---|---|---|---|---|---|---|---|---|")
        for rr in r["rounds"]:
            L.append(f"| r{rr['i']} | {rr['sub_seen']} | {rr['timeout']} | {rr['submit_locked']} | "
                     f"{rr['subBlocks']} | {rr['subWriting']} | {json.dumps(rr['subStatuses_counts'], ensure_ascii=False)} | "
                     f"{rr['t_subblocks_first_s']} | {rr['t_subwriting_zero_s']} |")

    L.append("\n## 三、跨轮红绿对照（C21 二批前 / C22 二批后 / C23 三批后）\n")
    L.append("| 项 | C21 | C22 | C23 |")
    L.append("|---|---|---|---|")
    def g(t, k):
        return out["cross_round_C"].get(t, {}).get(k)
    L.append(f"| round | {g('C21','round')} | {g('C22','round')} | {g('C23','round')} |")
    for key in ["lock_V_C1_subwriting_cleared_60s", "lock_V_C2_r2_submit_not_locked", "lock_T6_negative"]:
        L.append(f"| recalc.{key} | {g('C21','recalc_core').get(key)} | {g('C22','recalc_core').get(key)} | {g('C23','recalc_core').get(key)} |")
    L.append(f"| rounds_completed | {g('C21','recalc_core').get('rounds_completed')} | {g('C22','recalc_core').get('rounds_completed')} | {g('C23','recalc_core').get('rounds_completed')} |")
    L.append(f"| r1 subStatuses | {json.dumps(g('C21','r1_subStatuses_counts'), ensure_ascii=False)} | {json.dumps(g('C22','r1_subStatuses_counts'), ensure_ascii=False)} | {json.dumps(g('C23','r1_subStatuses_counts'), ensure_ascii=False)} |")
    L.append(f"| r1 subWriting(end_snap) | {g('C21','r1_end_snap').get('subWriting')} | {g('C22','r1_end_snap').get('subWriting')} | {g('C23','r1_end_snap').get('subWriting')} |")
    L.append(f"| r1 t_first→t_zero | {g('C21','r1_t_subblocks_first_s')}→{g('C21','r1_t_subwriting_zero_s')} | {g('C22','r1_t_subblocks_first_s')}→{g('C22','r1_t_subwriting_zero_s')} | {g('C23','r1_t_subblocks_first_s')}→{g('C23','r1_t_subwriting_zero_s')} |")
    L.append(f"| r1 disease_confirmed | {g('C21','r1_disease_confirmed')} | {g('C22','r1_disease_confirmed')} | {g('C23','r1_disease_confirmed')} |")
    L.append(f"| r2 submit_locked | {g('C21','r2_submit_locked')} | {g('C22','r2_submit_locked')} | {g('C23','r2_submit_locked')} |")
    L.append(f"| r2 snap_when_locked | {'在' if g('C21','r2_snap_when_locked') else '—'} | {'在' if g('C22','r2_snap_when_locked') else '—'} | {'在' if g('C23','r2_snap_when_locked') else '—'} |")

    L.append("\n## 四、D 臂 r2 异常性质（跨轮）\n")
    L.append("| run | timeout | wall_s | submit_locked | end_snap.subWriting | subStatuses |")
    L.append("|---|---|---|---|---|---|")
    for t, v in (out.get("cross_round_D_r2") or {}).items():
        L.append(f"| {t} | {v['timeout']} | {v['wall_s']} | {v['submit_locked']} | "
                 f"{(v['end_snap'] or {}).get('subWriting')} | {json.dumps(v['subStatuses_counts'], ensure_ascii=False)} |")

    L.append("\n## 五、器械 diff（rerun3 vs rerun2，归一化标签后）\n")
    for k, v in out["script_diff"].items():
        L.append(f"\n### {k}（差异行数 = {len(v)}）")
        L.append("```")
        L.extend(v if v else ["（无差异）"])
        L.append("```")

    L.append("\n## 六、dev_C23.log 扫描\n")
    L.append("```json")
    L.append(json.dumps(out["dev_log_scan"]["C23"], ensure_ascii=False, indent=2))
    L.append("```")

    (OUT / "_tables.md").write_text("\n".join(L), encoding="utf-8")
    print("OK ->", OUT / "_out.json", "|", OUT / "_tables.md")
    # 控制台摘要
    print(json.dumps({
        "round5_core": {t: out["round5"][t]["recalc_core"] for t in tags5},
        "asserts_mismatch": {t: out["compare_asserts"][t]["mismatch"] for t in tags5},
        "cross_round_C_core": {t: out["cross_round_C"][t].get("recalc_core") for t in ["C21", "C22", "C23"]},
        "script_diff_counts": {k: len(v) for k, v in out["script_diff"].items()},
        "dev_C23": {k: v for k, v in out["dev_log_scan"]["C23"].items() if k != "backfill_done_lines"},
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
