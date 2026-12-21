"""Fetch OpenCode Zen / Go model lists (read-only GET, no keys) and dump chat-only summary.

Outputs:
  models_opencode.json      raw response
  models_opencode-go.json   raw response
  models_summary.json       filtered chat-only id/name/group + type distribution
"""
from __future__ import annotations

import json
import os
import urllib.request
from collections import Counter

UA = "ai-sdk/openai-compatible/1.0.0"
OUT_DIR = r"D:\eureka_agent\test_reports\opencode_provider_20261215\leaf_a"
ENDPOINTS = {
    "opencode": "https://opencode.ai/zen/v1/models",
    "opencode-go": "https://opencode.ai/zen/go/v1/models",
}


def fetch(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    summary = {}
    for pid, url in ENDPOINTS.items():
        raw = fetch(url)
        with open(os.path.join(OUT_DIR, f"models_{pid}.json"), "w", encoding="utf-8") as fh:
            json.dump(raw, fh, ensure_ascii=False, indent=2)
        data = raw.get("data", raw if isinstance(raw, list) else [])
        types = Counter(str(item.get("type")) for item in data)
        chat = [item for item in data if item.get("type") == "chat"]
        summary[pid] = {
            "url": url,
            "total": len(data),
            "type_distribution": dict(types),
            "chat_count": len(chat),
            "chat_ids": [item.get("id") for item in chat],
            "has_deepseek_v4_1_flash": any(item.get("id") == "deepseek-v4.1-flash" for item in chat),
        }
    with open(os.path.join(OUT_DIR, "models_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=2)
    print(json.dumps({
        pid: {
            "total": s["total"],
            "types": s["type_distribution"],
            "chat_count": s["chat_count"],
            "has_deepseek_v4_1_flash": s["has_deepseek_v4_1_flash"],
        }
        for pid, s in summary.items()
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
