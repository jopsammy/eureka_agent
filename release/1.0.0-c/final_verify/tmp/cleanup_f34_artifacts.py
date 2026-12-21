import os, json, hashlib, datetime, pathlib
rt = pathlib.Path(r"D:\eureka_agent\cherry-studio-v1.9\dist\win-unpacked\resources\runtime")
tr = rt / "test_reports"
added = [
    "test_reports/f34/f34e/eureka_guard.log",
    "test_reports/f34/f34e/events.jsonl",
    "test_reports/f34/f34e/events.jsonl.stderr.log",
    "test_reports/f34/f34e/events.jsonl.stdout.log",
    "test_reports/f34/f34e/f34_shared.lock",
    "test_reports/f34/f34e/guard_state.json",
    "test_reports/f34/f34e/heartbeat.json",
]
existing = []
if tr.exists():
    for dp, dn, fn in os.walk(tr):
        for f in fn:
            existing.append(os.path.relpath(os.path.join(dp, f), rt).replace("\\", "/"))
evidence = {"ts": datetime.datetime.now().isoformat(timespec="seconds"), "existing_under_runtime_test_reports": existing, "expected_from_smoke": added, "exact_match": sorted(existing) == sorted(added), "removed": [], "dirs_removed": [], "skipped": []}
if evidence["exact_match"]:
    for rel in added:
        p = rt / rel
        try:
            evidence["removed"].append({"rel": rel, "size": p.stat().st_size})
            p.unlink()
        except Exception as e:
            evidence["skipped"].append({"rel": rel, "err": repr(e)})
    for d in [tr / "f34" / "f34e", tr / "f34", tr]:
        try:
            if d.exists() and not any(d.iterdir()):
                d.rmdir()
                evidence["dirs_removed"].append(str(d))
        except Exception as e:
            evidence["skipped"].append({"dir": str(d), "err": repr(e)})
else:
    evidence["skipped"].append("unexpected contents; refusing automatic cleanup")
# final scan
files = 0; pycache = 0; pyc = 0
for dp, dn, fn in os.walk(rt):
    if "__pycache__" in dn: pycache += 1
    for f in fn:
        files += 1
        if f.endswith((".pyc", ".pyo")): pyc += 1
wu = rt.parent.parent
wu_files = sum(len(fn) for _, _, fn in os.walk(wu))
evidence["after"] = {"runtime_files": files, "win_unpacked_files": wu_files, "runtime_pycache_dirs": pycache, "runtime_pyc_files": pyc, "runtime_test_reports_exists": tr.exists()}
out = pathlib.Path(r"D:\eureka_agent\test_reports\release_1_0_0_c\final_verify\cleanup_f34_artifacts.json")
out.write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(evidence, ensure_ascii=True, indent=1))