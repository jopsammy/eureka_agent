"""f46 P5c 通道 B capture 叶 —— 真实 prokaryon 路径 system 环境提示取证（FC9）。

路径类型（明确记录）：**in-process 真实 prokaryon 路径**
  ExecutionService（真实执行面） + ModelRunner（真实 OpenAI 兼容调用器）
  + 本地 HTTP capture server（记录实际发往 /chat/completions 的请求体）。
  这不是纯 build_system_text 单测：触摸发线程、真实 prompt 装配、
  真实流式/非流式 provider 请求构造、真实 urllib POST。

判据（FC9）：
  - EUREKA_SYSTEM_HINT=on  → 真实模型请求 messages[0].role=="system" 且 content 含环境提示；
  - EUREKA_SYSTEM_HINT=off → 模型请求 system content 不含环境提示。

器械自检：
  - capture server 必须至少收到 1 次 POST /chat/completions；收到 0 次 → BLOCKED（不伪造）。

证据落点：
  - test_reports/f46/channel_b/capture_on.json
  - test_reports/f46/channel_b/capture_off.json
  - test_reports/f46/channel_b/REPORT.md
  - case_result.json（写入 env TEST_WALL_CASE_RESULT_FILE，供适配器读取四值判定）

约束：代码级 deadline + 资源断言 + finally 关闭本地 server。
"""

from __future__ import annotations

import json
import os
import sys
import threading
import time
import traceback
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
# HERE = <repo>/test_reports/f46/channel_b → 上溯 3 层 = 工程根
_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
_MODULE_I = os.path.join(_REPO_ROOT, "modules", "模块i_EurekaProkaryon")
SESSION_DIR = os.path.join(_MODULE_I, "session")
AEP_DIR = os.path.join(_MODULE_I, "aep")
for _p in (SESSION_DIR, AEP_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

OUT_DIR = HERE
DEADLINE_S = 100.0          # 代码级时间墙（单案 ≤120s，留余量）
RSS_LIMIT_MB = 1024.0
AVAIL_FLOOR_MB = 6144.0
WAIT_TERMINAL_S = 60.0

_START = time.monotonic()


def _elapsed() -> float:
    return time.monotonic() - _START


def _remaining() -> float:
    return DEADLINE_S - _elapsed()


def _check_deadline(tag: str) -> None:
    if _remaining() <= 0:
        raise TimeoutError("code-level deadline %.1fs exceeded at %s" % (DEADLINE_S, tag))


def _utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def _write_progress(stage: str) -> None:
    path = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if not path:
        return
    try:
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(json.dumps({"stage": stage, "ts": _utc()}, ensure_ascii=False))
    except Exception:  # noqa: BLE001
        pass


def _avail_mb():
    try:
        import psutil  # type: ignore

        return float(psutil.virtual_memory().available) / (1024.0 * 1024.0)
    except Exception:  # noqa: BLE001
        pass
    try:
        import ctypes

        class _MEMSTATUSEX(ctypes.Structure):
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

        stat = _MEMSTATUSEX()
        stat.dwLength = ctypes.sizeof(_MEMSTATUSEX)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))
        return float(stat.ullAvailPhys) / (1024.0 * 1024.0)
    except Exception:  # noqa: BLE001
        return None


def _rss_mb():
    try:
        import psutil  # type: ignore

        return float(psutil.Process(os.getpid()).memory_info().rss) / (1024.0 * 1024.0)
    except Exception:  # noqa: BLE001
        return None


class _Capture:
    """本地 OpenAI 兼容捕获服务：记录 POST /chat/completions 请求体。"""

    def __init__(self) -> None:
        self._requests: list[dict] = []
        self._lock = threading.Lock()
        self._server: ThreadingHTTPServer | None = None
        self.port: int | None = None

    def start(self) -> None:
        outer = self

        class _Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):  # noqa: D401 - 静默
                return

            def do_POST(self):  # noqa: N802
                try:
                    length = int(self.headers.get("Content-Length") or 0)
                except Exception:  # noqa: BLE001
                    length = 0
                raw = self.rfile.read(length) if length > 0 else b""
                try:
                    body = json.loads(raw.decode("utf-8") or "{}")
                except Exception:  # noqa: BLE001
                    body = {"_raw": raw.decode("utf-8", "replace")}
                with outer._lock:
                    outer._requests.append(
                        {"path": self.path, "body": body, "ts": _utc()}
                    )
                payload = {
                    "choices": [
                        {"message": {"role": "assistant", "content": "ok", "tool_calls": []}}
                    ],
                    "usage": {},
                    "model": "capture",
                }
                data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def do_GET(self):  # noqa: N802
                data = b"ok"
                self.send_response(200)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        self._server.daemon_threads = True
        self.port = int(self._server.server_address[1])
        threading.Thread(target=self._server.serve_forever, daemon=True).start()

    def stop(self) -> None:
        server = self._server
        if server is not None:
            try:
                server.shutdown()
            except Exception:  # noqa: BLE001
                pass
            try:
                server.server_close()
            except Exception:  # noqa: BLE001
                pass

    def snapshot(self) -> list[dict]:
        with self._lock:
            return list(self._requests)


# ---- 延迟导入真实 prokaryon 组件（路径已就绪）----
from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from execution import ExecutionService  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from model_runner import ModelRunner  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402
import prompt_assembly  # noqa: E402
import system_env_hint  # noqa: E402


def _build_service(runner, instance_id: str) -> ExecutionService:
    port = FakeEventPort()
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1),
                manage_processes=False)
    controller = AepController(port, executor_id=instance_id, pool=pool)
    cfg = ExecConfig.from_env(env={"EUREKA_INSTANCE_ID": instance_id})
    return ExecutionService(port=port, pool=pool, controller=controller,
                            config=cfg, runner=runner)


def _wait_terminal(service: ExecutionService, sid: str, tag: str) -> bool:
    limit = min(WAIT_TERMINAL_S, max(1.0, _remaining()))
    deadline = time.monotonic() + limit
    while time.monotonic() < deadline:
        _check_deadline(tag)
        try:
            if service.state(sid).get("state") == "terminal":
                return True
        except Exception:  # noqa: BLE001
            pass
        time.sleep(0.02)
    try:
        return service.state(sid).get("state") == "terminal"
    except Exception:  # noqa: BLE001
        return False


def _run_turn(service: ExecutionService, tag: str) -> bool:
    status, frame = service.create_session({
        "agent": "eureka",
        "model": {"provider": "capture", "model_id": "capture"},
    })
    if status != 201:
        raise RuntimeError("create_session failed: %s %s" % (status, frame))
    sid = frame["session_id"]
    code, prompt_frame = service.prompt(sid, {"text": "hello"})
    if code != 202:
        raise RuntimeError("prompt failed: %s %s" % (code, prompt_frame))
    return _wait_terminal(service, sid, tag)


def _first_system(body: dict) -> tuple[str | None, list[dict]]:
    messages = body.get("messages") if isinstance(body, dict) else None
    if not isinstance(messages, list):
        return None, []
    for msg in messages:
        if isinstance(msg, dict) and msg.get("role") == "system":
            return msg.get("content"), messages
    return None, messages


def _write_json(path: str, data: dict) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def _write_case_result(verdict: str, reason: str, detail: dict) -> None:
    path = os.environ.get("TEST_WALL_CASE_RESULT_FILE") or os.path.join(
        OUT_DIR, "case_result.json")
    data = {"status": verdict, "reason": reason, "detail": detail, "ts": _utc()}
    try:
        _write_json(path, data)
    except Exception:  # noqa: BLE001
        pass


def main() -> int:
    verdict = "UNDECIDABLE"
    reason = ""
    detail: dict = {}
    capture = _Capture()
    result = {
        "path_type": "in-process real prokaryon (ExecutionService + ModelRunner + HTTP capture)",
        "note": "非纯 build_system_text 单测：真实执行面/真实 provider 请求构造/真实 urllib POST",
    }
    try:
        _write_progress("preflight")
        avail = _avail_mb()
        result["avail_mb_before"] = None if avail is None else round(avail, 1)
        if avail is not None and avail < AVAIL_FLOOR_MB:
            verdict = "BLOCKED"
            reason = "resource_avail_low avail=%.1f < %.1f" % (avail, AVAIL_FLOOR_MB)
            detail = {"avail_mb": avail}
            _write_case_result(verdict, reason, detail)
            return 0

        # 清理外部泄漏的 override，只保留受控的 EUREKA_SYSTEM_HINT 开关。
        for _k in (
            "EUREKA_SYSTEM_HINT_SCOPE", "EUREKA_SYSTEM_HINT_OS",
            "EUREKA_SYSTEM_HINT_CHINESE", "EUREKA_SYSTEM_HINT_TEXT",
            "EUREKA_PROVIDER_CONTRACT",
        ):
            os.environ.pop(_k, None)

        capture.start()
        _check_deadline("capture_start")
        base_url = "http://127.0.0.1:%d" % capture.port
        runner = ModelRunner(api_key="test-key", base_url=base_url,
                             model="capture", stream=False)
        result["base_url"] = base_url
        result["runner_model"] = runner.model
        result["runner_stream"] = runner.stream

        # ---------------- ON ----------------
        _write_progress("drive_on")
        os.environ["EUREKA_SYSTEM_HINT"] = "on"
        prompt_assembly._CACHE.clear()
        cfg_on = ExecConfig.from_env(env={"EUREKA_INSTANCE_ID": "inst-f46-b-on"})
        expected = system_env_hint.get_system_hint(cfg_on, "eureka")
        result["expected_hint_text"] = expected

        svc_on = _build_service(runner, "inst-f46-b-on")
        ok_on = _run_turn(svc_on, "on")
        on_requests = capture.snapshot()
        on_count = len(on_requests)
        result["on_terminal_reached"] = ok_on
        result["on_request_count"] = on_count

        on_body = on_requests[-1]["body"] if on_requests else {}
        on_system, on_messages = _first_system(on_body)
        on_system_ok = (
            bool(on_messages)
            and isinstance(on_messages[0], dict)
            and on_messages[0].get("role") == "system"
        )
        on_contains = bool(
            expected is not None and isinstance(on_system, str) and expected in on_system
        )
        on_evidence = {
            "path_type": result["path_type"],
            "env": {"EUREKA_SYSTEM_HINT": "on"},
            "expected_hint_text": expected,
            "request_count": on_count,
            "request_paths": [r.get("path") for r in on_requests],
            "on_terminal_reached": ok_on,
            "messages_count": len(on_messages),
            "messages_roles": [m.get("role") for m in on_messages
                               if isinstance(m, dict)],
            "first_role": (on_messages[0].get("role") if on_messages else None),
            "first_is_system": on_system_ok,
            "system_contains_hint": on_contains,
            "system_content": on_system,
            "model": on_body.get("model") if isinstance(on_body, dict) else None,
            "base_url": base_url,
            "timestamp": _utc(),
        }
        _write_json(os.path.join(OUT_DIR, "capture_on.json"), on_evidence)

        # 器械自检：capture server 必须收到请求，否则不得进入判绿。
        if on_count < 1:
            verdict = "BLOCKED"
            reason = "capture_server_received_no_request (instrument self-check failed)"
            detail = {"on_request_count": on_count}
            _write_case_result(verdict, reason, detail)
            return 0
        if expected is None:
            verdict = "BLOCKED"
            reason = "system_env_detection_returned_none (cannot prove hint injection)"
            detail = {"expected_hint_text": None}
            _write_case_result(verdict, reason, detail)
            return 0

        # ---------------- OFF ----------------
        _write_progress("drive_off")
        os.environ["EUREKA_SYSTEM_HINT"] = "off"
        prompt_assembly._CACHE.clear()
        svc_off = _build_service(runner, "inst-f46-b-off")
        ok_off = _run_turn(svc_off, "off")
        all_requests = capture.snapshot()
        off_requests = all_requests[on_count:]
        result["off_terminal_reached"] = ok_off
        result["off_request_count"] = len(off_requests)

        off_body = off_requests[-1]["body"] if off_requests else {}
        off_system, off_messages = _first_system(off_body)
        off_system_ok = (
            bool(off_messages)
            and isinstance(off_messages[0], dict)
            and off_messages[0].get("role") == "system"
        )
        off_contains = bool(
            expected is not None and isinstance(off_system, str) and expected in off_system
        )
        off_evidence = {
            "path_type": result["path_type"],
            "env": {"EUREKA_SYSTEM_HINT": "off"},
            "expected_hint_text": expected,
            "request_count": len(off_requests),
            "request_paths": [r.get("path") for r in off_requests],
            "off_terminal_reached": ok_off,
            "messages_count": len(off_messages),
            "messages_roles": [m.get("role") for m in off_messages
                               if isinstance(m, dict)],
            "first_role": (off_messages[0].get("role") if off_messages else None),
            "first_is_system": off_system_ok,
            "system_contains_hint": off_contains,
            "system_content": off_system,
            "model": off_body.get("model") if isinstance(off_body, dict) else None,
            "base_url": base_url,
            "timestamp": _utc(),
        }
        _write_json(os.path.join(OUT_DIR, "capture_off.json"), off_evidence)

        if len(off_requests) < 1:
            verdict = "BLOCKED"
            reason = "off_run_capture_server_received_no_request (instrument self-check failed)"
            detail = {"off_request_count": len(off_requests)}
            _write_case_result(verdict, reason, detail)
            return 0

        # ---------------- 判定（FC9）----------------
        _write_progress("judge")
        checks = {
            "on_request_count_ge_1": on_count >= 1,
            "off_request_count_ge_1": len(off_requests) >= 1,
            "on_terminal_reached": ok_on,
            "off_terminal_reached": ok_off,
            "on_first_role_system": on_system_ok,
            "off_first_role_system": off_system_ok,
            "on_system_contains_hint": on_contains,
            "off_system_absent_hint": not off_contains,
        }
        result["checks"] = checks
        result["hint_snippet"] = (expected[:80] if expected else None)
        result["on_system_snippet"] = (
            on_system[:200] if isinstance(on_system, str) else None)
        result["on_system_tail"] = (
            on_system[-200:] if isinstance(on_system, str) else None)
        result["off_system_snippet"] = (
            off_system[:200] if isinstance(off_system, str) else None)

        if all(checks.values()):
            verdict = "PASS"
            reason = "FC9 satisfied: on-system contains env hint; off-system absent; capture instrument saw requests"
        else:
            verdict = "FAIL"
            failed = [k for k, v in checks.items() if not v]
            reason = "FC9 failed checks: %s" % ", ".join(failed)

        rss = _rss_mb()
        avail_after = _avail_mb()
        result["rss_mb"] = None if rss is None else round(rss, 1)
        result["avail_mb_after"] = None if avail_after is None else round(avail_after, 1)
        result["expected_hint_text"] = expected
        result["timestamp"] = _utc()

        _write_json(os.path.join(OUT_DIR, "capture_summary.json"), result)

        if rss is not None and rss > RSS_LIMIT_MB:
            verdict = "BLOCKED"
            reason = "rss_limit_exceeded rss=%.1f > %.1f" % (rss, RSS_LIMIT_MB)
        elif avail_after is not None and avail_after < AVAIL_FLOOR_MB:
            verdict = "BLOCKED"
            reason = "avail_below_floor_after avail=%.1f < %.1f" % (
                avail_after, AVAIL_FLOOR_MB)

        detail = {
            "checks": checks,
            "on_request_count": on_count,
            "off_request_count": len(off_requests),
            "expected_hint_text": expected,
            "rss_mb": result.get("rss_mb"),
            "avail_mb_after": result.get("avail_mb_after"),
        }
        _write_case_result(verdict, reason, detail)
        return 0

    except TimeoutError as exc:
        verdict = "UNDECIDABLE"
        reason = "timeout: %s" % exc
        _write_case_result(verdict, reason, {"trace": traceback.format_exc()[-2000:]})
        return 0
    except Exception as exc:  # noqa: BLE001
        verdict = "UNDECIDABLE"
        reason = "script_error: %s: %s" % (type(exc).__name__, exc)
        _write_case_result(verdict, reason, {"trace": traceback.format_exc()[-4000:]})
        return 0
    finally:
        try:
            capture.stop()
        except Exception:  # noqa: BLE001
            pass
        try:
            _write_progress("closeout:" + verdict)
        except Exception:  # noqa: BLE001
            pass


if __name__ == "__main__":
    sys.exit(main())
