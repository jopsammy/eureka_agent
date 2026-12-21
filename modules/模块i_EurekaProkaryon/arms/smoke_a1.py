"""A1 真机 smoke（仅 1 次，真实 provider；费用受控）。

前置：env ``DEEPSEEK_API_KEY`` 由外部注入（本脚本不读任何 auth.json、不落盘密钥）。
缺失 → 直接输出单行 JSON ``{"status":"BLOCKED","reason":"model_credential_missing"}``，
不发起任何 API 调用。

流程：gateway + exec router + 1 真进程分片 → create → prompt
「Reply with exactly: A1-OK」→ 等 terminal → 断言账本含
``session.created`` / ``message.assistant`` / ``session.terminal`` → 单行 JSON。

代码级时间墙：整案 ≤120s（threading.Timer → os._exit(99)）；单步 ≤30s。
"""

from __future__ import annotations

import json
import os
import sys
import threading
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_SESSION_DIR = os.path.join(_MODULE_DIR, "session")
for _path in (_SESSION_DIR, _MODULE_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

WHOLE_WALL_S = 120.0
STEP_WALL_S = 30.0


def _arm(seconds: float, label: str, code: int) -> threading.Timer:
    def _fire() -> None:
        sys.stderr.write(f"\n[WALL] {label} exceeded {seconds:.0f}s -> abort\n")
        sys.stderr.flush()
        os._exit(code)
    timer = threading.Timer(max(0.5, seconds), _fire)
    timer.daemon = True
    timer.start()
    return timer


def _emit(payload: dict) -> None:
    print(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), flush=True)


def main(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description="A1 smoke（默认真实 provider；--fake 零费用）")
    parser.add_argument("--fake", action="store_true", help="用本地 fake provider（非真实模型）")
    args = parser.parse_args(argv)
    provider = "fake" if args.fake else "deepseek"

    timer = _arm(WHOLE_WALL_S, "smoke-whole", 99)
    started = time.monotonic()
    fake_server = None
    if not args.fake and not (os.environ.get("DEEPSEEK_API_KEY") or "").strip():
        _emit({"status": "BLOCKED", "reason": "model_credential_missing",
               "provider": provider, "api_calls": 0,
               "elapsed_ms": int((time.monotonic() - started) * 1000)})
        timer.cancel()
        return 0

    from e2e_harness import (http, start_exec, start_gateway, stop_exec, temp_db)

    fake_server = None
    worker_env = {"EUREKA_MODEL_RUNNER": "active"}
    if args.fake:
        from fake_openai_server import FakeOpenAIServer

        fake_server = FakeOpenAIServer(mode="ok").start()
        worker_env.update({"DEEPSEEK_API_KEY": "fake-key",
                           "F701_MODEL_BASE": fake_server.base_url,
                           "F701_MODEL": "deepseek-v4-pro",
                           "F701_MODEL_TIMEOUT_S": "10"})

    db_path = temp_db("smoke_a1")
    gateway, token = start_gateway(db_path)
    stack = None
    events: list[dict] = []
    result: dict = {"status": "FAIL", "provider": provider}
    try:
        stack = start_exec(gateway_url=gateway.write_url, token=token, shards=1,
                           worker_env=worker_env)
        host, port = stack["host"], stack["http_port"]
        status, frame = http(host, port, "POST", "/session",
                             {"agent": "eureka",
                              "model": {"provider": "deepseek",
                                        "model_id": os.environ.get("F701_MODEL",
                                                                   "deepseek-v4-pro")}})
        if status != 201:
            result = {"status": "FAIL", "stage": "create", "http_status": status, "body": frame}
            return 0
        sid = frame["session_id"]
        status, _ = http(host, port, "POST", f"/session/{sid}/prompt",
                         {"text": "Reply with exactly: A1-OK"})
        if status != 202:
            result = {"status": "FAIL", "stage": "prompt", "http_status": status}
            return 0

        deadline = time.monotonic() + STEP_WALL_S + 60.0
        state = None
        while time.monotonic() < deadline:
            status, state = http(host, port, "GET", f"/session/{sid}/state", timeout=5.0)
            if status == 200 and state.get("state") == "terminal":
                break
            time.sleep(0.25)
        events = stack["port"].fetch_events(session_id=sid, after_seq=-1, limit=5000)
        types = [row["type"] for row in events]
        seqs = [int(row["seq"]) for row in events]
        created = [row for row in events if row["type"] == "session.created"]
        assistants = [row for row in events if row["type"] == "message.assistant"]
        terminals = [row for row in events if row["type"] == "session.terminal"]
        usage = assistants[-1]["data"]["usage"] if assistants else {}
        result = {
            "status": "PASS" if (state and state.get("state") == "terminal"
                                 and len(created) == 1 and assistants and terminals) else "FAIL",
            "provider": provider,
            "session_id": sid,
            "state": None if state is None else state.get("state"),
            "terminal_reason": None if state is None else state.get("terminal_reason"),
            "types": types,
            "seqs": seqs,
            "session_created_count": len(created),
            "assistant_text": assistants[-1]["data"].get("text") if assistants else None,
            "usage": usage,
            "latency_ms": assistants[-1]["data"].get("latency_ms") if assistants else None,
            "http_status": assistants[-1]["data"].get("http_status") if assistants else None,
            "model": assistants[-1]["data"].get("model") if assistants else None,
            "terminal_error_code": terminals[-1]["data"].get("error_code") if terminals else None,
            "api_calls": len(assistants),
            "elapsed_ms": int((time.monotonic() - started) * 1000),
        }
        return 0
    except Exception as exc:  # noqa: BLE001
        result = {"status": "FAIL", "provider": provider, "stage": "exception",
                  "error": f"{type(exc).__name__}: {exc}",
                  "api_calls": len(events),
                  "elapsed_ms": int((time.monotonic() - started) * 1000)}
        return 0
    finally:
        if stack is not None:
            try:
                stop_exec(stack)
            except Exception:  # noqa: BLE001
                pass
        try:
            gateway.stop()
        except Exception:  # noqa: BLE001
            pass
        if fake_server is not None:
            try:
                fake_server.stop()
            except Exception:  # noqa: BLE001
                pass
        for suffix in ("", "-wal", "-shm"):
            try:
                os.remove(db_path + suffix)
            except OSError:
                pass
        timer.cancel()
        _emit(result)


if __name__ == "__main__":
    raise SystemExit(main())
