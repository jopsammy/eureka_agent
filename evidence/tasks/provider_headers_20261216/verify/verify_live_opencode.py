"""Independent real opencode-go call verification (leaf verify).

Reads key into memory only; never prints or writes key. Writes result JSON in verify/.
"""
from __future__ import annotations

import ctypes
import json
import os
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(r"D:\eureka_agent")
SESSION = ROOT / "modules" / "模块i_EurekaProkaryon" / "session"
sys.path.insert(0, str(SESSION))

from provider_runner_pool import ProviderRunnerPool  # noqa: E402

MODEL = "deepseek-v4.1-flash"
BASE = "https://opencode.ai/zen/go/v1"
AUTH_PATH = Path(os.path.expanduser("~/.local/share/opencode/auth.json"))
WALL_S = 90.0
AVAIL_FLOOR_MB = 6144.0
RSS_LIMIT_MB = 1024.0


class _Mem(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
        ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


class _ProcMem(ctypes.Structure):
    _fields_ = [
        ("cb", ctypes.c_ulong), ("PageFaultCount", ctypes.c_ulong),
        ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t),
    ]


def resources() -> dict:
    status = _Mem()
    status.dwLength = ctypes.sizeof(_Mem)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        raise RuntimeError("GlobalMemoryStatusEx failed")
    avail = round(float(status.ullAvailPhys) / (1024 * 1024), 1)
    counters = _ProcMem()
    counters.cb = ctypes.sizeof(_ProcMem)
    k32 = ctypes.windll.kernel32
    psapi = ctypes.windll.psapi
    k32.GetCurrentProcess.restype = ctypes.c_void_p
    psapi.GetProcessMemoryInfo.argtypes = [
        ctypes.c_void_p, ctypes.POINTER(_ProcMem), ctypes.c_ulong]
    psapi.GetProcessMemoryInfo.restype = ctypes.c_int
    handle = k32.GetCurrentProcess()
    if not psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb):
        raise RuntimeError("GetProcessMemoryInfo failed")
    rss = round(float(counters.WorkingSetSize) / (1024 * 1024), 1)
    return {"avail_mb": avail, "rss_mb": rss}


def load_key() -> str:
    try:
        data = json.loads(AUTH_PATH.read_text(encoding="utf-8"))
    except Exception:
        return ""
    entry = data.get("opencode-go") if isinstance(data, dict) else None
    if isinstance(entry, dict) and isinstance(entry.get("key"), str):
        return entry["key"].strip()
    return ""


def redact(text: str, secret: str) -> str:
    if secret:
        return str(text).replace(secret, "***")
    return str(text)


def main() -> int:
    started = time.monotonic()
    deadline = started + WALL_S
    key = load_key()
    report: dict = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "key_present": bool(key),
        "model": MODEL,
        "base_url": BASE,
        "resources_start": resources(),
    }
    if not key:
        report["status"] = "BLOCKED"
        report["reason"] = "auth_json_key_missing"
        (HERE / "live_result.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(report, ensure_ascii=False))
        return 2
    if report["resources_start"]["avail_mb"] < AVAIL_FLOOR_MB or \
            report["resources_start"]["rss_mb"] > RSS_LIMIT_MB:
        report["status"] = "BLOCKED"
        report["reason"] = "resource_gate"
        (HERE / "live_result.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(report, ensure_ascii=False))
        return 2

    session_header = f"eureka-verify-{uuid.uuid4()}"
    probe_header = f"probe-{uuid.uuid4()}"
    contract_path = HERE / "_live_contract_tmp.json"
    contract = {"providers": {"opencode-go": {
        "base_url": BASE,
        "api_key_env": "EUREKA_PKEY_OPENCODE_GO",
        "models": {MODEL: MODEL},
        "headers": {
            "x-opencode-session": session_header,
            "x-eureka-verify": probe_header,
        },
    }}}
    contract_path.write_text(json.dumps(contract, ensure_ascii=False, indent=2),
                             encoding="utf-8")
    try:
        env = {
            "EUREKA_PKEY_OPENCODE_GO": key,
            "EUREKA_PROVIDER_KEYS_PATH": str(HERE / "absent-keys-overlay.json"),
            "F701_MODEL_STREAM": "0",
            "F701_MODEL_TIMEOUT_S": "30",
            "F701_MODEL_TTFT_S": "30",
            "F701_MODEL_STREAM_IDLE_S": "30",
        }
        pool = ProviderRunnerPool(str(contract_path), env=env)
        resolved = pool.resolve("opencode-go", MODEL)
        runner = resolved.runner

        # Local build check: custom header merged over auto session; key not logged.
        req = runner._build_request({
            "model": MODEL, "messages": [{"role": "user", "content": "x"}],
            "stream": False,
        })
        sent_headers = {k.lower(): v for k, v in req.header_items()}
        report["headers_applied"] = {
            "custom_session_sent": sent_headers.get("x-opencode-session") == session_header,
            "probe_sent": sent_headers.get("x-eureka-verify") == probe_header,
            "authorization_is_bearer": str(
                sent_headers.get("authorization", "")).startswith("Bearer "),
            "content_type_json": "application/json" in sent_headers.get(
                "content-type", ""),
        }
        if time.monotonic() > deadline:
            raise TimeoutError("wall_deadline_exceeded_before_chat")
        response = runner.chat(
            [{"role": "user", "content": "Reply with OK only."}],
            options={"max_tokens": 16})
        text = str(response.text or "")
        report["chat"] = {
            "http_status": int(response.http_status),
            "text_len": len(text),
            "text_contains_ok": "OK" in text.upper(),
            "stream": bool(response.stream),
            "model": str(response.model or ""),
            "latency_ms": int((time.monotonic() - started) * 1000),
        }

        # Counterfactual: raw request to same endpoint with NO x-opencode-session.
        if time.monotonic() > deadline:
            raise TimeoutError("wall_deadline_exceeded_before_counterfactual")
        raw_body = json.dumps({
            "model": MODEL,
            "messages": [{"role": "user", "content": "Reply with OK only."}],
            "stream": False,
            "max_tokens": 16,
        }).encode("utf-8")
        raw_req = urllib.request.Request(
            BASE + "/chat/completions",
            data=raw_body,
            method="POST",
            headers={
                "Content-Type": "application/json; charset=utf-8",
                "Authorization": f"Bearer {key}",
                "User-Agent": "ai-sdk/openai-compatible/1.0.0",
            })
        missing_session = {}
        try:
            with urllib.request.urlopen(raw_req, timeout=30) as resp:
                raw_text = resp.read().decode("utf-8", "replace")
                missing_session = {
                    "http_status": int(resp.status),
                    "received_body_len": len(raw_text),
                    "contains_missing_session": "MissingSessionID" in raw_text,
                }
        except urllib.error.HTTPError as exc:
            raw_text = ""
            try:
                raw_text = exc.read().decode("utf-8", "replace")[:1000]
            except Exception:
                pass
            missing_session = {
                "http_status": int(exc.code),
                "contains_missing_session": "MissingSessionID" in raw_text,
                "error_code": (
                    "MissingSessionID" if "MissingSessionID" in raw_text else None),
            }
        except Exception as exc:  # noqa: BLE001
            missing_session = {
                "error": redact(f"{type(exc).__name__}: {exc}", key)[:300]}
        report["missing_session_counterfactual"] = missing_session

        ok = (
            report["chat"]["http_status"] == 200
            and report["chat"]["text_contains_ok"]
            and all(report["headers_applied"].values())
        )
        report["status"] = "PASS" if ok else "FAIL"
    except Exception as exc:  # noqa: BLE001
        report["status"] = "FAIL"
        report["error"] = redact(f"{type(exc).__name__}: {exc}", key)[:500]
    finally:
        try:
            contract_path.unlink(missing_ok=True)
        except Exception:
            pass
    report["resources_end"] = resources()
    report["elapsed_s"] = round(time.monotonic() - started, 3)
    (HERE / "live_result.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))
    return 0 if report.get("status") == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
