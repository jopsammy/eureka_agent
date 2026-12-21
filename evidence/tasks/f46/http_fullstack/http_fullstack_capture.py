"""f46 P5c-httpfull —— HTTP 全栈端到端尝试（FC9：on 含提示 / off 不含）。

路径类型（明确记录）：**真实 HTTP 全栈 prokaryon**
  - 起真实 `modules/模块i_EurekaProkaryon/session/server.py` 子进程（gateway + exec router
    + 真实 `aep.shard_worker` 分片子进程）；
  - 经真实 HTTP `POST /session` → `POST /session/:id/prompt` 驱动；
  - `EUREKA_PROVIDER_CONTRACT` 指向本地 capture provider（OpenAI 兼容），捕获实际发往
    `/chat/completions` 的请求体；
  - 断言：捕获到请求且 `messages[0].role=="system"`；on 时 system 含环境提示，off 时不含。

两臂（on / off）各起独立 server 子进程；每臂结束按自身 PID 树精确清理。

判据（FC9）：见上方。
器械自检：capture server 每臂必须收到 ≥1 次 POST /chat/completions；0 次 → BLOCKED（不伪造）。

四值：PASS / FAIL / BLOCKED / UNDECIDABLE。
  - BLOCKED：启动窗口 / 端口 / 事件面 / provider 契约 / 建模未进入被测路径；
  - UNDECIDABLE：观测动作未发生 / 超时；
  - FAIL：器械自检成立但 system 内容不符判据。

约束：代码级 deadline + 资源断言 + finally 按 PID 树清理自身进程。
"""

from __future__ import annotations

import json
import os
import queue
import re
import subprocess
import sys
import threading
import time
import traceback
import urllib.error
import urllib.request
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
# HERE = <repo>/test_reports/f46/http_fullstack → 上溯 3 层 = 工程根
_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
_MODULE_I = os.path.join(_REPO_ROOT, "modules", "模块i_EurekaProkaryon")
SESSION_DIR = os.path.join(_MODULE_I, "session")
SERVER_PY = os.path.join(SESSION_DIR, "server.py")

OUT_DIR = HERE
DEADLINE_S = 100.0            # 代码级时间墙（单案 ≤120s，留清理余量）
RSS_LIMIT_MB = 1024.0
AVAIL_FLOOR_MB = 6144.0
STARTUP_WAIT_S = 45.0         # 等 server listening 行
HEALTH_WAIT_S = 20.0          # 等 /healthz ready
CAPTURE_WAIT_S = 30.0         # 等 capture 收到请求
TERMINAL_WAIT_S = 15.0        # 等会话 terminal（信息性）

NO_WINDOW = 0x08000000 if os.name == "nt" else 0
PROVIDER = "capture"
REF_MODEL = "capmodel"
PROVIDER_MODEL = "capture-model"
API_KEY_ENV = "F46_CAPTURE_KEY"
API_KEY = "test-key"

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


# --------------------------------------------------------------------- capture
class _Capture:
    """本地 OpenAI 兼容捕获服务：记录 POST /chat/completions 请求体；支持流式/非流式响应。"""

    def __init__(self) -> None:
        self._requests: list[dict] = []
        self._lock = threading.Lock()
        self._server: ThreadingHTTPServer | None = None
        self.port: int | None = None

    def start(self) -> None:
        outer = self

        class _Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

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
                want_stream = isinstance(body, dict) and bool(body.get("stream"))
                if want_stream:
                    self._respond_stream()
                else:
                    self._respond_plain()

            def _respond_plain(self) -> None:
                payload = {
                    "id": "chatcmpl-capture",
                    "object": "chat.completion",
                    "choices": [
                        {"index": 0, "finish_reason": "stop",
                         "message": {"role": "assistant", "content": "ok",
                                     "tool_calls": []}}
                    ],
                    "usage": {"prompt_tokens": 1, "completion_tokens": 1,
                              "total_tokens": 2},
                    "model": "capture-model",
                }
                data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                self.wfile.flush()

            def _respond_stream(self) -> None:
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Connection", "close")
                self.end_headers()
                chunks = [
                    {"id": "chatcmpl-capture", "object": "chat.completion.chunk",
                     "choices": [{"index": 0, "delta": {"role": "assistant",
                                                        "content": "ok"},
                                  "finish_reason": None}]},
                    {"id": "chatcmpl-capture", "object": "chat.completion.chunk",
                     "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}],
                     "usage": {"prompt_tokens": 1, "completion_tokens": 1,
                               "total_tokens": 2}},
                ]
                try:
                    for chunk in chunks:
                        line = "data: " + json.dumps(chunk, ensure_ascii=False) + "\n\n"
                        self.wfile.write(line.encode("utf-8"))
                        self.wfile.flush()
                    self.wfile.write(b"data: [DONE]\n\n")
                    self.wfile.flush()
                except OSError:
                    pass

            def do_GET(self):  # noqa: N802
                data = b"ok"
                self.send_response(200)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                self.wfile.flush()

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


# ------------------------------------------------------------------- http utils
def _http_json(method: str, url: str, payload: dict | None, timeout_s: float = 5.0):
    data = None
    headers = {}
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json; charset=utf-8"
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            raw = resp.read()
            status = int(resp.status)
    except urllib.error.HTTPError as exc:  # 非 2xx 也返回可解析体
        raw = exc.read()
        status = int(exc.code)
    body = None
    if raw:
        try:
            body = json.loads(raw.decode("utf-8"))
        except Exception:  # noqa: BLE001
            body = {"_raw": raw.decode("utf-8", "replace")[:2000]}
    return status, body


# ------------------------------------------------------------------ server proc
class _ServerProc:
    def __init__(self, env: dict, truth_db: str) -> None:
        self.env = env
        self.truth_db = truth_db
        self.proc: subprocess.Popen | None = None
        self.port: int | None = None
        self.state: str | None = None
        self.lines: list[str] = []
        self._q: queue.Queue = queue.Queue()
        self._reader: threading.Thread | None = None
        self._re_listen = re.compile(r"listening http://127\.0\.0\.1:(\d+).*state=(\S+)")

    def _read_stdout(self) -> None:
        proc = self.proc
        if proc is None or proc.stdout is None:
            return
        try:
            for line in proc.stdout:
                self.lines.append(line.rstrip("\n"))
                self._q.put(line.rstrip("\n"))
        except Exception:  # noqa: BLE001
            pass

    def start(self) -> None:
        self.proc = subprocess.Popen(
            [sys.executable, SERVER_PY, "--host", "127.0.0.1", "--port", "0",
             "--db", self.truth_db],
            cwd=_REPO_ROOT,
            env=self.env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            creationflags=NO_WINDOW,
        )
        self._reader = threading.Thread(target=self._read_stdout, daemon=True)
        self._reader.start()

    def wait_listening(self, limit_s: float) -> None:
        deadline = time.monotonic() + max(1.0, min(limit_s, _remaining()))
        while time.monotonic() < deadline:
            _check_deadline("server_listening")
            try:
                line = self._q.get(timeout=0.2)
            except queue.Empty:
                if self.proc is not None and self.proc.poll() is not None:
                    raise RuntimeError(
                        "server 进程提前退出 rc=%s stderr_tail=%s"
                        % (self.proc.returncode, self._stderr_tail()))
                continue
            match = self._re_listen.search(line)
            if match:
                self.port = int(match.group(1))
                self.state = match.group(2)
                return
        raise TimeoutError("server 未在 %.1fs 内打印 listening 行" % limit_s)

    def _stderr_tail(self) -> str:
        proc = self.proc
        if proc is None or proc.stderr is None:
            return ""
        try:
            text = proc.stderr.read()
        except Exception:  # noqa: BLE001
            return ""
        return (text or "")[-2000:]

    def healthz(self, limit_s: float) -> tuple[bool, dict]:
        if self.port is None:
            return False, {"error": "no_port"}
        url = "http://127.0.0.1:%d/healthz" % self.port
        deadline = time.monotonic() + max(1.0, min(limit_s, _remaining()))
        last: dict = {}
        while time.monotonic() < deadline:
            _check_deadline("healthz")
            try:
                status, body = _http_json("GET", url, None, timeout_s=2.0)
            except Exception as exc:  # noqa: BLE001
                last = {"error": "%s: %s" % (type(exc).__name__, exc)}
                time.sleep(0.1)
                continue
            last = {"status": status, "body": body}
            if status == 200:
                return True, last
            time.sleep(0.1)
        return False, last

    def kill_tree(self) -> dict:
        proc = self.proc
        if proc is None:
            return {"method": "none"}
        info: dict = {"pid": proc.pid, "method": "none", "rc": None}
        try:
            completed = subprocess.run(
                ["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL, creationflags=NO_WINDOW, timeout=20,
            )
            info["method"] = "taskkill" if completed.returncode == 0 else "taskkill_rc_%d" % completed.returncode
        except Exception as exc:  # noqa: BLE001
            info["method"] = "taskkill_error:%s" % type(exc).__name__
            try:
                proc.kill()
            except Exception:  # noqa: BLE001
                pass
        try:
            info["rc"] = proc.wait(timeout=10)
        except Exception:  # noqa: BLE001
            pass
        return info


def _build_child_env(capture_port: int, truth_db: str, kernel_log: str,
                     arm: str, contract_path: str) -> dict:
    env = dict(os.environ)
    # 清除外部泄漏（确保自起 inline gateway / 受控提示开关）。
    for key in (
        "EUREKA_GATEWAY_WRITE_URL", "EUREKA_PROKARYON_WRITE_TOKEN",
        "EUREKA_EXEC_CONFIG",
        "EUREKA_SYSTEM_HINT_SCOPE", "EUREKA_SYSTEM_HINT_OS",
        "EUREKA_SYSTEM_HINT_CHINESE", "EUREKA_SYSTEM_HINT_TEXT",
        "EUREKA_PROVIDER_CONTRACT", "EUREKA_MODEL_REF",
    ):
        env.pop(key, None)
    env.update({
        "EUREKA_PROVIDER_CONTRACT": contract_path,
        "EUREKA_MODEL_REF": "%s/%s" % (PROVIDER, REF_MODEL),
        API_KEY_ENV: API_KEY,
        "EUREKA_TRUTH_DB": truth_db,
        "EUREKA_KERNEL_LOG_PATH": kernel_log,
        "EUREKA_SYSTEM_HINT": arm,
        "AEP_MODE": "fixed",
        "AEP_MIN": "1",
        "AEP_MAX": "1",
        "EUREKA_COLD_CONSUMER": "0",
        "EUREKA_MODEL_RUNNER": "active",
        "F701_MODEL_STREAM": "0",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONIOENCODING": "utf-8",
    })
    return env


def _write_contract(path: str, capture_port: int) -> str:
    contract = {
        "providers": {
            PROVIDER: {
                "base_url": "http://127.0.0.1:%d" % capture_port,
                "api_key_env": API_KEY_ENV,
                "models": {REF_MODEL: PROVIDER_MODEL},
            }
        }
    }
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(contract, fh, ensure_ascii=False)
    return path


def _first_system(body: dict) -> tuple[str | None, list]:
    messages = body.get("messages") if isinstance(body, dict) else None
    if not isinstance(messages, list):
        return None, []
    for msg in messages:
        if isinstance(msg, dict) and msg.get("role") == "system":
            return msg.get("content"), messages
    return None, messages


# ----------------------------------------------------------------------- arms
def _run_arm(arm: str, capture: _Capture, tmpdir: str, expected_hint: str | None) -> dict:
    """起独立 server、驱动 HTTP 全栈、捕获并取证一臂。返回 arm 结果字典。"""
    _check_deadline("arm_%s_start" % arm)
    base_count = len(capture.snapshot())
    truth_db = os.path.join(tmpdir, "truth_%s.db" % arm)
    kernel_log = os.path.join(tmpdir, "kernel_%s.log" % arm)
    contract_path = os.path.join(tmpdir, "contract_%s.json" % arm)
    _write_contract(contract_path, int(capture.port))

    result: dict = {
        "arm": arm,
        "env_EUREKA_SYSTEM_HINT": arm,
        "capture_base_url": "http://127.0.0.1:%d" % capture.port,
        "expected_hint_text": expected_hint,
        "verdict": "UNDECIDABLE",
        "reason": "",
    }
    server = _ServerProc(
        _build_child_env(int(capture.port), truth_db, kernel_log, arm, contract_path),
        truth_db,
    )
    result["server"] = server
    try:
        _write_progress("arm_%s_start_server" % arm)
        server.start()
        server.wait_listening(STARTUP_WAIT_S)
        result["server_port"] = server.port
        result["server_state"] = server.state
        if not (server.state or "").startswith("ready"):
            result["verdict"] = "BLOCKED"
            result["reason"] = "server_state_not_ready: %s" % server.state
            result["server_stdout_tail"] = server.lines[-10:]
            return result

        ready, health = server.healthz(HEALTH_WAIT_S)
        result["healthz"] = health
        if not ready:
            result["verdict"] = "BLOCKED"
            result["reason"] = "healthz_not_ready: %s" % json.dumps(
                health, ensure_ascii=False)[:300]
            return result

        base_url = "http://127.0.0.1:%d" % server.port
        _write_progress("arm_%s_create_session" % arm)
        status, body = _http_json(
            "POST", base_url + "/session",
            {"agent": "eureka",
             "model": {"provider": PROVIDER, "model_id": REF_MODEL}},
            timeout_s=10.0)
        result["create_session_status"] = status
        result["create_session_body"] = body
        if status >= 400 or not isinstance(body, dict):
            result["verdict"] = "BLOCKED"
            result["reason"] = "create_session_failed: %s %s" % (
                status, json.dumps(body, ensure_ascii=False)[:300])
            return result
        sid = body.get("session_id") or body.get("id")
        result["session_id"] = sid
        if not isinstance(sid, str) or not sid:
            result["verdict"] = "BLOCKED"
            result["reason"] = "create_session_no_session_id"
            return result

        _write_progress("arm_%s_prompt" % arm)
        pstatus, pbody = _http_json(
            "POST", "%s/session/%s/prompt" % (base_url, sid),
            {"text": "hello"}, timeout_s=10.0)
        result["prompt_status"] = pstatus
        result["prompt_body"] = pbody
        if pstatus >= 400:
            result["verdict"] = "BLOCKED"
            result["reason"] = "prompt_rejected: %s %s" % (
                pstatus, json.dumps(pbody, ensure_ascii=False)[:300])
            return result

        # 等 capture 收到新请求（有界）。
        _write_progress("arm_%s_wait_capture" % arm)
        cap_deadline = time.monotonic() + max(1.0, min(CAPTURE_WAIT_S, _remaining()))
        new_reqs: list[dict] = []
        while time.monotonic() < cap_deadline:
            _check_deadline("arm_%s_capture" % arm)
            snap = capture.snapshot()
            if len(snap) > base_count:
                new_reqs = snap[base_count:]
                break
            time.sleep(0.05)
        result["new_request_count"] = len(new_reqs)

        # 观察终态（信息性，有界；不阻断 capture 判据）。
        state_deadline = time.monotonic() + max(1.0, min(TERMINAL_WAIT_S, _remaining()))
        terminal_state = None
        while time.monotonic() < state_deadline:
            if _remaining() <= 0:
                break
            try:
                sstatus, sbody = _http_json(
                    "GET", "%s/session/%s/state" % (base_url, sid), None, timeout_s=3.0)
                if isinstance(sbody, dict):
                    terminal_state = sbody.get("state")
                    if terminal_state == "terminal":
                        break
            except Exception:  # noqa: BLE001
                pass
            time.sleep(0.1)
        result["terminal_state"] = terminal_state

        if not new_reqs:
            # 器械未观测到模型请求 —— 不判产品红/绿。
            result["verdict"] = "BLOCKED"
            result["reason"] = "capture_received_no_request (instrument self-check failed; "
            result["reason"] += "terminal_state=%s prompt_status=%s)" % (
                terminal_state, pstatus)
            return result

        req = new_reqs[-1]
        body_req = req.get("body") if isinstance(req, dict) else {}
        system_content, messages = _first_system(body_req)
        roles = [m.get("role") for m in messages if isinstance(m, dict)]
        first_role = messages[0].get("role") if (messages and isinstance(messages[0], dict)) else None
        contains = bool(
            isinstance(expected_hint, str) and expected_hint
            and isinstance(system_content, str) and expected_hint in system_content
        )
        result.update({
            "request_path": req.get("path"),
            "request_model": body_req.get("model") if isinstance(body_req, dict) else None,
            "request_stream": body_req.get("stream") if isinstance(body_req, dict) else None,
            "messages_count": len(messages),
            "messages_roles": roles,
            "first_role": first_role,
            "first_is_system": first_role == "system",
            "system_contains_hint": contains,
            "system_len": len(system_content) if isinstance(system_content, str) else None,
            "system_tail": (system_content[-160:] if isinstance(system_content, str) else None),
        })
        # 成功观测到模型请求：交给跨臂 _judge 判定 PASS/FAIL（此处不预判产品红绿）。
        result["verdict"] = "OBSERVED"
        result["reason"] = ""
        return result
    except TimeoutError as exc:
        result["verdict"] = "UNDECIDABLE"
        result["reason"] = "timeout: %s" % exc
        return result
    except Exception as exc:  # noqa: BLE001
        result["verdict"] = "BLOCKED"
        result["reason"] = "arm_error: %s: %s" % (type(exc).__name__, exc)
        result["trace"] = traceback.format_exc()[-2000:]
        return result
    finally:
        try:
            result["cleanup"] = server.kill_tree()
        except Exception as exc:  # noqa: BLE001
            result["cleanup"] = {"error": "%s: %s" % (type(exc).__name__, exc)}


def _judge(arm_on: dict, arm_off: dict, expected_hint: str | None) -> tuple[str, str, dict]:
    checks = {
        "on_capture_ge_1": arm_on.get("new_request_count", 0) >= 1,
        "off_capture_ge_1": arm_off.get("new_request_count", 0) >= 1,
        "on_first_role_system": bool(arm_on.get("first_is_system")),
        "off_first_role_system": bool(arm_off.get("first_is_system")),
        "on_system_contains_hint": bool(arm_on.get("system_contains_hint")),
        "off_system_absent_hint": not bool(arm_off.get("system_contains_hint")),
    }
    detail = {"checks": checks, "expected_hint_text": expected_hint}
    if expected_hint is None:
        return "BLOCKED", "system_env_detection_returned_none (cannot predict hint text)", detail
    if not (arm_on.get("new_request_count", 0) >= 1 and arm_off.get("new_request_count", 0) >= 1):
        return "BLOCKED", "instrument_self_check_failed: one arm captured no model request", detail
    if all(checks.values()):
        return "PASS", "FC9 satisfied on real HTTP full stack (on contains hint, off absent, messages[0]=system)", detail
    failed = [k for k, v in checks.items() if not v]
    return "FAIL", "FC9 checks failed: %s" % ", ".join(failed), detail


# ------------------------------------------------------------------------ main
def main() -> int:
    verdict = "UNDECIDABLE"
    reason = ""
    detail: dict = {}
    capture = _Capture()
    summary: dict = {
        "path_type": "real HTTP full stack prokaryon (server.py gateway+exec router+shard_worker)"
                     " + local capture provider",
        "note": "真实 HTTP /session + /session/:id/prompt 驱动；provider 请求体由本地 capture 捕获",
        "ts_start": _utc(),
    }
    servers: list[_ServerProc] = []
    tmpdir = None
    try:
        _write_progress("preflight")
        avail = _avail_mb()
        summary["avail_mb_before"] = None if avail is None else round(avail, 1)
        if avail is not None and avail < AVAIL_FLOOR_MB:
            verdict = "BLOCKED"
            reason = "resource_avail_low avail=%.1f < %.1f" % (avail, AVAIL_FLOOR_MB)
            _write_case_result(verdict, reason, {"avail_mb": avail})
            return 0

        if not os.path.isfile(SERVER_PY):
            verdict = "BLOCKED"
            reason = "server.py_not_found: %s" % SERVER_PY
            _write_case_result(verdict, reason, {})
            return 0

        # 预测本机检测结果（父进程与子进程同机；环境 override 已清除）。
        if SESSION_DIR not in sys.path:
            sys.path.insert(0, SESSION_DIR)
        expected_hint = None
        try:
            import system_env_hint  # noqa: E402

            expected_hint = system_env_hint.build_hint_text(
                system_env_hint.detect_system_env())
        except Exception as exc:  # noqa: BLE001
            summary["detect_error"] = "%s: %s" % (type(exc).__name__, exc)
        summary["expected_hint_text"] = expected_hint

        import tempfile

        tmpdir = tempfile.mkdtemp(prefix="f46_httpfull_")
        summary["tmpdir"] = tmpdir

        capture.start()
        _check_deadline("capture_start")
        summary["capture_port"] = capture.port

        # ---------------- ON ----------------
        _write_progress("drive_on")
        arm_on = _run_arm("on", capture, tmpdir, expected_hint)
        servers.append(arm_on.pop("server", None))
        summary["arm_on"] = arm_on
        _write_json(os.path.join(OUT_DIR, "capture_on.json"), _arm_evidence("on", arm_on))
        if arm_on.get("verdict") == "BLOCKED":
            verdict = "BLOCKED"
            reason = "on_arm_blocked: %s" % arm_on.get("reason")
            summary["verdict"] = verdict
            summary["reason"] = reason
            summary["ts_end"] = _utc()
            _write_json(os.path.join(OUT_DIR, "http_fullstack_result.json"), summary)
            _write_case_result(verdict, reason, {"arm_on": arm_on})
            return 0
        if arm_on.get("verdict") == "UNDECIDABLE":
            verdict = "UNDECIDABLE"
            reason = "on_arm_undecidable: %s" % arm_on.get("reason")
            summary["verdict"] = verdict
            summary["reason"] = reason
            summary["ts_end"] = _utc()
            _write_json(os.path.join(OUT_DIR, "http_fullstack_result.json"), summary)
            _write_case_result(verdict, reason, {"arm_on": arm_on})
            return 0

        # ---------------- OFF ----------------
        _write_progress("drive_off")
        arm_off = _run_arm("off", capture, tmpdir, expected_hint)
        servers.append(arm_off.pop("server", None))
        summary["arm_off"] = arm_off
        _write_json(os.path.join(OUT_DIR, "capture_off.json"), _arm_evidence("off", arm_off))
        if arm_off.get("verdict") == "BLOCKED":
            verdict = "BLOCKED"
            reason = "off_arm_blocked: %s" % arm_off.get("reason")
            summary["verdict"] = verdict
            summary["reason"] = reason
            summary["ts_end"] = _utc()
            _write_json(os.path.join(OUT_DIR, "http_fullstack_result.json"), summary)
            _write_case_result(verdict, reason, {"arm_off": arm_off})
            return 0
        if arm_off.get("verdict") == "UNDECIDABLE":
            verdict = "UNDECIDABLE"
            reason = "off_arm_undecidable: %s" % arm_off.get("reason")
            summary["verdict"] = verdict
            summary["reason"] = reason
            summary["ts_end"] = _utc()
            _write_json(os.path.join(OUT_DIR, "http_fullstack_result.json"), summary)
            _write_case_result(verdict, reason, {"arm_off": arm_off})
            return 0

        # ---------------- 判定（FC9）----------------
        _write_progress("judge")
        verdict, reason, judge_detail = _judge(arm_on, arm_off, expected_hint)
        summary["checks"] = judge_detail["checks"]
        summary["verdict"] = verdict
        summary["reason"] = reason

        rss = _rss_mb()
        avail_after = _avail_mb()
        summary["rss_mb"] = None if rss is None else round(rss, 1)
        summary["avail_mb_after"] = None if avail_after is None else round(avail_after, 1)
        summary["ts_end"] = _utc()

        if rss is not None and rss > RSS_LIMIT_MB:
            verdict = "BLOCKED"
            reason = "rss_limit_exceeded rss=%.1f > %.1f" % (rss, RSS_LIMIT_MB)
            summary["verdict"] = verdict
            summary["reason"] = reason
        elif avail_after is not None and avail_after < AVAIL_FLOOR_MB:
            verdict = "BLOCKED"
            reason = "avail_below_floor_after avail=%.1f < %.1f" % (avail_after, AVAIL_FLOOR_MB)
            summary["verdict"] = verdict
            summary["reason"] = reason

        _write_json(os.path.join(OUT_DIR, "http_fullstack_result.json"), summary)
        _write_case_result(verdict, reason, {
            "checks": judge_detail["checks"],
            "expected_hint_text": expected_hint,
            "on_new_request_count": arm_on.get("new_request_count"),
            "off_new_request_count": arm_off.get("new_request_count"),
            "rss_mb": summary.get("rss_mb"),
            "avail_mb_after": summary.get("avail_mb_after"),
        })
        return 0

    except TimeoutError as exc:
        verdict = "UNDECIDABLE"
        reason = "timeout: %s" % exc
        summary["verdict"] = verdict
        summary["reason"] = reason
        summary["ts_end"] = _utc()
        try:
            _write_json(os.path.join(OUT_DIR, "http_fullstack_result.json"), summary)
        except Exception:  # noqa: BLE001
            pass
        _write_case_result(verdict, reason, {"trace": traceback.format_exc()[-2000:]})
        return 0
    except Exception as exc:  # noqa: BLE001
        verdict = "UNDECIDABLE"
        reason = "script_error: %s: %s" % (type(exc).__name__, exc)
        summary["verdict"] = verdict
        summary["reason"] = reason
        summary["trace"] = traceback.format_exc()[-4000:]
        summary["ts_end"] = _utc()
        try:
            _write_json(os.path.join(OUT_DIR, "http_fullstack_result.json"), summary)
        except Exception:  # noqa: BLE001
            pass
        _write_case_result(verdict, reason, {"trace": traceback.format_exc()[-4000:]})
        return 0
    finally:
        # 兜底：清理可能仍存活的 server（按自身 PID 树）。
        for srv in servers:
            if srv is not None:
                try:
                    srv.kill_tree()
                except Exception:  # noqa: BLE001
                    pass
        try:
            capture.stop()
        except Exception:  # noqa: BLE001
            pass
        try:
            _write_progress("closeout:" + verdict)
        except Exception:  # noqa: BLE001
            pass


def _arm_evidence(arm: str, result: dict) -> dict:
    keep = {
        "arm": arm,
        "env": {"EUREKA_SYSTEM_HINT": arm},
        "server_port": result.get("server_port"),
        "server_state": result.get("server_state"),
        "healthz": result.get("healthz"),
        "create_session_status": result.get("create_session_status"),
        "prompt_status": result.get("prompt_status"),
        "session_id": result.get("session_id"),
        "new_request_count": result.get("new_request_count"),
        "request_path": result.get("request_path"),
        "request_model": result.get("request_model"),
        "request_stream": result.get("request_stream"),
        "messages_count": result.get("messages_count"),
        "messages_roles": result.get("messages_roles"),
        "first_role": result.get("first_role"),
        "first_is_system": result.get("first_is_system"),
        "system_contains_hint": result.get("system_contains_hint"),
        "system_len": result.get("system_len"),
        "system_tail": result.get("system_tail"),
        "expected_hint_text": result.get("expected_hint_text"),
        "terminal_state": result.get("terminal_state"),
        "verdict": result.get("verdict"),
        "reason": result.get("reason"),
        "cleanup": result.get("cleanup"),
        "timestamp": _utc(),
    }
    return keep


if __name__ == "__main__":
    sys.exit(main())
