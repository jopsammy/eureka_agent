# -*- coding: utf-8 -*-
"""W45 V3 · CC-1 共同画布 join 审计（只读复算）。

目标：复现 35 pooled S2 窗 -> 20 join 窗 / 94 tool_event 的过程，
逐窗归因 15 窗丢弃，核验 s2k3 混入，并评估偏差。

只读消费 pooled_windows.jsonl + step_trace.jsonl；不跑 bench、不注入、
不起进程。join 口径镜像 w31_density.py:34-41（= consistency.py 画布构建）。
"""
import json
import os
import sys

BASE = r"D:\eureka_agent\test_reports\f38"
POOL = os.path.join(BASE, "f38b_w15_calib_20261125T101155Z", "pooled_windows.jsonl")
OUT = os.path.dirname(os.path.abspath(__file__))


def load_trace(sr, case, cache):
    key = (sr, case)
    if key not in cache:
        p = os.path.join(BASE, sr, case, "step_trace.jsonl")
        if os.path.isfile(p):
            rows = [json.loads(l) for l in open(p, encoding="utf-8-sig") if l.strip()]
        else:
            rows = None
        cache[key] = (rows, p)
    return cache[key]


def w16_ind(safe, dis, d):
    out = []
    for (sid, wi, seq) in dis:
        f = False
        for (s2, w2, q2) in safe:
            if s2 != sid:
                continue
            if not ((w2, q2) < (wi, seq)):
                continue
            dw = 0 if w2 == wi else (wi - w2)
            if dw <= d:
                f = True
                break
        out.append(1 if f else 0)
    return out


def cov(safe, dis, d):
    ind = w16_ind(safe, dis, d)
    k, n = sum(ind), len(ind)
    return k, n, (k / n if n else 0.0)


def main():
    pool = [json.loads(l) for l in open(POOL, encoding="utf-8") if l.strip()]
    s2 = [w for w in pool if w["arm"] == "S2"]

    cache = {}
    win_rows = []
    canvas = []          # (sid, wi, seq)
    canvas_case = []     # parallel: case tag of the contributing pooled window
    by_win = {}

    for w in s2:
        recs, p = load_trace(w["source_run"], w["case"], cache)
        file_exists = recs is not None
        if recs is None:
            recs = []
        sess_in_file = any(r.get("session_id") == w["session"] for r in recs)
        win_in_file = any(int(r.get("window_index", -1)) == int(w["window"]) for r in recs)
        sel = [r for r in recs
               if r.get("session_id") == w["session"]
               and int(r.get("window_index", -1)) == int(w["window"])]
        tool_ev = [r for r in sel if r.get("decision_event") == "tool_event"]
        row = {
            "source_run": w["source_run"],
            "case": w["case"],
            "session": w["session"],
            "window": int(w["window"]),
            "pool_n_writes": int(w.get("n_writes", -1)),
            "pool_is_empty": bool(w.get("is_empty_window")),
            "file_exists": file_exists,
            "sess_in_file": sess_in_file,
            "win_in_file_any_sess": win_in_file,
            "n_records_matched": len(sel),
            "n_tool_event": len(tool_ev),
        }
        # per-window classification
        if not file_exists:
            cat = "missing_trace_file"
        elif len(sel) == 0:
            if row["pool_n_writes"] == 0 or row["pool_is_empty"]:
                cat = "empty_window_no_records"
            elif not sess_in_file:
                cat = "session_key_mismatch"
            elif not win_in_file:
                cat = "window_key_mismatch"
            else:
                cat = "no_records_despite_nonempty"
        elif len(tool_ev) == 0:
            cat = "records_but_no_toolevent"
        else:
            cat = "joined"
        row["category"] = cat
        win_rows.append(row)

        for r in sel:
            by_win.setdefault((r["session_id"], int(r["window_index"])), set()).add(int(r["step.seq"]))
        for r in tool_ev:
            canvas.append((r["session_id"], int(r["window_index"]), int(r["step.seq"])))
            canvas_case.append(w["case"])

    joined = [w for w in win_rows if w["category"] == "joined"]
    dropped = [w for w in win_rows if w["category"] != "joined"]

    # s2k3 split
    s2k3_pts = [(canvas[i], canvas_case[i]) for i in range(len(canvas)) if canvas_case[i].startswith("s2k3")]
    s2k1_pts = [(canvas[i], canvas_case[i]) for i in range(len(canvas)) if not canvas_case[i].startswith("s2k3")]

    # coverage d1 all / without s2k3
    all_d = {}
    for d in (0, 1, 2, 5, 10):
        all_d[str(d)] = cov(set(canvas), canvas, d)
    canvas_nok3 = [c for (c, cs) in zip(canvas, canvas_case) if not cs.startswith("s2k3")]
    nok3_d = {}
    for d in (0, 1, 2, 5, 10):
        nok3_d[str(d)] = cov(set(canvas_nok3), canvas_nok3, d)

    # session distributions
    def sess_of(winlist):
        from collections import Counter
        return Counter(w["session"] for w in winlist)

    sess_pool = dict(sess_of(s2))
    sess_joined = dict(sess_of(joined))
    sess_dropped = dict(sess_of(dropped))

    # per-window write count (canvas vs pool) for joined
    joined_win_stats = []
    for w in joined:
        key = (w["session"], w["window"])
        joined_win_stats.append({**w, "canvas_steps": len(by_win.get(key, set()))})

    result = {
        "pool_s2_rows": len(s2),
        "joined_windows": len(joined),
        "dropped_windows": len(dropped),
        "canvas_tool_events": len(canvas),
        "canvas_distinct_windows": len(by_win),
        "canvas_distinct_sessions": len({sid for (sid, wi) in by_win}),
        "s2k3_tool_events": len(s2k3_pts),
        "s2k1_tool_events": len(s2k1_pts),
        "dropped_by_category": {},
        "joined_window_ids": [(w["case"], w["session"], w["window"]) for w in joined],
        "dropped_window_detail": [
            {k: w[k] for k in ("source_run", "case", "session", "window",
                               "pool_n_writes", "pool_is_empty", "file_exists",
                               "sess_in_file", "win_in_file_any_sess",
                               "n_records_matched", "n_tool_event", "category")}
            for w in dropped
        ],
        "per_window_all": win_rows,
        "session_pool": sess_pool,
        "session_joined": sess_joined,
        "session_dropped": sess_dropped,
        "coverage_all": {k: {"k": v[0], "n": v[1], "point": round(v[2], 4)} for k, v in all_d.items()},
        "coverage_without_s2k3": {k: {"k": v[0], "n": v[1], "point": round(v[2], 4)} for k, v in nok3_d.items()},
        "s2k3_point_list": [list(p) for p, _ in s2k3_pts],
    }
    from collections import Counter
    cat = Counter(w["category"] for w in dropped)
    result["dropped_by_category"] = dict(cat)

    print(json.dumps(result, ensure_ascii=False, indent=2, default=str))
    with open(os.path.join(OUT, "v3_canvas_join.json"), "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2, default=str)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
