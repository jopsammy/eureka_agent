"""上下文溢出信号（CONTRACT B1-B3）red-first 单测。

覆盖：
- model_runner HTTP 400/413 上下文超限识别（plain + stream）→ model_context_overflow + 富化 error_details；
- 非超限 HTTP 400 保留 error_details.message（≤1000）；HTTP 正文安全读取/截断；孤立 token 不误判；
- `_fail_model` 富化（prompt_tokens / limit_context）与 message 截断；category 归一；
- reasoning-only 守卫：上下文满（prompt ≥90% 或 prompt 缺失时 total ≥ limit）→ failed model_context_overflow
  不 resume；非满保持 interrupted(resumable=true) + enqueue_resume；
- public schema / event/store regex 不变量（不改契约即可落 model_context_overflow）。

运行：
    python -m pytest modules/模块i_EurekaProkaryon/session/test_context_overflow_signal.py -q
"""

from __future__ import annotations

import io
import json
import os
import re
import sys
import urllib.error
import urllib.request
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
_ARMS_DIR = os.path.join(_MODULE_DIR, "arms")
for _path in (_HERE, _MODULE_DIR, _AEP_DIR, _ARMS_DIR, _MODULES_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from config import ExecConfig  # noqa: E402
from controller import AepController  # noqa: E402
from execution import ExecutionService  # noqa: E402
from fake_event_port import FakeEventPort  # noqa: E402
from model_runner import ModelCallError, ModelResponse, ModelRunner  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402

_MODEL = {"provider": "p", "model_id": "m"}


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch):
    monkeypatch.delenv("EUREKA_PROVIDER_CONTRACT", raising=False)
    monkeypatch.setenv("EUREKA_SYSTEM_HINT", "off")


# ---------------------------------------------------------------- model_runner
class _FakePlainResponse:
    def __init__(self, payload: dict, status: int = 200) -> None:
        self.status = status
        self._body = json.dumps(payload, ensure_ascii=False).encode("utf-8")

    def read(self, amt=None) -> bytes:
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *exc) -> bool:
        return False

    def close(self) -> None:
        return None


class _FakeStreamResponse:
    def __init__(self, lines, status: int = 200) -> None:
        self.status = status
        self._lines = [line if isinstance(line, bytes) else str(line).encode("utf-8")
                       for line in lines]
        self._i = 0

    def readline(self) -> bytes:
        if self._i >= len(self._lines):
            return b""
        line = self._lines[self._i]
        self._i += 1
        return line

    def close(self) -> None:
        return None


def _runner(*, stream: bool = False) -> ModelRunner:
    return ModelRunner(api_key="k", base_url="https://api.example.com/v1",
                       stream=stream, timeout_s=5.0)


def _http_error(code: int, body: bytes):
    def _raise(request, timeout=None):
        raise urllib.error.HTTPError(request.full_url, code, "err", {},
                                     io.BytesIO(body))
    return _raise


_MSG = [{"role": "user", "content": "hello"}]


def test_plain_http_400_context_overflow_detected(monkeypatch):
    body = b'{"error":{"message":"This model maximum context length is 8192 tokens"}}'
    monkeypatch.setattr(urllib.request, "urlopen", _http_error(400, body))
    with pytest.raises(ModelCallError) as exc:
        _runner(stream=False).chat(_MSG)
    err = exc.value
    assert err.code == "model_context_overflow", err.code
    assert err.http_status == 400
    details = err.error_details
    assert details["category"] == "context_overflow", details
    assert details["trigger"] == "http_error", details
    assert details["message"] and len(details["message"]) <= 1000
    assert "context length" in details["message"]


def test_stream_http_400_context_overflow_detected(monkeypatch):
    body = b'{"error":"context_length_exceeded: prompt is too long"}'
    monkeypatch.setattr(urllib.request, "urlopen", _http_error(400, body))
    with pytest.raises(ModelCallError) as exc:
        _runner(stream=True).chat(_MSG)
    err = exc.value
    assert err.code == "model_context_overflow", err.code
    assert err.http_status == 400
    assert err.error_details["category"] == "context_overflow"
    assert err.error_details["trigger"] == "http_error"
    assert "context_length_exceeded" in err.error_details["message"]


def test_http_413_chinese_context_overflow_detected(monkeypatch):
    body = "超过最大上下文长度限制".encode("utf-8")
    monkeypatch.setattr(urllib.request, "urlopen", _http_error(413, body))
    with pytest.raises(ModelCallError) as exc:
        _runner(stream=False).chat(_MSG)
    err = exc.value
    assert err.code == "model_context_overflow", err.code
    assert err.http_status == 413
    assert err.error_details["category"] == "context_overflow"


def test_plain_http_400_non_overflow_keeps_message(monkeypatch):
    body = b'{"error":"invalid request: bad field foo"}'
    monkeypatch.setattr(urllib.request, "urlopen", _http_error(400, body))
    with pytest.raises(ModelCallError) as exc:
        _runner(stream=False).chat(_MSG)
    err = exc.value
    assert err.code == "model_http_400", err.code
    assert isinstance(err.error_details, dict), err.error_details
    assert "invalid request" in err.error_details["message"]
    assert err.error_details.get("category") != "context_overflow"


def test_stream_http_400_non_overflow_keeps_message(monkeypatch):
    body = b'{"error":"bad stream request detail"}'
    monkeypatch.setattr(urllib.request, "urlopen", _http_error(400, body))
    with pytest.raises(ModelCallError) as exc:
        _runner(stream=True).chat(_MSG)
    err = exc.value
    assert err.code == "model_http_400", err.code
    assert isinstance(err.error_details, dict), err.error_details
    assert "bad stream request detail" in err.error_details["message"]


def test_http_error_message_truncated_to_1000_chars(monkeypatch):
    body = b"x" * 5000
    monkeypatch.setattr(urllib.request, "urlopen", _http_error(400, body))
    with pytest.raises(ModelCallError) as exc:
        _runner(stream=False).chat(_MSG)
    err = exc.value
    assert err.code == "model_http_400"
    msg = err.error_details["message"]
    assert len(msg) == 1000, len(msg)


def test_context_overflow_long_body_message_truncated(monkeypatch):
    body = ("maximum context length " + "y" * 5000).encode("utf-8")
    monkeypatch.setattr(urllib.request, "urlopen", _http_error(400, body))
    with pytest.raises(ModelCallError) as exc:
        _runner(stream=False).chat(_MSG)
    err = exc.value
    assert err.code == "model_context_overflow"
    msg = err.error_details["message"]
    assert len(msg) <= 1000 and "maximum context length" in msg


def test_isolated_token_does_not_false_positive(monkeypatch):
    body = b'{"error":"invalid token provided"}'
    monkeypatch.setattr(urllib.request, "urlopen", _http_error(400, body))
    with pytest.raises(ModelCallError) as exc:
        _runner(stream=False).chat(_MSG)
    err = exc.value
    assert err.code == "model_http_400", err.code
    assert err.error_details.get("category") != "context_overflow"


# ------------------------------------------------------------------- execution
class _FakeProviderPool:
    def __init__(self, runner, limit=None):
        self._runner = runner
        self._limit = limit

    def resolve(self, provider, model_ref, variant=None):
        return SimpleNamespace(runner=self._runner, options={}, model_ref=model_ref)

    def context_limit(self, provider, model_ref):
        return self._limit


class _RaisingRunner:
    def __init__(self, error: Exception):
        self._error = error

    def status(self) -> dict:
        return {"mode": "scripted", "enabled": True, "credential_present": True,
                "blocked_reason": None}

    def chat(self, messages, *, tools=None, cancel=None, **kwargs):
        raise self._error


class _ReasoningOnlyRunner:
    def __init__(self, *, usage=None, http_status=200):
        self._usage = dict(usage or {})
        self._http_status = http_status

    def status(self) -> dict:
        return {"mode": "scripted", "enabled": True, "credential_present": True,
                "blocked_reason": None}

    def chat(self, messages, *, tools=None, cancel=None, **kwargs):
        return ModelResponse(
            text="thinking about it...", tool_calls=[], usage=dict(self._usage),
            latency_ms=1, http_status=self._http_status, model="m",
            reasoning="thinking about it...")


class _OkRunner:
    def status(self) -> dict:
        return {"mode": "scripted", "enabled": True, "credential_present": True,
                "blocked_reason": None}

    def chat(self, messages, *, tools=None, cancel=None, **kwargs):
        return ModelResponse(text="ok", tool_calls=[], usage={"prompt_tokens": 1},
                             latency_ms=1, http_status=200, model="m")


def _make_service(monkeypatch, runner, *, limit=None):
    port = FakeEventPort()
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1),
                manage_processes=False)
    controller = AepController(port, executor_id="exec", pool=pool)
    config = ExecConfig.from_env(env={
        "EUREKA_TURN_STEPS": "1",
        "EUREKA_TURN_STEP_MS": "5",
        "EUREKA_INSTANCE_ID": "inst-overflow-signal",
        "EUREKA_AEP_CONTROL": "1",
    })
    service = ExecutionService(
        port=port, pool=pool, controller=controller, config=config,
        runner=runner, provider_pool=_FakeProviderPool(runner, limit=limit),
        auto_resume=False)
    return service, port


def _create(service, sid):
    status, frame = service.create_session({
        "agent": "eureka", "model": dict(_MODEL), "session_id": sid})
    assert status in (200, 201), frame
    return service._sessions[sid]


def _create_busy(service, sid):
    sess = _create(service, sid)
    with sess.lock:
        sess.state = "busy"
    return sess


def _terminals(port, sid):
    return [e for e in port.events_for(sid) if e["type"] == "session.terminal"]


def _run_prompt(service, sid, text="go"):
    status, body = service.prompt(sid, {"text": text})
    assert status == 202, body
    sess = service._sessions[sid]
    if sess.worker is not None:
        sess.worker.join(timeout=10.0)
    assert sess.state == "terminal", f"turn 未收口: {sess.state} last_error={sess.last_error}"
    return sess


def test_fail_model_context_overflow_enriched(monkeypatch):
    service, port = _make_service(monkeypatch, _OkRunner(), limit=1000)
    sid = "ses_" + "a" * 20
    sess = _create_busy(service, sid)
    sess.last_prompt_tokens = 950
    service._fail_model(
        sess, "model_context_overflow", http_status=400, latency_ms=12,
        error_details={"category": "context_overflow", "message": "max context exceeded",
                       "trigger": "http_error"})
    terms = _terminals(port, sid)
    assert len(terms) == 1, terms
    data = terms[0]["data"]
    assert data["reason"] == "failed"
    assert data["error_code"] == "model_context_overflow"
    details = data["error_details"]
    assert details["category"] == "context_overflow"
    assert details["message"] == "max context exceeded"
    assert details["trigger"] == "http_error"
    assert details["http_status"] == 400
    assert details["latency_ms"] == 12
    assert details["prompt_tokens"] == 950
    assert details["limit_context"] == 1000


def test_fail_model_category_normalizes_error_code(monkeypatch):
    service, port = _make_service(monkeypatch, _OkRunner(), limit=1000)
    sid = "ses_" + "b" * 20
    sess = _create_busy(service, sid)
    service._fail_model(
        sess, "model_http_400", http_status=400,
        error_details={"category": "context_overflow", "message": "overflow"})
    data = _terminals(port, sid)[0]["data"]
    assert data["reason"] == "failed"
    assert data["error_code"] == "model_context_overflow", data["error_code"]
    assert data["error_details"]["category"] == "context_overflow"
    assert data["error_details"]["limit_context"] == 1000


def test_fail_model_non_overflow_preserves_and_truncates_message(monkeypatch):
    service, port = _make_service(monkeypatch, _OkRunner(), limit=1000)
    sid = "ses_" + "c" * 20
    sess = _create_busy(service, sid)
    long_msg = "z" * 1500
    service._fail_model(sess, "model_http_400", http_status=400,
                        error_details={"message": long_msg})
    data = _terminals(port, sid)[0]["data"]
    assert data["reason"] == "failed"
    assert data["error_code"] == "model_http_400"
    assert data["error_details"]["message"] == "z" * 1000
    assert data["error_details"].get("category") != "context_overflow"


def test_turn_http_context_overflow_terminal_enriched(monkeypatch):
    error = ModelCallError(
        "model_context_overflow",
        "provider HTTP 400: maximum context length",
        http_status=400, latency_ms=7,
        error_details={"category": "context_overflow",
                       "message": "maximum context length",
                       "trigger": "http_error"})
    service, port = _make_service(monkeypatch, _RaisingRunner(error), limit=1000)
    sid = "ses_" + "d" * 20
    _create(service, sid)
    _run_prompt(service, sid, "boom")

    data = _terminals(port, sid)[0]["data"]
    assert data["reason"] == "failed"
    assert data["error_code"] == "model_context_overflow"
    details = data["error_details"]
    assert details["category"] == "context_overflow"
    assert details["message"] == "maximum context length"
    assert details["trigger"] == "http_error"
    assert details["http_status"] == 400
    assert details["latency_ms"] == 7
    assert details["limit_context"] == 1000
    assert "prompt_tokens" not in details, "未上报 prompt_tokens 时不得伪造"
    assert sid not in service._resume_queued


def test_turn_http_non_overflow_400_keeps_message(monkeypatch):
    error = ModelCallError(
        "model_http_400", "provider HTTP 400: bad field",
        http_status=400, latency_ms=3,
        error_details={"message": "bad field"})
    service, port = _make_service(monkeypatch, _RaisingRunner(error), limit=1000)
    sid = "ses_" + "e" * 20
    _create(service, sid)
    _run_prompt(service, sid, "boom")
    data = _terminals(port, sid)[0]["data"]
    assert data["reason"] == "failed"
    assert data["error_code"] == "model_http_400"
    assert data["error_details"]["message"] == "bad field"


# ---------------------------------------------------------------- reasoning-only
def test_reasoning_only_at_context_limit_fails_without_resume(monkeypatch):
    runner = _ReasoningOnlyRunner(
        usage={"prompt_tokens": 950, "completion_tokens": 10, "total_tokens": 960})
    service, port = _make_service(monkeypatch, runner, limit=1000)
    sid = "ses_" + "f" * 20
    _create(service, sid)
    sess = _run_prompt(service, sid, "go")

    terms = _terminals(port, sid)
    assert len(terms) == 1, terms
    data = terms[0]["data"]
    assert data["reason"] == "failed", data
    assert data["error_code"] == "model_context_overflow", data
    details = data["error_details"]
    assert details["category"] == "context_overflow"
    assert details["trigger"] == "reasoning_only_at_context_limit"
    assert details["prompt_tokens"] == 950
    assert details["limit_context"] == 1000
    assert details["http_status"] == 200
    assert "推理" in details["message"] or "上下文" in details["message"]
    assert sess.terminal_reason == "failed"
    assert sid not in service._resume_queued, "上下文满不得入续跑队列"


def test_reasoning_only_below_threshold_keeps_resumable_interrupted(monkeypatch):
    runner = _ReasoningOnlyRunner(
        usage={"prompt_tokens": 100, "completion_tokens": 10, "total_tokens": 110})
    service, port = _make_service(monkeypatch, runner, limit=1000)
    sid = "ses_" + "g" * 20
    _create(service, sid)
    sess = _run_prompt(service, sid, "go")
    data = _terminals(port, sid)[0]["data"]
    assert data["reason"] == "interrupted", data
    assert data["resumable"] is True
    assert data.get("error_code") is None
    assert sess.interrupted_resumable is True
    assert sid in service._resume_queued


def test_reasoning_only_total_tokens_at_limit_hits(monkeypatch):
    # prompt_tokens 缺失（且 last_prompt_tokens 缺失）→ 用 total_tokens >= limit 判定。
    runner = _ReasoningOnlyRunner(usage={"total_tokens": 1000})
    service, port = _make_service(monkeypatch, runner, limit=1000)
    sid = "ses_" + "h" * 20
    _create(service, sid)
    _run_prompt(service, sid, "go")
    data = _terminals(port, sid)[0]["data"]
    assert data["reason"] == "failed", data
    assert data["error_code"] == "model_context_overflow"
    assert data["error_details"]["trigger"] == "reasoning_only_at_context_limit"
    assert data["error_details"]["limit_context"] == 1000
    assert "prompt_tokens" not in data["error_details"]


def test_reasoning_only_total_tokens_at_limit_hits_even_when_prompt_below_90(monkeypatch):
    """CONTRACT B3 修订：total_tokens >= limit 无论 prompt 是否存在/是否低于 90% 均命中。

    反事实：prompt=500 (<90%)、completion=700、total=1200 >= limit=1000 →
    必须 failed/model_context_overflow，而非 interrupted+resume。
    """
    runner = _ReasoningOnlyRunner(
        usage={"prompt_tokens": 500, "completion_tokens": 700, "total_tokens": 1200})
    service, port = _make_service(monkeypatch, runner, limit=1000)
    sid = "ses_" + "k" * 20
    _create(service, sid)
    sess = _run_prompt(service, sid, "go")

    terms = _terminals(port, sid)
    assert len(terms) == 1, terms
    data = terms[0]["data"]
    assert data["reason"] == "failed", data
    assert data["error_code"] == "model_context_overflow", data
    details = data["error_details"]
    assert details["category"] == "context_overflow"
    assert details["trigger"] == "reasoning_only_at_context_limit"
    assert details["prompt_tokens"] == 500
    assert details["limit_context"] == 1000
    assert sess.terminal_reason == "failed"
    assert sid not in service._resume_queued, "上下文满不得入续跑队列"


def test_reasoning_only_without_limit_keeps_resumable_interrupted(monkeypatch):
    runner = _ReasoningOnlyRunner(
        usage={"prompt_tokens": 950, "total_tokens": 960})
    service, port = _make_service(monkeypatch, runner, limit=None)
    sid = "ses_" + "i" * 20
    _create(service, sid)
    _run_prompt(service, sid, "go")
    data = _terminals(port, sid)[0]["data"]
    assert data["reason"] == "interrupted", data
    assert data["resumable"] is True


# ----------------------------------------------------------- contract invariant
def test_model_context_overflow_matches_schema_and_store_regex():
    from 模块i_EurekaProkaryon.event.store import TERMINAL_ERROR_CODE_RE
    assert TERMINAL_ERROR_CODE_RE.match("model_context_overflow")
    schema_path = os.path.join(
        os.path.dirname(_MODULES_DIR), "public", "schema", "terminal",
        "terminal_event.schema.json")
    with open(schema_path, "r", encoding="utf-8") as handle:
        schema = json.load(handle)
    pattern = schema["properties"]["error_code"]["pattern"]
    assert re.match(pattern, "model_context_overflow") is not None

    envelope_path = os.path.join(
        os.path.dirname(_MODULES_DIR), "public", "schema", "prokaryon",
        "event_envelope.schema.json")
    with open(envelope_path, "r", encoding="utf-8") as handle:
        envelope = json.load(handle)

    def _find_error_details(node):
        if isinstance(node, dict):
            value = node.get("error_details")
            if isinstance(value, dict) and ("anyOf" in value or "type" in value):
                return value
            for child in node.values():
                found = _find_error_details(child)
                if found is not None:
                    return found
        elif isinstance(node, list):
            for child in node:
                found = _find_error_details(child)
                if found is not None:
                    return found
        return None

    details_schema = _find_error_details(envelope)
    assert details_schema is not None
    types = [item.get("type") for item in details_schema.get("anyOf", [])]
    assert "object" in types and "null" in types, details_schema


if __name__ == "__main__":
    raise SystemExit(pytest.main([os.path.abspath(__file__), "-q", "-p", "no:cacheprovider"]))
