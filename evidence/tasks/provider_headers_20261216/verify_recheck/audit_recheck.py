from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(r"D:\eureka_agent")
PREV = ROOT / "test_reports" / "provider_headers_20261216" / "verify" / "artifact_manifest.json"
THRESHOLD = datetime(2026, 12, 16, 16, 30, 0).timestamp()


def fmt(ts: float) -> str:
    return datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S")


KEY_FILES = [
    ROOT / "cherry-studio-v1.9" / "src" / "main" / "services" / "agents" / "services" / "prokaryonProviderContract.ts",
    ROOT / "cherry-studio-v1.9" / "src" / "main" / "services" / "agents" / "services" / "__tests__" / "prokaryonProviderContract.test.ts",
    ROOT / "cherry-studio-v1.9" / "src" / "main" / "services" / "agents" / "services" / "__tests__" / "prokaryonProviderContract.reasoning.test.ts",
    ROOT / "cherry-studio-v1.9" / "out" / "main" / "index.js",
    ROOT / "modules" / "模块i_EurekaProkaryon" / "session" / "model_runner.py",
    ROOT / "modules" / "模块i_EurekaProkaryon" / "session" / "provider_runner_pool.py",
    ROOT / "modules" / "模块i_EurekaProkaryon" / "session" / "test_model_runner_custom_headers.py",
    ROOT / "modules" / "模块0_核适配层" / "u0_provider_catalog.py",
    ROOT / "modules" / "模块0_核适配层" / "test_u0_provider_catalog.py",
    ROOT / ".trae" / "documents" / "20261216_模块0_Eureka内核自定义请求头透传.md",
]

prev = json.loads(PREV.read_text(encoding="utf-8")) if PREV.exists() else {}
files_out = {}
for f in KEY_FILES:
    st = f.stat()
    h = hashlib.sha256(f.read_bytes()).hexdigest()
    p = prev.get(str(f), {})
    files_out[str(f)] = {
        "size": st.st_size,
        "mtime": fmt(st.st_mtime),
        "sha256": h,
        "prev_sha256": p.get("sha256"),
        "unchanged_since_prev_verify": h == p.get("sha256"),
    }

# Protected paths: any file modified after 16:30?
protected = [
    ROOT / "public",
    ROOT / ".eureka",
    ROOT / ".trae" / "rules",
    ROOT / "AGENTS.md",
    ROOT / "current-note.md",
    ROOT / "modules" / "模块i_EurekaProkaryon" / "contracts" / "provider_contract.json",
    ROOT / "opencode",
]
protected_out = {}
for p in protected:
    recent = []
    latest = None
    latest_path = None
    count = 0
    if p.is_file():
        st = p.stat()
        protected_out[str(p)] = {
            "type": "file", "mtime": fmt(st.st_mtime), "size": st.st_size,
            "recent_after_16_30": int(st.st_mtime > THRESHOLD),
        }
        continue
    if not p.exists():
        protected_out[str(p)] = {"exists": False}
        continue
    for dp, _dirs, files in os.walk(p):
        for fn in files:
            fp = os.path.join(dp, fn)
            try:
                st = os.stat(fp)
            except OSError:
                continue
            count += 1
            if latest is None or st.st_mtime > latest:
                latest = st.st_mtime
                latest_path = fp
            if st.st_mtime > THRESHOLD:
                recent.append((fmt(st.st_mtime), fp))
    recent.sort(reverse=True)
    protected_out[str(p)] = {
        "type": "dir", "file_count": count,
        "latest_mtime": fmt(latest) if latest else None,
        "latest_path": latest_path,
        "recent_count_after_16_30": len(recent),
        "recent_sample": recent[:10],
    }

# Recent files in allowed change areas to compare against expected fix files.
watch = [
    ROOT / "modules" / "模块i_EurekaProkaryon" / "session",
    ROOT / "modules" / "模块0_核适配层",
    ROOT / "cherry-studio-v1.9" / "src" / "main" / "services" / "agents" / "services",
    ROOT / ".trae" / "documents",
]
watch_out = {}
for root in watch:
    recent = []
    for dp, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in ("__pycache__", ".pytest_cache")]
        for fn in files:
            fp = os.path.join(dp, fn)
            try:
                st = os.stat(fp)
            except OSError:
                continue
            if st.st_mtime > THRESHOLD:
                recent.append((fmt(st.st_mtime), fp))
    recent.sort(reverse=True)
    watch_out[str(root)] = {"recent_count_after_16_30": len(recent),
                            "recent": recent[:30]}

# Persisted Cherry provider stores (read-only mtime check).
stores = [
    Path(r"C:\Users\jopsa\AppData\Roaming\EurekaAgent\Local Storage"),
    Path(r"C:\Users\jopsa\AppData\Roaming\EurekaAgent\IndexedDB"),
    Path(r"C:\Users\jopsa\AppData\Roaming\CherryStudio\Local Storage"),
    Path(r"C:\Users\jopsa\AppData\Roaming\CherryStudio\IndexedDB"),
]
store_out = {}
for p in stores:
    latest = 0.0
    latest_path = None
    if p.exists():
        for dp, _dirs, files in os.walk(p):
            for fn in files:
                fp = os.path.join(dp, fn)
                try:
                    st = os.stat(fp)
                except OSError:
                    continue
                if st.st_mtime > latest:
                    latest = st.st_mtime
                    latest_path = fp
    store_out[str(p)] = {"exists": p.exists(),
                         "latest_mtime": fmt(latest) if latest else None,
                         "latest_path": latest_path,
                         "recent_after_16_30": bool(latest > THRESHOLD)}

out = {"generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
       "threshold": fmt(THRESHOLD), "files": files_out,
       "protected": protected_out, "watch": watch_out, "stores": store_out}
(HERE / "audit_recheck_result.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(out, ensure_ascii=False, indent=2))
