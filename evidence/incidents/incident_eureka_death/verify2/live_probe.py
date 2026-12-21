# -*- coding: utf-8 -*-
"""Live shared-stack read-only probe (verify2, re-run 2). GET only, bounded, low load.

Sequential samples + a bounded 10-way concurrent /api/session/status storm with
/healthz measured during and after. Does not restart anything, does not write DB.
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
OUT = os.path.join(HERE, "live_probe.json")

KERNEL = 23336
BRIDGE = 8770


def get(port, path, timeout=10.0):
    t = time.perf_counter()
    req = urllib.request.Request("http://127.0.0.1:%d%s" % (port, path), method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read()
            return {"path": path, "timeout_s": timeout,
                    "ms": round((time.perf_counter() - t) * 1000.0, 2),
                    "status": int(resp.status), "bytes": len(body),
                    "timeout": False, "error": None, "body": body}
    except urllib.error.HTTPError as exc:
        body = exc.read()
        return {"path": path, "timeout_s": timeout,
                "ms": round((time.perf_counter() - t) * 1000.0, 2),
                "status": int(exc.code), "bytes": len(body),
                "timeout": False, "error": "http_error", "body": body}
    except Exception as exc:  # noqa: BLE001
        return {"path": path, "timeout_s": timeout,
                "ms": round((time.perf_counter() - t) * 1000.0, 2),
                "status": None, "bytes": 0, "timeout": True,
                "error": "%s: %s" % (type(exc).__name__, exc), "body": b""}


def strip(r):
    return {k: v for k, v in r.items() if k != "body"}


def parse_json(r):
    try:
        return json.loads(r["body"].decode("utf-8"))
    except Exception:
        return None


def main() -> int:
    result = {"role": "verify2-live-readonly", "collected_at": datetime.now().isoformat(timespec="seconds"),
              "kernel_port": KERNEL, "bridge_port": BRIDGE, "rounds": []}
    endpoints = [
        (KERNEL, "/healthz"),
        (KERNEL, "/session/status"),
        (BRIDGE, "/healthz"),
        (BRIDGE, "/api/session/status"),
        (BRIDGE, "/api/session/active"),
    ]
    for rnd in range(3):
        row = {"round": rnd + 1, "samples": []}
        for port, path in endpoints:
            r = get(port, path, 10.0)
            parsed = parse_json(r)
            rec = strip(r)
            if path in ("/session/status",) and isinstance(parsed, dict):
                rec["n_total"] = len(parsed)
                rec["n_busy"] = sum(1 for v in parsed.values()
                                    if isinstance(v, dict) and v.get("type") == "busy")
            if path == "/api/session/status" and isinstance(parsed, dict):
                data = parsed.get("data")
                rec["data_is_list"] = isinstance(data, list)
                rec["data_len"] = len(data) if isinstance(data, list) else None
            if path == "/api/session/active" and isinstance(parsed, dict):
                rec["data_keys"] = sorted((parsed.get("data") or {}).keys()) if isinstance(parsed.get("data"), dict) else None
            if path == "/healthz" and isinstance(parsed, dict):
                data = parsed.get("data") or {}
                rec["healthz_keys"] = sorted(data.keys())
                if port == BRIDGE:
                    rec["kernel_backend"] = data.get("kernel_backend")
                    rec["b7"] = data.get("b7")
                    rec["kernelChannel"] = data.get("kernelChannel")
                    rec["bridgeCounters"] = data.get("bridgeCounters")
            row["samples"].append(rec)
        result["rounds"].append(row)

    # bounded 10-way concurrency against bridge status
    errs = []
    results = [None] * 10

    def one(i):
        try:
            r = get(BRIDGE, "/api/session/status", 8.0)
            results[i] = strip(r)
        except Exception as exc:  # noqa: BLE001
            errs.append("%s: %s" % (type(exc).__name__, exc))

    t0 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=10) as ex:
        futs = [ex.submit(one, i) for i in range(10)]
        time.sleep(0.15)
        hz_during = get(BRIDGE, "/healthz", 10.0)
        for f in futs:
            f.result()
    storm_elapsed = round((time.perf_counter() - t0) * 1000.0, 2)
    time.sleep(0.3)
    hz_after = get(BRIDGE, "/healthz", 10.0)
    codes = {}
    for r in results:
        if r is None:
            continue
        codes[r["status"]] = codes.get(r["status"], 0) + 1
    result["storm"] = {
        "n": 10,
        "elapsed_ms": storm_elapsed,
        "status_codes": codes,
        "n_504": codes.get(504, 0),
        "n_503": codes.get(503, 0),
        "n_200": codes.get(200, 0),
        "errors": errs,
        "sample_times_ms": [r["ms"] if r else None for r in results],
        "healthz_during": strip(hz_during),
        "healthz_after": strip(hz_after),
    }
    # boundary mtimes
    def mtime(path):
        try:
            return {"path": path, "mtime": datetime.fromtimestamp(os.stat(path).st_mtime).isoformat(timespec="seconds"),
                    "size": os.stat(path).st_size}
        except OSError:
            return {"path": path, "exists": False}

    result["shared_db"] = {
        "truth_eureka.db": mtime(os.path.join(ROOT, "modules", "模块i_EurekaProkaryon", "data", "truth_eureka.db")),
        "cold.db": mtime(os.path.join(ROOT, "modules", "模块i_EurekaProkaryon", "data", "cold.db")),
    }
    newest = []
    cutoff = datetime(2026, 12, 4, 23, 30, 0).timestamp()
    for base, _dirs, files in os.walk(os.path.join(ROOT, "public")):
        for name in files:
            p = os.path.join(base, name)
            try:
                st = os.stat(p)
            except OSError:
                continue
            if st.st_mtime > cutoff:
                newest.append({"path": p, "mtime": datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds")})
    result["public_after_2330"] = newest
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
