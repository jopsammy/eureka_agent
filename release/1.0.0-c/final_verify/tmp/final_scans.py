import os, json, hashlib, datetime, pathlib
root = pathlib.Path(r"D:\eureka_agent")
dist = root / "cherry-studio-v1.9" / "dist"
setup = dist / "Eureka-Agent-1.0.0-c-x64-setup.exe"
wu = dist / "win-unpacked"
data = setup.read_bytes()
def h(x):
    return hashlib.sha256(x).hexdigest()
res = {}
res["setup_raw"] = {
    "size": len(data),
    "sha256": h(data),
    "mz": data[:2] == b"MZ",
    "requireAdministrator_ascii": b"requireAdministrator" in data,
    "level_requireAdministrator_utf8": 'level="requireAdministrator"'.encode("utf-8") in data,
    "level_requireAdministrator_utf16le": 'level="requireAdministrator"'.encode("utf-16le") in data,
    "text_8GB_utf8": "系统最小内存建议为 8GB".encode("utf-8") in data,
    "text_8GB_utf16le": "系统最小内存建议为 8GB".encode("utf-16le") in data,
    "text_8GB_ascii_8GB": b"8GB" in data,
    "nsis_7z_present": any(p.name.lower().endswith(".7z") for p in dist.iterdir()),
    "uninstaller_present": any("uninstaller" in p.name.lower() for p in dist.iterdir()),
}
res["dist_top"] = sorted(p.name for p in dist.iterdir())
# files under win-unpacked modified after smoke start (17:38 local = 09:38 UTC)
cut = datetime.datetime(2026, 12, 19, 9, 38, 0, tzinfo=datetime.timezone.utc).timestamp()
recent = []
for dp, dn, fn in os.walk(wu):
    for f in fn:
        p = pathlib.Path(dp) / f
        st = p.stat()
        if st.st_mtime > cut:
            recent.append({"path": str(p.relative_to(wu)), "mtime": datetime.datetime.fromtimestamp(st.st_mtime, datetime.timezone.utc).isoformat()})
res["win_unpacked_recent_after_smoke"] = recent[:30]
res["win_unpacked_recent_count"] = len(recent)
# runtime pycache scan
rt = wu / "resources" / "runtime"
pc = sum(1 for dp, dn, fn in os.walk(rt) if "__pycache__" in dn)
pyc = sum(1 for dp, dn, fn in os.walk(rt) for f in fn if f.endswith((".pyc", ".pyo")))
res["runtime_pollution"] = {"pycache_dirs": pc, "pyc_files": pyc, "files": sum(len(fn) for _, _, fn in os.walk(rt))}
res["win_unpacked_files"] = sum(len(fn) for _, _, fn in os.walk(wu))
res["win_unpacked_bytes"] = sum((pathlib.Path(dp) / f).stat().st_size for dp, dn, fn in os.walk(wu) for f in fn)
out = root / "test_reports" / "release_1_0_0_c" / "final_verify" / "final_scans.json"
out.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(res, ensure_ascii=True, indent=1))