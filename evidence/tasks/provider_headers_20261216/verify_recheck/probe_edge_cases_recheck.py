"""Independent recheck of trailing-LF header-name fix (leaf verify_recheck).

Read-only against product code; writes evidence only inside verify_recheck/.
"""
from __future__ import annotations

import ctypes
import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(r"D:\eureka_agent")
SESSION = ROOT / "modules" / "模块i_EurekaProkaryon" / "session"
MOD0 = ROOT / "modules" / "模块0_核适配层"
for p in (SESSION, MOD0):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import model_runner as mr  # noqa: E402
import u0_provider_catalog as u0cat  # noqa: E402
from provider_runner_pool import ProviderRunnerPool, _parse_provider_specs  # noqa: E402

BAD_NAME = "X-Bad\n"
KEY_ENV = "VERIFY_RECHECK_KEY"
TEST_KEY = "verify-recheck-key-123"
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


class State:
    def __init__(self) -> None:
        self.requests: list[dict] = []
        self.lock = threading.Lock()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args) -> None:
        return

    def do_POST(self) -> None:  # noqa: N802
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b""
        try:
            payload = json.loads(raw.decode("utf-8") or "{}")
        except Exception:
            payload = {}
        headers = {k.lower(): v for k, v in self.headers.items()}
        state: State = self.server.state  # type: ignore[attr-defined]
        with state.lock:
            state.requests.append({"path": self.path, "headers": headers,
                                   "payload": payload})
        body = json.dumps({
            "model": payload.get("model") or "m",
            "choices": [{"index": 0,
                         "message": {"role": "assistant", "content": "OK"},
                         "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
        }).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main() -> int:
    started = time.monotonic()
    deadline = started + WALL_S
    checks: list[dict] = []
    report: dict = {"resources_start": resources(),
                    "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}

    def check(name: str, ok: bool, detail=None) -> None:
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    if report["resources_start"]["avail_mb"] < AVAIL_FLOOR_MB or \
            report["resources_start"]["rss_mb"] > RSS_LIMIT_MB:
        report["status"] = "BLOCKED"
        report["reason"] = "resource_gate"
        (HERE / "edge_recheck_result.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(report, ensure_ascii=False))
        return 2

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    httpd.daemon_threads = True
    httpd.state = State()  # type: ignore[attr-defined]
    thread = threading.Thread(target=httpd.serve_forever,
                              kwargs={"poll_interval": 0.02}, daemon=True)
    thread.start()
    contract_path = HERE / "_edge_recheck_contract.json"
    try:
        # 1) regex / sanitize direct checks
        names = {
            "X-Ok": True, "X_Custom.1": True, "X-Bad\n": False,
            "X-Bad\r": False, "X-Bad\r\n": False, "bad name": False,
            "X:Bad": False, "X-Bad\x00": False,
        }
        actual = {n: bool(mr.CUSTOM_HEADER_NAME_RE.fullmatch(n)) for n in names}
        check("model_runner_fullmatch_token_behavior", actual == names, actual)

        sanitized = mr.sanitize_custom_headers({
            BAD_NAME: "v", "X-Ok": "1", "X_Custom.1": "ok-token",
            "Authorization": "Bearer evil", "proxy-auTHorization": "x",
            "x-crlf": "a\r\nX-Injected: 1", "x-lf": "a\nb",
            "x-nul": "a\x00b", "x-empty": "", 42: "non-string-key",
            "x-num": 7,
        })
        check("sanitize_drops_trailing_lf_and_preserves_valid",
              sanitized == {"X-Ok": "1", "X_Custom.1": "ok-token", "x-empty": ""},
              sanitized)
        check("sanitize_drops_reserved_and_bad_values",
              all(k not in sanitized for k in (
                  "Authorization", "proxy-auTHorization", "x-crlf", "x-lf",
                  "x-nul", "x-num")), sorted(sanitized))

        parsed = mr._parse_contract_custom_headers({BAD_NAME: "v", "X-Ok": "1"}, "p")
        check("parse_contract_drops_trailing_lf", parsed == {"X-Ok": "1"}, parsed)
        for label, bad in (("str", "bad"), ("list", ["x"]), ("num", 123),
                           ("num_value", {"x": 1}), ("null_value", {"x": None})):
            try:
                mr._parse_contract_custom_headers(bad, "p")
                got = "NO_ERROR"
            except mr.ProviderContractError as exc:
                got = exc.code
            check(f"parse_contract_invalid_shape_{label}", got ==
                  "provider_contract_invalid_shape", {"result": got})

        specs = _parse_provider_specs({"providers": {"p": {
            "base_url": "http://127.0.0.1:9/v1", "api_key_env": KEY_ENV,
            "models": {"r": "m"}, "headers": {BAD_NAME: "v", "X-Ok": "1"},
        }}})
        check("pool_spec_drops_trailing_lf", specs["p"].headers == {"X-Ok": "1"},
              specs["p"].headers)
        try:
            _parse_provider_specs({"providers": {"p": {
                "base_url": "http://127.0.0.1:9/v1", "api_key_env": KEY_ENV,
                "models": {"r": "m"}, "headers": {1: "v"},
            }}})
            non_string_key = "NO_ERROR"
        except mr.ProviderContractError as exc:
            non_string_key = exc.code
        check("pool_spec_non_string_key_typed_error",
              non_string_key == "provider_contract_invalid_shape", non_string_key)

        u0_cleaned = u0cat._provider_headers(
            {"headers": {BAD_NAME: "v", "X-Ok": "1", "Authorization": "Bearer evil"}}, "p")
        check("u0_provider_headers_drops_trailing_lf",
              u0_cleaned == {"X-Ok": "1"}, u0_cleaned)
        u0_contract = u0cat.normalize_catalog({"providers": [{
            "name": "p", "base_url": "http://127.0.0.1:9/v1",
            "api_key_env": "K", "models": {"r": "m"},
            "headers": {BAD_NAME: "v", "X-Ok": "1"},
        }]})
        u0_headers = u0_contract["providers"]["p"].get("headers", {})
        check("u0_normalize_catalog_drops_trailing_lf",
              u0_headers == {"X-Ok": "1"}, u0_headers)

        # 2) actual ProviderRunnerPool -> fake server request with BAD_NAME
        base_url = f"http://127.0.0.1:{httpd.server_address[1]}/v1"
        contract_path.write_text(json.dumps({"providers": {"pa": {
            "base_url": base_url, "api_key_env": KEY_ENV,
            "models": {"ref-one": "mapped-one"},
            "headers": {
                BAD_NAME: "v", "X-Ok": "1", "Authorization": "Bearer evil",
                "Content-Type": "text/plain", "x-crlf": "a\r\nb", "x-nul": "a\x00b",
            },
        }}}, ensure_ascii=False, indent=2), encoding="utf-8")
        pool = ProviderRunnerPool(str(contract_path), env={
            KEY_ENV: TEST_KEY,
            "EUREKA_PROVIDER_KEYS_PATH": str(HERE / "absent-keys.json"),
            "F701_MODEL_STREAM": "0",
        })
        resolved = pool.resolve("pa", "ref-one")
        response = resolved.runner.chat([{"role": "user", "content": "hi"}])
        check("pool_chat_with_bad_name_http_200", response.http_status == 200,
              {"http_status": response.http_status, "text": response.text})
        with httpd.state.lock:  # type: ignore[attr-defined]
            received = list(httpd.state.requests)  # type: ignore[attr-defined]
        check("fake_server_received_request", len(received) == 1,
              {"request_count": len(received)})
        headers = received[-1]["headers"] if received else {}
        check("bad_name_not_sent",
              "x-bad\n" not in headers and "x-bad" not in headers and
              all("\n" not in k for k in headers),
              {"header_names": sorted(headers)})
        check("valid_header_sent", headers.get("x-ok") == "1")
        check("reserved_not_overridden",
              headers.get("authorization") == f"Bearer {TEST_KEY}"
              and "application/json" in headers.get("content-type", ""),
              {"authorization_is_bearer": str(headers.get("authorization", "")).startswith("Bearer "),
               "content_type": headers.get("content-type")})
        check("bad_values_not_sent", "x-crlf" not in headers and "x-nul" not in headers)
        status_text = json.dumps(pool.status(), ensure_ascii=False) + json.dumps(
            resolved.runner.status(), ensure_ascii=False)
        check("status_no_header_leak",
              "x-ok" not in status_text and "Bearer" not in status_text)
        check("deadline_not_exceeded", time.monotonic() <= deadline)

        observations = {
            "explicit_headers_null_parse_contract_result":
                mr._parse_contract_custom_headers(None, "p"),
            "explicit_headers_null_u0_result":
                u0cat._provider_headers({"headers": None}, "p"),
            "u0_headers_vs_extra_headers_precedence":
                u0cat._provider_headers({"headers": {}, "extra_headers": {"x-alias": "yes"}}, "p"),
        }
    except Exception as exc:  # noqa: BLE001
        report["exception"] = f"{type(exc).__name__}: {exc}"
        observations = {}
    finally:
        try:
            contract_path.unlink(missing_ok=True)
        except Exception:
            pass
        try:
            httpd.shutdown()
            httpd.server_close()
            thread.join(timeout=5)
        except Exception:
            pass

    report["checks"] = checks
    report["passed"] = sum(1 for c in checks if c["ok"])
    report["failed"] = sum(1 for c in checks if not c["ok"])
    report["observations"] = observations
    report["resources_end"] = resources()
    report["status"] = "PASS" if report["failed"] == 0 and "exception" not in report else "FAIL"
    report["elapsed_s"] = round(time.monotonic() - started, 3)
    (HERE / "edge_recheck_result.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"status": report["status"], "passed": report["passed"],
                      "failed": report["failed"],
                      "failed_checks": [c for c in checks if not c["ok"]],
                      "observations": observations,
                      "elapsed_s": report["elapsed_s"]}, ensure_ascii=False))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
