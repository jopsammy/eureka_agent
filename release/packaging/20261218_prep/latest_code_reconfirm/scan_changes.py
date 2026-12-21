import hashlib
import json
import os
import time
from pathlib import Path

ROOT = Path(r"D:\eureka_agent")
CHERRY = ROOT / "cherry-studio-v1.9"
RUNTIME = CHERRY / "resources" / "runtime"
OUT = ROOT / "test_reports" / "packaging_prep_20261218" / "latest_code_reconfirm"

T_STAGE = time.mktime(time.strptime("2026-12-18 16:03:00", "%Y-%m-%d %H:%M:%S"))
T_PREP = time.mktime(time.strptime("2026-12-18 16:25:00", "%Y-%m-%d %H:%M:%S"))


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def ts(m):
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(m))


def add_recent(store, path, root_lbl):
    st = path.stat()
    if st.st_mtime < T_STAGE:
        return
    rec = {
        "path": str(path),
        "root": root_lbl,
        "size": st.st_size,
        "mtime": ts(st.st_mtime),
        "mtime_epoch": st.st_mtime,
        "sha256": sha256(path),
        "after_stage_16_03": st.st_mtime >= T_STAGE,
        "after_prep_16_25": st.st_mtime >= T_PREP,
    }
    store.append(rec)


def walk_scope(label, base, rel_root, skip_fn):
    files = []
    for dp, dns, fns in os.walk(base):
        d = Path(dp)
        keep = []
        for name in dns:
            full = d / name
            rel = full.relative_to(rel_root).as_posix() if rel_root else full.as_posix()
            if skip_fn(full, rel, True, name):
                continue
            keep.append(name)
        dns[:] = keep
        for fn in fns:
            full = d / fn
            rel = full.relative_to(rel_root).as_posix() if rel_root else full.as_posix()
            if skip_fn(full, rel, False, fn):
                continue
            files.append(full)
    return files


def module_skip(full: Path, rel: str, is_dir: bool, name: str) -> bool:
    parts = Path(rel).parts
    if name in ("__pycache__", ".pytest_cache", "node_modules", ".git") and is_dir:
        return True
    if is_dir and name == "data":
        return True
    if is_dir and name == "target":
        # Only allow 模块16 target/release/eureka-tui.exe (handled separately by direct scan)
        return True
    return False


def cherry_skip(full: Path, rel: str, is_dir: bool, name: str) -> bool:
    if is_dir and name in ("node_modules", ".git", "__pycache__", ".pytest_cache"):
        return True
    return False


def basic_skip(full: Path, rel: str, is_dir: bool, name: str) -> bool:
    if is_dir and name in ("node_modules", ".git", "__pycache__", ".pytest_cache"):
        return True
    return False


def staged_candidates(src: Path):
    cands = []
    if src.is_relative_to(ROOT / "modules"):
        parts = src.relative_to(ROOT / "modules").parts
        cands.append(RUNTIME / "modules" / parts[0] / Path(*parts[1:]))
    elif src.is_relative_to(ROOT / "public"):
        cands.append(RUNTIME / "public" / src.relative_to(ROOT / "public"))
    elif src.is_relative_to(ROOT / ".eureka"):
        parts = src.relative_to(ROOT / ".eureka").parts
        if parts[0] in ("rules", "skills", "agents"):
            cands.append(RUNTIME / "templates" / "eureka" / Path(*parts))
    return cands


results = {
    "generated_at": ts(time.time()),
    "thresholds": {"staging_16_03": ts(T_STAGE), "prep_complete_16_25": ts(T_PREP)},
    "scope_counts": {},
    "recent_after_16_03": [],
    "recent_after_16_25": [],
}

# Cherry specific files + dirs
cherry_roots = []
for direct in [CHERRY / "electron-builder.yml", CHERRY / "package.json"]:
    add_recent(results["recent_after_16_03"], direct, "cherry_root_file")
    results["scope_counts"][str(direct)] = 1
for sub in ["src", "packages", "scripts", "build", "resources/vendor"]:
    base = CHERRY / sub
    if sub == "resources/vendor":
        files = walk_scope("cherry_vendor", base, CHERRY, basic_skip)
    else:
        files = walk_scope("cherry_" + sub, base, CHERRY, cherry_skip)
    results["scope_counts"]["cherry/" + sub] = len(files)
    for f in files:
        add_recent(results["recent_after_16_03"], f, "cherry/" + sub)

# modules (exclude data / pycache / target intermediate; include dist/ui/dist/contracts)
mod_files = walk_scope("modules", ROOT / "modules", ROOT, module_skip)
results["scope_counts"]["modules"] = len(mod_files)
for f in mod_files:
    add_recent(results["recent_after_16_03"], f, "modules")

# TUI release exe explicit (required artifact)
tui_exe = ROOT / "modules" / "模块16_TUI终端面" / "target" / "release" / "eureka-tui.exe"
add_recent(results["recent_after_16_03"], tui_exe, "modules/tui_release_exe")

# .eureka rules/skills/agents, public, cherry vendor
for sub in ["rules", "skills", "agents"]:
    files = walk_scope(".eureka/" + sub, ROOT / ".eureka" / sub, ROOT, basic_skip)
    results["scope_counts"][".eureka/" + sub] = len(files)
    for f in files:
        add_recent(results["recent_after_16_03"], f, ".eureka/" + sub)

pub_files = walk_scope("public", ROOT / "public", ROOT, basic_skip)
results["scope_counts"]["public"] = len(pub_files)
for f in pub_files:
    add_recent(results["recent_after_16_03"], f, "public")

# compare each recent item against staged counterpart
for rec in results["recent_after_16_03"]:
    p = Path(rec["path"])
    comps = []
    for c in staged_candidates(p):
        if c.exists() and c.is_file():
            comps.append({
                "staged_path": str(c),
                "staged_mtime": ts(c.stat().st_mtime),
                "staged_size": c.stat().st_size,
                "staged_sha256": sha256(c),
                "hash_equal_to_staged": sha256(c) == rec["sha256"],
            })
        else:
            comps.append({"staged_path": str(c), "exists": False})
    rec["staged_comparison"] = comps
    if rec["mtime_epoch"] >= T_PREP:
        results["recent_after_16_25"].append(rec)

# Known packaging-prep window changes: try to preserve documented baseline evidence
results["cherry_config_current"] = {}
for p in [CHERRY / "electron-builder.yml", CHERRY / "scripts" / "packaging-preflight.js", CHERRY / "scripts" / "before-pack.js", CHERRY / "package.json"]:
    st = p.stat()
    results["cherry_config_current"][str(p)] = {"size": st.st_size, "mtime": ts(st.st_mtime), "sha256": sha256(p)}

# provider contract explicit
pc_src = ROOT / "modules" / "模块i_EurekaProkaryon" / "contracts" / "provider_contract.json"
pc_staged = RUNTIME / "modules" / "模块i_EurekaProkaryon" / "contracts" / "provider_contract.json"
results["provider_contract"] = {}
for lbl, p in [("source", pc_src), ("staged", pc_staged)]:
    st = p.stat()
    results["provider_contract"][lbl] = {"path": str(p), "size": st.st_size, "mtime": ts(st.st_mtime), "sha256": sha256(p)}
results["provider_contract"]["hash_equal"] = results["provider_contract"]["source"]["sha256"] == results["provider_contract"]["staged"]["sha256"]

# also check runtime files modified after 16:03:30 (potential post-staging content write)
rt_recent = []
for dp, dns, fns in os.walk(RUNTIME):
    dns[:] = [d for d in dns if d not in ("__pycache__",)]
    for fn in fns:
        p = Path(dp) / fn
        try:
            m = p.stat().st_mtime
        except OSError:
            continue
        if m > time.mktime(time.strptime("2026-12-18 16:03:30", "%Y-%m-%d %H:%M:%S")):
            rt_recent.append({"path": str(p.relative_to(RUNTIME)).replace("\\", "/"), "mtime": ts(m), "size": p.stat().st_size})
results["runtime_files_mtime_after_16_03_30"] = rt_recent
results["runtime_files_mtime_after_16_03_30_count"] = len(rt_recent)

(OUT / "scan_changes.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")

lines = []
lines.append("generated_at=" + results["generated_at"])
lines.append("scope_counts=" + json.dumps(results["scope_counts"], ensure_ascii=False))
lines.append("recent_after_16_03=" + str(len(results["recent_after_16_03"])))
for rec in sorted(results["recent_after_16_03"], key=lambda r: -r["mtime_epoch"]):
    lines.append(f"  {rec['mtime']}  {rec['size']:>10}  {rec['sha256'][:16]}  {rec['root']}  {rec['path']}")
    for c in rec.get("staged_comparison", []):
        if c.get("exists") is False:
            lines.append("    staged: MISSING " + c["staged_path"])
        else:
            lines.append(f"    staged: {c['staged_path']} mtime={c['staged_mtime']} hash_equal={c['hash_equal_to_staged']} sha={c['staged_sha256'][:16]}")
lines.append("recent_after_16_25=" + str(len(results["recent_after_16_25"])))
for rec in results["recent_after_16_25"]:
    lines.append(f"  {rec['mtime']}  {rec['sha256'][:16]}  {rec['path']}")
lines.append("provider_contract=" + json.dumps(results["provider_contract"], ensure_ascii=False))
lines.append("runtime_files_mtime_after_16_03_30=" + str(results["runtime_files_mtime_after_16_03_30_count"]))
for r in rt_recent[:50]:
    lines.append("  " + json.dumps(r, ensure_ascii=False))
(OUT / "scan_changes.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))
