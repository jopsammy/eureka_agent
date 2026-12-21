"""链2（口径修正版）：执行层「无重试」红证据——针对**事故时点**产品代码的只读冻结副本。

背景（必须披露）：本次取证进行中，工作树内
  modules/模块i_EurekaProkaryon/session/execution.py
被并行修复叶改动（208238 -> 214217 bytes, mtime 2026-12-07 17:34:23，新增
`_chat_with_retry` / `EUREKA_MODEL_RETRY_ATTEMPTS`）。事故时点版本已不在工作树。
因此本脚本指向 2026-12-05 的只读 IDE 基线快照副本（execution.py 208238 bytes、
3989 LF、锚点行号 `_model_chat`=2614 / `_fail_model`=3295 / `shutdown`=3977 与
事故时点读取完全一致，且不含 `_chat_with_retry`），并以 sha256 钉住该副本。

判据同上：runner 第 1 次抛 model_timeout，第 2 次可成功；执行层必须只调用 1 次、
终态 failed(model_timeout)、http_status=None、latency_ms=21060、无 assistant/part 事件。
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import threading
import time

SNAP_ROOT = (r"D:\eureka_agent\test_reports\instances\dev-343\userData\ide_panel"
             r"\baselines\session_1796441261100_vj0dkdt68.snap\D\eureka_agent"
             r"\modules\模块i_EurekaProkaryon")
MODULE_DIR = SNAP_ROOT
SESSION_DIR = os.path.join(MODULE_DIR, "session")
EXPECT_SHA256 = "A2D75E65AFA7C223"  # execution.py 前 16 位（快照副本）
for path in (SESSION_DIR, MODULE_DIR, os.path.join(MODULE_DIR, "aep"),
             os.path.join(MODULE_DIR, "arms")):
    if path not in sys.path:
        sys.path.insert(0, path)

from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from execution import ExecutionService  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from ids import new_session_id  # noqa: E402
from model_runner import ModelCallError, ModelResponse  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402

DEADLINE_S = 120.0
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "chain2_frozen_output.json")


def _watchdog():
    print("[deadline] %.0fs exceeded -> hard exit(3)" % DEADLINE_S, flush=True)
    os._exit(3)


class _FailOnceRunner:
    def __init__(self) -> None:
        self.calls = 0
        self.stream = False

    def status(self) -> dict:
        return {"mode": "fail-once", "enabled": True, "credential_present": True,
                "blocked_reason": None}

    def chat(self, messages, *, tools=None, cancel=None) -> ModelResponse:
        self.calls += 1
        if self.calls == 1:
            raise ModelCallError("model_timeout", "probe: zero header, zero chunk",
                                 http_status=None, latency_ms=21060, ttft_ms=None)
        return ModelResponse(text="ok", http_status=200, latency_ms=5,
                             model="deepseek-flash", ttft_ms=1, stream=False, chunks=1)


def _wait(predicate, timeout_s: float = 10.0):
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        value = predicate()
        if value:
            return value
        time.sleep(0.02)
    return predicate()


def main() -> int:
    timer = threading.Timer(DEADLINE_S, _watchdog)
    timer.daemon = True
    timer.start()
    exe_path = os.path.join(SESSION_DIR, "execution.py")
    with open(exe_path, "rb") as fh:
        raw = fh.read()
    result: dict = {
        "python": sys.version.split()[0],
        "frozen_root": SNAP_ROOT,
        "execution_file": exe_path,
        "execution_bytes": len(raw),
        "execution_lines": raw.count(b"\n"),
        "execution_sha256_16": hashlib.sha256(raw).hexdigest().upper()[:16],
        "has_chat_with_retry": b"_chat_with_retry" in raw,
        "imported_execution": getattr(sys.modules.get("execution"), "__file__", None),
    }
    if result["execution_sha256_16"] != EXPECT_SHA256:
        result["assert_ok"] = False
        result["error"] = "frozen execution.py sha256 mismatch"
        timer.cancel()
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 1
    runner = _FailOnceRunner()
    port = FakeEventPort()
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1),
                manage_processes=False)
    controller = AepController(port, executor_id="exec", pool=pool)
    config = ExecConfig.from_env(env={
        "EUREKA_TURN_STEPS": "1",
        "EUREKA_TURN_STEP_MS": "5",
        "EUREKA_SSE_HEARTBEAT_MS": "120",
        "EUREKA_SSE_MAX_BACKLOG": "64",
        "EUREKA_INSTANCE_ID": "f38-probe",
        "EUREKA_AEP_CONTROL": "1",
    })
    service = ExecutionService(port=port, pool=pool, controller=controller,
                               config=config, runner=runner)
    try:
        sid = new_session_id()
        status, _body = service.create_session(
            {"agent": "eureka", "session_id": sid,
             "model": {"provider": "deepseek", "model_id": "deepseek-flash"}})
        result["create_status"] = status
        status, admitted = service.prompt(sid, {"text": "second-call probe"})
        result["prompt_status"] = status
        result["admitted"] = admitted
        assert _wait(lambda: any(row["type"] == "session.terminal"
                                 for row in port.events_for(sid)), 10.0), "no terminal"
        events = port.events_for(sid)
        result["events"] = [
            {"seq": row["seq"], "type": row["type"], "data": row["data"]}
            for row in events]
        types = [row["type"] for row in events]
        terminal = [row for row in events if row["type"] == "session.terminal"][0]
        tdata = terminal["data"]
        details = tdata.get("error_details") or {}
        result["terminal"] = {"reason": tdata.get("reason"),
                              "error_code": tdata.get("error_code"),
                              "error_details": tdata.get("error_details"),
                              "cause": tdata.get("cause")}
        result["service_runner_calls"] = runner.calls
        second = runner.chat([{"role": "user", "content": "again"}])
        result["second_call_when_forced"] = second.to_data()
        result["runner_calls_after_forced_second"] = runner.calls
        result["counters"] = service.healthz()["counters"]
        forbidden = [t for t in types if t.startswith("part.")
                     or t in ("message.assistant", "tool.call", "tool.result")]
        result["forbidden_event_types"] = forbidden
        result["assert_ok"] = (
            result["service_runner_calls"] == 1  # 服务只调用 1 次；第 2 次是脚本强制调用
            and result["counters"].get("model_failures_total") == 1
            and tdata.get("reason") == "failed"
            and tdata.get("error_code") == "model_timeout"
            and details.get("http_status") is None
            and details.get("latency_ms") == 21060
            and not forbidden
            and types.count("message.user") == 1
        )
    finally:
        try:
            service.shutdown()
        except Exception as exc:  # noqa: BLE001
            result["shutdown_error"] = "%s: %s" % (type(exc).__name__, exc)
        timer.cancel()

    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2, default=str)
    print(json.dumps({k: v for k, v in result.items() if k != "events"},
                     ensure_ascii=False, indent=2, default=str))
    print("event_types:", [e["type"] for e in result.get("events", [])])
    return 0 if result.get("assert_ok") else 1


if __name__ == "__main__":
    sys.exit(main())
