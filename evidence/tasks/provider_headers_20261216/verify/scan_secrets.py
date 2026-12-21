"""Scan evidence directories for the real loaded opencode-go key without printing/writing it."""
from __future__ import annotations

import json
import os
from pathlib import Path

ROOT = Path(r"D:\eureka_agent")
BASE = ROOT / "test_reports" / "provider_headers_20261216"
TARGETS = {
    "verify": BASE / "verify",
    "leaf_a": BASE / "leaf_a",
    "leaf_b": BASE / "leaf_b",
    "group_lead_verify": BASE / "group_lead_verify",
}
AUTH_PATH = Path(os.path.expanduser("~/.local/share/opencode/auth.json"))
OUT = BASE / "verify" / "secret_scan_result.json"


def load_secret() -> str:
    try:
        data = json.loads(AUTH_PATH.read_text(encoding="utf-8"))
    except Exception:
        return ""
    entry = data.get("opencode-go") if isinstance(data, dict) else None
    if isinstance(entry, dict) and isinstance(entry.get("key"), str):
        return entry["key"].strip()
    return ""


secret = load_secret()
result = {
    "key_loaded": bool(secret),
    "targets": {},
}
needle = secret.encode("utf-8") if secret else b""
for label, root in TARGETS.items():
    scanned = 0
    hits = []
    if root.exists():
        for dp, _dirs, files in os.walk(root):
            for fn in files:
                fp = Path(dp) / fn
                try:
                    raw = fp.read_bytes()
                except OSError:
                    continue
                scanned += 1
                if needle and needle in raw:
                    hits.append(str(fp.relative_to(BASE)))
    result["targets"][label] = {
        "path": str(root),
        "scanned_files": scanned,
        "secret_hits": len(hits),
        "hit_files": hits,
    }
OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(result, ensure_ascii=False, indent=2))
