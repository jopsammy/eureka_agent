import datetime
import hashlib
import json
import os

CH = r"D:\eureka_agent\cherry-studio-v1.9"
EVID = r"D:\eureka_agent\test_reports\packaging_run_20261218"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def info(path):
    if not os.path.exists(path):
        return {"path": path, "status": "MISSING"}
    st = os.stat(path)
    d = {
        "path": path,
        "status": "EXISTS",
        "size": st.st_size,
        "mtime": datetime.datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds"),
    }
    if os.path.isfile(path):
        d["sha256"] = sha256(path)
    return d


res = {}
res["timestamp"] = datetime.datetime.now().isoformat(timespec="seconds")
res["pack_meta"] = json.load(open(os.path.join(EVID, "pack_meta.json"), encoding="utf-8"))

# dist tree
dist = os.path.join(CH, "dist")
dist_entries = []
total = 0
if os.path.exists(dist):
    for dp, dn, fn in os.walk(dist):
        for f in fn:
            fp = os.path.join(dp, f)
            try:
                st = os.stat(fp)
                sz = st.st_size
            except OSError:
                sz = -1
            total += max(sz, 0)
            rel = os.path.relpath(fp, dist)
            entry = {"rel": rel, "size": sz}
            if rel.lower().endswith((".exe", ".7z", ".blockmap", ".yml")):
                try:
                    entry["sha256"] = sha256(fp)
                    entry["mtime"] = datetime.datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds")
                except Exception:
                    pass
            dist_entries.append(entry)
res["dist"] = {
    "exists": os.path.exists(dist),
    "file_count": len(dist_entries),
    "total_bytes": total,
    "entries": sorted(dist_entries, key=lambda x: x["rel"]),
}

# key artifacts
out_idx = os.path.join(CH, "out", "main", "index.js")
res["out_main_index"] = info(out_idx)
if os.path.exists(out_idx):
    with open(out_idx, "rb") as f:
        b = f.read()
    res["out_main_index"]["contains_model_context_overflow"] = b"model_context_overflow" in b

res["openapi_spec"] = info(os.path.join(CH, "src", "main", "apiServer", "generated", "openapi-spec.json"))
res["openapi_spec"]["before_sha256"] = "4efd52f47d8fac9a4389298e63ce5d5342a133f376c3f13a7d6eccdc3a1322ef"

sel1 = os.path.join(CH, "node_modules", "selection-hook", "build", "Release", "selection-hook.node")
sel2 = os.path.join(CH, "node_modules", ".pnpm", "selection-hook@2.0.1", "node_modules", "selection-hook", "build", "Release", "selection-hook.node")
res["selection_hook"] = [info(sel1), info(sel2)]
res["selection_hook"][0]["before_sha256"] = "de79b2b0ae4935f1794aca91b7cab3e37947cdeb13e89e74c12b9b9628658b1c"

tui = os.path.normpath(os.path.join(CH, "..", "modules", "模块16_TUI终端面", "target", "release", "eureka-tui.exe"))
res["tui_exe"] = info(tui)

# staged runtime
rt = os.path.join(CH, "resources", "runtime")
rt_info = {"exists": os.path.exists(rt)}
if os.path.exists(rt):
    n = 0
    b = 0
    for dp, dn, fn in os.walk(rt):
        for f in fn:
            fp = os.path.join(dp, f)
            n += 1
            try:
                b += os.path.getsize(fp)
            except OSError:
                pass
    rt_info["files"] = n
    rt_info["bytes"] = b
    obj = os.path.join(rt, "tui", "eureka-tui.exe") if os.path.exists(os.path.join(rt, "tui", "eureka-tui.exe")) else os.path.join(CH, "resources", "eureka-tui", "eureka-tui.exe")
    rt_info["tui_binary"] = info(obj)
    manifest = os.path.join(rt, "manifest.json")
    rt_info["manifest"] = info(manifest)
    if os.path.exists(manifest):
        try:
            mj = json.load(open(manifest, encoding="utf-8"))
            rt_info["manifest_keys"] = list(mj.keys())
            rt_info["manifest_generatedAt"] = mj.get("generatedAt")
            rt_info["manifest_modulesMirror"] = mj.get("modulesMirror")
            rt_info["manifest_components"] = mj.get("components")
        except Exception as e:
            rt_info["manifest_read_error"] = str(e)
    # runtime module mirror check
    modroot = os.path.join(rt, "modules")
    if os.path.exists(modroot):
        dirs = sorted([d for d in os.listdir(modroot) if os.path.isdir(os.path.join(modroot, d))])
        mfiles = 0
        mbytes = 0
        for dp, dn, fn in os.walk(modroot):
            for f in fn:
                mfiles += 1
                try:
                    mbytes += os.path.getsize(os.path.join(dp, f))
                except OSError:
                    pass
        rt_info["runtime_modules_dir_count"] = len(dirs)
        rt_info["runtime_modules_dirs"] = dirs
        rt_info["runtime_modules_files"] = mfiles
        rt_info["runtime_modules_bytes"] = mbytes
res["staged_runtime"] = rt_info

# provider contract source+staged
pc_out = {}
for label, p in [
    ("source", os.path.normpath(os.path.join(CH, "..", "modules", "模块i_EurekaProkaryon", "contracts", "provider_contract.json"))),
    ("staged", os.path.join(CH, "resources", "runtime", "modules", "模块i_EurekaProkaryon", "contracts", "provider_contract.json")),
]:
    if os.path.exists(p):
        d = json.load(open(p, encoding="utf-8"))
        ctx = d.get("providers", {}).get("deepseek", {}).get("models", {}).get("deepseek-flash", {}).get("limit", {}).get("context")
        pc_out[label] = {"path": p, "sha256": sha256(p), "deepseek_flash_context": ctx, "size": os.path.getsize(p), "mtime": datetime.datetime.fromtimestamp(os.stat(p).st_mtime).isoformat(timespec="seconds")}
    else:
        pc_out[label] = {"path": p, "status": "MISSING"}
res["provider_contract"] = pc_out

# search for installer exe anywhere in dist
setup_like = [e for e in res["dist"]["entries"] if e["rel"].lower().endswith(".exe") and "setup" in e["rel"].lower()]
res["setup_like_entries"] = setup_like

out = os.path.join(EVID, "postpack_evidence.json")
with open(out, "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)

# pretty text summary
lines = []
lines.append(f"postpack evidence @ {res['timestamp']}")
lines.append(f"pack rc={res['pack_meta']['rc']} timed_out={res['pack_meta']['timed_out']} elapsed={res['pack_meta']['elapsed_sec']}s lines={res['pack_meta']['lines']}")
lines.append(f"dist exists={res['dist']['exists']} files={res['dist']['file_count']} total_bytes={res['dist']['total_bytes']}")
for e in res["dist"]["entries"]:
    if not e["rel"].startswith("win-unpacked\\") and not e["rel"].startswith("win-unpacked/"):
        lines.append(f"  DIST {e['rel']} size={e['size']} sha256={e.get('sha256','')} mtime={e.get('mtime','')}")
wun_count = sum(1 for e in res["dist"]["entries"] if e["rel"].startswith("win-unpacked") or e["rel"].startswith("win-unpacked/"))
wun_bytes = sum(e["size"] for e in res["dist"]["entries"] if e["rel"].startswith("win-unpacked") or e["rel"].startswith("win-unpacked/"))
lines.append(f"  win-unpacked entries={wun_count} bytes={wun_bytes}")
lines.append("out/main/index.js: " + json.dumps(res["out_main_index"], ensure_ascii=False))
lines.append("openapi-spec: " + json.dumps(res["openapi_spec"], ensure_ascii=False))
lines.append("selection-hook: " + json.dumps(res["selection_hook"], ensure_ascii=False))
lines.append("tui_exe: " + json.dumps(res["tui_exe"], ensure_ascii=False))
lines.append("staged_runtime: " + json.dumps({k: v for k, v in res["staged_runtime"].items() if k not in ("runtime_modules_dirs",)}, ensure_ascii=False))
lines.append("runtime_modules_dirs: " + json.dumps(res["staged_runtime"].get("runtime_modules_dirs"), ensure_ascii=False))
lines.append("provider_contract: " + json.dumps(res["provider_contract"], ensure_ascii=False))
lines.append("setup_like_entries: " + json.dumps(res["setup_like_entries"], ensure_ascii=False))

txt = os.path.join(EVID, "postpack_evidence.txt")
with open(txt, "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print("\n".join(lines))
print("WROTE", out, txt)
