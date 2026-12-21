"""R15.5 no-run analysis of R15 E14 evidence.

Read-only. Produces:
  - components_n21.json : full per-sample components (D_total/A_main/B_render/D_commit/D_DOM/D_abort)
                          + post_idle decomposition (wake tick / fresh poll) for the 21 valid cases.
  - components_n21.md   : human table + distributions.

Definitions (from probe_r15_e14.py:11-17, run_e14.py:735-737):
  D_total  = t_ui    - t_decide
  A_main   = t_frame_emit - t_decide        (main-process click->terminal-frame)
  B_render = renderer marker span (probe-side)
  D_commit = t_commit - t_store_post
  D_DOM    = t_ui - t_commit
  D_abort  = t_kernel - t_decide
  post_idle = t_frame_emit - first confirm_poll_end.t
  wake tick = confirm_poll#2.start - confirm_poll#1.end   (ChildSessionCoordinator sleep/wake race)
"""
import json
import os
import re
import statistics

E14 = r"D:\eureka_agent\test_reports\r15\w1\e14"
RAW = os.path.join(E14, "raw")
TRACE = os.path.join(E14, "trace")
OUT = r"D:\eureka_agent\test_reports\r15_5"

FIELDS = ["D_total", "A_main", "B_render", "D_commit", "D_DOM", "D_abort"]
TS_RE = re.compile(r"(\d\d):(\d\d):(\d\d\.\d\d\d)")


def pct(vals, p):
    v = sorted(vals)
    n = len(v)
    if n == 0:
        return None
    k = (n - 1) * p / 100.0
    lo = int(k)
    hi = min(lo + 1, n - 1)
    return round(v[lo] + (v[hi] - v[lo]) * (k - lo), 1)


def log_ms(line):
    m = TS_RE.search(line)
    if not m:
        return None
    return (int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))) * 1000.0


def parse_raw(case):
    """Extract stop-confirm stages + log density inside the wake window."""
    path = os.path.join(RAW, case + ".frame_delta.log")
    out = {"polls": [], "wakes": [], "mirror_events_in_wake": 0,
           "log_lines_in_wake": 0, "wake_d": None, "poll2_d": None, "_anchors": []}
    if not os.path.isfile(path):
        return out
    stamped = []
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            t = log_ms(line)
            i = line.find("F02R9B ")
            if i >= 0:
                try:
                    d = json.loads(line[i + 7:].strip())
                except Exception:
                    d = None
                if d:
                    st = d.get("stage")
                    if st in ("confirm_poll_start", "confirm_poll_end", "wake_start", "wake_end"):
                        out["polls"].append({"stage": st, "t": d.get("t"),
                                             "d": d.get("d"), "result": d.get("result")})
                    if isinstance(d.get("t"), (int, float)) and t is not None:
                        out["_anchors"].append({"t": d["t"], "ms": t})
            if t is not None:
                stamped.append((t, line))
    polls = out["polls"]
    ends = [p for p in polls if p["stage"] == "confirm_poll_end"]
    starts = [p for p in polls if p["stage"] == "confirm_poll_start"]
    wstarts = [p for p in polls if p["stage"] == "wake_start"]
    wends = [p for p in polls if p["stage"] == "wake_end"]
    if wends:
        out["wake_d"] = wends[0].get("d")
    if len(starts) >= 2:
        out["poll2_d"] = next((p.get("d") for p in ends[1:]), None)
        out["poll2_start"] = starts[1].get("t")
    if len(ends) >= 1:
        out["poll1_end"] = ends[0].get("t")
    # count log lines / mirror events strictly inside [wake_start.t, poll2_start.t]
    # epoch mapping: each F02R9B line carries BOTH epoch `t` and its HH:MM:SS.mmm prefix;
    # offset = t - log_ms (take the median over all F02R9B lines to avoid stray first lines).
    offsets = sorted(o["t"] - o["ms"] for o in out.pop("_anchors", []))
    if wstarts and starts and offsets:
        off = offsets[len(offsets) // 2]
        t0 = wstarts[0].get("t")
        t1 = starts[1].get("t") if len(starts) >= 2 else None
        if isinstance(t0, (int, float)) and isinstance(t1, (int, float)):
            for t, line in stamped:
                abs_t = t + off
                if t0 <= abs_t <= t1:
                    out["log_lines_in_wake"] += 1
                    if '"stage":"mirror_event"' in line:
                        out["mirror_events_in_wake"] += 1
    out.pop("_anchors", None)
    return out


def sse_target_idle(case, sid):
    """First session.status/idle(busy=false) for the target sid after kernel clear."""
    path = os.path.join(TRACE, case, "sse.jsonl")
    if not os.path.isfile(path):
        return None
    first_idle = None
    last_busy = None
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                d = json.loads(line)
            except Exception:
                continue
            if d.get("sid") != sid:
                continue
            if d.get("type") == "session.status" and d.get("status") == "idle":
                first_idle = first_idle or d.get("t")
                break
            if d.get("type") == "session.status" and d.get("status") == "busy":
                last_busy = d.get("t")
    return {"first_status_idle_t": first_idle, "last_status_busy_t": last_busy}


def main():
    agg = json.load(open(os.path.join(E14, "aggregate.json"), encoding="utf-8"))
    cases = [r["case"] for r in agg["A2"]["rows"]]
    rows = []
    for c in cases:
        tl = json.load(open(os.path.join(E14, "cases", c, "timeline.json"), encoding="utf-8"))
        s = tl["samples"][0]
        met = tl["metrics_summary"]["all"]
        cj = json.load(open(os.path.join(E14, "cases", c, "case.json"), encoding="utf-8"))
        inp = (s.get("r13_metrics") or {}).get("inputs") or {}
        raw = parse_raw(c)
        row = {"case": c, "status": s.get("status"), "path": s.get("path")}
        for f in FIELDS:
            row[f] = (met.get(f) or {}).get("p50")
        row["post_idle"] = cj["parsed"].get("post_idle")
        row["polls"] = cj["parsed"].get("poll_results")
        row["branch"] = cj["parsed"].get("branch")
        row["kernel_clear_ms"] = cj.get("kernel_clear_ms")
        row["t_decide"] = inp.get("t_decide")
        row["t_frame_emit"] = inp.get("t_frame_emit")
        row["wake_d"] = raw["wake_d"]
        row["poll2_d"] = raw["poll2_d"]
        row["mirror_events_in_wake"] = raw["mirror_events_in_wake"]
        row["log_lines_in_wake"] = raw["log_lines_in_wake"]
        idle = sse_target_idle(c, cj.get("sid_kernel"))
        row["sse_status_idle_t"] = (idle or {}).get("first_status_idle_t")
        if row["sse_status_idle_t"] and row["t_decide"]:
            row["sse_idle_delay_ms"] = round(row["sse_status_idle_t"] - row["t_decide"], 1)
        else:
            row["sse_idle_delay_ms"] = None
        row["longtask_max_ms"] = (s.get("longtask") or {}).get("max_ms")
        rows.append(row)

    dist = {}
    for f in FIELDS + ["post_idle"]:
        vals = [r[f] for r in rows if isinstance(r.get(f), (int, float))]
        dist[f] = {"n": len(vals), "min": min(vals) if vals else None,
                   "p50": pct(vals, 50), "p95": pct(vals, 95),
                   "max": max(vals) if vals else None, "values": vals}

    # correlation: wake overshoot vs mirror_event log lines in wake window
    pairs = [(r["mirror_events_in_wake"], r["wake_d"]) for r in rows
             if isinstance(r["wake_d"], (int, float))]
    corr = None
    if len(pairs) >= 3:
        xs = [p[0] for p in pairs]
        ys = [p[1] for p in pairs]
        try:
            corr = round(statistics.correlation(xs, ys), 3)
        except Exception:
            corr = None

    out = {
        "source": "R15 W1-E14 evidence (no new run)",
        "valid_n": len(rows),
        "definitions": {
            "D_total": "t_ui - t_decide",
            "A_main": "t_frame_emit - t_decide",
            "B_render": "renderer marker span (probe-side)",
            "D_commit": "t_commit - t_store_post",
            "D_DOM": "t_ui - t_commit",
            "D_abort": "t_kernel - t_decide",
            "post_idle": "t_frame_emit - first confirm_poll_end.t",
            "wake_d": "ChildSessionCoordinator waitNextConfirmationTick duration (ms)",
            "poll2_d": "second probeKernelBusyForStop duration (ms)",
        },
        "distributions": dist,
        "wake_vs_storm_correlation": corr,
        "rows": rows,
    }
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "components_n21.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)

    # markdown
    L = []
    L.append("# R15.5 · E14 n=21 全分量补全（无新跑，只读复算）\n")
    L.append("> 来源：`test_reports/r15/w1/e14`（E14 已有证据）。本文件不改判据、不宣称闭合。\n")
    L.append("## 全分量分布（n=21 valid）\n")
    L.append("| 分量 | n | min | p50 | p95 | max |")
    L.append("|---|---:|---:|---:|---:|---:|")
    for f in ["D_total", "A_main", "B_render", "D_commit", "D_DOM", "D_abort", "post_idle"]:
        d = dist[f]
        L.append("| %s | %d | %s | %s | %s | %s |" % (f, d["n"], d["min"], d["p50"], d["p95"], d["max"]))
    L.append("\n> `post_idle` 为 A-3 判据；其余为 R14-C / R16 report 全分量。")
    L.append("\n## 逐样本（post_idle 降序）\n")
    L.append("| case | post_idle | wake_d | poll2_d | D_total | A_main | B_render | D_commit | D_DOM | D_abort | kernel_clear_ms | sse_idle_delay_ms | mirror_evt_in_wake |")
    L.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for r in sorted(rows, key=lambda x: -(x["post_idle"] or 0)):
        L.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            r["case"], r["post_idle"], r["wake_d"], r["poll2_d"],
            r["D_total"], r["A_main"], r["B_render"], r["D_commit"], r["D_DOM"], r["D_abort"],
            r["kernel_clear_ms"], r["sse_idle_delay_ms"], r["mirror_events_in_wake"]))
    L.append("\n## 观察（仅描述，不作结论）\n")
    L.append("- `post_idle ≈ wake_d + poll2_d`（框架 `ChildSessionCoordinator`：首拍 busy ⇒ 等待拍间隔 ⇒ 第二拍）。")
    L.append("- `wake_d` 设计值 = 50ms（`STOP_CONFIRM_INTERVAL_MS`）；实测 p50 见上表。")
    L.append("- `wake_d` 与 `mirror_events_in_wake`（等待窗内镜像状态事件日志行数）相关系数 = %s。" % corr)
    L.append("- `sse_idle_delay_ms` = 目标会话的 `session.status(idle)` SSE 到达时间 − `t_decide`；用于判断镜像 busy 清除是否晚于核真相。")
    L.append("- `D_commit` p50 已超出 spec §5 C-1 的 80ms 门（该门为 W3 B 臂判据，E14 path 全为 `iso`，不可直接外推）。")
    with open(os.path.join(OUT, "components_n21.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")
    print(json.dumps({"valid_n": len(rows), "dist": {k: {kk: v[kk] for kk in ("n", "p50", "p95", "max")} for k, v in dist.items()}, "corr": corr}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
