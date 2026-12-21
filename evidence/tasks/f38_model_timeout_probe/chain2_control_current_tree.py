"""对照（非事故结论）：同一「首调用失败/次调用成功」探针跑在**当前工作树**。

背景：取证进行中工作树 execution.py 已被并行修复叶改动（新增 `_chat_with_retry`，
208238 -> 214217 bytes, mtime 2026-12-07 17:34:23）。本脚本只作**探针鉴别力对照**：
若同一探针在当前树得到 completed 且 service 调用 2 次，说明探针能区分「有重试/无重试」，
而不是恒返回 failed。**本输出不用于事故时点的结论**（事故版本见 chain2_no_retry_frozen.py）。

构造与判据同事故版；本对照只观察 service 侧调用次数与终态。
"""
from __future__ import annotations

import json
import os
import sys
import threading
import time

ROOT = r"D:\eureka_agent"
MODULE_DIR = os.path.join(ROOT, "modules", "模块i_EurekaProkaryon")
SESSION_DIR = os.path.join(MODULE_DIR, "session")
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
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "chain2_current_tree_output.json")


def _watchdog():
    print("[deadline] %.0fs exceeded -> hard exit(3)" % DEADLINE_S, flush=True)
    os._exit(3)


class _FailOnceRunner:
    """第 1 次 model_timeout；第 2 次成功（若执行层重试，就会走第 2 次）。"""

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
    result: dict = {"python": sys.version.split()[0]}
    try:
        sid = new_session_id()
        status, body = service.create_session(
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
        result["terminal"] = {"reason": tdata.get("reason"),
                              "error_code": tdata.get("error_code"),
                              "error_details": tdata.get("error_details"),
                              "cause": tdata.get("cause")}
        result["runner_calls"] = runner.calls
        # 第 2 次调用可用性证明（执行层未触发它，但桩确实能成功）
        second = runner.chat([{"role": "user", "content": "again"}])
        result["second_call_when_forced"] = second.to_data()
        result["runner_calls_after_forced_second"] = runner.calls
        result["counters"] = service.healthz()["counters"]

        forbidden = [t for t in types if t.startswith("part.")
                     or t == "message.assistant" or t == "tool.call" or t == "tool.result"]
        result["forbidden_event_types"] = forbidden
        result["service_calls"] = result["runner_calls_after_forced_second"] - 1
        result["control_retry_observed"] = (
            result["service_calls"] != 1 or tdata.get("reason") == "completed")
        result["control_assert_ok"] = result["control_retry_observed"]
    finally:
        try:
            service.shutdown()
        except Exception as exc:  # noqa: BLE001
            result["shutdown_error"] = "%s: %s" % (type(exc).__name__, exc)
        timer.cancel()

    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2, default=str)
    print(json.dumps({k: v for k, v in result.items() if k != "events"},
                     ensure_ascii=False, indent=2))
    print("event_types:", [row[0] for row in
                          [(e["type"], e["seq"]) for e in result.get("events", [])]])
    return 0 if result.get("control_assert_ok") else 1


if __name__ == "__main__":
    sys.exit(main())
