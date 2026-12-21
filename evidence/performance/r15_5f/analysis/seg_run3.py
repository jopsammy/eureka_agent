"""R15.5f RUN3 extraction + self-check (A_clean; end-anchor mapping, NEW profile).

Reads only:  r15_5f/arms/clean/out/cNN/timeline.json
             r15_5f/arms/clean/out/cNN/r155f_prof_raw.json   (raw Profiler.stop, NEW)
             r15_5f/arms/clean/cases/cNN/case.json          (runner validity)
Writes:      r15_5f/analysis/seg_run3.json
             r15_5f/analysis/seg_run3.md
             r15_5f/arms/clean/cases/cNN/r155f_prof.json      (summary)
             r15_5f/arms/clean/cases/cNN/r155f_prof_raw.json  (raw, copied verbatim)
             r15_5f/arms/clean/cases/cNN/r155f_seg.json

Rule: DATA + candidate labels only. Never decides product red/green. The profiler is a
statistical self-time sample, not a call graph. `selected_prof_ms` is recomputed from the
raw profile independently of the probe summary (end-anchor: page_ms = js1 + (ts - endTime)/1000)
and compared to `window_ms` with the RUN3 hard self-check |selected_prof_ms - window_ms| <= 2ms.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

ROOT = Path(r"D:\eureka_agent")
BASE = ROOT / "test_reports" / "r15_5f"
ARM = BASE / "arms" / "clean"
OUT = ARM / "out"
CASES = ARM / "cases"
ANALYSIS = BASE / "analysis"

COMMIT_LIKE_FNS = (
    "commitRoot", "commitRootImpl", "commitMutationEffects", "commitLayoutEffects",
    "flushPassiveEffects", "flushSyncWork", "performWorkOnRoot", "renderRootSync",
    "reconcileChildren",
)
# candidate "second render/commit form" tokens (raw names are reported, never rewritten)
SECOND_RT_HINTS = (
    "beginWork", "renderWithHooks", "commitRoot", "commitRootImpl", "performWorkOnRoot",
    "scheduleUpdateOnFiber", "dispatchSetState", "flushSync", "commitMutationEffects",
    "commitLayoutEffects", "flushPassiveEffects", "reconcileChildren", "renderRootSync",
    "renderWithHooksAgain", "updateFunctionComponent", "bailoutOnAlreadyFinishedWork",
)
MAPPING_TOL_MS = 2.0
BUCKETS = (("0-10ms", 0.0, 10.0), ("10-100ms", 10.0, 100.0), ("100ms+", 100.0, 1e9))


def load(p: Path):
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)


def dump(p: Path, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=1)


def _num(v):
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def overlap_ms(t0, t1, lo, hi):
    a = max(float(t0), float(lo))
    b = min(float(t1), float(hi))
    return max(0.0, b - a)


def recompute_from_raw(profile, js1, t_commit, t_ui):
    """Independent end-anchor recompute from the RAW profile (no probe summary used)."""
    out = {"ok": False, "reason": None, "n_selected": 0, "selected_sum_deltas_ms": None,
           "selected_span_ms": None, "fn_totals": {}, "window_seq": [], "top": []}
    if not isinstance(profile, dict):
        out["reason"] = "raw_not_dict"
        return out
    samples = profile.get("samples")
    deltas = profile.get("timeDeltas")
    nodes = profile.get("nodes")
    pstart, pend = _num(profile.get("startTime")), _num(profile.get("endTime"))
    if not isinstance(samples, list) or not isinstance(deltas, list):
        out["reason"] = "raw_samples_or_deltas_missing"
        return out
    if pstart is None or pend is None or js1 is None or t_commit is None or t_ui is None:
        out["reason"] = "raw_anchor_missing"
        return out
    id2cf = {n.get("id"): (n.get("callFrame") or {}) for n in (nodes or []) if isinstance(n, dict)}
    cum = float(pstart)
    sum_d = 0.0
    first_start = None
    last_end = None
    self_ms, fn_totals, window_seq = {}, {}, []
    prev = None
    for i, nid in enumerate(samples):
        d = _num(deltas[i]) if i < len(deltas) else None
        d = d if d is not None else 0.0
        page_start = float(js1) + (cum - float(pend)) / 1000.0
        page_end = page_start + d / 1000.0
        if float(t_commit) <= page_start <= float(t_ui):
            sum_d += d / 1000.0
            if first_start is None:
                first_start = page_start
            last_end = page_end
            cf = id2cf.get(nid) or {}
            fn = cf.get("functionName") or "(anonymous)"
            self_ms[fn] = self_ms.get(fn, 0.0) + d / 1000.0
            ft = fn_totals.setdefault(fn, {"n_samples": 0, "self_ms": 0.0})
            ft["n_samples"] += 1
            ft["self_ms"] = round(ft["self_ms"] + d / 1000.0, 3)
            if window_seq and prev == nid:
                window_seq[-1]["dur_ms"] = round(window_seq[-1]["dur_ms"] + d / 1000.0, 3)
            elif len(window_seq) < 60:
                window_seq.append({"fn": fn, "url": cf.get("url") or "",
                                   "line": cf.get("lineNumber"),
                                   "t_rel_ms": round(page_start - float(t_commit), 3),
                                   "dur_ms": round(d / 1000.0, 3)})
            prev = nid
        else:
            prev = None
        cum += d
    cf_by_fn = {}
    for cf in id2cf.values():
        cf_by_fn.setdefault(cf.get("functionName") or "(anonymous)", cf)
    rows = []
    for fn, ms in self_ms.items():
        cf = cf_by_fn.get(fn) or {}
        rows.append({"fn": fn, "url": cf.get("url") or "", "line": cf.get("lineNumber"),
                     "self_ms": round(ms, 3)})
    rows.sort(key=lambda r: -r["self_ms"])
    out["ok"] = True
    out["n_selected"] = sum(v["n_samples"] for v in fn_totals.values()) if fn_totals else 0
    out["selected_sum_deltas_ms"] = round(sum_d, 3)
    out["selected_span_ms"] = (round(last_end - first_start, 3)
                               if first_start is not None and last_end is not None else None)
    out["fn_totals"] = fn_totals
    out["window_seq"] = window_seq
    out["top"] = rows[:200]
    return out


def analyse_case(cid: str):
    tl_path = OUT / cid / "timeline.json"
    cj_path = CASES / cid / "case.json"
    raw_path = OUT / cid / "r155f_prof_raw.json"
    rec = {"case": cid, "timeline": str(tl_path), "raw": str(raw_path)}
    if not tl_path.is_file():
        rec["verdict"] = "MISSING_TIMELINE"
        return rec
    tl = load(tl_path)
    s = (tl.get("samples") or [{}])[0]
    cj = load(cj_path) if cj_path.is_file() else {}
    seg = s.get("r155f_seg") or {}
    prof = s.get("r155f_prof") or {}
    install = tl.get("r155f_seg_install") or {}
    seg_flag = tl.get("r155f_seg_flag")
    prof_flag = tl.get("r155f_prof_flag")
    rm = s.get("r13_metrics") or {}
    inputs = rm.get("inputs") or {}
    metrics = {k: ((v or {}).get("value") if isinstance(v, dict) else v)
               for k, v in (rm.get("metrics") or {}).items()}
    t_commit = _num(inputs.get("t_commit"))
    t_ui = _num(inputs.get("t_ui"))
    if t_commit is None:
        t_commit = _num((s.get("marks") or {}).get("commit", {}).get(s.get("child_cherry")))
    if t_ui is None:
        t_ui = _num(s.get("t_ui"))
    five = {k: _num(metrics.get(k)) for k in
            ("D_total", "A_main", "B_render", "D_commit", "D_DOM")}
    d_dom = five["D_DOM"]

    # ---- seg instrumentation self-check (task list)
    wraps = install.get("wraps") or []
    errors = install.get("errors") or []
    counts = seg.get("counts") or {}
    seg_checks = {
        "seg_present": seg.get("present") is True,
        "install_ok": install.get("ok") is True,
        "wraps_setAttribute": "Element.setAttribute" in wraps,
        "wraps_removeAttribute": "Element.removeAttribute" in wraps,
        "errors_no_MutationObserver": not any("MutationObserver" in str(e) for e in errors),
        "counts_attrs_gt0": isinstance(counts.get("attrs"), int) and counts.get("attrs", 0) > 0,
    }
    seg_fail = [k for k, v in seg_checks.items() if not v]
    rec["seg_health"] = {"ok": not seg_fail, "checks": seg_checks, "failures": seg_fail,
                         "wraps_n": len(wraps), "errors": errors[:10]}

    # ---- profiler self-check (task list)
    prof_checks = {}
    selected_prof_ms = None
    mapping_ok = None
    recompute = None
    if prof_flag == "on":
        span = prof.get("span_check") or {}
        prof_checks = {
            "prof_present": prof.get("present") is True,
            "delta1_ms_gt0": _num(span.get("delta1_ms")) is not None and _num(span.get("delta1_ms")) > 0,
            "accounted_ms_gt0": _num(prof.get("accounted_ms")) is not None and _num(prof.get("accounted_ms")) > 0,
            "accounted_gt_window_false": prof.get("accounted_gt_window") is False,
            "fn_totals_nonempty": bool(prof.get("fn_totals")),
            "window_seq_nonempty": bool(prof.get("window_seq")),
            "span_check": span,
            "accounted_ms": prof.get("accounted_ms"),
            "pct": prof.get("pct"),
            "window_ms": prof.get("window_ms"),
            "commit_like": prof.get("commit_like") or {},
            "null_reason": prof.get("null_reason"),
        }
        # ---- independent recompute from RAW + NEW hard check
        if raw_path.is_file():
            raw_doc = load(raw_path)
            raw_prof = (raw_doc.get("s00") if isinstance(raw_doc, dict) else None)
            recompute = recompute_from_raw(raw_prof, _num(prof.get("js1")), t_commit, t_ui)
            selected_prof_ms = recompute.get("selected_sum_deltas_ms")
            win = _num(prof.get("window_ms"))
            if _num(selected_prof_ms) is not None and win is not None:
                mapping_ok = abs(float(selected_prof_ms) - win) <= MAPPING_TOL_MS
                rec["mapping_dev_ms"] = round(float(selected_prof_ms) - win, 3)
        prof_checks["selected_prof_ms"] = selected_prof_ms
        prof_checks["selected_span_ms"] = (recompute or {}).get("selected_span_ms")
        prof_checks["mapping_dev_within_2ms"] = mapping_ok
        prof_checks["recompute_n_selected"] = (recompute or {}).get("n_selected")
        prof_checks["recompute_ok"] = (recompute or {}).get("ok")
        prof_core = all(v for k, v in prof_checks.items()
                        if k in ("prof_present", "delta1_ms_gt0", "accounted_ms_gt0",
                                 "accounted_gt_window_false", "fn_totals_nonempty",
                                 "window_seq_nonempty"))
        prof_checks["core_ok"] = bool(prof_core)
    rec["prof_health"] = prof_checks or None

    runner_valid = bool(cj.get("valid"))
    f40 = cj.get("f40") or {}
    rec.update({
        "seg_flag": seg_flag, "prof_flag": prof_flag, "runner_valid": runner_valid,
        "sample_status": cj.get("sample_status", s.get("status")),
        "sample_reason": cj.get("sample_reason", s.get("reason")),
        "f40_status": f40.get("f40_status"), "f40_reason": f40.get("f40_reason"),
        "five": five, "t_commit": t_commit, "t_ui": t_ui,
        "window_ms": (round(t_ui - t_commit, 3) if t_commit is not None and t_ui is not None else None),
    })

    prof_ok = (prof_flag == "on" and (prof_checks or {}).get("core_ok") and mapping_ok is True)
    valid_for_run3 = bool(runner_valid and not seg_fail and prof_ok)
    rec["valid_for_run3"] = valid_for_run3
    if not runner_valid:
        rec["verdict"] = "INVALID(runner:%s:%s)" % (rec["sample_status"], rec["sample_reason"])
    elif seg_fail:
        rec["verdict"] = "UNDECIDABLE(seg_instrumentation_%s)" % ",".join(seg_fail)
    elif prof_flag != "on":
        rec["verdict"] = "SEG_ONLY(no_prof)"
    elif not (prof_checks or {}).get("core_ok"):
        rec["verdict"] = "UNDECIDABLE(prof_core:%s)" % (prof_checks or {}).get("null_reason")
    elif mapping_ok is not True:
        rec["verdict"] = "UNDECIDABLE(prof_mapping_dev:%.3fms)" % (rec.get("mapping_dev_ms") or 0.0)
    else:
        rec["verdict"] = "VALID_PROFILED"

    # ---- window_seq first 30 + second-render/commit candidate scan
    wseq = (prof.get("window_seq") or []) if prof_flag == "on" else []
    rec["window_seq_first30"] = [{"fn": x.get("fn"), "t_rel_ms": x.get("t_rel_ms"),
                                  "dur_ms": x.get("dur_ms")} for x in wseq[:30]]
    second = []
    for x in wseq:
        t = _num(x.get("t_rel_ms"))
        fn = x.get("fn") or ""
        if t is not None and t > 1.0 and any(h in fn for h in SECOND_RT_HINTS):
            second.append({"fn": fn, "url": x.get("url"), "line": x.get("line"),
                           "t_rel_ms": t, "dur_ms": x.get("dur_ms")})
    rec["second_render_commit_candidates"] = second
    rec["has_second_render_commit_form"] = bool(second)

    # ---- three buckets (segment-bearing sample proportion, pure data)
    bucket_seg = {b[0]: 0 for b in BUCKETS}
    bucket_sample = {b[0]: False for b in BUCKETS}
    for x in wseq:
        t = _num(x.get("t_rel_ms"))
        if t is None:
            continue
        for name, lo, hi in BUCKETS:
            inb = (t >= lo) and (t < hi if name != "100ms+" else True)
            if inb:
                bucket_seg[name] += 1
                bucket_sample[name] = True
    rec["commit_buckets"] = {
        "segments": bucket_seg,
        "samples_with_bucket": {k: int(v) for k, v in bucket_sample.items()},
    }

    # ---- seg window accounting (read/attr/storage overlap, same rule as RUN1)
    if t_commit is not None and t_ui is not None:
        attrs = [a for a in (seg.get("attrs") or []) if _num(a.get("t0")) is not None]
        reads = [r for r in (seg.get("reads") or []) if _num(r.get("t0")) is not None]
        storage = [x for x in (seg.get("storage") or []) if _num(x.get("t0")) is not None]
        read_ms = sum(overlap_ms(r["t0"], r["t1"], t_commit, t_ui) for r in reads if _num(r.get("t1")) is not None)
        attr_ms = sum(overlap_ms(a["t0"], a["t1"], t_commit, t_ui) for a in attrs if _num(a.get("t1")) is not None)
        storage_ms = sum(overlap_ms(x["t0"], x["t1"], t_commit, t_ui) for x in storage if _num(x.get("t1")) is not None)
        acc = read_ms + attr_ms + storage_ms
        rec["seg_accounting"] = {"read_ms": round(read_ms, 3), "attr_ms": round(attr_ms, 3),
                                 "storage_ms": round(storage_ms, 3), "accounted_ms": round(acc, 3),
                                 "unaccounted_ms": (round(max(0.0, d_dom - acc), 3) if d_dom else None),
                                 "unaccounted_pct": (round(100.0 * max(0.0, d_dom - acc) / d_dom, 2) if d_dom else None)}
        rec["canvas_domops_attr_window"] = {
            "counts": {k: counts.get(k) for k in ("canvas", "domops", "attrs", "reads", "storage", "events", "mut", "raf", "lt", "attr_names")},
            "canvas_ms": round(sum(max(0.0, float(e["t1"]) - float(e["t0"])) for e in (seg.get("canvas") or []) if _num(e.get("t0")) is not None and _num(e.get("t1")) is not None), 3),
            "domops_ms": round(sum(max(0.0, float(e["t1"]) - float(e["t0"])) for e in (seg.get("domops") or []) if _num(e.get("t0")) is not None and _num(e.get("t1")) is not None), 3),
            "attr_all_probe_cumulative_names": len(seg.get("attr_all") or {}),
        }
    return rec


def classify_url(url: str):
    u = url or ""
    if "cherry-studio-v1.9" in u and "/src/" in u:
        return "product_cherry_src"
    if u.startswith("http") and "/src/" in u and "/node_modules/" not in u and "/@fs/" not in u:
        return "product_cherry_src"
    if "node_modules" in u:
        if any(x in u for x in ("/deps/react", "/deps/client-", "scheduler", "react_jsx", "react-dom")):
            return "node_modules_react"
        return "node_modules_other"
    if not u or u in (":-1", ":0"):
        return "native_or_anonymous"
    return "other_url"


def main():
    ANALYSIS.mkdir(parents=True, exist_ok=True)
    case_ids = []
    for p in sorted(OUT.glob("c*")):
        tl_p = p / "timeline.json"
        if not (p.is_dir() and tl_p.is_file()):
            continue
        try:
            tlj = load(tl_p)
        except Exception:  # noqa: BLE001
            continue
        # RUN3 = profiled attempts only (excludes the RUN2 leftover seg-only c12)
        if tlj.get("r155f_prof_flag") == "on":
            case_ids.append(p.name)
    results, valid, invalid = [], [], []
    agg = {}
    total_accounted = 0.0
    bucket_frac = {b[0]: 0 for b in BUCKETS}

    for cid in case_ids:
        rec = analyse_case(cid)
        results.append(rec)
        # per-sample verbatim files
        tl = load(OUT / cid / "timeline.json") if (OUT / cid / "timeline.json").is_file() else {}
        s = (tl.get("samples") or [{}])[0]
        if s.get("r155f_seg"):
            dump(CASES / cid / "r155f_seg.json",
                 {"case": cid, "seg_health": rec.get("seg_health"),
                  "t_commit": rec.get("t_commit"), "t_ui": rec.get("t_ui"),
                  "seg": s.get("r155f_seg")})
        if rec.get("prof_flag") == "on" and s.get("r155f_prof"):
            dump(CASES / cid / "r155f_prof.json",
                 {"case": cid, "prof_health": rec.get("prof_health"),
                  "t_commit": rec.get("t_commit"), "t_ui": rec.get("t_ui"),
                  "prof": s.get("r155f_prof")})
            raw_src = OUT / cid / "r155f_prof_raw.json"
            if raw_src.is_file():
                (CASES / cid).mkdir(parents=True, exist_ok=True)
                shutil.copyfile(raw_src, CASES / cid / "r155f_prof_raw.json")
        if rec.get("valid_for_run3"):
            valid.append(cid)
            acc = (s.get("r155f_prof") or {}).get("accounted_ms")
            if _num(acc):
                total_accounted += float(acc)
            for name, _lo, _hi in BUCKETS:
                if rec["commit_buckets"]["samples_with_bucket"].get(name):
                    bucket_frac[name] += 1
            # aggregate fn_totals by fn|url|line
            id2cf = {}
            raw_src = OUT / cid / "r155f_prof_raw.json"
            if raw_src.is_file():
                raw_prof = (load(raw_src) or {}).get("s00") or {}
                id2cf = {n.get("id"): (n.get("callFrame") or {}) for n in (raw_prof.get("nodes") or []) if isinstance(n, dict)}
            ft = (s.get("r155f_prof") or {}).get("fn_totals") or {}
            # url/line lookup by fn from top rows
            by_fn = {}
            for row in ((s.get("r155f_prof") or {}).get("top") or []):
                by_fn.setdefault(row.get("fn"), (row.get("url") or "", row.get("line")))
            for fn, v in ft.items():
                url, line = by_fn.get(fn, ("", None))
                key = "%s|%s|%s" % (fn, url, line)
                a = agg.setdefault(key, {"fn": fn, "url": url, "line": line,
                                         "self_ms": 0.0, "samples": set(), "url_class": classify_url(url)})
                a["self_ms"] += float(v.get("self_ms") or 0.0)
                a["samples"].add(cid)
        else:
            invalid.append({"case": cid, "verdict": rec.get("verdict"),
                            "sample_status": rec.get("sample_status"),
                            "sample_reason": rec.get("sample_reason"),
                            "f40_status": rec.get("f40_status"),
                            "f40_reason": rec.get("f40_reason")})

    rows = []
    for key, a in agg.items():
        rows.append({"fn": a["fn"], "url": a["url"], "line": a["line"],
                     "self_ms": round(a["self_ms"], 3),
                     "pct_of_valid_accounted": (round(100.0 * a["self_ms"] / total_accounted, 3)
                                                if total_accounted else None),
                     "samples": len(a["samples"]),
                     "sample_ids": sorted(a["samples"]),
                     "url_class": a["url_class"]})
    rows.sort(key=lambda r: -r["self_ms"])

    n_valid = len(valid)
    out = {
        "run": "RUN3", "mapping": "end-anchor + slope 1 (js1)/(endTime), no stretch",
        "attempted": len(results), "valid_profiled": n_valid,
        "valid_ids": valid, "invalid": invalid,
        "total_valid_accounted_ms": round(total_accounted, 3),
        "commit_bucket_sample_fraction": {k: (round(v / n_valid, 4) if n_valid else None)
                                          for k, v in bucket_frac.items()},
        "samples": results,
        "fn_aggregate": rows,
        "fn_aggregate_top15": rows[:15],
        "caveats": [
            "Profiler self-time is a statistical sample (V8 pseudo-frames (program)/(idle)/(garbage collector) included).",
            "attr_all is per-sample cumulative since RESET (NOT window-filtered); window attr counts come from seg.attrs.",
            "selected_prof_ms = sum of RAW timeDeltas of samples mapped into [t_commit,t_ui] under end-anchor; independent of probe summary.",
            "DATA + candidate labels only; no product red/green.",
        ],
    }
    dump(ANALYSIS / "seg_run3.json", out)
    write_md(out)
    print(json.dumps({"attempted": out["attempted"], "valid_profiled": n_valid,
                      "valid_ids": valid, "invalid": invalid}, ensure_ascii=False, indent=1))


def write_md(out):
    L = []
    L.append("# R15.5f · RUN3（A_clean, offset 66）— 末端锚定 profiler 归因（数据 + 候选，非结论）\n")
    L.append("> mapping = **end-anchor + slope 1**：`page_ms = js1 + (ts_us - endTime)/1000`（不拉伸）。")
    L.append("> 硬自检：`|selected_prof_ms − window_ms| ≤ 2ms`（selected 由 RAW timeDeltas 独立复算）。")
    L.append("> 只交数据与候选；不产产品红/绿。\n")
    L.append("## 0. 汇总\n")
    L.append("| attempted | valid profiled | valid ids |")
    L.append("|---:|---:|---|")
    L.append("| %d | %d | %s |\n" % (out["attempted"], out["valid_profiled"], ", ".join(out["valid_ids"]) if out["valid_ids"] else "—"))
    L.append("invalid / 不可判定：\n")
    L.append("| case | verdict | status | reason | f40 |")
    L.append("|---|---|---|---|---|")
    for iv in out["invalid"]:
        L.append("| %s | %s | %s | %s | %s |" % (
            iv.get("case"), iv.get("verdict"), iv.get("sample_status"), iv.get("sample_reason"),
            ("%s:%s" % (iv.get("f40_status"), iv.get("f40_reason"))) if iv.get("f40_reason") else (iv.get("f40_status") or "—")))
    L.append("\n## 1. 逐样本主表（五分量 + accounted/pct + span + commit_like + mapping）\n")
    L.append("> 仅列 **valid profiled**（5）；invalid 见 §0。注：c04 为 F40 STALL，`out/c04/timeline.json` 仍是 RUN2 旧件（未覆盖），故不作为 RUN3 prof 数据。\n")
    L.append("| case | valid | D_total | A_main | B_render | D_commit | D_DOM | window_ms | accounted_ms | pct | delta1_ms | acc_gt_win(false=ok) | selected_prof_ms | map_dev | commit_like |")
    L.append("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---|")
    for s in out["samples"]:
        if not s.get("valid_for_run3"):
            continue
        f = s.get("five") or {}
        ph = s.get("prof_health") or {}
        sp = ph.get("span_check") or {}
        cl = ph.get("commit_like") or {}
        cl_txt = ",".join("%s:%s" % (k, v) for k, v in cl.items()) if cl else "∅"
        L.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            s["case"], s.get("valid_for_run3"),
            _fmt(f.get("D_total")), _fmt(f.get("A_main")), _fmt(f.get("B_render")),
            _fmt(f.get("D_commit")), _fmt(f.get("D_DOM")),
            _fmt(ph.get("window_ms")), _fmt(ph.get("accounted_ms")), _fmt(ph.get("pct")),
            _fmt(sp.get("delta1_ms")), ("F" if ph.get("accounted_gt_window_false") else "T"),
            _fmt(ph.get("selected_prof_ms")), _fmt(s.get("mapping_dev_ms")), cl_txt))
    L.append("\n## 2. 器械自检逐样本\n")
    L.append("| case | seg_ok | prof_core_ok | map_ok(≤2ms) | selected−window | verdict |")
    L.append("|---|---|---|---|---:|---|")
    for s in out["samples"]:
        if s.get("prof_flag") != "on":
            continue
        ph = s.get("prof_health") or {}
        L.append("| %s | %s | %s | %s | %s | %s |" % (
            s["case"], (s.get("seg_health") or {}).get("ok"), ph.get("core_ok"),
            ph.get("mapping_dev_within_2ms"), _fmt(s.get("mapping_dev_ms")), s.get("verdict")))
    L.append("\n## 3. 跨样本 fn 聚合 top 15（按 fn|url|line; self_ms 和 / 样本数 / 占 valid accounted）\n")
    L.append("| # | fn | url:line | url_class | self_ms | pct(%) | samples |")
    L.append("|---:|---|---|---|---:|---:|---:|")
    for i, r in enumerate(out["fn_aggregate_top15"], 1):
        L.append("| %d | `%s` | %s:%s | %s | %s | %s | %d |" % (
            i, r["fn"], _short(r["url"]), r["line"], r["url_class"], _fmt(r["self_ms"]),
            _fmt(r["pct_of_valid_accounted"]), r["samples"]))
    L.append("\n## 4. window_seq 前 30 段 + commit 后第二段 render/commit 候选（原文，不改写）\n")
    for s in out["samples"]:
        if not s.get("valid_for_run3"):
            continue
        L.append("### %s (window=%.1fms, D_DOM=%s)\n" % (s["case"], s.get("window_ms") or 0.0, _fmt((s.get("five") or {}).get("D_DOM"))))
        L.append("| # | fn | t_rel_ms | dur_ms |")
        L.append("|---:|---|---:|---:|")
        for i, x in enumerate(s.get("window_seq_first30") or [], 1):
            L.append("| %d | `%s` | %s | %s |" % (i, x.get("fn"), _fmt(x.get("t_rel_ms")), _fmt(x.get("dur_ms"))))
        second = s.get("second_render_commit_candidates") or []
        if second:
            L.append("\n**commit 后第二段 render/commit 形态候选（t_rel_ms>1ms）**：")
            for x in second:
                L.append("- `%s` @ t_rel=%sms dur=%sms (%s:%s)" % (
                    x.get("fn"), _fmt(x.get("t_rel_ms")), _fmt(x.get("dur_ms")),
                    _short(x.get("url")), x.get("line")))
        else:
            L.append("\n**commit 后第二段 render/commit 形态候选**：∅（window_seq 前 60 段内未见 SECOND_RT_HINTS 命中的 fn）")
        L.append("")
    L.append("\n## 5. commit 后三桶（样本量占比，纯数据）\n")
    L.append("| bucket | samples_with_bucket | fraction | segments |")
    L.append("|---|---:|---:|---:|")
    for name, _lo, _hi in BUCKETS:
        cnt = sum(1 for s in out["samples"] if s.get("valid_for_run3") and (s.get("commit_buckets") or {}).get("samples_with_bucket", {}).get(name))
        frac = (cnt / out["valid_profiled"]) if out["valid_profiled"] else None
        segs = sum((s.get("commit_buckets") or {}).get("segments", {}).get(name, 0) for s in out["samples"] if s.get("valid_for_run3"))
        L.append("| %s | %d | %s | %d |" % (name, cnt, _fmt(frac), segs))
    L.append("\n## 6. canvas / domops / attr（窗口内，来自 R155F_READ 过滤）\n")
    L.append("| case | canvas_n | canvas_ms | domops_n | domops_ms | attrs_n | attr_names | reads_n |")
    L.append("|---|---:|---:|---:|---:|---:|---:|---:|")
    for s in out["samples"]:
        if not s.get("valid_for_run3"):
            continue
        c = s.get("canvas_domops_attr_window") or {}
        cn = c.get("counts") or {}
        L.append("| %s | %s | %s | %s | %s | %s | %s | %s |" % (
            s["case"], cn.get("canvas"), _fmt(c.get("canvas_ms")), cn.get("domops"),
            _fmt(c.get("domops_ms")), cn.get("attrs"), cn.get("attr_names"), cn.get("reads")))
    L.append("\n## 7. 不可判定 / caveats\n")
    for c in out["caveats"]:
        L.append("- %s" % c)
    (ANALYSIS / "seg_run3.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def _fmt(v):
    if isinstance(v, bool):
        return str(v)
    if isinstance(v, (int, float)):
        return ("%.3f" % v).rstrip("0").rstrip(".")
    return "—" if v is None else str(v)


def _short(u):
    if not u:
        return ""
    u = str(u)
    return u if len(u) <= 70 else u[:34] + "…" + u[-32:]


if __name__ == "__main__":
    main()
