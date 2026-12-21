"""Leaf B 真实连通验证（opencode-go / opencode；不发散、不打印密钥）。

流程：
1. 从本机 ``~/.local/share/opencode/auth.json`` 读 ``opencode-go`` / ``opencode`` key
   （仅内存持有，输出/落盘前统一脱敏；绝不写盘、不打印、不回显 headers）。
2. 直连 ``ModelRunner`` 调 opencode-go ``deepseek-v4.1-flash``：stream=False / True。
3. ``ProviderRunnerPool`` + 证据目录临时契约（含 opencode / opencode-go 条目）
   resolve('opencode-go','deepseek-v4.1-flash') → chat。
4. opencode（Zen）本地 key 真实请求：401 Invalid credential 如实登记残差（不伪造修复）。

护栏：代码级 wall（watchdog）+ 资源断言（avail>=6144MB / 本进程 RSS<=1024MB）。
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

from model_runner import ModelBlockedError, ModelCallError, ModelRunner  # noqa: E402
from provider_runner_pool import ProviderRunnerPool  # noqa: E402

MODEL = "deepseek-v4.1-flash"
GO_BASE = "https://opencode.ai/zen/go/v1"
ZEN_BASE = "https://opencode.ai/zen/v1"
WALL_S = 110.0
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


def _load_auth_keys() -> tuple[str, str]:
    path = os.path.expanduser("~/.local/share/opencode/auth.json")
    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    def _key(name: str) -> str:
        entry = data.get(name) if isinstance(data, dict) else None
        if isinstance(entry, dict):
            key = entry.get("key")
            if isinstance(key, str) and key.strip():
                return key.strip()
        return ""
    return _key("opencode-go"), _key("opencode")


def _summarize_response(response, elapsed_ms: int) -> dict:
    text = str(getattr(response, "text", "") or "")
    status = "PASS" if int(getattr(response, "http_status", 0)) == 200 and text.strip() else "FAIL"
    return {
        "status": status,
        "http_status": int(getattr(response, "http_status", 0)),
        "text_len": len(text),
        "text_prefix": text[:200],
        "elapsed_ms": elapsed_ms,
        "stream": bool(getattr(response, "stream", False)),
        "chunks": int(getattr(response, "chunks", 0) or 0),
    }


def _chat_once(provider: str, base_url: str, key: str, stream: bool,
               secrets: list[str], *, session_id: str | None = None) -> dict:
    started = time.monotonic()
    try:
        _check_resources(_resource_snapshot())
        runner = ModelRunner(
            api_key=key, base_url=base_url, model=MODEL,
            timeout_s=30, ttft_timeout_s=30, stream_idle_timeout_s=30,
            provider=provider, stream=stream,
        )
        kwargs = {"session_id": session_id} if session_id else {}
        response = runner.chat(
            [{"role": "user", "content": "Reply with OK only."}], **kwargs)
        record = _summarize_response(
            response, int((time.monotonic() - started) * 1000))
        record["provider"] = provider
        record["base_url"] = base_url
        return record
    except ResourceGateError as exc:
        return {
            "provider": provider, "base_url": base_url,
            "status": "BLOCKED", "error_code": "resource_gate",
            "error": _redact(str(exc), secrets)[:300],
            "elapsed_ms": int((time.monotonic() - started) * 1000),
        }
    except ModelBlockedError as exc:
        return {
            "provider": provider, "base_url": base_url,
            "status": "BLOCKED", "error_code": getattr(exc, "code", "model_blocked"),
            "error": _redact(str(exc), secrets)[:300],
            "elapsed_ms": int((time.monotonic() - started) * 1000),
        }
    except ModelCallError as exc:
        return {
            "provider": provider, "base_url": base_url,
            "status": "FAIL", "error_code": getattr(exc, "code", "model_call_error"),
            "http_status": getattr(exc, "http_status", None),
            "error": _redact(getattr(exc, "message", str(exc)), secrets)[:300],
            "elapsed_ms": int((time.monotonic() - started) * 1000),
        }
    except Exception as exc:  # noqa: BLE001
        return {
            "provider": provider, "base_url": base_url,
            "status": "FAIL", "error_code": type(exc).__name__,
            "error": _redact(str(exc), secrets)[:300],
            "elapsed_ms": int((time.monotonic() - started) * 1000),
        }


def _write_temp_contract() -> str:
    path = os.path.join(HERE, "verify_live_contract.json")
    contract = {"providers": {
        "opencode": {
            "base_url": ZEN_BASE,
            "api_key_env": "EUREKA_PKEY_OPENCODE",
            "models": {MODEL: MODEL},
        },
        "opencode-go": {
            "base_url": GO_BASE,
            "api_key_env": "EUREKA_PKEY_OPENCODE_GO",
            "models": {MODEL: MODEL},
        },
    }}
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(contract, fh, ensure_ascii=False, indent=2)
    return path


def _pool_resolve_chat(go_key: str, zen_key: str, secrets: list[str]) -> dict:
    started = time.monotonic()
    try:
        _check_resources(_resource_snapshot())
        contract = _write_temp_contract()
        overlay_absent = os.path.join(
            HERE, f"no_keys_overlay_{uuid.uuid4().hex}.json")
        env = {
            "EUREKA_PKEY_OPENCODE": zen_key,
            "EUREKA_PKEY_OPENCODE_GO": go_key,
            "EUREKA_PROVIDER_KEYS_PATH": overlay_absent,
            "F701_MODEL_STREAM": "0",
            "F701_MODEL_TIMEOUT_S": "30",
            "F701_MODEL_TTFT_S": "30",
            "F701_MODEL_STREAM_IDLE_S": "30",
        }
        pool = ProviderRunnerPool(contract, env=env)
        resolved = pool.resolve("opencode-go", MODEL)
        runner = resolved.runner
        runner_info = {
            "provider": runner.provider,
            "base_url": runner.base_url,
            "model": runner.model,
            "stream": bool(runner.stream),
            "credential_present": bool(runner.blocked_reason is None),
            "session_header_logic": runner._is_opencode_family(),
        }
        response = runner.chat(
            [{"role": "user", "content": "Reply with OK only."}],
            session_id="leaf-b-live-pool",
        )
        record = _summarize_response(
            response, int((time.monotonic() - started) * 1000))
        record.update({
            "provider": "opencode-go",
            "base_url": GO_BASE,
            "runner": runner_info,
            "resolve": {
                "provider": resolved.provider,
                "model_ref": resolved.model_ref,
                "variant": resolved.variant,
            },
        })
        record["status"] = (
            "PASS" if record["status"] == "PASS" and runner_info["provider"] == "opencode-go"
            and runner_info["base_url"] == GO_BASE
            and runner_info["model"] == MODEL
            and runner_info["credential_present"]
            and runner_info["session_header_logic"] else "FAIL")
        return record
    except ResourceGateError as exc:
        return {"status": "BLOCKED", "error_code": "resource_gate",
                "error": _redact(str(exc), secrets)[:300]}
    except Exception as exc:  # noqa: BLE001
        return {"status": "FAIL", "error_code": type(exc).__name__,
                "error": _redact(str(exc), secrets)[:300],
                "elapsed_ms": int((time.monotonic() - started) * 1000)}


def _run() -> tuple[dict, int]:
    go_key, zen_key = _load_auth_keys()
    secrets = [k for k in (go_key, zen_key) if k]
    report: dict = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "model": MODEL,
        "keys_present": {"opencode-go": bool(go_key), "opencode": bool(zen_key)},
        "resources_start": _resource_snapshot(),
        "results": {},
        "residual": {},
    }
    if not go_key:
        report["results"]["direct_opencode_go_nonstream"] = {
            "status": "BLOCKED", "error_code": "auth_json_key_missing"}
        report["results"]["direct_opencode_go_stream"] = {
            "status": "BLOCKED", "error_code": "auth_json_key_missing"}
        report["results"]["pool_opencode_go_resolve_chat"] = {
            "status": "BLOCKED", "error_code": "auth_json_key_missing"}
        report["overall"] = "BLOCKED"
        return report, 2

    report["results"]["direct_opencode_go_nonstream"] = _chat_once(
        "opencode-go", GO_BASE, go_key, False, secrets)
    report["results"]["direct_opencode_go_stream"] = _chat_once(
        "opencode-go", GO_BASE, go_key, True, secrets)
    report["results"]["pool_opencode_go_resolve_chat"] = _pool_resolve_chat(
        go_key, zen_key, secrets)

    if zen_key:
        zen_record = _chat_once("opencode", ZEN_BASE, zen_key, False, secrets)
        is_401 = (zen_record.get("http_status") == 401)
        zen_record["status"] = (
            "RESIDUAL_401_INVALID_CREDENTIAL" if is_401 else
            ("UNEXPECTED_" + str(zen_record.get("status"))))
        zen_record["residual"] = (
            "local opencode (Zen) auth.json key returns HTTP 401 Invalid credential; "
            "build/link layer still wired with x-opencode-session header"
            if is_401 else "local opencode (Zen) key result differs from 401 residual")
        report["residual"]["opencode_zen_local_key"] = zen_record
    else:
        report["residual"]["opencode_zen_local_key"] = {
            "status": "BLOCKED", "error_code": "auth_json_key_missing"}

    required = [
        report["results"]["direct_opencode_go_nonstream"],
        report["results"]["direct_opencode_go_stream"],
        report["results"]["pool_opencode_go_resolve_chat"],
    ]
    report["resources_end"] = _resource_snapshot()
    ok = all(item.get("status") == "PASS" for item in required)
    report["overall"] = "PASS" if ok else "FAIL"
    return report, (0 if ok else 1)


def main() -> int:
    out_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        HERE, "verify_live_opencode_result.json")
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
    go_key, zen_key = "", ""
    try:
        go_key, zen_key = _load_auth_keys()
    except Exception:  # noqa: BLE001
        pass
    secrets = [k for k in (go_key, zen_key) if k]
    serialized = json.dumps(report, ensure_ascii=False, indent=2)
    serialized = _redact(serialized, secrets)
    for secret in secrets:
        assert secret not in serialized, "密钥脱敏失败（拒绝落盘）"
    assert "Authorization" not in serialized and "authorization" not in serialized
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(serialized + "\n")
    print(serialized)
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
