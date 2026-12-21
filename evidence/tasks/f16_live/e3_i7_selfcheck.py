"""E3 I7 器械自检汇总：observer 条目计数>0 + 与送显帧计数交叉非空（取自 i8green/restore/probes 实跑数据）。"""
import json
import time

g = json.load(open("e3_onscreen_i8green.json", encoding="utf-8"))
r = json.load(open("e3_onscreen_i8restore.json", encoding="utf-8"))
p = json.load(open("e3_lcp_paint_main.json", encoding="utf-8"))
l = json.load(open("e3_loaf_main.json", encoding="utf-8"))

gi7 = g["i7_selfcheck"]
out = {
    "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
    "verdict": "PASS" if gi7["pass"] else "FAIL",
    "checks": gi7["checks"],
    "numbers": {
        "observer_counts_green": gi7["numbers"]["observer_counts"],
        "marker_element_entries_green": gi7["numbers"]["marker_element_entries"],
        "presented_frames_green": gi7["numbers"]["presented"],
        "presented_frames_restore": r["i7_selfcheck"]["numbers"]["presented"],
        "source_event": g["criterion"]["presented"]["source_event"],
        "raf_green": gi7["numbers"]["raf"],
        "clock_bridge_offsets_green": g["criterion"]["clock_bridge"]["offsets"],
        "probes_paint_entries": len(p["paint"]),
        "probes_lcp_entries": len(p["lcp"]),
        "probes_element_entries": len(p["element"]),
        "probes_loaf_entries": len(l["loaf"]),
        "loaf_covering_busy_block": [
            {"startTime": e["startTime"], "duration": e["duration"],
             "renderStart": e.get("renderStart"), "styleAndLayoutStart": e.get("styleAndLayoutStart"),
             "blockingDuration": e.get("blockingDuration"), "scripts_n": len(e.get("scripts", []))}
            for e in l["loaf"] if e["startTime"] >= l["busy_block"]["busyStart"] - 100][-1:],
    },
    "cross": {
        "observer_x_presented_non_empty": gi7["checks"].get("cross_non_empty"),
        "loaf_x_busy_block": len([e for e in l["loaf"] if e["startTime"] >= l["busy_block"]["busyStart"] - 100]) > 0,
        "marker_et_x_frames": gi7["numbers"]["marker_element_entries"] > 0 and gi7["numbers"]["presented"] > 0,
    },
    "sources": ["e3_onscreen_i8green.json", "e3_onscreen_i8restore.json",
                "e3_lcp_paint_main.json", "e3_loaf_main.json"],
}
with open("e3_i7_selfcheck.json", "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
print("verdict:", out["verdict"], "| cross:", out["cross"])
print("written e3_i7_selfcheck.json")
