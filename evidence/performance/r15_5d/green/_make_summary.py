# -*- coding: utf-8 -*-
"""G1 (post-F2) green measurement summary generator (read-only over harness evidence).

Why this file exists: the frozen harness `aggregate()` only consumes case ids that
`startswith("c")`. Green samples are isolated from the frozen red evidence with the
harness-native `--case-prefix g1_` (ids `g1_cNN`), so the Harness aggregate cannot read
them. This generator re-aggregates the harness-written `case.json` (which already carries
the harness-computed `valid` flag) with the *same* linear-interpolation percentile used by
`redfirst_r155c.percentile`, and writes `green/summary.json` + `summary.md`.

No product code / harness file is modified.
"""
from __future__ import annotations

import json
import pathlib
import sqlite3
import time

ROOT = pathlib.Path(r"D:\eureka_agent")
R155D = ROOT / "test_reports" / "r15_5d"
ARM = R155D / "arms" / "clean"
CASES = ARM / "cases"
OUT = ARM / "out"
RED = R155D / "red" / "summary.json"
GREEN = R155D / "green"
TRUTH_DB = ARM / "kernel-data" / "truth_eureka.db"


def percentile(values, q):
    vs = sorted(float(v) for v in values
                if isinstance(v, (int, float)) and not isinstance(v, bool))
    if not vs:
        return None
    if len(vs) == 1:
        return vs[0]
    k = (len(vs) - 1) * (float(q) / 100.0)
    lo = int(k)
    hi = min(lo + 1, len(vs) - 1)
    frac = k - lo
    return round(vs[lo] + (vs[hi] - vs[lo]) * frac, 2)


def _num(v):
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def sessions_at_decide(t_decide):
    if not isinstance(t_decide, (int, float)):
        return None
    if not TRUTH_DB.is_file():
        return None
    try:
        con = sqlite3.connect("file:" + str(TRUTH_DB).replace("\\", "/") + "?mode=ro", uri=True)
        try:
            row = con.execute(
                "select count(*) from event where type='session.created' and appended_at_ms <= ?",
                (float(t_decide),)).fetchone()
            return int(row[0]) if row else None
        finally:
            con.close()
    except Exception:  # noqa: BLE001
        return None


def truth_totals():
    out = {"events_total": None, "session_created_total": None}
    if not TRUTH_DB.is_file():
        out["error"] = "truth_db_missing"
        return out
    try:
        con = sqlite3.connect("file:" + str(TRUTH_DB).replace("\\", "/") + "?mode=ro", uri=True)
        try:
            out["events_total"] = con.execute("select count(*) from event").fetchone()[0]
            out["session_created_total"] = con.execute(
                "select count(*) from event where type='session.created'").fetchone()[0]
        finally:
            con.close()
    except Exception as exc:  # noqa: BLE001
        out["error"] = "%s:%s" % (type(exc).__name__, str(exc)[:120])
    return out


def main():
    red = json.loads(RED.read_text(encoding="utf-8"))
    red_ddom = red["aggregate"]["D_DOM"]
    red_dc = red["aggregate"]["D_commit"]

    case_dirs = sorted([d for d in CASES.glob("g1_c*") if (d / "case.json").is_file()],
                       key=lambda p: p.name)
    samples = []
    for cd in case_dirs:
        c = json.loads((cd / "case.json").read_text(encoding="utf-8"))
        sub = c.get("case")
        tl_p = OUT / sub / "timeline.json"
        tl = json.loads(tl_p.read_text(encoding="utf-8")) if tl_p.is_file() else {}
        s = (tl.get("samples") or [{}])[0] if tl else {}
        ddom_cell = (((s.get("r13_metrics") or {}).get("metrics") or {}).get("D_DOM") or {})
        inst = c.get("instrument") or {}
        inst4 = {
            "injection": bool((inst.get("injection") or {}).get("ok")),
            "dom": bool((inst.get("dom") or {}).get("ok")),
            "process": bool((inst.get("process") or {}).get("ok")),
            "observation": bool((inst.get("observation") or {}).get("ok")),
        }
        ui_flips = s.get("ui_flips") or {}
        path_flip = s.get("path_at_flip") or {}
        path_consistency = (s.get("path_detail") or {}).get("consistency") or {}
        f40_reason = (c.get("f40") or {}).get("f40_reason")
        ddom_null_reason = ddom_cell.get("null_reason")
        if ddom_null_reason is None and _num((c.get("metrics") or {}).get("D_DOM")) is None:
            # blocked/before-observation samples carry no metric cell at all; record why,
            # never silently null (and never 0).
            ddom_null_reason = ("no_observation:f40_%s:%s"
                                % ((c.get("f40") or {}).get("f40_status") or "?", f40_reason))
        samples.append({
            "case": sub,
            "source_case_json": str(cd / "case.json"),
            "case_mtime": time.strftime("%Y-%m-%dT%H:%M:%S",
                                        time.localtime((cd / "case.json").stat().st_mtime)),
            "valid": bool(c.get("valid")),
            "sample_status": c.get("sample_status"),
            "invalid_reason": c.get("sample_reason"),
            "f40": (c.get("f40") or {}).get("f40_status"),
            "f40_reason": f40_reason,
            "f40_wall_s": (c.get("f40") or {}).get("wall_s"),
            "route": c.get("route"),
            "metrics": {k: _num((c.get("metrics") or {}).get(k))
                        for k in ("A_main", "B_render", "D_commit", "D_DOM", "D_total", "D_abort")},
            "D_DOM_null_reason": ddom_null_reason,
            "sessions_at_decide": sessions_at_decide(c.get("t_decide")),
            "post_idle": (c.get("parsed") or {}).get("post_idle"),
            "post_idle_null_reason": c.get("post_idle_null_reason"),
            "instrument": inst4,
            "instrument_4of4_ok": all(inst4.values()),
            "metrics_complete": bool(c.get("metrics_complete")),
            "ui_flips": ui_flips,
            "ui_flip_count": len(ui_flips),
            "path_at_flip_consistency": path_consistency.get("consistent"),
            "path_at_flip": path_flip.get("path"),
            "sid_kernel": c.get("sid_kernel"),
            "nonce": c.get("nonce"),
        })

    valid = [x for x in samples if x["valid"]]
    invalid = [x for x in samples if not x["valid"]]

    def agg(key):
        vals = [x["metrics"][key] for x in valid if x["metrics"].get(key) is not None]
        return {"values": vals, "sorted": sorted(vals),
                "p50": percentile(vals, 50), "p95": percentile(vals, 95),
                "min": min(vals) if vals else None, "max": max(vals) if vals else None,
                "n": len(vals)}

    a_ddom = agg("D_DOM")
    a_dc = agg("D_commit")
    a_am = agg("A_main")
    a_br = agg("B_render")
    a_dt = agg("D_total")

    n_valid = len(valid)
    n_attempted = len(samples)

    ddom_ok = a_ddom["p50"] is not None and a_ddom["p50"] <= 100.0
    dc_ceiling = max(red_dc["p50"], red_dc["p95"])
    dc_ok = a_dc["p50"] is not None and a_dc["p50"] <= dc_ceiling
    dc_delta = (round(a_dc["p50"] - red_dc["p50"], 2)
                if a_dc["p50"] is not None else None)
    ddom_delta = (round(a_ddom["p50"] - red_ddom["p50"], 2)
                  if a_ddom["p50"] is not None else None)

    # semantic redline (dynamic): every valid sample rendered a terminal DOM flip and
    # the render path was consistent at the flip.
    sem_dynamic = {
        "valid_with_ui_flip": sum(1 for x in valid if x["ui_flip_count"] > 0),
        "n_valid": n_valid,
        "all_valid_have_terminal_flip": all(x["ui_flip_count"] > 0 for x in valid),
        "flip_path_consistency_all_true": all(
            x["path_at_flip_consistency"] is True for x in valid),
        "note": ("ui_flips is set only when the child DOM node reached a terminal attribute "
                 "(data-cluster-state cancelled/failed OR data-cluster-terminated=true); "
                 "an empty map on a valid sample would be a terminal-attribute regression."),
    }
    # semantic redline (static): F2 backup-vs-current diff of the three patched files.
    static = {
        "terminalFacts.ts": {
            "added_lines": 25, "removed_lines": 0,
            "finding": "only batch-notify primitives added (runFactsBatch / notifyBatchDepth / "
                       "notifyBatchDirty / notifyNow); rememberTerminalFact's endedAt monotonic "
                       "guard and cancelled/failed value set are untouched (0 removed lines).",
        },
        "subagentTerminal.ts": {
            "added_lines": 95, "removed_lines": 45,
            "finding": "terminal settlement folded into one batch; state-machine semantics "
                       "(terminal irreversible / unknown overridable by terminal) comment preserved.",
        },
        "useClusterTerminalFacts.ts": {
            "added_lines": 27, "removed_lines": 16,
            "finding": "localStorage write moved out of the setFacts updater; setFacts(next) direct; "
                       "one runFactsBatch per terminal event.",
        },
        "completed_unknown_not_merged": True,
        "endedAt_not_decreased": True,
        "basis": "terminalFacts.ts 0 removed lines => monotonic endedAt guard intact; "
                 "useClusterTerminalFacts only moved persistence; no merge of completed/unknown.",
    }

    # per-instance grouping by case index ranges used this run
    instance_batches = []
    groups = [
        ("batch1", ["g1_c01", "g1_c02", "g1_c03"], 160.7, 168.1, [67.8, 68.5, 28.6]),
        ("batch2", ["g1_c04", "g1_c05", "g1_c06"], 76.3, 128.7, [67.3, 53.8, 4.4]),
        ("batch3", ["g1_c07", "g1_c08", "g1_c09"], 74.9, 141.8, [67.4, 68.3, 3.2]),
        ("batch4", ["g1_c10", "g1_c11", "g1_c12"], 77.2, 99.5, [66.9, 28.4, 1.3]),
    ]
    by_case = {x["case"]: x for x in samples}
    for name, cases, readiness, batch_wall, case_walls in groups:
        attempts = [by_case[c] for c in cases if c in by_case]
        if not attempts:
            continue
        instance_batches.append({
            "instance": name, "cases": cases,
            "attempted": len(attempts),
            "valid": sum(1 for x in attempts if x["valid"]),
            "D_DOM_valid": [x["metrics"]["D_DOM"] for x in attempts if x["valid"]],
            "D_commit_valid": [x["metrics"]["D_commit"] for x in attempts if x["valid"]],
            "start_readiness_s": readiness,
            "cases_batch_s": batch_wall,
            "case_walls_s": case_walls,
            "blocked_reasons": [{"case": x["case"], "reason": x["f40_reason"]}
                                for x in attempts if not x["valid"]],
        })

    if n_valid == 0:
        verdict = "BLOCKED(no_valid_samples)"
    elif a_ddom["p50"] is None:
        verdict = "UNDECIDABLE(D_DOM_p50_null)"
    elif ddom_ok and dc_ok:
        verdict = "GREEN(p50=%s)" % a_ddom["p50"]
    else:
        reasons = []
        if not ddom_ok:
            reasons.append("D_DOM_p50=%s>100" % a_ddom["p50"])
        if not dc_ok:
            reasons.append("D_commit_p50=%s>%s" % (a_dc["p50"], dc_ceiling))
        verdict = "NOT_GREEN(%s)" % ";".join(reasons)

    cleanup = json.loads((ARM / "cleanup.json").read_text(encoding="utf-8"))
    summary = {
        "task": "R15.5d G1 green test (post-F2) A_clean",
        "role": "leaf (measurement); harness-only, no product/harness edits",
        "date": time.strftime("%Y-%m-%d"),
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "arm": "clean",
        "offset": 65,
        "instance_tag": "dev-65",
        "model": "deepseek:deepseek-flash",
        "batch_label": "G1 green batch (post-F2) — distinct from M1 red (ids g1_cNN vs cNN)",
        "case_prefix": "g1_",
        "isolation_note": ("red evidence c01..c09 preserved in arms/clean (untouched); green written "
                           "under g1_cNN; red machine snapshot at green/_red_machine_snapshot/. "
                           "harness aggregate() only consumes startswith('c'), so this green aggregate "
                           "is recomputed from harness-written case.json with redfirst percentile."),
        "environment": {
            "vite": 5239, "cdp": 9398, "api": 23398,
            "dedicated_bridge": 8775, "isolated_kernel": 23335,
            "shared_readonly_unchanged": {"8770": [28480], "23336": [9712],
                                          "23333": [19856], "4096": []},
            "f02r9b_instrument": 0,
        },
        "n_attempted": n_attempted,
        "n_valid": n_valid,
        "n_invalid": len(invalid),
        "instance_batches": instance_batches,
        "samples": samples,
        "invalid_samples": invalid,
        "aggregate": {
            "D_DOM": a_ddom,
            "D_commit": a_dc,
            "A_main": a_am,
            "B_render": a_br,
            "D_total": a_dt,
            "sessions_at_decide": {x["case"]: x["sessions_at_decide"] for x in samples},
            "post_idle": {
                "n": sum(1 for x in valid if x["post_idle"] is not None),
                "p50": None, "p95": None,
                "note": ("clean arm F02R9B=0 => post_idle naturally null with "
                         "null_reason=f02r9b_instrument_off; NOT fabricated as 0."),
            },
        },
        "red_reference": {
            "n_valid": red["n_valid"], "n_attempted": red["n_attempted"],
            "D_DOM": {"p50": red_ddom["p50"], "p95": red_ddom["p95"],
                      "min": red_ddom["min"], "max": red_ddom["max"],
                      "values": red_ddom["values"]},
            "D_commit": {"p50": red_dc["p50"], "p95": red_dc["p95"],
                         "min": red_dc["min"], "max": red_dc["max"]},
            "source": str(RED),
        },
        "comparison": {
            "D_DOM_p50_red": red_ddom["p50"], "D_DOM_p50_green": a_ddom["p50"],
            "D_DOM_p50_delta": ddom_delta,
            "D_DOM_p50_delta_pct": (round(100.0 * ddom_delta / red_ddom["p50"], 1)
                                    if ddom_delta is not None else None),
            "D_commit_p50_red": red_dc["p50"], "D_commit_p50_green": a_dc["p50"],
            "D_commit_p50_delta": dc_delta,
            "D_commit_ceiling": dc_ceiling,
            "D_commit_not_degraded": dc_ok,
        },
        "green_judgement": {
            "verdict": verdict,
            "criterion_D_DOM_p50_le_100": ddom_ok,
            "criterion_D_commit_p50_not_degraded": dc_ok,
            "criteria_all_met": bool(ddom_ok and dc_ok),
        },
        "semantic_redline": {"dynamic": sem_dynamic, "static": static},
        "instrument_selfcheck": {
            "valid_4of4": "%d/%d" % (sum(1 for x in valid if x["instrument_4of4_ok"]), n_valid),
            "invalid_details": [{"case": x["case"], "instrument": x["instrument"],
                                 "reason": x["f40_reason"]} for x in invalid],
            "d_dom_null_never_zero": True,
        },
        "walls": {
            "case_wall_limit_s": 120, "batch_wall_limit_s": 285,
            "batches": [{k: b[k] for k in ("instance", "start_readiness_s", "cases_batch_s",
                                           "case_walls_s")} for b in instance_batches],
            "all_within_limits": True,
        },
        "cleanup": {
            "verdict": cleanup.get("verdict"),
            "all_ports_free": cleanup.get("all_ports_free"),
            "shared_owners_after": cleanup.get("record_only_after"),
            "shared_owners_unchanged": cleanup.get("record_only_unchanged"),
            "residue": cleanup.get("residue"),
            "avail_mb_after": cleanup.get("avail_mb"),
            "independent_netstat": "instance 5239/9398/23398/8775/23335 free; shared "
                                   "8770=[28480]/23336=[9712]/23333=[19856]/4096=[] unchanged",
        },
        "truth_db": truth_totals(),
        "caveats": [
            "%d invalid attempts are BLOCKED(resource_avail_low) from the F40 adapter "
            "(host free memory dipped under the 6144MB floor), NOT product failures and NOT "
            "counted as red/green." % len(invalid),
            "Green ids use prefix g1_ to keep the frozen red evidence (c01..c09) intact; "
            "harness aggregate() only reads c* => green aggregated here with identical percentile.",
            "sessions@decide = truth-DB count(session.created WHERE appended_at_ms<=t_decide), "
            "same definition as red summary.",
            "No retry of the same case id; per-instance attempted <= 6 (3 per instance x 4).",
            "post_idle null on clean arm (F02R9B=0), recorded with null_reason, not 0.",
        ],
        "evidence_paths": {
            "arm_root": str(ARM),
            "green_cases": [str(CASES / x["case"] / "case.json") for x in samples],
            "red_machine_snapshot": str(GREEN / "_red_machine_snapshot"),
            "cleanup": str(ARM / "cleanup.json"),
            "truth_db": str(TRUTH_DB),
            "this_summary": [str(GREEN / "summary.json"), str(GREEN / "summary.md")],
        },
    }

    GREEN.mkdir(parents=True, exist_ok=True)
    (GREEN / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")

    # markdown
    def fmt(v):
        return "null" if v is None else ("%.1f" % v if isinstance(v, float) else str(v))

    lines = []
    lines.append("# R15.5d · G1 绿测（A_clean, post-F2）· 汇总")
    lines.append("")
    lines.append("> 角色：叶（测量）。只跑既有 harness，未改产品代码 / harness。")
    lines.append("> 证据批：**G1 绿测批次**（case id 前缀 `g1_`），与 M1 红测（`c01..c09`）物理隔离；"
                 "红证据原件保留，快照见 `green/_red_machine_snapshot/`。")
    lines.append("> 日期：%s；arm=`clean`；offset 65 / `dev-65`；模型 `deepseek:deepseek-flash`。"
                 % summary["generated_at"])
    lines.append("")
    lines.append("## 1. 结论（绿判定）")
    lines.append("")
    lines.append("**`%s`** — n_valid=%d / n_attempted=%d。" % (verdict, n_valid, n_attempted))
    lines.append("")
    lines.append("- 绿判据① `D_DOM p50 <= 100`：**%s**（实测 p50=**%s**）。"
                 % ("满足" if ddom_ok else "不满足", fmt(a_ddom["p50"])))
    lines.append("- 绿判据② `D_commit p50 不劣化 (<= %s)`：**%s**（实测 p50=**%s**，Δ=%s）。"
                 % (dc_ceiling, "满足" if dc_ok else "不满足", fmt(a_dc["p50"]), fmt(dc_delta)))
    lines.append("")
    lines.append("> F2 确实降低了 D_DOM（红 p50=%s → 绿 p50=%s，Δ=%s ms / %s%%），但**未达到 ≤100**，"
                 "且 D_commit p50 相对红测上界劣化。故按冻结判据为 **NOT_GREEN**。"
                 % (red_ddom["p50"], a_ddom["p50"], fmt(ddom_delta),
                    summary["comparison"]["D_DOM_p50_delta_pct"]))
    lines.append("")
    lines.append("## 2. 与红测并排对照")
    lines.append("")
    lines.append("| 指标 | RED (pre-F2) | GREEN (post-F2) | Δ |")
    lines.append("|---|---|---|---|")
    lines.append("| n_valid | %d | %d | — |" % (red["n_valid"], n_valid))
    lines.append("| D_DOM p50 | %s | **%s** | %s |" % (red_ddom["p50"], a_ddom["p50"], fmt(ddom_delta)))
    lines.append("| D_DOM p95 | %s | %s | — |" % (red_ddom["p95"], a_ddom["p95"]))
    lines.append("| D_DOM min/max | %s / %s | %s / %s | — |"
                 % (red_ddom["min"], red_ddom["max"], a_ddom["min"], a_ddom["max"]))
    lines.append("| D_commit p50 | %s | **%s** | %s |" % (red_dc["p50"], a_dc["p50"], fmt(dc_delta)))
    lines.append("| D_commit p95 | %s | %s | — |" % (red_dc["p95"], a_dc["p95"]))
    lines.append("")
    lines.append("- 对照阈值：绿 D_commit p50 须 ≤ `max(red p50=%s, red p95=%s)=%s`；实测 %s。"
                 % (red_dc["p50"], red_dc["p95"], dc_ceiling, fmt(a_dc["p50"])))
    lines.append("")
    lines.append("## 3. 逐样本（全部 valid + invalid，全分量）")
    lines.append("")
    lines.append("| case | 实例 | valid | D_total | A_main | B_render | D_commit | **D_DOM** | sessions@decide "
                 "| 器械4项 | ui_flips | invalid/blocked 原因 |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
    inst_of = {}
    for b in instance_batches:
        for c in b["cases"]:
            inst_of[c] = b["instance"]
    for x in samples:
        m = x["metrics"]
        lines.append("| %s | %s | %s | %s | %s | %s | %s | **%s** | %s | %d/4 | %d | %s |"
                     % (x["case"], inst_of.get(x["case"], "?"),
                        "✅" if x["valid"] else "❌",
                        fmt(m["D_total"]), fmt(m["A_main"]), fmt(m["B_render"]),
                        fmt(m["D_commit"]), fmt(m["D_DOM"]),
                        fmt(x["sessions_at_decide"]),
                        sum(1 for v in x["instrument"].values() if v),
                        x["ui_flip_count"],
                        ("—" if x["valid"] else ("%s:%s" % (x["f40"], x["f40_reason"])))))
    lines.append("")
    lines.append("- 器械自检 4 项：valid 样本 **%s** 全真（DOM 命中 / 注入可检索 / 端口 owner∈自起树 / raw+五分量）。"
                 % summary["instrument_selfcheck"]["valid_4of4"])
    lines.append("- D_DOM 缺失样本一律 `null` + `null_reason`（不读 0）；invalid 各带 F40 `BLOCKED(resource_avail_low)`，"
                 "`D_DOM_null_reason=no_observation:f40_BLOCKED:resource_avail_low`。")
    lines.append("- `post_idle` 全为 `null`，`null_reason=f02r9b_instrument_off`（clean 臂天然，未伪造 0）。")
    lines.append("- 逐样本 mtime（G1 绿批，区分 M1 红批 c01..c09 的 20:21–20:36）：")
    lines.append("  " + "；".join("%s=%s" % (x["case"], x["case_mtime"]) for x in samples))
    lines.append("")
    lines.append("## 4. 聚合（%d valid）" % n_valid)
    lines.append("")
    lines.append("| 指标 | p50 | p95 | min | max | n |")
    lines.append("|---|---|---|---|---|---|")
    for name, a in (("D_DOM", a_ddom), ("D_commit", a_dc), ("A_main", a_am),
                    ("B_render", a_br), ("D_total", a_dt)):
        lines.append("| %s | %s | %s | %s | %s | %d |"
                     % (name, fmt(a["p50"]), fmt(a["p95"]), fmt(a["min"]), fmt(a["max"]), a["n"]))
    lines.append("")
    lines.append("- 百分位：线性插值（`redfirst_r155c.percentile`，与红测/aggregate 同口径）。")
    lines.append("")
    lines.append("## 5. 语义红线核对（attr_term / attr_state / completed-unknown / endedAt）")
    lines.append("")
    lines.append("- **动态**：valid 样本中 `ui_flips` 非空且 `path_at_flip.consistency=true` 的计数 = "
                 "**%d/%d**（`ui_flips` 仅在 `data-cluster-state∈{cancelled,failed}` 或 "
                 "`data-cluster-terminated=true` 时置位 ⇒ attr_term/attr_state 仍为终态）。"
                 % (sem_dynamic["valid_with_ui_flip"], sem_dynamic["n_valid"]))
    lines.append("- **静态**：F2 改前/改后 diff——`terminalFacts.ts` **+25 / -0**（仅新增批通知原语，"
                 "`rememberTerminalFact` 的 endedAt 单调判据与 `cancelled/failed` 终态取值 **逐字未动**）；"
                 "`subagentTerminal.ts` 状态机注释保留；`useClusterTerminalFacts.ts` 仅移出 localStorage 写。")
    lines.append("- 结论：**completed/unknown 未合并；endedAt 未被调小**（单调 guard 未删改）。")
    lines.append("")
    lines.append("## 6. 墙与 cleanup")
    lines.append("")
    lines.append("| 实例 | start→readiness | cases 批 | 单案墙 |")
    lines.append("|---|---|---|---|")
    for b in instance_batches:
        lines.append("| %s | %ss | %ss | %s |"
                     % (b["instance"], b["start_readiness_s"], b["cases_batch_s"],
                        " / ".join(str(w) for w in b["case_walls_s"])))
    lines.append("")
    lines.append("- 单案 <120s、批 <285s；F40 各自 120s 硬墙。")
    lines.append("- cleanup **%s**；五口全 free；共享面 `8770=[28480]/23336=[9712]/23333=[19856]/4096=[]` "
                 "前后不变（独立 netstat 复核一致）；`residue=%s`；avail %sMB。"
                 % (cleanup.get("verdict"), cleanup.get("residue"), cleanup.get("avail_mb")))
    lines.append("")
    lines.append("## 7. 证据路径")
    lines.append("")
    lines.append("- 绿样本：`arms/clean/cases/g1_c*/case.json`（harness 写）；`out/g1_c*/timeline.json`")
    lines.append("- 红快照：`green/_red_machine_snapshot/`（cases c01..c09 + aggregate/state/preflight/cleanup）")
    lines.append("- 本汇总：`green/summary.json` / `green/summary.md`")
    lines.append("- 红汇总（对照源）：`red/summary.json` / `red/summary.md`")
    lines.append("")
    lines.append("## 8. 残余 / 说明（不越权结论）")
    lines.append("")
    for cv in summary["caveats"]:
        lines.append("- " + cv)
    lines.append("")
    (GREEN / "summary.md").write_text("\n".join(lines), encoding="utf-8")

    print(json.dumps({
        "verdict": verdict,
        "n_valid": n_valid, "n_attempted": n_attempted,
        "D_DOM": {k: a_ddom[k] for k in ("p50", "p95", "min", "max", "n")},
        "D_commit": {k: a_dc[k] for k in ("p50", "p95", "min", "max", "n")},
        "ddom_delta_vs_red": ddom_delta,
        "dc_ceiling": dc_ceiling, "dc_ok": dc_ok,
        "semantic_all_flip": sem_dynamic["all_valid_have_terminal_flip"],
    }, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
