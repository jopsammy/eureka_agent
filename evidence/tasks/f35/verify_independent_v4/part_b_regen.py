# -*- coding: utf-8 -*-
"""Part B (independent): full regen with gen_soundscape_v4.py + spot-check per-sound gens."""
import hashlib, json, os, shutil, subprocess, sys, time

MODULE = r"D:\eureka_agent\modules\模块15_音景资产"
SCRIPTS = os.path.join(MODULE, "scripts")
DRIVER = os.path.join(SCRIPTS, "gen_soundscape_v4.py")
SOUNDS = os.path.join(SCRIPTS, "sounds_v4")
AUDIO_V4 = os.path.join(MODULE, "assets", "audio", "v4")
REF_MANIFEST = os.path.join(AUDIO_V4, "manifest_v4.json")
EVID = os.path.dirname(os.path.abspath(__file__))
REGEN = os.path.join(EVID, "regen_v4")
PY = sys.executable
NOWIN = 0x08000000 if os.name == "nt" else 0

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(65536), b""):
            h.update(c)
    return h.hexdigest().upper()

ref = json.load(open(REF_MANIFEST, "r", encoding="utf-8"))
rows = ref["sounds"]

if os.path.isdir(REGEN):
    shutil.rmtree(REGEN)

t0 = time.monotonic()
r = subprocess.run([PY, DRIVER, "--out", REGEN], capture_output=True, text=True, creationflags=NOWIN)
elapsed = time.monotonic() - t0
print("DRIVER_EXIT:", r.returncode, "ELAPSED_SEC:", round(elapsed, 2))
print("DRIVER_STDOUT:", r.stdout.strip())
if r.stderr.strip():
    print("DRIVER_STDERR:", r.stderr.strip())

ok = 0; bad = []
for row in rows:
    p = os.path.join(REGEN, row["asset"])
    a = sha(p) if os.path.exists(p) else "<missing>"
    if a == row["sha256"]:
        ok += 1
    else:
        bad.append({"id": row["id"], "expected": row["sha256"], "actual": a})
print("FULL_REGEN_SHA: %d/%d" % (ok, len(rows)))
if bad:
    for b in bad:
        print("  BAD", b)

regen_manifest = json.load(open(os.path.join(REGEN, "manifest_v4.json"), "r", encoding="utf-8"))
print("REGEN_MANIFEST_DEEP_EQUAL:", regen_manifest == ref)

spot = ["gen_madoka_engage", "gen_ide_panel_toggle", "gen_message_send", "gen_question_asked"]
ref_by_id = {r["id"]: r for r in rows}
spot_results = []
for mod in spot:
    sid = mod[len("gen_"):]
    outdir = os.path.join(EVID, "spot", sid)
    if os.path.isdir(outdir):
        shutil.rmtree(outdir)
    r2 = subprocess.run([PY, os.path.join(SOUNDS, mod + ".py"), "--out", outdir],
                        capture_output=True, text=True, creationflags=NOWIN)
    p = os.path.join(outdir, ref_by_id[sid]["asset"])
    a = sha(p) if os.path.exists(p) else "<missing>"
    passed = (a == ref_by_id[sid]["sha256"])
    spot_results.append({"id": sid, "exit": r2.returncode, "sha": a,
                         "expected": ref_by_id[sid]["sha256"], "pass": passed})
    print("SPOT %-22s exit=%d %s %s" % (sid, r2.returncode, "PASS" if passed else "FAIL", a))

verdict = r.returncode == 0 and ok == len(rows) and regen_manifest == ref and all(s["pass"] for s in spot_results)
print("PART_B_VERDICT:", "PASS" if verdict else "FAIL")
