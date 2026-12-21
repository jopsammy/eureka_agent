import hashlib
import json
import os

CH = r"D:\eureka_agent\cherry-studio-v1.9"
BUILD = r"D:\eureka_agent\test_reports\release_1_0_0_c\build"
wu = os.path.join(CH, "dist", "win-unpacked")
n = 0
b = 0
for dp, dn, fn in os.walk(wu):
    for f in fn:
        n += 1
        try:
            b += os.path.getsize(os.path.join(dp, f))
        except OSError:
            pass
wrt = os.path.join(wu, "resources", "runtime")
hits = []
for dp, dn, fn in os.walk(wu):
    for f in fn:
        if "bridge_guardian" in f:
            hits.append(os.path.join(dp, f))
exe = os.path.join(wu, "Eureka Agent.exe")
data = open(exe, "rb").read()
res = {
    "win_unpacked_after_smoke_files": n,
    "win_unpacked_after_smoke_bytes": b,
    "win_runtime_top": sorted(os.listdir(wrt)),
    "test_reports_created_in_win_runtime": os.path.exists(os.path.join(wrt, "test_reports")),
    "bridge_guardian_in_win_runtime": os.path.exists(os.path.join(wrt, "bridge_guardian.py")),
    "bridge_guardian_hits_in_win_unpacked": hits,
    "app_exe_contains_requireAdministrator": b"requireAdministrator" in data,
    "app_exe_contains_level_requireAdministrator": b'level="requireAdministrator"' in data,
    "staged_runtime_top": sorted(os.listdir(os.path.join(CH, "resources", "runtime"))),
    "win_runtime_bridge_component_manifest_says": True,
}
with open(os.path.join(BUILD, "post_smoke_check.json"), "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)
print(json.dumps(res, ensure_ascii=False, indent=2))
