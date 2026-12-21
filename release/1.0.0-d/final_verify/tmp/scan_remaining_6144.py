# -*- coding: utf-8 -*-
import json, os, re
from pathlib import Path

ROOT = Path(r"D:\eureka_agent")
WIN = ROOT / "cherry-studio-v1.9" / "dist" / "win-unpacked"
RT = WIN / "resources" / "runtime" / "modules"
FV = ROOT / "test_reports" / "release_1_0_0_d" / "final_verify"
pats = ["6144", "spawnGateMb", "RESOURCE_GATE_MB", "RESOURCE_WARN_MB", "MIN_AVAIL_MB", "DEFAULT_MIN_AVAIL_MB",
        "min_avail_mb", "RESOURCE_POLICY_VERSION", "resourcePolicyVersion", "--replace-stale-policy", "legacy_guard_stop_failed"]

hits = {}
for base_name in ["modules", "src"]:
    base = RT if base_name == "modules" else ROOT / "cherry-studio-v1.9" / "src"
    exts = {".py", ".ts", ".tsx", ".js", ".mjs", ".json", ".md"}
    for p in base.rglob("*"):
        if not p.is_file() or p.suffix.lower() not in exts:
            continue
        try:
            if p.stat().st_size > 3_000_000:
                continue
            t = p.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        lines_hit = []
        for i, ln in enumerate(t.splitlines(), 1):
            for pat in pats:
                if pat in ln:
                    lines_hit.append({"line": i, "pat": pat, "text": ln.strip()[:240]})
                    break
        if lines_hit:
            rel = str(p.relative_to(base))
            hits[base_name + "/" + rel] = lines_hit[:60]

# raw scans of bundles
def raw_scan(path, pats):
    data = Path(path).read_bytes()
    out = {}
    for pat in pats:
        b = pat.encode("utf-8")
        out[pat] = data.count(b)
    return out

raw_targets = {
    "app.asar": WIN / "resources" / "app.asar",
    "out/main/index.js": ROOT / "cherry-studio-v1.9" / "out" / "main" / "index.js",
}
raw = {}
for name, path in raw_targets.items():
    if path.exists():
        raw[name] = raw_scan(path, ["6144", "RESOURCE_GATE_MB", "RESOURCE_WARN_MB", "spawnGateMb", "MIN_AVAIL_MB",
                                    "RESOURCE_POLICY_VERSION", "--replace-stale-policy", "resource_tight", "3072"])

# NSIS source 8GB text
nsis = ROOT / "cherry-studio-v1.9" / "build" / "nsis-installer.nsh"
nsis_text = nsis.read_text(encoding="utf-8", errors="replace") if nsis.exists() else ""
nsis_hits = [{"line": i, "text": ln.strip()[:200]} for i, ln in enumerate(nsis_text.splitlines(), 1) if "8GB" in ln or "8 GB" in ln]

out = {"runtime_and_src_hits": hits, "raw_bundle_counts": raw,
       "nsis_8gb_lines": nsis_hits,
       "nsis_path": str(nsis), "nsis_exists": nsis.exists()}
(FV / "remaining_6144_scan.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
for k, v in hits.items():
    print("====", k)
    for h in v[:40]:
        print(f"  {h['line']}: {h['text']}")
print("RAW", json.dumps(raw, ensure_ascii=False, indent=2))
print("NSIS_8GB", json.dumps(nsis_hits, ensure_ascii=False))
