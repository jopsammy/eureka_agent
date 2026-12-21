# -*- coding: utf-8 -*-
"""独立验证 E：写面审计 + 部署生效（PID 启动时间 vs 源 mtime）。只读。"""
from __future__ import annotations

import datetime as dt
import json
import os
import sys

PROJ = r"D:\eureka_agent"
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

CUTOFF = dt.datetime(2026, 12, 8, 15, 30, 0)
EXCLUDE_DIRS = {"__pycache__", ".pytest_cache", "data", "node_modules", ".git"}


def mtime(p):
    try:
        return dt.datetime.fromtimestamp(os.path.getmtime(p))
    except OSError:
        return None


def walk_recent(root, cutoff):
    hits = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in EXCLUDE_DIRS]
        for fn in filenames:
            if fn.endswith((".pyc", ".pyo")):
                continue
            p = os.path.join(dirpath, fn)
            t = mtime(p)
            if t and t >= cutoff:
                hits.append({"path": os.path.relpath(p, PROJ), "mtime": t.strftime("%Y-%m-%d %H:%M:%S")})
    hits.sort(key=lambda x: x["mtime"])
    return hits


def stat(path):
    p = os.path.join(PROJ, path)
    t = mtime(p)
    return {"path": path, "exists": os.path.exists(p),
            "mtime": t.strftime("%Y-%m-%d %H:%M:%S") if t else None}


def proc_start(pid):
    try:
        import psutil
        p = psutil.Process(pid)
        return dt.datetime.fromtimestamp(p.create_time()).strftime("%Y-%m-%d %H:%M:%S")
    except Exception as e:
        return f"ERR:{type(e).__name__}"


def main():
    out = {}
    out["recent_modules"] = walk_recent(os.path.join(PROJ, "modules"), CUTOFF)
    out["recent_trae_documents"] = [
        h for h in walk_recent(os.path.join(PROJ, ".trae", "documents"), CUTOFF)
        if "20261208" in os.path.basename(h["path"])
    ]
    out["protected_surfaces"] = [stat(p) for p in (
        "AGENTS.md", "current-note.md", "README.md",
        "public", ".eureka/rules", ".trae/rules",
        "modules/模块0_核适配层/u0_kernel_adapter.py",
        "modules/模块i_EurekaProkaryon/session/router.py",
        "modules/模块0_核适配层/test_20261208_history_user_content_recall.py",
        "modules/模块i_EurekaProkaryon/session/test_20261208_history_readmodel_priority.py",
    )]
    out["processes"] = {
        "kernel_pid_26020_start": proc_start(26020),
        "bridge_pid_21524_start": proc_start(21524),
        "kernel_shard_pid_25260_start": proc_start(25260),
        "b7_pid_32732_start": proc_start(32732),
    }
    out["source_mtimes"] = {
        "u0_kernel_adapter.py": stat("modules/模块0_核适配层/u0_kernel_adapter.py")["mtime"],
        "router.py": stat("modules/模块i_EurekaProkaryon/session/router.py")["mtime"],
    }
    # 部署判据
    def ge(a, b):
        return a is not None and b is not None and a >= b
    out["deployment"] = {
        "kernel_after_router_mtime": ge(out["processes"]["kernel_pid_26020_start"], out["source_mtimes"]["router.py"]),
        "bridge_after_adapter_mtime": ge(out["processes"]["bridge_pid_21524_start"], out["source_mtimes"]["u0_kernel_adapter.py"]),
    }
    path = os.path.join(PROJ, "test_reports", "history_recall_20261208", "verify_E_audit.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    print("WROTE", path)
    print("== recent modules (>=15:30) ==")
    for h in out["recent_modules"]:
        print("  ", h["mtime"], h["path"])
    print("== protected ==")
    for s in out["protected_surfaces"]:
        print("  ", s["mtime"], s["path"], "exists=", s["exists"])
    print("== processes ==", json.dumps(out["processes"], ensure_ascii=False))
    print("== deployment ==", json.dumps(out["deployment"], ensure_ascii=False))


if __name__ == "__main__":
    main()
