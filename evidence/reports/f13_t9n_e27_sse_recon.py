# -*- coding: utf-8 -*-
"""E27 活测辅助：侦察 SSE 事件帧实际格式（text 部分）+ 裁决面板两级展开。"""
import json
import sys
import time
from pathlib import Path

import requests

API = "http://127.0.0.1:23333"
CFG = Path(r"C:\Users\jopsa\AppData\Roaming\cherrystudioDev\api-server-config-cache.json")
AGENT_ID = "agent_1786455138768_4d2dad0c"


def hdr():
    return {"x-api-key": json.loads(CFG.read_text(encoding="utf-8"))["apiKey"],
            "Content-Type": "application/json"}


def main():
    r = requests.post(
        f"{API}/v1/agents/{AGENT_ID}/sessions",
        headers=hdr(),
        json={"name": "E27sse侦察%d" % (int(time.time()) % 100000),
              "model": "deepseek:deepseek-flash",
              "accessible_paths": ["d:\\eureka_agent"]},
        timeout=30,
    )
    sid = r.json()["id"]
    print("session:", sid)
    lines = []
    with requests.post(
        f"{API}/v1/agents/{AGENT_ID}/sessions/{sid}/messages",
        headers=hdr(),
        json={"content": "只回复两个词：收到，明白。"},
        stream=True,
        timeout=(15, 60),
    ) as resp:
        for raw in resp.iter_lines(decode_unicode=True):
            if raw:
                lines.append(raw)
    Path(r"d:\eureka_agent\test_reports\f13_t9n_e27_sse_recon.txt").write_text(
        "\n".join(lines), encoding="utf-8")
    print("event types seen:")
    seen = set()
    for ln in lines:
        if ln.startswith("data:"):
            try:
                evt = json.loads(ln[5:].strip())
                seen.add(str(evt.get("type") or evt.get("event") or list(evt.keys())[:3]))
            except ValueError:
                seen.add("<unparsed>")
    for s in sorted(seen):
        print(" -", s)
    print("total lines:", len(lines))


if __name__ == "__main__":
    main()
