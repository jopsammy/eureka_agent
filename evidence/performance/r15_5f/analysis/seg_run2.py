"""R15.5f RUN2 (A_clean; batch A seg+prof, batch B seg-only) extraction + self-check.

Reads only:  r15_5f/arms/clean/out/cNN/timeline.json
             r15_5f/arms/clean/cases/cNN/case.json (validity flag from runner)
Writes:      r15_5f/analysis/seg_run2.json
             r15_5f/analysis/seg_run2.md
             r15_5f/arms/clean/cases/cNN/r155f_prof.json   (profiled cases)
             r15_5f/arms/clean/cases/cNN/r155f_seg.json    (all cases with seg)

Rule: DATA + candidate labels only. Never decides product red/green, never
invents a cause. Profiler self-time is a statistical sample, not a call graph.
Aggregation uses each sample's `top` (top-25 self-time rows) because the raw
CDP profile is not persisted; the tail below top-25 is NOT in the sums.
"""

from __future__ import annotations

import json
import statistics
from pathlib import Path

ROOT = Path(r"D:\eureka_agent")
ARM = ROOT / "test_reports" / "r15_5f" / "arms" / "clean"
OUT = ARM / "out"
CASES = ARM / "cases"
ANALYSIS = ROOT / "test_reports" / "r15_5f" / "analysis"
BK = ANALYSIS / "run1_cases_backup"

TOP_N = 25  # probe prof_summary_of keeps rows[:25]; aggregation is over that.

COMMIT_LIKE_FNS = (
    "commitRoot", "commitRootImpl", "commitMutationEffects", "commitLayoutEffects",
    "flushPassiveEffects", "flushSyncWork", "performWorkOnRoot", "renderRootSync",
    "reconcileChildren",
)


def load(p: Path):
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)


def dump(p: Path, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=1)


def overlap_ms(t0, t1, lo, hi):
    a = max(float(t0), float(lo))
    b = min(float(t1), float(hi))
    return max(0.0, b - a)


def classify_url(url: str):
    import re as _re
    u = url or ""
    # cherry renderer src is served two ways by vite: full @fs path with the repo dir,
    # or directly under the dev-server root as http://127.0.0.1:5239/src/...
    if "cherry-studio-v1.9" in u and "/src/" in u:
        return "product_cherry_src"
    if _re.match(r"^https?://[^/]+/src/", u) and "/node_modules/" not in u:
        return "product_cherry_src"
    if ("ClusterTreeCanvas" in u or "/modules/" in u or "%E5%8F%AF%E8%A7%86%E5%8C%96" in u) and "/src/" in u:
        return "product_module12_src"
    if "node_modules" in u:
        # react-dom ships as deps/client-<hash>.js; react core as deps/react-*.js
        if ("/deps/react" in u or "/deps/client-" in u or "scheduler" in u
                or "react_jsx" in u or "react-dom" in u):
            return "node_modules_react"
        return "node_modules_other"
    if not u or u in (":-1", ":0"):
        return "native_or_anonymous"
    return "other_url"


def rel(mark_row, cid):
    v = (mark_row or {}).get(cid)
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def analyse_case(case_id: str):
    tl_path = OUT / case_id / "timeline.json"
    cj = CASES / case_id / "case.json"
    rec = {"case": case_id, "timeline": str(tl_path)}
    if not tl_path.is_file():
        rec["verdict"] = "MISSING_TIMELINE"
        return rec, None, None
    tl = load(tl_path)
    s = (tl.get("samples") or [{}])[0]
    cj_data = load(cj) if cj.is_file() else {}

    seg_flag = tl.get("r155f_seg_flag")
    prof_flag = tl.get("r155f_prof_flag")
    install = tl.get("r155f_seg_install") or {}
    seg = s.get("r155f_seg") or {}
    prof = s.get("r155f_prof") or {}
    marks = s.get("marks") or {}
    cid = s.get("child_cherry")
    rm = s.get("r13_metrics") or {}
    inputs = rm.get("inputs") or {}
    metrics = {k: (v or {}).get("value") if isinstance(v, dict) else None
               for k, v in (rm.get("metrics") or {}).items()}
    t_commit = inputs.get("t_commit")
    if not isinstance(t_commit, (int, float)):
        t_commit = rel(marks.get("commit"), cid)
    t_ui = inputs.get("t_ui")
    if not isinstance(t_ui, (int, float)):
        t_ui = s.get("t_ui") if isinstance(s.get("t_ui"), (int, float)) else rel(marks.get("ui"), cid)
    d_dom = metrics.get("D_DOM")

    runner_valid = bool(cj_data.get("valid"))
    sample_status = cj_data.get("sample_status", s.get("status"))
    sample_reason = cj_data.get("sample_reason", s.get("reason"))

    # ---- seg instrumentation self-check
    wraps = install.get("wraps") or []
    errors = install.get("errors") or []
    counts = seg.get("counts") or {}
    seg_checks = {
        "flag_on": seg_flag == "on",
        "install_ok": install.get("ok") is True,
        "wraps_setAttribute": "Element.setAttribute" in wraps,
        "wraps_removeAttribute": "Element.removeAttribute" in wraps,
        "no_MutationObserver_error": not any("MutationObserver" in str(e) for e in errors),
        "seg_present": seg.get("present") is True,
        "seg_attrs_gt0": isinstance(counts.get("attrs"), int) and counts.get("attrs", 0) > 0,
        "t_commit_present": isinstance(t_commit, (int, float)),
        "t_ui_present": isinstance(t_ui, (int, float)),
    }
    if isinstance(d_dom, (int, float)) and isinstance(t_commit, (int, float)) and isinstance(t_ui, (int, float)):
        seg_checks["d_dom_matches_t_ui_minus_commit"] = abs(float(d_dom) - (float(t_ui) - float(t_commit))) <= 0.6
    else:
        seg_checks["d_dom_matches_t_ui_minus_commit"] = False
    seg_fail = [k for k, v in seg_checks.items() if not v]
    rec["seg_health"] = {"ok": not seg_fail, "checks": seg_checks,
                         "failures": seg_fail, "wraps_n": len(wraps), "errors": errors[:10]}

    # ---- profiler self-check (profiled samples only)
    prof_checks = None
    prof_span_ms = None
    if prof_flag == "on":
        mapped = prof.get("mapped_window_ms")
        ps = prof.get("prof_start_us")
        pe = prof.get("prof_end_us")
        if isinstance(ps, (int, float)) and isinstance(pe, (int, float)):
            prof_span_ms = round((float(pe) - float(ps)) / 1000.0, 3)
        taut = None
        if isinstance(mapped, (int, float)) and isinstance(prof.get("js1"), (int, float)) and isinstance(prof.get("js0"), (int, float)):
            js_span = float(prof["js1"]) - float(prof["js0"])
            denom = abs(js_span) if js_span else 1.0
            taut = {"mapped_window_ms": mapped, "js1_minus_js0_ms": round(js_span, 3),
                    "abs_diff_ms": round(abs(float(mapped) - js_span), 3),
                    "rel": round(abs(float(mapped) - js_span) / denom, 4),
                    "note": "probe sets mapped_window_ms = js1-js0; this check is a code tautology (D-T1 oracle)"}
        prof_checks = {
            "present": prof.get("present") is True,
            "accounted_ms_gt0": isinstance(prof.get("accounted_ms"), (int, float)) and prof.get("accounted_ms", 0) > 0,
            "top_nonempty": bool(prof.get("top")),
            "commit_like_nonempty": bool(prof.get("commit_like")),
            "window_ms": prof.get("window_ms"),
            "accounted_ms": prof.get("accounted_ms"),
            "pct": prof.get("pct"),
            "mapped_window_tautology": taut,
            "profiler_span_ms": prof_span_ms,
            "window_over_profiler_span": (round(prof.get("window_ms") / prof_span_ms, 4)
                                          if prof_span_ms and isinstance(prof.get("window_ms"), (int, float)) else None),
            "null_reason": prof.get("null_reason"),
        }
        prof_core_ok = (prof_checks["present"] and prof_checks["accounted_ms_gt0"]
                        and prof_checks["top_nonempty"])
        prof_checks["core_ok"] = prof_core_ok
        prof_checks["commit_like_available"] = bool(prof.get("commit_like"))
    rec["prof_health"] = prof_checks

    base_valid = (runner_valid and seg_checks["seg_present"] and seg_checks["install_ok"]
                  and seg_checks["wraps_setAttribute"] and seg_checks["wraps_removeAttribute"]
                  and seg_checks["no_MutationObserver_error"] and seg_checks["seg_attrs_gt0"]
                  and isinstance(d_dom, (int, float)))
    if prof_flag == "on":
        sample_usable = base_valid and prof_checks is not None and prof_checks["core_ok"]
    else:
        sample_usable = base_valid

    rec.update({
        "seg_flag": seg_flag, "prof_flag": prof_flag,
        "runner_valid": runner_valid,
        "sample_status": sample_status, "sample_reason": sample_reason,
        "metrics": {k: metrics.get(k) for k in
                    ("D_DOM", "D_commit", "A_main", "B_render", "D_total", "D_abort")},
        "t_commit": t_commit, "t_ui": t_ui,
        "prof": {"present": prof.get("present"), "accounted_ms": prof.get("accounted_ms"),
                 "pct": prof.get("pct"), "window_ms": prof.get("window_ms"),
                 "mapped_window_ms": prof.get("mapped_window_ms"),
                 "n_samples": prof.get("n_samples"), "outside_ms": prof.get("outside_ms"),
                 "commit_like": prof.get("commit_like"), "null_reason": prof.get("null_reason")},
        "sample_usable_for_attribution": sample_usable,
    })

    if seg_fail or not isinstance(t_commit, (int, float)) or not isinstance(t_ui, (int, float)):
        rec["verdict"] = "UNDECIDABLE(seg_instrumentation_%s)" % ",".join(seg_fail or ["no_window"])
        return rec, seg if seg.get("present") else None, prof if prof_flag == "on" else None

    # ---- window accounting (same rule as RUN1)
    attrs = [a for a in (seg.get("attrs") or []) if isinstance(a.get("t0"), (int, float))]
    reads = [r for r in (seg.get("reads") or []) if isinstance(r.get("t0"), (int, float))]
    storage = [x for x in (seg.get("storage") or []) if isinstance(x.get("t0"), (int, float))]
    read_ms = sum(overlap_ms(r["t0"], r["t1"], t_commit, t_ui) for r in reads
                  if isinstance(r.get("t1"), (int, float)))
    attr_ms = sum(overlap_ms(a["t0"], a["t1"], t_commit, t_ui) for a in attrs
                  if isinstance(a.get("t1"), (int, float)))
    storage_ms = sum(overlap_ms(x["t0"], x["t1"], t_commit, t_ui) for x in storage
                     if isinstance(x.get("t1"), (int, float)))
    accounted = read_ms + attr_ms + storage_ms
    ddom_f = float(d_dom) if isinstance(d_dom, (int, float)) else None
    rec["seg_accounting"] = {
        "read_ms_in_dom": round(read_ms, 3), "attr_ms_in_dom": round(attr_ms, 3),
        "storage_ms_in_dom": round(storage_ms, 3), "accounted_ms": round(accounted, 3),
        "unaccounted_ms": round(max(0.0, ddom_f - accounted), 3) if ddom_f else None,
        "unaccounted_pct": round(100.0 * max(0.0, ddom_f - accounted) / ddom_f, 1) if ddom_f else None,
    }

    # ---- canvas / domops / attr_all by name (window-filtered by R155F_READ)
    def by_name(rows):
        agg = {}
        for e in rows:
            nm = e.get("name") or "?"
            d = 0.0
            if isinstance(e.get("t0"), (int, float)) and isinstance(e.get("t1"), (int, float)):
                d = max(0.0, float(e["t1"]) - float(e["t0"]))
            a = agg.setdefault(nm, {"n": 0, "ms": 0.0})
            a["n"] += 1
            a["ms"] += d
        for k in agg:
            agg[k]["ms"] = round(agg[k]["ms"], 3)
        return dict(sorted(agg.items(), key=lambda kv: -kv[1]["ms"]))

    attr_all = seg.get("attr_all") or {}
    attr_all_sorted = dict(sorted(((k, {"n": v.get("n"), "ms": round(float(v.get("ms") or 0), 3)})
                                   for k, v in attr_all.items()), key=lambda kv: -(kv[1]["ms"] or 0)))
    rec["canvas_domops_attr"] = {
        "canvas": by_name(seg.get("canvas") or []),
        "domops": by_name(seg.get("domops") or []),
        "attr_all": dict(list(attr_all_sorted.items())[:30]),
        "attr_all_names": len(attr_all),
    }

    rec["verdict"] = ("DATA_ONLY(usable_for_attribution)" if sample_usable
                      else "DATA_ONLY(sample_not_usable:%s)" % (sample_reason or sample_status))
    return rec, seg, prof


def main():
    ANALYSIS.mkdir(parents=True, exist_ok=True)
    results = []
    profiled, segonly, invalid = [], [], []
    agg = {}          # key -> {fn,url,line,url_class,self_ms,per_sample:{}}
    commit_like_per = {}
    commit_like_total = {}
    canvas_rows = {}
    case_ids = sorted(p.name for p in OUT.glob("c*") if p.is_dir()
                      and (p / "timeline.json").is_file())

    for cid in case_ids:
        rec, seg, prof = analyse_case(cid)
        results.append(rec)
        # per-sample raw-ish json
        if seg is not None:
            dump(CASES / cid / "r155f_seg.json",
                 {"case": cid, "seg_flag": rec.get("seg_flag"), "t_commit": rec.get("t_commit"),
                  "t_ui": rec.get("t_ui"), "seg_health": rec.get("seg_health"), "seg": seg})
        if rec.get("prof_flag") == "on" and isinstance(prof, dict):
            dump(CASES / cid / "r155f_prof.json",
                 {"case": cid, "prof_flag": "on", "t_commit": rec.get("t_commit"),
                  "t_ui": rec.get("t_ui"), "prof_health": rec.get("prof_health"),
                  "prof": prof})
        if rec.get("sample_usable_for_attribution"):
            if rec.get("prof_flag") == "on":
                profiled.append(cid)
                pf = prof
                cl = pf.get("commit_like") or {}
                commit_like_per[cid] = {fn: cl.get(fn, 0) for fn in COMMIT_LIKE_FNS}
                for fn, cnt in cl.items():
                    commit_like_total[fn] = commit_like_total.get(fn, 0) + int(cnt or 0)
                for row in (pf.get("top") or [])[:TOP_N]:
                    fn = row.get("fn") or "(anonymous)"
                    url = row.get("url") or ""
                    line = row.get("line")
                    key = "%s|%s|%s" % (fn, url, line)
                    a = agg.setdefault(key, {"fn": fn, "url": url, "line": line,
                                             "url_class": classify_url(url),
                                             "self_ms": 0.0, "samples": []})
                    a["self_ms"] += float(row.get("self_ms") or 0.0)
                    a["samples"].append(cid)
            else:
                segonly.append(cid)
        else:
            invalid.append({"case": cid, "valid": rec.get("runner_valid"),
                            "sample_status": rec.get("sample_status"),
                            "sample_reason": rec.get("sample_reason"),
                            "verdict": rec.get("verdict")})
        if rec.get("canvas_domops_attr"):
            canvas_rows[cid] = rec["canvas_domops_attr"]

    by_case = {r["case"]: r for r in results}
    total_accounted = sum(float(((by_case[c].get("prof") or {}).get("accounted_ms") or 0))
                          for c in profiled)
    top = []
    top25_sum = sum(a["self_ms"] for a in agg.values())
    for a in agg.values():
        row = {"fn": a["fn"], "url": a["url"], "line": a["line"], "url_class": a["url_class"],
               "self_ms": round(a["self_ms"], 3),
               "sample_n": len(set(a["samples"])), "samples": sorted(set(a["samples"])),
               "pct_of_accounted": round(100.0 * a["self_ms"] / total_accounted, 3) if total_accounted else None,
               "pct_of_top25_sum": round(100.0 * a["self_ms"] / top25_sum, 3) if top25_sum else None}
        top.append(row)
    top.sort(key=lambda r: -r["self_ms"])
    top = top[:30]

    by_class = {}
    for a in agg.values():
        by_class[a["url_class"]] = round(by_class.get(a["url_class"], 0.0) + a["self_ms"], 3)

    def vals(key, cids):
        out = []
        for c in cids:
            v = (next(r for r in results if r["case"] == c).get("metrics") or {}).get(key)
            if isinstance(v, (int, float)):
                out.append(float(v))
        return out

    def stat(v):
        if not v:
            return {"n": 0, "mean": None, "p50": None}
        return {"n": len(v), "mean": round(statistics.mean(v), 2),
                "p50": round(statistics.median(v), 2)}

    batchA_DDOM = vals("D_DOM", profiled)
    batchB_DDOM = vals("D_DOM", segonly)

    summary = {
        "run": "RUN2",
        "arm": "clean",
        "offset": 66,
        "batch_A": {"flag": "--r155f-seg=on --r155f-prof=on", "profiled_valid": profiled},
        "batch_B": {"flag": "--r155f-seg=on (seg-only control)", "segonly_valid": segonly},
        "attempted": len(results),
        "valid_profiled": len(profiled),
        "valid_segonly": len(segonly),
        "invalid": invalid,
        "samples": results,
        "aggregate": {
            "profiled_n": len(profiled),
            "source": "per-sample prof_summary_of .top (top-25 rows; raw profile not persisted)",
            "total_accounted_ms": round(total_accounted, 3),
            "top25_self_ms_sum": round(top25_sum, 3),
            "top30": top,
            "by_url_class_self_ms": dict(sorted(by_class.items(), key=lambda kv: -kv[1])),
            "commit_like_per_sample": commit_like_per,
            "commit_like_total": commit_like_total,
            "commit_like_available": bool(commit_like_total),
        },
        "canvas_domops_attr_by_case": canvas_rows,
        "batchA_vs_B_D_DOM": {
            "batch_A_profiled": {**stat(batchA_DDOM), "values": batchA_DDOM},
            "batch_B_segonly": {**stat(batchB_DDOM), "values": batchB_DDOM},
            "note": "observer-effect comparison; small n, numbers only, no conclusion",
        },
        "undecidable": [],
        "note": ("DATA + candidate labels only; no product red/green. Profiler self-time is "
                 "statistical sampling (CDP), aggregated over top-25 rows/sample; commit_like "
                 "counts are sample-strength proxies, not call counts."),
    }

    # undecidable list (honest)
    und = []
    for r in results:
        ph = r.get("prof_health")
        if r.get("prof_flag") == "on" and isinstance(ph, dict):
            if not ph.get("commit_like_available"):
                und.append({"case": r["case"], "item": "commit_like_unavailable",
                            "detail": "no sampled React commit-phase frames in [t_commit,t_ui]",
                            "impact": "commit_like counts unusable; self-time top still available"})
            acc = ph.get("accounted_ms")
            win = ph.get("window_ms")
            if isinstance(acc, (int, float)) and isinstance(win, (int, float)) and win > 100 and acc < 5:
                und.append({"case": r["case"], "item": "prof_mapping_or_sampling",
                            "detail": "accounted_ms~0 with window>100"})
            if isinstance(acc, (int, float)) and isinstance(win, (int, float)) and win > 0 and acc > win:
                und.append({"case": r["case"], "item": "accounted_gt_window",
                            "detail": "accounted_ms %.1f > window_ms %.1f (sampler delta spanning boundary; sum can exceed window)" % (acc, win),
                            "impact": "pct_of_window >100%; do not read as physical occupancy"})
    summary["undecidable"] = und

    dump(ANALYSIS / "seg_run2.json", summary)
    write_md(summary)
    print(json.dumps({"attempted": summary["attempted"],
                      "valid_profiled": summary["valid_profiled"],
                      "valid_segonly": summary["valid_segonly"],
                      "invalid": invalid,
                      "top5": [{k: r[k] for k in ("fn", "url", "line", "self_ms", "pct_of_accounted", "sample_n")} for r in top[:5]],
                      "commit_like_total": commit_like_total,
                      "undecidable_n": len(und)}, ensure_ascii=False, indent=1))


def write_md(summary):
    L = []
    L.append("# R15.5f · RUN2 CPU profiler 归因数据（A_clean，批次 A seg+prof / 批次 B seg-only）\n")
    L.append("> 角色：RUN2 叶。**只交数据与候选，不下产品结论**。归因与修复归本中层 + FIX 叶。")
    L.append("> 源：`analysis/seg_run2.json`（脚本 `analysis/seg_run2.py`，可复算）；逐样本原样 "
             "`arms/clean/cases/cNN/r155f_prof.json` + `r155f_seg.json`。\n")
    L.append("## 1. 计数\n")
    L.append("| 项 | 值 |\n|---|---|")
    L.append("| attempted | %d |" % summary["attempted"])
    L.append("| valid profiled (批次 A) | %d |" % summary["valid_profiled"])
    L.append("| valid seg-only (批次 B) | %d |" % summary["valid_segonly"])
    inv = summary["invalid"]
    L.append("| invalid | %s |" % ("<br>".join("%s: %s / %s" % (i["case"], i["sample_status"], i["sample_reason"]) for i in inv) or "—"))
    L.append("")
    L.append("批次 A profiled = `%s` ｜ 批次 B seg-only = `%s`\n" % (summary["batch_A"]["profiled_valid"], summary["batch_B"]["segonly_valid"]))

    L.append("## 2. 逐样本主表\n")
    L.append("| case | batch | D_DOM | D_commit | A_main | B_render | D_total | window_ms | accounted_ms | prof_pct | usable |")
    L.append("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|")
    for r in summary["samples"]:
        m = r.get("metrics") or {}
        pf = r.get("prof") or {}
        batch = "A(prof+seg)" if r.get("prof_flag") == "on" else "B(seg)"
        def f(x):
            return "" if x is None else (round(float(x), 1) if isinstance(x, (int, float)) else x)
        L.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            r["case"], batch, f(m.get("D_DOM")), f(m.get("D_commit")), f(m.get("A_main")),
            f(m.get("B_render")), f(m.get("D_total")), f(pf.get("window_ms")),
            f(pf.get("accounted_ms")), f(pf.get("pct")),
            "yes" if r.get("sample_usable_for_attribution") else "no"))
    L.append("")

    L.append("## 3. 跨样本聚合 top 30（profiled 样本，self_ms 求和；按 function+url:line）\n")
    L.append("> 注意：聚合来源 = 每样本 `top`（top-25），原始 CDP profile 未持久化 ⇒ top-25 之外的尾部不在求和内。"
             "`pct_of_accounted` 分母 = 各 profiled 样本 accounted_ms 之和；`pct_of_top25_sum` 分母 = 聚合 top-25 自身和。\n")
    L.append("| # | fn | url:line | class | self_ms | pct_of_accounted | pct_of_top25_sum | samples |")
    L.append("|---:|---|---|---|---:|---:|---:|---:|")
    for i, r in enumerate(summary["aggregate"]["top30"], 1):
        url = r.get("url") or "(native)"
        if len(url) > 70:
            url = "…" + url[-68:]
        L.append("| %d | `%s` | `%s:%s` | %s | %.3f | %s | %s | %d |" % (
            i, r["fn"], url, r.get("line"), r["url_class"], r["self_ms"],
            r.get("pct_of_accounted"), r.get("pct_of_top25_sum"), r["sample_n"]))
    L.append("")

    L.append("### 3.1 按 url 类别汇总 self_ms\n")
    L.append("| class | self_ms_sum |\n|---|---:|")
    for k, v in summary["aggregate"]["by_url_class_self_ms"].items():
        L.append("| %s | %.3f |" % (k, v))
    L.append("")
    L.append("**产品代码判定**：`product_cherry_src` = `cherry-studio-v1.9/src/**`；"
             "`product_module12_src` = `modules/模块12_集群树可视化/src/**`（含 `ClusterTreeCanvas.tsx`）；"
             "`node_modules_react` = React/ReactDOM/scheduler bundle；`node_modules_other` = 其他三方；"
             "`native_or_anonymous` = 无 url 的浏览器原生/匿名帧（getBoundingClientRect / insertBefore / (program) / (idle) 等）。\n")

    L.append("## 4. commit_like 逐样本计数（采样代理，非调用计数）\n")
    clt = summary["aggregate"]["commit_like_total"]
    L.append("| case | " + " | ".join(COMMIT_LIKE_FNS) + " |")
    L.append("|---|" + "---:|" * len(COMMIT_LIKE_FNS))
    for cid, row in summary["aggregate"]["commit_like_per_sample"].items():
        L.append("| %s | %s |" % (cid, " | ".join(str(row.get(fn, 0)) for fn in COMMIT_LIKE_FNS)))
    L.append("")
    L.append("**合计** = `%s`（全部为 0 ⇒ commit_like 不可用，见 §7 不可判定清单）。\n" % json.dumps(clt, ensure_ascii=False))

    L.append("## 5. canvas / domops / attr_all 窗口内计数与累计耗时（按 name）\n")
    for cid, blk in summary["canvas_domops_attr_by_case"].items():
        L.append("### %s\n" % cid)
        L.append("**canvas**（n / ms）：`%s`\n" % json.dumps(blk.get("canvas") or {}, ensure_ascii=False))
        L.append("**domops**（n / ms）：`%s`\n" % json.dumps(dict(list((blk.get("domops") or {}).items())[:12]), ensure_ascii=False))
        L.append("**attr_all top12**（n / ms）：`%s`（共 %s 个 name）\n" % (
            json.dumps(dict(list((blk.get("attr_all") or {}).items())[:12]), ensure_ascii=False),
            blk.get("attr_all_names")))
    L.append("")

    L.append("## 6. 批次 A(prof+seg) vs 批次 B(seg-only) D_DOM 对照（观察者效应；样本少，只报数）\n")
    cmp = summary["batchA_vs_B_D_DOM"]
    L.append("| batch | n | mean | p50 | values |")
    L.append("|---|---:|---:|---:|---|")
    A = cmp["batch_A_profiled"]; B = cmp["batch_B_segonly"]
    L.append("| A prof+seg | %d | %s | %s | %s |" % (A["n"], A["mean"], A["p50"], A["values"]))
    L.append("| B seg-only | %d | %s | %s | %s |" % (B["n"], B["mean"], B["p50"], B["values"]))
    L.append("")
    L.append("> 观察者效应比较：仅报数，不下结论。\n")

    L.append("## 7. 当前不可判定清单（原文）\n")
    if summary["undecidable"]:
        L.append("| case | item | detail | impact |\n|---|---|---|---|")
        for u in summary["undecidable"]:
            L.append("| %s | %s | %s | %s |" % (u.get("case"), u.get("item"), u.get("detail"), u.get("impact", "")))
    else:
        L.append("—")
    L.append("")
    L.append("## 8. 器械自检摘要\n")
    L.append("| case | prof_core_ok | commit_like_avail | accounted_ms | window_ms | profiler_span_ms | window/span |")
    L.append("|---|---|---|---:|---:|---:|---:|")
    for r in summary["samples"]:
        ph = r.get("prof_health")
        if r.get("prof_flag") != "on" or not isinstance(ph, dict):
            continue
        L.append("| %s | %s | %s | %s | %s | %s | %s |" % (
            r["case"], ph.get("core_ok"), ph.get("commit_like_available"),
            ph.get("accounted_ms"), ph.get("window_ms"), ph.get("profiler_span_ms"),
            ph.get("window_over_profiler_span")))
    L.append("")
    L.append("> `mapped_window_ms − (js1−js0)` 检查为代码恒等（probe 定义二者相等）⇒ oracle 恒真（D-T1），不具区分力；"
             "另列 `profiler_span_ms` 作真实跨度参照。\n")
    with open(ANALYSIS / "seg_run2.md", "w", encoding="utf-8") as fh:
        fh.write("\n".join(L))


if __name__ == "__main__":
    main()
