"""F38 独立复核探针（绿证据）：不复制产品测试，自建 scripted runner + FakeEventPort 驱动当前执行面。

覆盖 a–e（与委派清单一一对应）+ f2（我自己补充的预算粒度反例）。

窗口/延迟常量依据：
- 各用例退避 5ms：只为让「退避等待」可观测且几乎不占时，不是产品阈值；
- c 的 150ms vs 预算 100ms：让首次尝试耗时**确定性越过** 100ms 预算（受控延迟，非产品阈值）；
- f2 的 1500/800ms vs 预算 2000ms：让首次尝试落在预算内、第二次尝试越过预算，
  用于观测「预算在发起新尝试前判定、不是硬墙」，延迟为受控注入、不逼近产品 60s。
- 所有等待用 `_wait` 轮询 + 服务终态，不用固定 sleep 撞概率。

脚本内置 120s 代码级 deadline；每个 case 独立 service，finally shutdown。
"""
from __future__ import annotations

import json
import os
import sys
import threading
import time
import traceback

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
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "verify_probe_output.json")


def _watchdog():
    print("[deadline] %.0fs exceeded -> hard exit(3)" % DEADLINE_S, flush=True)
    os._exit(3)


class _EnvPatch:
    """临时设置/清除指定 env，退出时完整还原（重试策略是每次调用时读 env）。"""

    KEYS = ("EUREKA_MODEL_RETRY_ATTEMPTS", "EUREKA_MODEL_RETRY_BACKOFF_MS",
            "EUREKA_MODEL_RETRY_BUDGET_MS")

    def __init__(self, values: dict) -> None:
        self._values = values
        self._saved: dict = {}

    def __enter__(self):
        for key in self.KEYS:
            self._saved[key] = os.environ.get(key)
            os.environ.pop(key, None)
        for key, value in self._values.items():
            if value is not None:
                os.environ[key] = str(value)
        return self

    def __exit__(self, *exc):
        for key, value in self._saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        return False


class _ScriptedRunner:
    """确定性脚本 runner：每次 chat 按脚本执行；记录调用次数与 cancel 观测。"""

    def __init__(self, behaviors) -> None:
        self._behaviors = list(behaviors)
        self.calls = 0
        self.cancel_refs: list = []
        self.stream = False

    def status(self) -> dict:
        return {"mode": "scripted", "enabled": True, "credential_present": True,
                "blocked_reason": None, "stream": self.stream}

    def chat(self, messages, *, tools=None, cancel=None, on_delta=None,
             on_reasoning=None, options=None) -> ModelResponse:
        index = self.calls
        self.calls += 1
        self.cancel_refs.append(cancel)
        behavior = self._behaviors[min(index, len(self._behaviors) - 1)]
        return behavior(on_delta, on_reasoning, cancel)


def _resp(text: str, *, latency_ms: int = 5) -> ModelResponse:
    return ModelResponse(text=text, tool_calls=[], usage={"prompt_tokens": 1,
                                                        "completion_tokens": 1,
                                                        "total_tokens": 2},
                         latency_ms=latency_ms, http_status=200,
                         model="deepseek-flash", ttft_ms=1, stream=True, chunks=1)


def _timeout(latency_ms: int = 21060, *, sleep_s: float = 0.0, schedule_cancel=None):
    def _behavior(on_delta, on_reasoning, cancel):
        if schedule_cancel is not None:
            schedule_cancel(cancel)
        if sleep_s:
            time.sleep(sleep_s)
        raise ModelCallError("model_timeout", "no header / no chunk",
                             http_status=None, latency_ms=latency_ms,
                             ttft_ms=None)
    return _behavior


def _ok(pieces: list[str], text: str):
    def _behavior(on_delta, on_reasoning, cancel):
        for piece in pieces:
            if on_delta is not None:
                on_delta(piece)
        return _resp(text)
    return _behavior


def _reasoning_then_interrupt():
    def _behavior(on_delta, on_reasoning, cancel):
        if on_reasoning is not None:
            on_reasoning("think")
        raise ModelCallError("model_stream_interrupted", "mid-stream break",
                             http_status=None, latency_ms=120, ttft_ms=1)
    return _behavior


def _wait(predicate, timeout_s: float = 10.0):
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        value = predicate()
        if value:
            return value
        time.sleep(0.02)
    return predicate()


class _CaptureErr:
    """临时接管 sys.stderr：产品 `_probe` 用 print(file=sys.stderr)，据此按 case 采集。"""

    def __init__(self, original) -> None:
        self.original = original
        self.lines: list[str] = []

    def write(self, text: str) -> int:
        self.lines.append(text)
        return self.original.write(text)

    def flush(self) -> None:
        try:
            self.original.flush()
        except Exception:  # noqa: BLE001
            pass

    def model_retry_lines(self) -> list[str]:
        joined = "".join(self.lines)
        return [line for line in joined.splitlines() if "model.retry" in line]


def _run_case(*, behaviors, delta_sink: bool, env: dict, delta_cfg=None):
    runner = _ScriptedRunner(behaviors)
    runner.stream = bool(delta_sink)
    port = FakeEventPort()
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1),
                manage_processes=False)
    controller = AepController(port, executor_id="exec", pool=pool)
    config = ExecConfig.from_env(env={
        "EUREKA_TURN_STEPS": "1",
        "EUREKA_TURN_STEP_MS": "5",
        "EUREKA_SSE_HEARTBEAT_MS": "120",
        "EUREKA_SSE_MAX_BACKLOG": "64",
        "EUREKA_INSTANCE_ID": "f38-verify",
        "EUREKA_AEP_CONTROL": "1",
    })
    service = ExecutionService(port=port, pool=pool, controller=controller,
                               config=config, runner=runner,
                               delta_sink=bool(delta_sink), delta_cfg=delta_cfg)
    result = {"delta_sink": bool(delta_sink)}
    capture = _CaptureErr(sys.stderr)
    sys.stderr = capture
    try:
        sid = new_session_id()
        status, _body = service.create_session(
            {"agent": "eureka", "session_id": sid,
             "model": {"provider": "deepseek", "model_id": "deepseek-flash"}})
        result["create_status"] = status
        started = time.monotonic()
        status, admitted = service.prompt(sid, {"text": "verify retry"})
        result["prompt_status"] = status
        assert _wait(lambda: any(row["type"] == "session.terminal"
                                 for row in port.events_for(sid)), 10.0), "no terminal"
        result["wall_ms"] = int((time.monotonic() - started) * 1000)
        events = port.events_for(sid)
        result["events"] = [{"seq": row["seq"], "type": row["type"],
                             "data": row["data"]} for row in events]
        result["calls"] = runner.calls
        result["counters"] = service.healthz()["counters"]
        terminal = [row for row in events if row["type"] == "session.terminal"][0]
        result["terminal"] = {"reason": terminal["data"].get("reason"),
                              "error_code": terminal["data"].get("error_code"),
                              "error_details": terminal["data"].get("error_details"),
                              "cause": terminal["data"].get("cause")}
        result["types"] = [row["type"] for row in events]
        assistant = [row for row in events if row["type"] == "message.assistant"]
        result["assistant_count"] = len(assistant)
        result["assistant_texts"] = [row["data"].get("text") for row in assistant]
        result["part_text_started"] = sum(1 for row in events
                                          if row["type"] == "part.text.started")
        result["part_text_ended"] = sum(1 for row in events
                                        if row["type"] == "part.text.ended")
        result["part_text_single"] = sum(1 for row in events
                                         if row["type"] == "part.text")
        result["reasoning_started"] = sum(1 for row in events
                                          if row["type"] == "part.reasoning.started")
        result["reasoning_ended"] = sum(1 for row in events
                                        if row["type"] == "part.reasoning.ended")
        result["reasoning_text"] = "".join(
            row["data"].get("text", "") for row in events
            if row["type"] == "part.reasoning.delta")
        result["text_deltas"] = "".join(
            row["data"].get("text", "") for row in events
            if row["type"] == "part.text.delta")
    finally:
        sys.stderr = capture.original
        result["stderr_model_retry"] = capture.model_retry_lines()
        try:
            service.shutdown()
        except Exception as exc:  # noqa: BLE001
            result["shutdown_error"] = "%s: %s" % (type(exc).__name__, exc)
    return result


def _case_a(delta_sink: bool) -> dict:
    with _EnvPatch({"EUREKA_MODEL_RETRY_BACKOFF_MS": "5,5"}):
        r = _run_case(
            behaviors=[_timeout(), _ok(["ok"], "ok")],
            delta_sink=delta_sink,
            env={},
            delta_cfg={"start_ms": 0, "start_chars": 1, "flush_ms": 0, "flush_chars": 1},
        )
    checks = {
        "calls==2": r["calls"] == 2,
        "completed": r["terminal"]["reason"] == "completed",
        "assistant_count==1": r["assistant_count"] == 1,
        "assistant_text=='ok'": r["assistant_texts"] == ["ok"],
        "no_part_text_dup": (r["part_text_started"] == 1 if delta_sink
                             else r["part_text_single"] == 1),
        "no_reasoning_started": r["reasoning_started"] == 0,
        "probe_retry_emitted": len(r.get("stderr_model_retry") or []) >= 1,
    }
    r["checks"] = checks
    r["ok"] = all(checks.values())
    return r


def _case_b() -> dict:
    with _EnvPatch({"EUREKA_MODEL_RETRY_BACKOFF_MS": "5,5"}):
        r = _run_case(
            behaviors=[_reasoning_then_interrupt(), _ok(["unexpected"], "unexpected")],
            delta_sink=True, env={})
    checks = {
        "calls==1": r["calls"] == 1,
        "failed": r["terminal"]["reason"] == "failed",
        "code=model_stream_interrupted":
            r["terminal"]["error_code"] == "model_stream_interrupted",
        "reasoning_started==1": r["reasoning_started"] == 1,
        "reasoning_ended==1": r["reasoning_ended"] == 1,
        "reasoning_text=='think'": r["reasoning_text"] == "think",
        "no_assistant": r["assistant_count"] == 0,
        "no_text_part": r["part_text_started"] == 0 and r["part_text_single"] == 0,
        "no_retry_probe": (r.get("stderr_model_retry") or []) == [],
    }
    r["checks"] = checks
    r["ok"] = all(checks.values())
    return r


def _case_c() -> dict:
    with _EnvPatch({"EUREKA_MODEL_RETRY_BUDGET_MS": "100",
                    "EUREKA_MODEL_RETRY_BACKOFF_MS": "5,5"}):
        r = _run_case(
            behaviors=[_timeout(150, sleep_s=0.15), _ok(["unexpected"], "unexpected")],
            delta_sink=False, env={})
    details = r["terminal"]["error_details"] or {}
    checks = {
        "calls==1": r["calls"] == 1,
        "failed": r["terminal"]["reason"] == "failed",
        "code=model_timeout": r["terminal"]["error_code"] == "model_timeout",
        "latency=150": details.get("latency_ms") == 150,
        "http_status=None": details.get("http_status") is None,
        "wall>=150": r["wall_ms"] >= 150,
        "no_retry_probe": (r.get("stderr_model_retry") or []) == [],
    }
    r["checks"] = checks
    r["ok"] = all(checks.values())
    return r


def _case_d() -> dict:
    def _first(on_delta, on_reasoning, cancel):
        threading.Timer(0.05, cancel.set).start()
        raise ModelCallError("model_timeout", "transient", http_status=None,
                             latency_ms=21060, ttft_ms=None)

    with _EnvPatch({"EUREKA_MODEL_RETRY_BACKOFF_MS": "1000"}):
        r = _run_case(behaviors=[_first, _ok(["unexpected"], "unexpected")],
                      delta_sink=False, env={})
    checks = {
        "calls==1": r["calls"] == 1,
        "interrupted": r["terminal"]["reason"] == "interrupted",
        "error_code=None": r["terminal"]["error_code"] is None,
        "not_failed_timeout": not (r["terminal"]["reason"] == "failed"
                                   and r["terminal"]["error_code"] == "model_timeout"),
    }
    # 观测（非判据）：取消在退避窗口内生效时，model.retry probe 已在退避前发出
    # （probe 位于 backoff 之前），但第 2 次调用未发生、终态 interrupted。
    r["note_probe"] = ("cancel-in-backoff: probe_emitted=%d, calls=%d" % (
        len(r.get("stderr_model_retry") or []), r["calls"]))
    r["checks"] = checks
    r["ok"] = all(checks.values())
    return r


def _case_e() -> dict:
    with _EnvPatch({"EUREKA_MODEL_RETRY_ATTEMPTS": "1",
                    "EUREKA_MODEL_RETRY_BACKOFF_MS": "5,5"}):
        r = _run_case(behaviors=[_timeout(), _ok(["unexpected"], "unexpected")],
                      delta_sink=False, env={})
    checks = {
        "calls==1": r["calls"] == 1,
        "failed": r["terminal"]["reason"] == "failed",
        "code=model_timeout": r["terminal"]["error_code"] == "model_timeout",
        "no_retry_probe": (r.get("stderr_model_retry") or []) == [],
    }
    r["checks"] = checks
    r["ok"] = all(checks.values())
    return r


def _case_f2() -> dict:
    """自补充：预算粒度反例（预算不是硬墙；单次在飞尝试可越过预算）。"""
    with _EnvPatch({"EUREKA_MODEL_RETRY_BUDGET_MS": "2000",
                    "EUREKA_MODEL_RETRY_BACKOFF_MS": "5"}):
        r = _run_case(
            behaviors=[_timeout(1500, sleep_s=1.5), _timeout(800, sleep_s=0.8),
                       _ok(["unexpected"], "unexpected")],
            delta_sink=False, env={})
    details = r["terminal"]["error_details"] or {}
    checks = {
        "calls==2": r["calls"] == 2,
        "failed": r["terminal"]["reason"] == "failed",
        "code=model_timeout": r["terminal"]["error_code"] == "model_timeout",
        "last_error_used": details.get("latency_ms") == 800,
        "total_wall_exceeds_budget": r["wall_ms"] > 2000,
        "probe_retry_emitted": len(r.get("stderr_model_retry") or []) >= 1,
    }
    r["checks"] = checks
    r["ok"] = all(checks.values())
    r["note"] = ("预算 2000ms；首次尝试 1500ms(<预算) → 发起第二次；第二次 800ms → "
                 "失败后 elapsed≈2305ms>=预算 → 不再发起第三次；总静默 > 预算。"
                 "说明预算是“发起前门”，不是硬墙。")
    return r


def _case_f3() -> dict:
    """自补充：预算==单次超时时，「跑满一次超时」会耗尽预算 → 实际不重试。"""
    with _EnvPatch({"EUREKA_MODEL_RETRY_BUDGET_MS": "1000",
                    "EUREKA_MODEL_RETRY_BACKOFF_MS": "5"}):
        r = _run_case(
            behaviors=[_timeout(1000, sleep_s=1.0), _ok(["unexpected"], "unexpected")],
            delta_sink=False, env={})
    checks = {
        "calls==1": r["calls"] == 1,
        "failed": r["terminal"]["reason"] == "failed",
        "code=model_timeout": r["terminal"]["error_code"] == "model_timeout",
        "wall>=1000": r["wall_ms"] >= 1000,
        "no_retry_probe": (r.get("stderr_model_retry") or []) == [],
    }
    r["checks"] = checks
    r["ok"] = all(checks.values())
    r["note"] = ("预算 1000ms；首次尝试跑满 1000ms → elapsed>=预算 → 不再发起新尝试。"
                 "即当单次尝试耗时≈预算（生产默认预算 60s == F701_MODEL_TIMEOUT_S 60s）时，"
                 "“跑满超时”的失败不会获得重试；重试只覆盖耗时 < 预算的快速失败。")
    return r


def _case_f4() -> dict:
    """自补充：第 3 次尝试也可越过预算（文档 81s 推算未计入第 3 次尝试）。"""
    with _EnvPatch({"EUREKA_MODEL_RETRY_BUDGET_MS": "2000",
                    "EUREKA_MODEL_RETRY_BACKOFF_MS": "5,5"}):
        r = _run_case(
            behaviors=[_timeout(700, sleep_s=0.7), _timeout(700, sleep_s=0.7),
                       _timeout(800, sleep_s=0.8)],
            delta_sink=False, env={})
    checks = {
        "calls==3": r["calls"] == 3,
        "failed": r["terminal"]["reason"] == "failed",
        "code=model_timeout": r["terminal"]["error_code"] == "model_timeout",
        "total_wall_exceeds_budget": r["wall_ms"] > 2000,
        "probe_retry_emitted": len(r.get("stderr_model_retry") or []) >= 1,
    }
    r["checks"] = checks
    r["ok"] = all(checks.values())
    r["note"] = ("预算 2000ms；A1 700ms → A2 700ms（此时 elapsed≈1410<2000，允许 A3）→ "
                 "A3 800ms；总静默≈2210ms > 预算。对应文档“21s+60s≈81s”漏计的第 3 次尝试。")
    return r


def main() -> int:
    timer = threading.Timer(DEADLINE_S, _watchdog)
    timer.daemon = True
    timer.start()
    results: dict = {"python": sys.version.split()[0], "cases": {}}
    prev_probe = os.environ.get("EUREKA_EXEC_PROBE")
    os.environ["EUREKA_EXEC_PROBE"] = "1"
    try:
        cases = [
            ("a_delta", lambda: _case_a(True)),
            ("a_legacy", lambda: _case_a(False)),
            ("b_landed_reasoning", _case_b),
            ("c_budget", _case_c),
            ("d_cancel_backoff", _case_d),
            ("e_attempts_one", _case_e),
            ("f2_budget_granularity", _case_f2),
            ("f3_full_timeout_consumes_budget", _case_f3),
            ("f4_third_attempt_overruns_budget", _case_f4),
        ]
        for name, fn in cases:
            try:
                results["cases"][name] = fn()
            except BaseException as exc:  # noqa: BLE001
                results["cases"][name] = {"ok": False, "error":
                                          "%s: %s" % (type(exc).__name__, exc),
                                          "traceback": traceback.format_exc()}
    finally:
        if prev_probe is None:
            os.environ.pop("EUREKA_EXEC_PROBE", None)
        else:
            os.environ["EUREKA_EXEC_PROBE"] = prev_probe
        timer.cancel()
    results["all_ok"] = all(case.get("ok") for case in results["cases"].values())
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(results, fh, ensure_ascii=False, indent=2, default=str)
    for name, case in results["cases"].items():
        if case.get("ok"):
            print("[PASS] %s calls=%s terminal=%s checks=%s" % (
                name, case.get("calls"), case.get("terminal"),
                json.dumps(case.get("checks"), ensure_ascii=False)))
        else:
            print("[FAIL] %s -> %s" % (name, json.dumps(
                {k: v for k, v in case.items() if k != "events"}, ensure_ascii=False)))
    print("[summary] all_ok=%s output=%s" % (results["all_ok"], OUT))
    return 0 if results["all_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
