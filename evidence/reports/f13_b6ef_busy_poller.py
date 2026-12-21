# -*- coding: utf-8 -*-
"""govexec v2r2 并行 busy 观测：每 2s 采桥接 busy 全集（重叠窗证据）。"""
import json
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")
import urllib.request


def _get(url, timeout=3):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception as e:  # noqa: BLE001
        return {"err": f"{type(e).__name__}"}


def main():
    out = []
    t0 = time.time()
    deadline = t0 + 150
    while time.time() < deadline:
        out.append({"t": round(time.time() - t0, 1),
                    "ts": time.strftime("%H:%M:%S"),
                    "busy": _get("http://127.0.0.1:8770/api/session/status")})
        time.sleep(2)
    with open(r"d:\eureka_agent\sandbox\b6ef_govexec_v2r2_busy_poll.jsonl", "w",
              encoding="utf-8") as f:
        for row in out:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print("samples:", len(out))


if __name__ == "__main__":
    main()
