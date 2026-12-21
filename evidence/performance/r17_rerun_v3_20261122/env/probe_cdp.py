# -*- coding: utf-8 -*-
"""CDP + process-load probe for the R17-RERUN-V3 dev-70 restart (READ-ONLY).

Probes are run BEFORE any restart action and again AFTER readiness, so the
before/after pair is a proper 变因对照 (variable-isolation contrast) instead of
a conclusion drawn from a single sample.

Modes:
  before -> env/10_restart_before.json
  after  -> env/12_cdp_after.json

Nothing here starts/stops/kills; it only reads ports, HTTP and psutil metrics.
"""
from __future__ import annotations

import json
import os
import pathlib
import statistics
import sys
import time
import urllib.request

import psutil

ROOT = pathlib.Path(r"D:\eureka_agent")
ENV = ROOT / "test_reports" / "r17_rerun_v3_20261122" / "env"
RUNTIME_PORTS = ROOT / "test_reports" / "runtime_ports_dev-70.json"
CDP_PORT = 9403
ROUNDS = 3
TIMEOUT = 5.0
DEV_PORTS = (5243, 9403, 23403, 23404, 8781, 23342)
SHARED = (23336, 8770, 8779, 23333)
PROTECTED = (8788, 23349, 9410, 5250, 5232, 9392, 23392, 23407)

_no_proxy = os.environ.get("NO_PROXY") or ""
for _h in ("127.0.0.1", "localhost"):
    if _h not in _no_proxy:
        _no_proxy = (_no_proxy + "," + _h) if _no_proxy else _h
os.environ["NO_PROXY"] = _no_proxy


def avail_mb():
    return int(psutil.virtual_memory().available / (1024 * 1024))


def listen_map():
    out = {}
    for c in psutil.net_connections(kind="inet"):
        if c.status == psutil.CONN_LISTEN and c.laddr and c.pid:
            out.setdefault(int(c.laddr.port), set()).add(int(c.pid))
    return {k: sorted(v) for k, v in out.items()}


def http_get(url, timeout=TIMEOUT):
    t0 = time.monotonic()
    try:
        req = urllib.request.Request(url, headers={"Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            code = int(resp.status)
        try:
            body = json.loads(raw.decode("utf-8", "replace"))
        except Exception:  # noqa: BLE001
            body = None
        return {"url": url, "code": code, "ok": 200 <= code < 300,
                "ms": round((time.monotonic() - t0) * 1000, 1),
                "body_kind": ("list[%d]" % len(body)) if isinstance(body, list)
                else ("object" if isinstance(body, dict) else "unparsed"),
                "body": body}
    except Exception as exc:  # noqa: BLE001
        return {"url": url, "code": None, "ok": False,
                "ms": round((time.monotonic() - t0) * 1000, 1),
                "error": "%s:%s" % (type(exc).__name__, str(exc)[:120]), "body": None}


def rounds(fn, n=ROUNDS, gap_s=0.8):
    out = []
    for i in range(n):
        out.append(fn())
        if i + 1 < n:
            time.sleep(gap_s)
    return out


def electron_tree():
    rp_pid = None
    try:
        rp = json.loads(RUNTIME_PORTS.read_text(encoding="utf-8"))
        rp_pid = rp.get("pid")
    except Exception:  # noqa: BLE001
        pass
    if not isinstance(rp_pid, int):
        return {"root_pid": None, "procs": [], "error": "runtime_ports_pid_missing"}
    try:
        root = psutil.Process(rp_pid)
        procs = [root] + root.children(recursive=True)
    except Exception as exc:  # noqa: BLE001
        return {"root_pid": rp_pid, "procs": [], "error": type(exc).__name__}
    for p in procs:
        try:
            p.cpu_percent(None)
        except Exception:  # noqa: BLE001
            pass
    time.sleep(1.0)
    rows = []
    for p in procs:
        try:
            cmd = " ".join(p.cmdline())
            kind = "main"
            for flag in ("--type=renderer", "--type=gpu-process", "--type=utility",
                         "--type=zygote", "--type=crashpad-handler"):
                if flag in cmd:
                    kind = flag.split("=")[-1]
                    break
            rows.append({"pid": p.pid, "name": p.name(), "kind": kind,
                         "cpu_pct": round(p.cpu_percent(None) or 0.0, 1),
                         "rss_mb": round((p.memory_info().rss or 0) / (1024 * 1024), 1),
                         "status": p.status()})
        except Exception:  # noqa: BLE001
            continue
    rend = [r for r in rows if r["kind"] == "renderer"]
    return {
        "root_pid": rp_pid,
        "proc_count": len(rows),
        "renderer_count": len(rend),
        "renderer_cpu_pct_sum": round(sum(r["cpu_pct"] for r in rend), 1),
        "renderer_rss_mb_sum": round(sum(r["rss_mb"] for r in rend), 1),
        "tree_cpu_pct_sum": round(sum(r["cpu_pct"] for r in rows), 1),
        "tree_rss_mb_sum": round(sum(r["rss_mb"] for r in rows), 1),
        "procs": rows,
    }


def snapshot(tag):
    lm = listen_map()
    ver = rounds(lambda: http_get("http://127.0.0.1:%d/json/version" % CDP_PORT))
    lst = rounds(lambda: http_get("http://127.0.0.1:%d/json" % CDP_PORT))
    ok_ver = [r["ok"] for r in ver]
    ok_lst = [r["ok"] for r in lst]
    return {
        "tag": tag,
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "avail_mb": avail_mb(),
        "runtime_ports": (json.loads(RUNTIME_PORTS.read_text(encoding="utf-8"))
                          if RUNTIME_PORTS.is_file() else None),
        "port_owners": {
            "dev70": {str(p): lm.get(p, []) for p in DEV_PORTS},
            "shared": {str(p): lm.get(p, []) for p in SHARED},
            "protected_others": {str(p): lm.get(p, []) for p in PROTECTED},
        },
        "cdp_json_version": {"rounds": ver, "ok_count": sum(ok_ver), "n": len(ver),
                             "all_ok": all(ok_ver)},
        "cdp_json": {"rounds": lst, "ok_count": sum(ok_lst), "n": len(lst),
                     "all_ok": all(ok_lst)},
        "latency_ms": {
            "json_version": [r["ms"] for r in ver],
            "json": [r["ms"] for r in lst],
            "json_version_median": round(statistics.median([r["ms"] for r in ver]), 1),
            "json_median": round(statistics.median([r["ms"] for r in lst]), 1),
        },
        "electron_tree": electron_tree(),
        "probe_discipline": {
            "timeout_s": TIMEOUT, "rounds": ROUNDS,
            "interpretation_rule": "a timeout is an observation, not a verdict; "
                                   "product judgement needs the before/after pair",
        },
    }


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "before"
    out = snapshot(mode)
    name = {"before": "10_restart_before.json", "after": "12_cdp_after.json"}[mode]
    path = ENV / name
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"out": str(path),
                      "json_version": "%d/%d" % (out["cdp_json_version"]["ok_count"],
                                                 out["cdp_json_version"]["n"]),
                      "json": "%d/%d" % (out["cdp_json"]["ok_count"],
                                         out["cdp_json"]["n"]),
                      "lat_ver_ms": out["latency_ms"]["json_version"],
                      "lat_json_ms": out["latency_ms"]["json"],
                      "renderer_cpu": out["electron_tree"].get("renderer_cpu_pct_sum"),
                      "tree_rss_mb": out["electron_tree"].get("tree_rss_mb_sum"),
                      "avail_mb": out["avail_mb"]}, ensure_ascii=False))
