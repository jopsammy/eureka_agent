# -*- coding: utf-8 -*-
"""Pre-pack read-only snapshot: openapi spec + key asset/service hashes + env clean list."""
import datetime
import hashlib
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

REPO = r"D:\eureka_agent"
CH = os.path.join(REPO, "cherry-studio-v1.9")
REL = os.path.join(REPO, "test_reports", "release_1_0_0_i")
BUILD = os.path.join(REL, "build")


def sha256(path):
    if not os.path.isfile(path):
        return None
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def info(path):
    if not os.path.isfile(path):
        return {"path": path, "status": "MISSING"}
    st = os.stat(path)
    return {
        "path": path,
        "status": "EXISTS",
        "size": st.st_size,
        "mtime": datetime.datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds"),
        "sha256": sha256(path),
    }


def clean_env():
    prefixes = ("EUREKA_", "XDG_")
    exact = ("PYTHONPATH", "PYTHONHOME", "PYTHONSTARTUP")
    removed = []
    env = os.environ.copy()
    for k in list(env.keys()):
        if k.startswith(prefixes) or k in exact:
            env.pop(k, None)
            removed.append(k)
    return sorted(removed)


res = {
    "timestamp": datetime.datetime.now().isoformat(timespec="seconds"),
    "env_cleaned_keys_currently_present": clean_env(),
    "env_cleaned_rule": ["EUREKA_*", "XDG_*", "PYTHONPATH", "PYTHONHOME", "PYTHONSTARTUP"],
    "openapi_spec_before": info(os.path.join(CH, "src", "main", "apiServer", "generated", "openapi-spec.json")),
    "builtin_tools_source": info(os.path.join(REPO, "modules", "模块i_EurekaProkaryon", "session", "builtin_tools.py")),
    "builtin_tools_staged_current": info(os.path.join(CH, "resources", "runtime", "modules", "模块i_EurekaProkaryon",
                                                     "session", "builtin_tools.py")),
    "runtime_manifest_current": info(os.path.join(CH, "resources", "runtime", "manifest.json")),
    "bash_python": sys.executable,
}
with open(os.path.join(BUILD, "prepack_snapshot.json"), "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=2)
print(json.dumps(res, ensure_ascii=False, indent=2))
