"""Scan for actual auth.json key material in verification/task evidence and changed files.

Prints only hit counts + file paths; never prints key values.
"""
from __future__ import annotations

import json
import os

ROOT = r"D:\eureka_agent"
AUTH = os.path.expanduser("~/.local/share/opencode/auth.json")
data = json.load(open(AUTH, encoding="utf-8"))
keys = []
for name, entry in data.items():
    if isinstance(entry, dict) and isinstance(entry.get("key"), str) and entry["key"].strip():
        keys.append((name, entry["key"].strip()))

# scan task evidence root + changed product files
targets = [os.path.join(ROOT, "test_reports", "opencode_provider_20261215")]
changed = [
    "cherry-studio-v1.9/src/renderer/src/types/provider.ts",
    "cherry-studio-v1.9/src/renderer/src/config/providers.ts",
    "cherry-studio-v1.9/src/renderer/src/config/models/default.ts",
    "cherry-studio-v1.9/src/renderer/src/i18n/label.ts",
    "cherry-studio-v1.9/src/renderer/src/i18n/locales/zh-cn.json",
    "cherry-studio-v1.9/src/renderer/src/i18n/locales/en-us.json",
    "cherry-studio-v1.9/src/renderer/src/i18n/locales/zh-tw.json",
    "cherry-studio-v1.9/src/renderer/src/store/migrate.ts",
    "cherry-studio-v1.9/src/renderer/src/store/index.ts",
    "cherry-studio-v1.9/src/renderer/src/config/__tests__/opencodeProviders.test.ts",
    "cherry-studio-v1.9/src/renderer/src/assets/images/providers/opencode.svg",
    "modules/模块i_EurekaProkaryon/session/model_runner.py",
    "modules/模块i_EurekaProkaryon/session/execution.py",
    "modules/模块i_EurekaProkaryon/session/test_model_runner_opencode_session_header.py",
    "cherry-studio-v1.9/src/main/services/agents/services/__tests__/prokaryonProviderContract.test.ts",
    ".trae/documents/20261215_模块0_opencode内置provider接入.md",
]
for rel in changed:
    targets.append(os.path.join(ROOT, rel.replace("/", os.sep)))

key_bytes = [(name, k.encode("utf-8")) for name, k in keys]
hits = []
files_scanned = 0
bytes_scanned = 0
for start in targets:
    if os.path.isfile(start):
        files = [start]
    else:
        files = []
        for dp, dn, fn in os.walk(start):
            for f in fn:
                files.append(os.path.join(dp, f))
    for p in files:
        try:
            if os.path.getsize(p) > 80 * 1024 * 1024:
                continue
            raw = open(p, "rb").read()
        except OSError:
            continue
        files_scanned += 1
        bytes_scanned += len(raw)
        for name, kb in key_bytes:
            if kb and kb in raw:
                hits.append({"path": os.path.relpath(p, ROOT), "auth_entry": name})
print(json.dumps({
    "auth_entries_with_keys": [n for n, _ in keys],
    "targets_scanned": files_scanned,
    "bytes_scanned": bytes_scanned,
    "secret_hits": len(hits),
    "hit_paths": hits[:20],
}, ensure_ascii=False, indent=2))
