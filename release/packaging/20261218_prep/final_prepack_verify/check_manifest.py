import hashlib
import json
import os

ROOT = r"D:\eureka_agent"
CHERRY = os.path.join(ROOT, "cherry-studio-v1.9")
RT = os.path.join(CHERRY, "resources", "runtime")


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def info(path):
    st = os.stat(path)
    return {"size": st.st_size, "mtime": st.st_mtime, "sha256": sha(path)}


manifest_path = os.path.join(RT, "manifest.json")
with open(manifest_path, "r", encoding="utf-8") as fh:
    manifest = json.load(fh)
mirror = manifest.get("modulesMirror", {})
print("manifest_info=", info(manifest_path))
print("manifest_keys=", sorted(manifest.keys()))
print("modulesMirror_type=", type(mirror).__name__)
if isinstance(mirror, dict):
    print("modulesMirror_keys=", sorted(mirror.keys()))
    mods = mirror.get("modules") or mirror.get("entries") or mirror.get("modulesMirror")
    print("mirror_summary=", {k: mirror.get(k) for k in mirror if not isinstance(mirror.get(k), (list, dict))})
    if isinstance(mods, list):
        print("mirror_modules_count=", len(mods))
        names = [m.get("name") if isinstance(m, dict) else str(m) for m in mods]
        print("mirror_module_names=", names)
        files = sum(int((m or {}).get("files", 0)) for m in mods if isinstance(m, dict))
        bytes_ = sum(int((m or {}).get("bytes", 0)) for m in mods if isinstance(m, dict))
        print("mirror_files_sum=", files, "mirror_bytes_sum=", bytes_)
    elif isinstance(mods, dict):
        print("mirror_modules_count=", len(mods))
else:
    print("modulesMirror=", str(mirror)[:500])

# test_context files in runtime / mirror
hits = []
for base in [RT, os.path.join(RT, "modules")]:
    for dirpath, _dirnames, filenames in os.walk(base):
        for name in filenames:
            if name.startswith("test_context_") and name.endswith(".py"):
                hits.append(os.path.join(dirpath, name))
print("runtime_test_context_hits=", len(hits))
for h in hits[:10]:
    print("  ", h)

# session files hash compare
for rel in ["execution.py", "model_runner.py", "provider_runner_pool.py"]:
    src = os.path.join(ROOT, "modules", "模块i_EurekaProkaryon", "session", rel)
    rt = os.path.join(RT, "modules", "模块i_EurekaProkaryon", "session", rel)
    print(rel, "src=", sha(src), "rt=", sha(rt), "same=", sha(src) == sha(rt))

# dist / setup
dist = os.path.join(CHERRY, "dist")
print("dist_exists=", os.path.isdir(dist))
if os.path.isdir(dist):
    entries = os.listdir(dist)
    print("dist_entries=", entries)
setup_hits = []
for base in [ROOT, CHERRY]:
    if not os.path.isdir(base):
        continue
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = [d for d in dirnames if d not in ("node_modules", ".git", "target", "resources")]
        for name in filenames:
            if name.lower().endswith(".exe") and "setup" in name.lower():
                setup_hits.append(os.path.join(dirpath, name))
print("setup_exe_hits=", len(setup_hits))
for h in setup_hits[:10]:
    print("  ", h)

pkg = os.path.join(CHERRY, "package.json")
with open(pkg, "r", encoding="utf-8") as fh:
    pdata = json.load(fh)
print("package_version=", pdata.get("version"))

# openapi spec candidates
for cand in [
    os.path.join(CHERRY, "src", "openapi.json"),
    os.path.join(CHERRY, "openapi.json"),
    os.path.join(CHERRY, "src", "main", "openapi.json"),
]:
    if os.path.isfile(cand):
        print("openapi_candidate=", cand, info(cand))
with open(pkg, "r", encoding="utf-8") as fh:
    scripts = json.load(fh).get("scripts", {})
print("openapi_scripts=", {k: v for k, v in scripts.items() if "openapi" in k.lower()})
