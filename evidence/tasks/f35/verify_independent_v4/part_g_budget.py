# -*- coding: utf-8 -*-
"""Part G (informational): V4 total bytes, durations vs V1 duration band."""
import json, os

MODULE = r"D:\eureka_agent\modules\模块15_音景资产"
AUDIO = os.path.join(MODULE, "assets", "audio")
v4 = json.load(open(os.path.join(AUDIO, "v4", "manifest_v4.json"), "r", encoding="utf-8"))
v1 = json.load(open(os.path.join(AUDIO, "manifest.json"), "r", encoding="utf-8"))
v3 = json.load(open(os.path.join(AUDIO, "v3", "manifest_v3.json"), "r", encoding="utf-8"))
v1_by = {r["id"]: r for r in v1["sounds"]}
v3_by = {r["id"]: r for r in v3["sounds"]}

v4_total = 0
rows = []
for r in v4["sounds"]:
    p = os.path.join(AUDIO, "v4", r["asset"])
    nb = os.path.getsize(p)
    v4_total += nb
    v1r = v1_by.get(r["id"])
    v3r = v3_by.get(r["id"])
    delta_v1 = (r["durationMs"] - v1r["durationMs"]) if v1r else None
    delta_v3 = (r["durationMs"] - v3r["durationMs"]) if v3r else None
    rows.append({
        "id": r["id"], "bytes": nb,
        "v4_dur_ms": r["durationMs"],
        "v3_dur_ms": v3r["durationMs"] if v3r else None,
        "v1_dur_ms": v1r["durationMs"] if v1r else None,
        "v4_minus_v1_ms": delta_v1,
        "v4_minus_v3_ms": delta_v3,
    })

v1_total = sum(os.path.getsize(os.path.join(AUDIO, r["asset"])) for r in v1["sounds"])
v3_total = sum(os.path.getsize(os.path.join(AUDIO, "v3", r["asset"])) for r in v3["sounds"])
print("V4_WAV_COUNT:", len(rows))
print("V4_TOTAL_BYTES:", v4_total, "(%.2f KiB)" % (v4_total / 1024))
print("V1_TOTAL_BYTES(20):", v1_total, " V3_TOTAL_BYTES(22):", v3_total)
print("V4_VS_V3_TOTAL_DELTA:", v4_total - v3_total)
print()
print("%-24s %8s %9s %9s %9s %11s %11s" % ("id", "bytes", "v4_ms", "v3_ms", "v1_ms", "d(v4-v1)", "d(v4-v3)"))
for r in rows:
    print("%-24s %8d %9s %9s %9s %11s %11s" % (
        r["id"], r["bytes"], r["v4_dur_ms"], r["v3_dur_ms"], r["v1_dur_ms"],
        r["v4_minus_v1_ms"], r["v4_minus_v3_ms"]))

exceed = [r for r in rows if r["v1_dur_ms"] is not None and r["v4_dur_ms"] > r["v1_dur_ms"]]
print("\nV4_DUR > V1_DUR count:", len(exceed), "/", sum(1 for r in rows if r["v1_dur_ms"] is not None))
for r in exceed:
    print("  exceed:", r["id"], "v1=%s v4=%s (+%s ms)" % (r["v1_dur_ms"], r["v4_dur_ms"], r["v4_minus_v1_ms"]))
print("NEW_SOUNDS_NO_V1:", [r["id"] for r in rows if r["v1_dur_ms"] is None])
maxdur = max(r["v4_dur_ms"] for r in rows)
print("V4_MAX_DUR_MS:", maxdur)
