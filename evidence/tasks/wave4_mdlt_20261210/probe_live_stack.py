# -*- coding: utf-8 -*-
"""wave-4B · 只读活栈探针（不重启 / 不 kill / 不注入）。

目的：为 MDLT P0 预检提供「当前运行栈是否已加载新码（activation 握手字段）」的第一手只读证据。
只发只读 GET，不写任何东西。目标口：核 23336 / 桥 8770（当前运行栈）。

判定：/healthz 是否含 contract_version / contracts / build（R6 新码标志）。
输出：stdout JSON（供 test_reports/wave4_mdlt_20261210/ 存档）。
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request

TARGETS = [
    ("kernel", "http://127.0.0.1:23336/healthz"),
    ("bridge", "http://127.0.0.1:8770/healthz"),
]


def probe(name: str, url: str) -> dict:
    out = {"name": name, "url": url, "status": None, "error": None,
           "keys": None, "contract_version": None,
           "has_contracts": None, "has_build": None, "has_kernel_handshake": None}
    resp = None
    try:
        req = urllib.request.Request(url, method="GET")
        resp = urllib.request.urlopen(req, timeout=4)
        out["status"] = int(getattr(resp, "status", 0) or 0)
        body = resp.read().decode("utf-8", "replace")
        try:
            payload = json.loads(body)
        except Exception:
            payload = None
        if isinstance(payload, dict):
            out["keys"] = sorted(payload.keys())
            out["contract_version"] = payload.get("contract_version")
            out["has_contracts"] = "contracts" in payload
            out["has_build"] = "build" in payload
            out["has_kernel_handshake"] = "kernel_handshake" in payload
    except urllib.error.HTTPError as exc:
        out["status"] = int(getattr(exc, "code", 0) or 0)
        out["error"] = "HTTPError"
        try:
            exc.close()
        except Exception:
            pass
    except Exception as exc:  # noqa: BLE001
        out["error"] = type(exc).__name__
    finally:
        if resp is not None:
            try:
                resp.close()
            except Exception:
                pass
    return out


def main() -> None:
    results = [probe(name, url) for name, url in TARGETS]
    new_code = all(
        r["status"] == 200 and r["has_build"] and r["contract_version"]
        for r in results
    )
    print(json.dumps(
        {"targets": results, "new_code_loaded": new_code,
         "interpretation": (
             "新码已加载（activation 字段可见）" if new_code
             else "旧码运行栈：/healthz 缺 contract_version/build（R6 未加载），live P1-P3 需人类重启后再跑"
         )},
        ensure_ascii=False, indent=2,
    ))


if __name__ == "__main__":
    main()
