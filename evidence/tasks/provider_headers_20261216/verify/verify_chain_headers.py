"""Independent verification: provider_contract.headers -> ProviderRunnerPool -> fake HTTP server.

Read-only against product code; writes evidence only inside verify/.
"""
from __future__ import annotations

import ctypes
import json
import os
import shutil
import sys
import tempfile
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(r"D:\eureka_agent")
SESSION = ROOT / "modules" / "模块i_EurekaProkaryon" / "session"
sys.path.insert(0, str(SESSION))

import model_runner as mr  # noqa: E402
from model_runner import ModelRunner, ProviderContractError  # noqa: E402
from provider_runner_pool import ProviderRunnerPool, _parse_provider_specs  # noqa: E402

KEY_ENV = "VERIFY_HEADERS_KEY"
TEST_KEY = "verify-test-key-123"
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
    ok = psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb)
    if not ok:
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
        headers = {}
        raw_items = []
        for k, v in self.headers.items():
            raw_items.append([k, v])
            headers[k.lower()] = v
        record = {"path": self.path, "headers": headers, "raw_items": raw_items,
                  "payload": payload}
        state: State = self.server.state  # type: ignore[attr-defined]
        with state.lock:
            state.requests.append(record)
        if payload.get("stream"):
            body = (
                b'data: {"choices":[{"index":0,"delta":{"content":"OK"}}]}\n\n'
                b"data: [DONE]\n\n"
            )
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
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


class FakeServer:
    def __init__(self) -> None:
        self.state = State()
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.httpd.daemon_threads = True
        self.httpd.state = self.state  # type: ignore[attr-defined]
        self.thread = threading.Thread(
            target=self.httpd.serve_forever, kwargs={"poll_interval": 0.02},
            name="verify-fake-server", daemon=True)

    def start(self) -> "FakeServer":
        self.thread.start()
        return self

    @property
    def base_url(self) -> str:
        return f"http://127.0.0.1:{self.httpd.server_address[1]}/v1"

    def stop(self) -> None:
        self.httpd.shutdown()
        self.httpd.server_close()
        self.thread.join(timeout=5)

    def last(self) -> dict:
        with self.state.lock:
            if not self.state.requests:
                raise RuntimeError("fake server received no request")
            return self.state.requests[-1]


def write_contract(path: Path, providers: dict) -> None:
    path.write_text(json.dumps({"providers": providers}, ensure_ascii=False, indent=2),
                    encoding="utf-8")


def provider(base_url: str, *, headers=..., extra: dict | None = None) -> dict:
    entry = {
        "base_url": base_url,
        "api_key_env": KEY_ENV,
        "models": {"ref-one": "mapped-one"},
    }
    if headers is not ...:
        entry["headers"] = headers
    if extra:
        entry.update(extra)
    return entry


def pool_for(path: Path, **extra_env) -> ProviderRunnerPool:
    return ProviderRunnerPool(str(path), env={
        KEY_ENV: TEST_KEY,
        "EUREKA_PROVIDER_KEYS_PATH": str(path.parent / "absent-keys.json"),
        "F701_MODEL_STREAM": "0",
        **extra_env,
    })


def main() -> int:
    started = time.monotonic()
    deadline = started + WALL_S
    checks: list[dict] = []
    report: dict = {"started_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                    "wall_s": WALL_S, "resources_start": resources()}

    def check(name: str, ok: bool, detail: object = None) -> None:
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    if report["resources_start"]["avail_mb"] < AVAIL_FLOOR_MB or \
            report["resources_start"]["rss_mb"] > RSS_LIMIT_MB:
        report["status"] = "BLOCKED"
        report["reason"] = "resource_gate"
        (HERE / "chain_result.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(report, ensure_ascii=False))
        return 2

    tmp = Path(tempfile.mkdtemp(prefix="chain_", dir=str(HERE)))
    server = FakeServer().start()
    try:
        # 1) Valid contract with custom headers + reserved/bad attempts.
        contract = tmp / "contract.json"
        reserved_custom = {
            "Authorization": "Bearer evil-authorization",
            "Proxy-Authorization": "Basic evil-proxy",
            "Host": "evil.example",
            "Content-Length": "999",
            "Content-Type": "text/plain",
            "Transfer-Encoding": "chunked",
            "Connection": "evil-connection",
            "Upgrade": "evil-upgrade",
            "TE": "evil-te",
            "Trailer": "evil-trailer",
        }
        valid_headers = {
            "x-custom": "hello-chain",
            "X-Api-Key": "user-key-123",
            "User-Agent": "custom-verify-agent/1.0",
            "x-empty": "",
            "bad name": "drop-space",
            "bad:name": "drop-colon",
            "中文头": "drop-non-ascii",
            "x-crlf": "a\r\nX-Injected: 1",
            "x-lf": "a\nb",
            "x-nul": "a\x00b",
            **reserved_custom,
        }
        write_contract(contract, {"pa": provider(server.base_url, headers=valid_headers)})
        pool = pool_for(contract)
        resolved = pool.resolve("pa", "ref-one")
        response = resolved.runner.chat([{"role": "user", "content": "hi"}])
        check("valid_chain_http_200", response.http_status == 200,
              {"http_status": response.http_status, "text": response.text})
        captured = server.last()["headers"]
        check("custom_header_reaches", captured.get("x-custom") == "hello-chain")
        check("custom_x_api_key_reaches", captured.get("x-api-key") == "user-key-123")
        check("custom_user_agent_overrides",
              captured.get("user-agent") == "custom-verify-agent/1.0")
        check("custom_empty_value_reaches", captured.get("x-empty") == "")
        check("authorization_not_overridden",
              captured.get("authorization") == f"Bearer {TEST_KEY}",
              {"authorization_is_bearer": str(captured.get("authorization", "")).startswith("Bearer ")})
        check("content_type_json",
              "application/json" in captured.get("content-type", ""))
        check("host_not_overridden", captured.get("host") != "evil.example",
              {"host": captured.get("host")})
        check("content_length_not_999", captured.get("content-length") != "999",
              {"content_length": captured.get("content-length")})
        check("reserved_not_present",
              all(k not in captured for k in (
                  "proxy-authorization", "upgrade", "te", "trailer")),
              {k: captured.get(k) for k in (
                  "proxy-authorization", "upgrade", "te", "trailer")})
        check("connection_not_custom", captured.get("connection") != "evil-connection",
              {"connection": captured.get("connection")})
        check("transfer_encoding_not_custom",
              captured.get("transfer-encoding") != "chunked",
              {"transfer_encoding": captured.get("transfer-encoding")})
        check("invalid_headers_dropped",
              all(k not in captured for k in (
                  "bad name", "bad:name", "中文头", "x-crlf", "x-lf", "x-nul", "x-injected")),
              {"raw_header_names": sorted(captured)})
        check("non_opencode_no_auto_session", "x-opencode-session" not in captured)

        # status leak check
        status_text = json.dumps(pool.status(), ensure_ascii=False) + json.dumps(
            resolved.runner.status(), ensure_ascii=False)
        check("status_no_header_leak", all(v not in status_text for v in (
            "hello-chain", "user-key-123", "custom-verify-agent/1.0")),
            {"status_length": len(status_text)})

        # 2) opencode family: auto session, and custom override.
        opencode_contract = tmp / "opencode.json"
        write_contract(opencode_contract, {
            "opencode-go": provider(server.base_url, headers=...),
        })
        opencode_pool = pool_for(opencode_contract)
        r_auto = opencode_pool.resolve("opencode-go", "ref-one")
        r_auto.runner.chat([{"role": "user", "content": "hi"}])
        auto_session = server.last()["headers"].get("x-opencode-session")
        check("opencode_auto_session_present",
              isinstance(auto_session, str) and bool(auto_session.strip()),
              {"present": bool(auto_session)})

        write_contract(opencode_contract, {
            "opencode-go": provider(server.base_url, headers={
                "x-opencode-session": "eureka-verify-custom-session",
                "x-custom-opencode": "yes",
            }),
        })
        # ensure reload signature changes
        os.utime(opencode_contract, ns=(time.time_ns(), time.time_ns() + 1_000_000_000))
        r_override = opencode_pool.resolve("opencode-go", "ref-one")
        r_override.runner.chat([{"role": "user", "content": "hi"}])
        captured_o = server.last()
        check("opencode_custom_session_overrides",
              captured_o["headers"].get("x-opencode-session") == "eureka-verify-custom-session")
        check("opencode_custom_header_reaches",
              captured_o["headers"].get("x-custom-opencode") == "yes")
        session_values = [v for k, v in captured_o["headers"].items()
                          if k.lower() == "x-opencode-session"]
        check("opencode_session_single_value", len(session_values) == 1,
              {"count": len(session_values)})

        # host-based family detection
        host_runner = ModelRunner(api_key=TEST_KEY, base_url="https://opencode.ai/zen/v1",
                                  model="m", provider="other")
        check("opencode_host_family_detected", host_runner._is_opencode_family() is True)
        check("local_non_opencode_family", resolved.runner._is_opencode_family() is False)

        # 3) hot reload: custom header changes and clearing removes header.
        reload_contract = tmp / "reload.json"
        write_contract(reload_contract, {"pa": provider(server.base_url, headers={
            "x-reload": "first"})})
        reload_pool = pool_for(reload_contract)
        reload_pool.resolve("pa", "ref-one").runner.chat([{"role": "user", "content": "hi"}])
        check("reload_initial_header", server.last()["headers"].get("x-reload") == "first")
        gen1 = reload_pool.status()["generation"]
        write_contract(reload_contract, {"pa": provider(server.base_url, headers={
            "x-reload": "second-longer"})})
        reload_pool.resolve("pa", "ref-one").runner.chat([{"role": "user", "content": "hi"}])
        captured_r2 = server.last()["headers"]
        gen2 = reload_pool.status()["generation"]
        check("reload_changed_header",
              captured_r2.get("x-reload") == "second-longer" and gen2 > gen1,
              {"generation_before": gen1, "generation_after": gen2})
        write_contract(reload_contract, {"pa": provider(server.base_url, headers=...)})
        os.utime(reload_contract, ns=(time.time_ns(), time.time_ns() + 2_000_000_000))
        reload_pool.resolve("pa", "ref-one").runner.chat([{"role": "user", "content": "hi"}])
        check("reload_cleared_header_absent",
              "x-reload" not in server.last()["headers"])

        # 4) invalid shapes -> ProviderContractError(provider_contract_invalid_shape)
        before_requests = len(server.state.requests)
        bad_shapes = [
            ("non_object", "not-an-object"),
            ("array", ["x"]),
            ("number", 123),
            ("num_value", {"x-num": 42}),
            ("null_value", {"x-null": None}),
            ("list_value", {"x-list": ["a"]}),
            ("obj_value", {"x-obj": {"a": 1}}),
            ("bool_value", {"x-bool": True}),
        ]
        bad_results = {}
        for label, bad in bad_shapes:
            bad_contract = tmp / f"bad_{label}.json"
            write_contract(bad_contract, {"pa": provider(server.base_url, headers=bad)})
            bad_pool = pool_for(bad_contract)
            try:
                bad_pool.resolve("pa", "ref-one")
                bad_results[label] = "NO_ERROR"
            except ProviderContractError as exc:
                bad_results[label] = exc.code
            except Exception as exc:  # noqa: BLE001
                bad_results[label] = f"OTHER:{type(exc).__name__}"
        check("bad_headers_shapes_typed_error",
              all(v == "provider_contract_invalid_shape" for v in bad_results.values()),
              bad_results)
        try:
            _parse_provider_specs({"providers": {"pa": {
                "base_url": "http://127.0.0.1:9/v1", "api_key_env": KEY_ENV,
                "models": {"ref-one": "mapped-one"}, "headers": {1: "v"}}}})
            non_string_key = "NO_ERROR"
        except ProviderContractError as exc:
            non_string_key = exc.code
        except Exception as exc:  # noqa: BLE001
            non_string_key = f"OTHER:{type(exc).__name__}"
        check("non_string_header_key_typed_error",
              non_string_key == "provider_contract_invalid_shape",
              {"result": non_string_key})
        check("invalid_shape_no_http_request",
              len(server.state.requests) == before_requests,
              {"before": before_requests, "after": len(server.state.requests)})

        # 5) from_provider_contract carries headers and filters reserved
        from_contract = tmp / "from_contract.json"
        write_contract(from_contract, {"pa": provider(server.base_url, headers={
            "x-from-contract": "yes", "Authorization": "Bearer evil"})})
        from_runner = ModelRunner.from_provider_contract(
            str(from_contract), "pa/ref-one",
            env={KEY_ENV: TEST_KEY, "F701_MODEL_STREAM": "0",
                 "EUREKA_PROVIDER_KEYS_PATH": str(tmp / "absent-keys.json")})
        from_runner.chat([{"role": "user", "content": "hi"}])
        captured_f = server.last()["headers"]
        check("from_provider_contract_custom_header",
              captured_f.get("x-from-contract") == "yes")
        check("from_provider_contract_auth_preserved",
              captured_f.get("authorization") == f"Bearer {TEST_KEY}")

        # 6) streaming path carries headers too
        stream_contract = tmp / "stream.json"
        write_contract(stream_contract, {"pa": provider(server.base_url, headers={
            "x-stream": "yes"})})
        stream_pool = pool_for(stream_contract, F701_MODEL_STREAM="1")
        r_stream = stream_pool.resolve("pa", "ref-one")
        resp_stream = r_stream.runner.chat([{"role": "user", "content": "hi"}])
        check("streaming_200_and_header",
              resp_stream.http_status == 200 and resp_stream.stream is True
              and server.last()["headers"].get("x-stream") == "yes",
              {"stream": resp_stream.stream, "status": resp_stream.http_status})

        # 7) responses path request carries headers & preserves reserved
        resp_runner = ModelRunner(
            api_key=TEST_KEY, base_url="http://127.0.0.1:9/v1", model="m",
            provider="pa", api="responses",
            headers={"x-responses": "yes", "Authorization": "Bearer evil",
                     "Content-Type": "text/plain"})
        req = resp_runner._build_request({"model": "m", "input": [], "stream": True},
                                         session_id="sess-verify")
        req_headers = {k.lower(): v for k, v in req.header_items()}
        check("responses_path_header_and_reserved",
              req_headers.get("x-responses") == "yes"
              and req_headers.get("authorization") == f"Bearer {TEST_KEY}"
              and "application/json" in req_headers.get("content-type", ""))

        check("deadline_not_exceeded", time.monotonic() <= deadline)
    except Exception as exc:  # noqa: BLE001
        report["exception"] = f"{type(exc).__name__}: {exc}"
    finally:
        server.stop()
        shutil.rmtree(tmp, ignore_errors=True)

    report["resources_end"] = resources()
    report["checks"] = checks
    report["passed"] = sum(1 for c in checks if c["ok"])
    report["failed"] = sum(1 for c in checks if not c["ok"])
    report["status"] = "PASS" if report["failed"] == 0 and "exception" not in report else "FAIL"
    report["elapsed_s"] = round(time.monotonic() - started, 3)
    (HERE / "chain_result.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"status": report["status"], "passed": report["passed"],
                      "failed": report["failed"],
                      "failed_checks": [c for c in checks if not c["ok"]],
                      "elapsed_s": report["elapsed_s"]}, ensure_ascii=False))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
