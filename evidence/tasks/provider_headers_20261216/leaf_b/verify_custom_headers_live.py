"""Leaf B 真实验证：provider_contract.headers 端到端透传到 opencode-go。

流程：
1. 从 ``~/.local/share/opencode/auth.json`` 读 ``opencode-go`` key（仅内存持有，不打印/不落盘）；
2. 写临时契约到本目录（``verify_custom_headers_contract.json``），provider ``opencode-go``：
   base_url ``https://opencode.ai/zen/go/v1``、model ``deepseek-v4.1-flash``、
   headers 含 ``x-opencode-session: eureka-custom-<uuid>`` + ``x-eureka-probe: <uuid>``；
3. ``ProviderRunnerPool(contract, env=...)`` resolve → ``runner.chat``；
4. 断言 HTTP 200 + 非空文本；另以 ``_build_request`` 核对请求头确已合并自定义值；
5. 扫描本目录全部文件确认无 key 明文命中（写 ``secret_scan_result.json``）。
护栏：代码级 deadline（watchdog）+ 资源断言（avail>=6144MB / RSS<=1024MB）。
"""
from __future__ import annotations

import ctypes
import json
import os
import sys
import threading
import time
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = r"D:\eureka_agent"
SESSION_DIR = os.path.join(REPO_ROOT, "modules", "模块i_EurekaProkaryon", "session")
if SESSION_DIR not in sys.path:
    sys.path.insert(0, SESSION_DIR)

from model_runner import ModelBlockedError, ModelCallError  # noqa: E402
from provider_runner_pool import ProviderRunnerPool  # noqa: E402

MODEL = "deepseek-v4.1-flash"
GO_BASE = "https://opencode.ai/zen/go/v1"
AUTH_PATH = os.path.expanduser("~/.local/share/opencode/auth.json")
WALL_S = 100.0
AVAIL_FLOOR_MB = 6144.0
RSS_LIMIT_MB = 1024.0


class ResourceGateError(RuntimeError):
    pass


class _MemoryStatusEx(ctypes.Structure):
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


class _ProcessMemoryCounters(ctypes.Structure):
    _fields_ = [
        ("cb", ctypes.c_ulong),
        ("PageFaultCount", ctypes.c_ulong),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t),
    ]


def _avail_mb() -> float:
    status = _MemoryStatusEx()
    status.dwLength = ctypes.sizeof(_MemoryStatusEx)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        raise ResourceGateError("GlobalMemoryStatusEx failed")
    return round(float(status.ullAvailPhys) / (1024 * 1024), 1)


def _rss_mb() -> float:
    counters = _ProcessMemoryCounters()
    counters.cb = ctypes.sizeof(_ProcessMemoryCounters)
    kernel32 = ctypes.windll.kernel32
    psapi = ctypes.windll.psapi
    kernel32.GetCurrentProcess.restype = ctypes.c_void_p
    psapi.GetProcessMemoryInfo.argtypes = [
        ctypes.c_void_p, ctypes.POINTER(_ProcessMemoryCounters), ctypes.c_ulong]
    psapi.GetProcessMemoryInfo.restype = ctypes.c_int
    handle = kernel32.GetCurrentProcess()
    ok = psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb)
    if not ok:
        raise ResourceGateError("GetProcessMemoryInfo failed")
    return round(float(counters.WorkingSetSize) / (1024 * 1024), 1)


def _resource_snapshot() -> dict:
    return {"avail_mb": _avail_mb(), "rss_mb": _rss_mb()}


def _check_resources(snapshot: dict) -> None:
    if snapshot["avail_mb"] < AVAIL_FLOOR_MB:
        raise ResourceGateError(
            f"avail_below_floor:{snapshot['avail_mb']}<{AVAIL_FLOOR_MB}")
    if snapshot["rss_mb"] > RSS_LIMIT_MB:
        raise ResourceGateError(
            f"rss_above_limit:{snapshot['rss_mb']}>{RSS_LIMIT_MB}")


def _redact(text: str, secrets: list[str]) -> str:
    out = str(text)
    for secret in secrets:
        if isinstance(secret, str) and secret:
            out = out.replace(secret, "***")
    return out


def _load_go_key() -> str:
    with open(AUTH_PATH, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    entry = data.get("opencode-go") if isinstance(data, dict) else None
    if isinstance(entry, dict) and isinstance(entry.get("key"), str):
        return entry["key"].strip()
    return ""


def _scan_secrets(secrets: list[str], exclude: set[str]) -> dict:
    hits = []
    scanned = 0
    for dp, _dirs, fns in os.walk(HERE):
        for fn in fns:
            path = os.path.join(dp, fn)
            if os.path.abspath(path) in exclude:
                continue
            scanned += 1
            try:
                data = open(path, "rb").read()
            except Exception:  # noqa: BLE001
                continue
            for secret in secrets:
                if secret and secret.encode("utf-8") in data:
                    hits.append({"file": os.path.relpath(path, HERE)})
    result = {
        "scanned_files": scanned,
        "checked_secret_count": len([s for s in secrets if s]),
        "secret_hits": len(hits),
        "hits": hits,
    }
    out = os.path.join(HERE, "secret_scan_result.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2)
    return result


def _run() -> tuple[dict, int]:
    key = _load_go_key()
    secrets = [key] if key else []
    report: dict = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "model": MODEL,
        "base_url": GO_BASE,
        "key_present": bool(key),
        "resources_start": _resource_snapshot(),
    }
    if not key:
        report["status"] = "BLOCKED"
        report["error_code"] = "auth_json_key_missing"
        return report, 2

    session_header = f"eureka-custom-{uuid.uuid4()}"
    probe_header = f"probe-{uuid.uuid4()}"
    contract_path = os.path.join(HERE, "verify_custom_headers_contract.json")
    contract = {"providers": {
        "opencode-go": {
            "base_url": GO_BASE,
            "api_key_env": "EUREKA_PKEY_OPENCODE_GO",
            "models": {MODEL: MODEL},
            "headers": {
                "x-opencode-session": session_header,
                "x-eureka-probe": probe_header,
            },
        },
    }}
    with open(contract_path, "w", encoding="utf-8") as fh:
        json.dump(contract, fh, ensure_ascii=False, indent=2)

    started = time.monotonic()
    try:
        _check_resources(_resource_snapshot())
        overlay_absent = os.path.join(
            HERE, f"no_keys_overlay_{uuid.uuid4().hex}.json")
        env = {
            "EUREKA_PKEY_OPENCODE_GO": key,
            "EUREKA_PROVIDER_KEYS_PATH": overlay_absent,
            "F701_MODEL_STREAM": "0",
            "F701_MODEL_TIMEOUT_S": "30",
            "F701_MODEL_TTFT_S": "30",
            "F701_MODEL_STREAM_IDLE_S": "30",
        }
        pool = ProviderRunnerPool(contract_path, env=env)
        resolved = pool.resolve("opencode-go", MODEL)
        runner = resolved.runner

        req = runner._build_request({
            "model": MODEL, "messages": [{"role": "user", "content": "x"}],
            "stream": False})
        sent_headers = {k.lower(): v for k, v in req.header_items()}
        headers_applied = (
            sent_headers.get("x-opencode-session") == session_header
            and sent_headers.get("x-eureka-probe") == probe_header
            and sent_headers.get("authorization", "").startswith("Bearer ")
            and "application/json" in sent_headers.get("content-type", "")
        )

        response = runner.chat(
            [{"role": "user", "content": "Reply with OK only."}],
            options={"max_tokens": 16})
        text = str(response.text or "")
        latency_ms = int((time.monotonic() - started) * 1000)
        report["latency_ms"] = latency_ms
        report["http_status"] = int(response.http_status)
        report["text_len"] = len(text)
        report["text_contains_ok"] = "OK" in text.upper()
        report["model"] = str(response.model or "")
        report["stream"] = bool(response.stream)
        report["usage"] = dict(response.usage or {})
        report["headers_applied"] = {
            "custom_session_header_sent": headers_applied,
            "x_eureka_probe_sent": sent_headers.get("x-eureka-probe") == probe_header,
            "authorization_is_bearer": sent_headers.get("authorization", "").startswith(
                "Bearer "),
            "content_type_json": "application/json" in sent_headers.get(
                "content-type", ""),
        }
        report["status"] = (
            "PASS" if report["http_status"] == 200 and text.strip() and headers_applied
            else "FAIL")
        report["resources_end"] = _resource_snapshot()
    except ResourceGateError as exc:
        report["status"] = "BLOCKED"
        report["error_code"] = "resource_gate"
        report["error"] = _redact(str(exc), secrets)[:300]
    except ModelBlockedError as exc:
        report["status"] = "BLOCKED"
        report["error_code"] = getattr(exc, "code", "model_blocked")
        report["error"] = _redact(str(exc), secrets)[:300]
    except ModelCallError as exc:
        report["status"] = "FAIL"
        report["error_code"] = getattr(exc, "code", "model_call_error")
        report["http_status"] = getattr(exc, "http_status", None)
        report["error"] = _redact(getattr(exc, "message", str(exc)), secrets)[:300]
        report["latency_ms"] = int((time.monotonic() - started) * 1000)
    except Exception as exc:  # noqa: BLE001
        report["status"] = "FAIL"
        report["error_code"] = type(exc).__name__
        report["error"] = _redact(str(exc), secrets)[:300]
        report["latency_ms"] = int((time.monotonic() - started) * 1000)

    report["resources_end"] = report.get("resources_end") or _resource_snapshot()
    return report, (0 if report.get("status") == "PASS" else 1)


def main() -> int:
    out_path = os.path.join(HERE, "verify_custom_headers_result.json")
    expired = {"v": False}

    def _watchdog() -> None:
        expired["v"] = True
        try:
            with open(out_path + ".timeout.txt", "w", encoding="utf-8") as fh:
                fh.write(f"WALL exceeded {WALL_S}s\n")
        except Exception:  # noqa: BLE001
            pass
        os._exit(99)

    timer = threading.Timer(WALL_S, _watchdog)
    timer.daemon = True
    timer.start()
    try:
        report, rc = _run()
    finally:
        timer.cancel()
    key = _load_go_key()
    secrets = [key] if key else []
    serialized = json.dumps(report, ensure_ascii=False, indent=2)
    serialized = _redact(serialized, secrets)
    for secret in secrets:
        assert secret not in serialized, "密钥脱敏失败（拒绝落盘）"
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(serialized + "\n")
    scan = _scan_secrets(secrets, exclude={os.path.abspath(__file__)})
    print(serialized)
    print(json.dumps({"secret_scan": scan}, ensure_ascii=False))
    if scan["secret_hits"] != 0:
        return 3
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
