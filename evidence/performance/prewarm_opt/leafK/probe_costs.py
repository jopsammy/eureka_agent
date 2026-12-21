# -*- coding: utf-8 -*-
"""Leaf K 冷启链成本探针（只读、无 spawn、无 bind、无网络）。

用法：
    python probe_costs.py            # 汇总：bridge 导入 / kernel session 导入 / shard_worker 导入 / httpx client 构造
    python probe_costs.py --child <kind>   # 子进程内部：按 kind 做一次导入并打印 JSON

设计：
- 每个模块导入在**全新子进程**中测（避免 A 模块预热影响 B 模块的 import 时间）。
- 子进程通过 env 传模块名（避免 PowerShell 中文 argv 编码损坏）。
- HTTP client 构造走 adapter 的真实 profile 规格（default + terminal_replay），只构造不联网。
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time

NO_WINDOW = 0x08000000 if os.name == "nt" else 0
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
MODULES = os.path.join(ROOT, "modules")

# kind -> (dotted module, cwd, extra PYTHONPATH)
TARGETS = {
    "bridge": ("模块0_核适配层.u0_http_bridge", ROOT, []),
    "adapter": ("模块0_核适配层.u0_kernel_adapter", ROOT, []),
    "shard_worker": ("aep.shard_worker", os.path.join(MODULES, "模块i_EurekaProkaryon"),
                     [os.path.join(MODULES, "模块i_EurekaProkaryon")]),
    "kernel_server": ("server", os.path.join(MODULES, "模块i_EurekaProkaryon", "session"),
                      [os.path.join(MODULES, "模块i_EurekaProkaryon", "session"),
                       os.path.join(MODULES, "模块i_EurekaProkaryon", "aep"),
                       MODULES]),
}


def child(kind: str) -> int:
    import importlib
    t = time.perf_counter()
    try:
        importlib.import_module(kind and TARGETS[kind][0])
        err = None
    except Exception as exc:  # noqa: BLE001
        err = "%s: %s" % (type(exc).__name__, exc)
    elapsed = time.perf_counter() - t
    print("@@RESULT@@" + json.dumps({"kind": kind, "import_s": round(elapsed, 4), "error": err}))
    return 0


def probe_import(kind: str) -> dict:
    mod, cwd, extra = TARGETS[kind]
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    env["PYTHONPATH"] = os.pathsep.join([MODULES] + extra)
    env["PROBE_KIND"] = kind
    p = subprocess.run(
        [sys.executable, os.path.abspath(__file__), "--child", kind],
        cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8",
        errors="replace", timeout=120, creationflags=NO_WINDOW,
    )
    for line in (p.stdout or "").splitlines():
        if line.startswith("@@RESULT@@"):
            return json.loads(line[len("@@RESULT@@"):])
    return {"kind": kind, "import_s": None, "error": "no_result rc=%s tail=%s" % (
        p.returncode, (p.stderr or "")[-300:])}


def probe_httpx_clients() -> dict:
    """真实构造 adapter 的两个预热 profile（default + terminal_replay），只构造不联网。"""
    import asyncio

    sys.path.insert(0, MODULES)
    try:
        import importlib
        ad = importlib.import_module("模块0_核适配层.u0_kernel_adapter")
        specs = [
            ("default", ad.REQUEST_TIMEOUT, ad.KERNEL_HTTP_LIMITS),
            ("terminal_replay", ad._TERMINAL_REPLAY_TIMEOUT, ad.KERNEL_HTTP_LIMITS),
        ]
        out = {}
        total = 0.0

        async def _run():
            nonlocal total
            for name, timeout, limits in specs:
                t = time.perf_counter()
                cli = ad._get_shared_client(timeout, limits)
                dt = time.perf_counter() - t
                out[name] = round(dt, 4)
                total += dt
                try:
                    await cli.aclose()
                except Exception:  # noqa: BLE001
                    pass

        asyncio.run(_run())
        return {"profiles_s": out, "total_s": round(total, 4), "error": None}
    except Exception as exc:  # noqa: BLE001
        return {"profiles_s": {}, "total_s": None, "error": "%s: %s" % (type(exc).__name__, exc)}


def main(argv) -> int:
    if len(argv) >= 2 and argv[0] == "--child":
        return child(argv[1])
    result = {
        "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        "python": sys.version.split()[0],
        "imports": {k: probe_import(k) for k in TARGETS},
        "httpx": probe_httpx_clients(),
    }
    outp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "costs_result.json")
    with open(outp, "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    print("WROTE:", outp)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
