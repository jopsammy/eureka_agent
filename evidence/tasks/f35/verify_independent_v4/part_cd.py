# -*- coding: utf-8 -*-
"""Part C: frozen 8 V4==V3 SHA. Part D: V4 script structure / core usage."""
import hashlib, json, os, re, glob

MODULE = r"D:\eureka_agent\modules\模块15_音景资产"
SCRIPTS = os.path.join(MODULE, "scripts")
SOUNDS_V4 = os.path.join(SCRIPTS, "sounds_v4")
AUDIO = os.path.join(MODULE, "assets", "audio")

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(65536), b""):
            h.update(c)
    return h.hexdigest().upper()

v4 = json.load(open(os.path.join(AUDIO, "v4", "manifest_v4.json"), "r", encoding="utf-8"))
v3 = json.load(open(os.path.join(AUDIO, "v3", "manifest_v3.json"), "r", encoding="utf-8"))
v4_by = {r["id"]: r for r in v4["sounds"]}
v3_by = {r["id"]: r for r in v3["sounds"]}

frozen = ["madoka_engage", "madoka_disengage", "ide_ref_dropped", "ide_drag_start",
          "ide_panel_toggle", "decision_submitted", "action_success", "subagent_terminal"]

print("=== C: frozen 8 V4==V3 ===")
c_ok = 0
for sid in frozen:
    p4 = os.path.join(AUDIO, "v4", v4_by[sid]["asset"])
    p3 = os.path.join(AUDIO, "v3", v3_by[sid]["asset"])
    s4 = sha(p4); s3 = sha(p3)
    eq = (s4 == s3 == v3_by[sid]["sha256"] == v4_by[sid]["sha256"])
    c_ok += 1 if eq else 0
    print("%-22s V4=%s V3=%s eq=%s" % (sid, s4, s3, eq))
print("C_SUMMARY: %d/%d" % (c_ok, len(frozen)))
print("C_VERDICT:", "PASS" if c_ok == len(frozen) else "FAIL")

print("\n=== D: V4 script structure ===")
gen_files = sorted(glob.glob(os.path.join(SOUNDS_V4, "gen_*.py")))
print("GEN_SCRIPT_COUNT:", len(gen_files))
tuned = [i for i in v4["tunedIds"]]
print("FROZEN_COUNT:", len(frozen), "TUNED_COUNT:", len(tuned))
d_ok = True
for gf in gen_files:
    sid = os.path.basename(gf)[len("gen_"):-3]
    txt = open(gf, "r", encoding="utf-8").read()
    uses_v3 = "soundscape_core_v3" in txt and "sounds_v3" in txt
    uses_v4 = "soundscape_core_v4" in txt and "build_row_v4" in txt
    if sid in frozen:
        kind = "FROZEN"; good = uses_v3 and not uses_v4
    else:
        kind = "TUNED"; good = uses_v4 and not uses_v3
    d_ok = d_ok and good
    print("%-22s %-7s uses_v3=%-5s uses_v4=%-5s %s" % (sid, kind, uses_v3, uses_v4, "OK" if good else "MISMATCH"))
print("D_VERDICT:", "PASS" if (len(gen_files) == 22 and d_ok) else "FAIL")
