# -*- coding: utf-8 -*-
"""Independent dynamic probe: new-install missing config + all search keys -> free."""
from __future__ import annotations

import hashlib
import json
import os
import sys
import tempfile
from datetime import datetime

ROOT = r"D:\eureka_agent"
OUT_DIR = os.path.join(ROOT, "test_reports", "release_1_0_0_i", "final_verify")
SESSION_DIR = os.path.join(ROOT, "modules", "模块i_EurekaProkaryon", "session")

# Clean provider-related env before import and probe.
REMOVE_EXACT = [
    "EUREKA_SEARCH_PROVIDER", "EUREKA_FETCH_PROVIDER",
    "EUREKA_DEEPSEEK_API_KEY", "EUREKA_DEEPSEEK_BASE_URL",
    "EUREKA_PROVIDER_KEYS_PATH", "EUREKA_USER_DATA_DIR",
    "EUREKA_PROVIDER_CONTRACT", "EUREKA_PROJECT_ROOT", "EUREKA_INSTANCE_TAG",
    "DEEPSEEK_API_KEY", "EXA_API_KEY", "PARALLEL_API_KEY", "F701_MODEL_BASE",
]
for k in REMOVE_EXACT:
    os.environ.pop(k, None)

empty_root = tempfile.mkdtemp(prefix="search_probe_root_", dir=OUT_DIR)
sys.path.insert(0, SESSION_DIR)
import builtin_tools  # noqa: E402

# Isolate config lookup and provider-key overlay.
builtin_tools.REPO_ROOT = empty_root
builtin_tools.tempfile.gettempdir = lambda: empty_root

# Simulate keys being present.
os.environ["DEEPSEEK_API_KEY"] = "dk"
os.environ["EUREKA_DEEPSEEK_API_KEY"] = "edk"
os.environ["EXA_API_KEY"] = "ek"
os.environ["PARALLEL_API_KEY"] = "pk"

cfg = builtin_tools._load_search_and_files_config()
resolved = builtin_tools._resolve_search_provider()
out = {
    "timestamp": datetime.now().isoformat(timespec="seconds"),
    "isolated_empty_root": empty_root,
    "config_files_is_empty": cfg == {},
    "load_config": cfg,
    "resolve_search_provider": list(resolved),
    "resolved_free": resolved == ("free", None),
    "constants": {
        "FREE_SEARCH_PROVIDER": builtin_tools.FREE_SEARCH_PROVIDER,
        "DEFAULT_SEARCH_PROVIDER": builtin_tools.DEFAULT_SEARCH_PROVIDER,
        "equal": builtin_tools.DEFAULT_SEARCH_PROVIDER == builtin_tools.FREE_SEARCH_PROVIDER == "free",
    },
    "active_env_keys": {k: os.environ.get(k) for k in ["DEEPSEEK_API_KEY", "EUREKA_DEEPSEEK_API_KEY", "EXA_API_KEY", "PARALLEL_API_KEY"]},
    "builtin_tools_source_sha256": hashlib.sha256(open(os.path.join(SESSION_DIR, "builtin_tools.py"), "rb").read()).hexdigest(),
}
out_path = os.path.join(OUT_DIR, "search_probe.json")
with open(out_path, "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=2)
# cleanup empty temp dir (only the one this script created)
try:
    os.rmdir(empty_root)
except OSError:
    pass
print(json.dumps(out, ensure_ascii=False, indent=2))
