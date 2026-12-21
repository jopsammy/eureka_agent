# -*- coding: utf-8 -*-
"""R15.5f pre-analysis: re-read R15.5e A_clean marks (no new run, read-only).

Goal: for every valid sample, decompose D_DOM = t_ui - t_commit using the
*existing* first-write-wins marks, so the P2 probe can be aimed at the segment
that is actually unaccounted for.
"""
import json
from pathlib import Path

ROOT = Path(r"D:\eureka_agent")
AGG = ROOT / "test_reports" / "r15_5e" / "arms" / "clean" / "aggregate.json"
OUT = Path(__file__).resolve().parent

STAGES = ("route_chunk", "route_dedicated", "stream", "handle", "evt", "store_pre",
          "store_post", "bridge", "settle", "render_start", "render_end",
          "shell_start", "shell_end", "panel_start", "panel_end",
          "iso_start", "iso_end", "canvas_start", "canvas_end",
          "cube_start", "cube_end", "label_start", "label_end",
          "label_layout", "canvas_layout", "iso_layout", "commit", "vm", "paint")


def mark(marks, stage, cid):
    return ((marks.get(stage) or {}).get(cid))


def main():
    agg = json.loads(AGG.read_text(encoding="utf-8"))
    rows = []
    for r in agg.get("rows") or []:
        if not r.get("valid"):
            continue
        case = json.loads(Path(r["case_json"]).read_text(encoding="utf-8"))
        tl = json.loads(Path(case["timeline"]).read_text(encoding="utf-8"))
        s = (tl.get("samples") or [{}])[0]
        cid = s.get("child_cherry")
        m = s.get("marks") or {}
        inp = ((s.get("r13_metrics") or {}).get("inputs") or {})
        t_commit = inp.get("t_commit")
        t_ui = inp.get("t_ui")
        t_sp = inp.get("t_store_post")
        row = {"case": r["case"], "cid": cid,
               "D_DOM": ((s.get("r13_metrics") or {}).get("metrics") or {}).get("D_DOM", {}).get("value"),
               "D_commit": r["D_commit"], "A_main": r["A_main"], "B_render": r["B_render"],
               "D_total": r["D_total"],
               "longtask": s.get("longtask")}
        for st in STAGES:
            v = mark(m, st, cid)
            row[st] = None if v is None else round(v - (t_sp or 0), 1)
        row["commit_abs"] = t_commit
        row["t_ui_abs"] = t_ui
        row["t_store_post_abs"] = t_sp
        row["obs_timeOrigin"] = (s.get("observer") or {}).get("timeOrigin")
        # gaps relative to commit
        if t_commit:
            row["g_commit_to_vm"] = None if row.get("vm") is None else round(row["vm"] - (t_commit - (t_sp or 0)), 1)
            row["g_vm_to_ui"] = None if row.get("vm") is None else round((t_ui - t_commit) - row["g_commit_to_vm"], 1)
            row["g_ui_to_paint"] = None if row.get("paint") is None else round(row["paint"] - (t_ui - (t_sp or 0)), 1)
        # longtask alignment (relative to timeOrigin)
        to = row.get("obs_timeOrigin")
        if to and t_commit:
            rel_commit = t_commit - to
            rel_ui = t_ui - to
            hits = []
            for e in ((s.get("longtask") or {}).get("entries") or []):
                st, dur = e.get("start"), e.get("dur")
                if st is None or dur is None:
                    continue
                end = st + dur
                if end >= rel_commit - 5 and st <= rel_ui + 5:
                    hits.append({"start": st, "dur": dur, "end": end,
                                 "contains_commit": st <= rel_commit <= end,
                                 "ends_at_ui": abs(end - rel_ui) <= 2.0})
            row["lt_window"] = {"rel_commit": round(rel_commit, 1), "rel_ui": round(rel_ui, 1),
                                "entries": hits}
        rows.append(row)
    (OUT / "pre_marks.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")

    lines = ["# R15.5f pre-analysis (R15.5e A_clean marks re-read)", "",
             "All values ms relative to `store_post` (D_commit origin) unless noted.", "",
             "| case | D_commit | D_DOM | render_end | label_layout | canvas_layout | commit | vm | t_ui | paint | commit→vm | vm→ui | ui→paint |",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in rows:
        def f(k):
            v = r.get(k)
            return "-" if v is None else ("%.1f" % v)
        lines.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            r["case"], f("D_commit"), f("D_DOM"), f("render_end"), f("label_layout"),
            f("canvas_layout"), f("commit"), f("vm"),
            "%.1f" % (r["t_ui_abs"] - r["t_store_post_abs"]) if r.get("t_ui_abs") and r.get("t_store_post_abs") else "-",
            f("paint"), f("g_commit_to_vm"), f("g_vm_to_ui"), f("g_ui_to_paint")))
    lines += ["", "## long-task alignment (renderer timeOrigin)", ""]
    for r in rows:
        lw = r.get("lt_window") or {}
        lines.append("- **%s** rel_commit=%s rel_ui=%s" % (r["case"], lw.get("rel_commit"), lw.get("rel_ui")))
        for e in lw.get("entries") or []:
            lines.append("  - LT start=%s dur=%s end=%s contains_commit=%s ends_at_ui=%s" % (
                e["start"], e["dur"], e["end"], e["contains_commit"], e["ends_at_ui"]))
    (OUT / "pre_marks.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
