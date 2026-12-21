# -*- coding: utf-8 -*-
"""V2 独立复核：生产桥 8770 只读/健康 + 极简 U6 信号路由在线验证。

约束（严格遵守任务）：
- 只读健康检查：GET /healthz、GET /api/capability/semantics。
- 新路由验证：**最多 1 次无令牌 403 + 1 次合法注入**；合法注入只用**假 session_id**，
  绝不触碰真实会话；任何额外 POST 一律不发。
- 不启动 dev / 不重启共享核/桥 / 不改任何产品码。
- 代码级时间墙：单请求 socket timeout=10s；整体 hard deadline=60s；
  每步前检查 deadline；资源自检（avail>=6144MB）；finally 报告清理。

运行：仅经 F40 唯一入口
  test_reports/_harness/test_entry_adapter.py --script <本文件> --script-arg --out --script-arg <json>
"""

from __future__ import annotations

import ctypes
import json
import os
import sys
import time
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8770"
SIDECAR = r"D:\eureka_agent\modules\模块0_核适配层\data\logs\bridge_instance.json"
# 明显假会话 id，绝不可能是真实会话。
FAKE_SESSION = "ses_f35v2probe_do_not_use_20261109"

SINGLE_TIMEOUT_S = 10.0
HARD_DEADLINE_S = 60.0
T0 = time.monotonic()
checks: list[dict] = []


def elapsed() -> float:
    return time.monotonic() - T0


def deadline_guard() -> None:
    if elapsed() > HARD_DEADLINE_S:
        raise RuntimeError("hard_deadline_exceeded %.1fs > %.1fs" % (elapsed(), HARD_DEADLINE_S))


def avail_mb() -> int | None:
    try:
        class MEMSTATUS(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]

        st = MEMSTATUS()
        st.dwLength = ctypes.sizeof(MEMSTATUS)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st))
        return int(st.ullAvailPhys // (1024 * 1024))
    except Exception:
        return None


def http(method: str, url: str, body: dict | None = None, headers: dict | None = None) -> dict:
    deadline_guard()
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    if body is not None:
        req.add_header("Content-Type", "application/json")
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    try:
        with urllib.request.urlopen(req, timeout=SINGLE_TIMEOUT_S) as resp:
            raw = resp.read().decode("utf-8", "replace")
            return {"status": resp.status, "body": raw[:2000], "error": None}
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", "replace")
        return {"status": exc.code, "body": raw[:2000], "error": None}
    except Exception as exc:  # noqa: BLE001
        return {"status": None, "body": "", "error": "%s: %s" % (type(exc).__name__, exc)}


def record(name: str, ok: bool, **detail) -> None:
    checks.append({"name": name, "ok": bool(ok), **detail})


def main() -> int:
    out_path = None
    argv = sys.argv[1:]
    if "--out" in argv:
        i = argv.index("--out")
        if i + 1 < len(argv):
            out_path = argv[i + 1]

    result: dict = {
        "kind": "prod_bridge_u6_signal_probe",
        "base": BASE,
        "fake_session": FAKE_SESSION,
        "single_timeout_s": SINGLE_TIMEOUT_S,
        "hard_deadline_s": HARD_DEADLINE_S,
        "checks": checks,
    }

    # 资源自检（F40 §4.13 v46）
    am = avail_mb()
    result["avail_mb"] = am
    resource_ok = am is None or am >= 6144
    record("resource_avail_floor", resource_ok, avail_mb=am, floor=6144)
    if not resource_ok:
        result["verdict"] = "BLOCKED(resource)"
        _write(out_path, result)
        print(json.dumps(result, ensure_ascii=False))
        return 0

    # sidecar（实例归属自检）
    try:
        with open(SIDECAR, "r", encoding="utf-8") as fh:
            sidecar = json.load(fh)
        record("sidecar_read", True, pid=sidecar.get("pid"), port=sidecar.get("bridgePort"))
    except Exception as exc:  # noqa: BLE001
        sidecar = {}
        record("sidecar_read", False, error=str(exc))

    # 1) GET /healthz
    hz = http("GET", BASE + "/healthz")
    hz_ok = hz["status"] == 200
    hz_data = {}
    if hz_ok:
        try:
            hz_data = json.loads(hz["body"]).get("data", {})
        except Exception:
            hz_ok = False
    pid_match = bool(sidecar) and hz_data.get("pid") == sidecar.get("pid")
    record(
        "healthz_200",
        hz_ok,
        status=hz["status"],
        pid=hz_data.get("pid"),
        sidecar_pid=sidecar.get("pid"),
        pid_match=pid_match,
        uptime_ms=hz_data.get("uptimeMs"),
        kernel_base=hz_data.get("kernelBaseUrl"),
        error=hz["error"],
    )

    # 2) GET /api/capability/semantics
    sem = http("GET", BASE + "/api/capability/semantics")
    sem_ok = sem["status"] == 200 and '"capabilities"' in sem["body"]
    record("capability_semantics_200", sem_ok, status=sem["status"], error=sem["error"])

    # 3) 无令牌 403（证明新路由已加载 + 鉴权门生效；无副作用）
    no_token = http(
        "POST",
        BASE + "/api/u6/signal",
        body={
            "signal_id": "f35v2-probe-notoken:%s:0" % FAKE_SESSION,
            "signal_type": "notification",
            "session_id": FAKE_SESSION,
            "payload": {"kind": "root_pacing", "attempt": 1, "root_session_id": FAKE_SESSION},
        },
        headers=None,
    )
    record("no_token_403", no_token["status"] == 403, status=no_token["status"], error=no_token["error"])

    # 4) 合法注入（唯一 1 次；假 session_id；白名单 root_pacing）
    token = None
    token_path = sidecar.get("modeControlTokenPath") if sidecar else None
    if isinstance(token_path, str) and token_path:
        try:
            with open(token_path, "r", encoding="utf-8") as fh:
                token = fh.read().strip() or None
        except Exception:
            token = None
    record("mode_token_read", bool(token), token_present=bool(token))

    if token:
        legal = http(
            "POST",
            BASE + "/api/u6/signal",
            body={
                "signal_id": "f35v2-probe-legal:%s:1:%d" % (FAKE_SESSION, int(time.time() * 1000)),
                "signal_type": "notification",
                "level": "L2",
                "session_id": FAKE_SESSION,
                "parent_session_id": None,
                "payload": {"kind": "root_pacing", "attempt": 1, "root_session_id": FAKE_SESSION},
                "created_at": "2026-11-09T04:00:00+00:00",
            },
            headers={"X-Eureka-Mode-Token": token},
        )
        delivered = False
        if legal["status"] == 200:
            try:
                delivered = json.loads(legal["body"]).get("data", {}).get("delivered") is True
            except Exception:
                delivered = False
        record("legal_injection_200_delivered", legal["status"] == 200 and delivered,
               status=legal["status"], delivered=delivered, error=legal["error"])
    else:
        record("legal_injection_200_delivered", False, status=None, reason="token_unavailable")

    ok = all(c["ok"] for c in checks)
    result["verdict"] = "PASS" if ok else "FAIL"
    result["elapsed_s"] = round(elapsed(), 3)
    result["cleanup"] = "no_child_processes_spawned; urllib connections closed by context managers"
    _write(out_path, result)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if ok else 1


def _write(out_path: str | None, result: dict) -> None:
    if not out_path:
        return
    try:
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as fh:
            json.dump(result, fh, ensure_ascii=False, indent=2)
    except Exception as exc:  # noqa: BLE001
        print("write_result_error: %s" % exc, file=sys.stderr)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:  # noqa: BLE001
        print("probe_fatal: %s: %s" % (type(exc).__name__, exc), file=sys.stderr)
        sys.exit(3)
