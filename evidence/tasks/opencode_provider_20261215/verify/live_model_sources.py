"""Independent fetch of opencode model lists and comparison with hardcoded arrays.

Read-only; no key needed. Prints JSON summary only. Code-level wall via socket timeout.
"""
from __future__ import annotations

import json
import os
import re
import urllib.request

ROOT = r"D:\eureka_agent"
DEFAULT_TS = os.path.join(ROOT, "modules", "模块i_EurekaProkaryon", "session")
# avoid importing product modules unnecessarily here
DEFAULT_PATH = os.path.join(ROOT, "cherry-studio-v1.9", "src", "renderer", "src", "config", "models", "default.ts")
UA = "ai-sdk/openai-compatible/1.0.0"
ENDPOINTS = {
    "opencode": "https://opencode.ai/zen/v1/models",
    "opencode-go": "https://opencode.ai/zen/go/v1/models",
}
ARRAYS = {
    "opencode": "OPENCODE_CHAT_MODEL_IDS",
    "opencode-go": "OPENCODE_GO_CHAT_MODEL_IDS",
}


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=25) as resp:
        raw = resp.read()
        return resp.status, json.loads(raw.decode("utf-8"))


def main():
    src = open(DEFAULT_PATH, encoding="utf-8").read()
    out = {"endpoints": {}, "comparison": {}, "ok": True}
    for pid, url in ENDPOINTS.items():
        try:
            status, data = fetch(url)
            items = data.get("data") if isinstance(data, dict) else data
            if not isinstance(items, list):
                items = []
            types = {}
            for it in items:
                if isinstance(it, dict):
                    t = it.get("type")
                    types[t] = types.get(t, 0) + 1
            chat_ids = [it.get("id") for it in items
                        if isinstance(it, dict) and it.get("type") == "chat" and isinstance(it.get("id"), str)]
            m = re.search(rf"const {ARRAYS[pid]} = \[([\s\S]*?)\]", src)
            hard = re.findall(r"'([^']+)'", m.group(1)) if m else []
            live_set, hard_set = set(chat_ids), set(hard)
            out["endpoints"][pid] = {
                "url": url,
                "http_status": status,
                "total": len(items),
                "type_distribution": dict(sorted(types.items(), key=lambda kv: (-kv[1], kv[0]))),
                "chat_count": len(chat_ids),
                "has_deepseek_v4_1_flash": "deepseek-v4.1-flash" in live_set,
            }
            out["comparison"][pid] = {
                "hardcoded_count": len(hard),
                "hardcoded_unique": len(hard_set),
                "live_chat_count": len(live_set),
                "equal_sets": live_set == hard_set,
                "missing_from_hardcoded": sorted(live_set - hard_set)[:20],
                "extra_in_hardcoded": sorted(hard_set - live_set)[:20],
            }
            if live_set != hard_set:
                out["ok"] = False
        except Exception as exc:  # noqa: BLE001
            out["ok"] = False
            out["endpoints"][pid] = {"url": url, "error": f"{type(exc).__name__}: {exc}"}
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
