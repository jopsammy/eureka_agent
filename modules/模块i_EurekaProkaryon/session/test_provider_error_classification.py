"""模块i · provider 错误分类（wave-9 红先证）。

对端 = 确定性机制（`model_runner.py::_chat_plain` / `_chat_stream` 的 provider 业务错误
分类）：provider 内部不可观测，「HTTP 200 是否被当成成功」只能经执行面行为观测；同一
构造响应必得同一结论，缺陷可用确定性手段（假响应/假 SSE）复现 ⇒ popper-sword 对端两问
均成立，属 coding 域。

统一税则（与 Geass 契约逐字）：
  base_resp.status_code==1002            -> model_http_429（可重试）
  finish_reason/input_sensitive/1026/1027 -> model_content_filtered（不可重试）
  finish_reason∈{insufficient_system_resource,aborted} -> model_generation_interrupted（可重试）
  base_resp.status_code!=0 其余           -> model_provider_error（不可重试）
  finish_reason∈{stop,tool_calls,length,None} -> 正常

RED（改前行为对照，见变更档 §四）：
  RED-1 base_resp=1008 + choices 带 content：改前静默成功 → 改后 model_provider_error。
  RED-2 finish_reason=content_filter / input_sensitive=true：改前成功 → 改后 filtered。
  RED-4 finish_reason=aborted：改前成功 → 改后 generation_interrupted。
  RED-3（HTTP 429 重试）在 test_model_retry.py（需执行面重试策略）。

时间墙：`session/conftest.py`（单例 ≤30s / 整轮 ≤120s，代码级 Timer）。
"""

from __future__ import annotations

import io
import json
import os
import sys
import urllib.error
import urllib.request

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_AEP_DIR = os.path.join(_MODULE_DIR, "aep")
for _path in (_HERE, _MODULE_DIR, _AEP_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from model_runner import ModelCallError, ModelResponse, ModelRunner  # noqa: E402


# ------------------------------------------------------------------ helpers
class _FakePlainResponse:
    """非流式 urlopen 假响应（context manager + status + read）。"""

    def __init__(self, payload: dict, status: int = 200) -> None:
        self.status = status
        self._body = json.dumps(payload, ensure_ascii=False).encode("utf-8")

    def read(self) -> bytes:
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *exc) -> bool:
        return False

    def close(self) -> None:
        return None


class _FakeStreamResponse:
    """流式 urlopen 假响应：逐行返回脚本；EOF 返回 b""。"""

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


def _data(event: dict) -> bytes:
    return b"data: " + json.dumps(event, ensure_ascii=False).encode("utf-8") + b"\n"


_MSG = [{"role": "user", "content": "hello"}]


def _runner(*, stream: bool, base_url: str = "https://api.minimax.cn/v1") -> ModelRunner:
    return ModelRunner(api_key="k", base_url=base_url, stream=stream, timeout_s=5.0)


def _install_plain(monkeypatch, payload: dict) -> None:
    monkeypatch.setattr(urllib.request, "urlopen",
                        lambda request, timeout=None: _FakePlainResponse(payload))


def _install_stream(monkeypatch, lines) -> None:
    monkeypatch.setattr(urllib.request, "urlopen",
                        lambda request, timeout=None: _FakeStreamResponse(lines))


def _http_error(code: int, body: bytes = b'{"error":"x"}') -> None:
    def _raise(request, timeout=None):
        raise urllib.error.HTTPError(request.full_url, code, "err", {},
                                     io.BytesIO(body))
    return _raise


# ===================================================================
# 非流式：RED-1 provider 业务错误不被静默成功
# ===================================================================
def test_plain_base_resp_1008_with_choices_raises_provider_error(monkeypatch):
    """RED-1：base_resp=1008 + choices 带 content ⇒ 改前静默成功；改后 provider_error。"""
    payload = {
        "base_resp": {"status_code": 1008, "status_msg": "insufficient balance"},
        "choices": [{"index": 0, "finish_reason": "stop",
                     "message": {"role": "assistant", "content": "MUST-NOT-BE-OK"}}],
    }
    _install_plain(monkeypatch, payload)
    runner = _runner(stream=False)

    with pytest.raises(ModelCallError) as exc:
        runner.chat(_MSG)
    err = exc.value
    assert err.code == "model_provider_error", err
    assert err.error_details["base_resp_status"] == 1008, err.error_details
    assert err.error_details["provider"] == "minimax", err.error_details
    assert err.error_details["message"], err.error_details
    # 归因锚：绝不回显密钥/请求头。
    assert "api_key" not in err.error_details
    assert "Authorization" not in json.dumps(err.error_details, ensure_ascii=False)


def test_plain_base_resp_1008_without_choices_is_provider_error_not_bad_response(monkeypatch):
    """choices 缺失 + base_resp=1008 ⇒ 改前 model_bad_response；改后 provider_error。"""
    payload = {"base_resp": {"status_code": 1008, "status_msg": "insufficient balance"}}
    _install_plain(monkeypatch, payload)
    runner = _runner(stream=False)

    with pytest.raises(ModelCallError) as exc:
        runner.chat(_MSG)
    assert exc.value.code == "model_provider_error", exc.value
    assert exc.value.error_details["base_resp_status"] == 1008


def test_plain_base_resp_1002_maps_to_http_429(monkeypatch):
    payload = {"base_resp": {"status_code": 1002, "status_msg": "rate limit"},
               "choices": [{"message": {"content": "x"}}]}
    _install_plain(monkeypatch, payload)
    runner = _runner(stream=False)
    with pytest.raises(ModelCallError) as exc:
        runner.chat(_MSG)
    assert exc.value.code == "model_http_429", exc.value
    assert exc.value.error_details["base_resp_status"] == 1002


# ===================================================================
# 非流式：RED-2 内容审核不静默成功
# ===================================================================
def test_plain_finish_reason_content_filter_raises_filtered(monkeypatch):
    payload = {"choices": [{"index": 0, "finish_reason": "content_filter",
                            "message": {"role": "assistant", "content": ""}}]}
    _install_plain(monkeypatch, payload)
    runner = _runner(stream=False)
    with pytest.raises(ModelCallError) as exc:
        runner.chat(_MSG)
    assert exc.value.code == "model_content_filtered", exc.value
    assert exc.value.error_details["finish_reason"] == "content_filter"


def test_plain_input_sensitive_true_raises_filtered(monkeypatch):
    payload = {"input_sensitive": True, "input_sensitive_type": 1,
               "choices": [{"message": {"content": "leaked?"}}]}
    _install_plain(monkeypatch, payload)
    runner = _runner(stream=False)
    with pytest.raises(ModelCallError) as exc:
        runner.chat(_MSG)
    assert exc.value.code == "model_content_filtered", exc.value


def test_plain_base_resp_1026_maps_to_filtered(monkeypatch):
    payload = {"base_resp": {"status_code": 1026}, "choices": [{"message": {"content": ""}}]}
    _install_plain(monkeypatch, payload)
    runner = _runner(stream=False)
    with pytest.raises(ModelCallError) as exc:
        runner.chat(_MSG)
    assert exc.value.code == "model_content_filtered", exc.value
    assert exc.value.error_details["base_resp_status"] == 1026


# ===================================================================
# 非流式：RED-4 生成被中断
# ===================================================================
@pytest.mark.parametrize("finish", ["aborted", "insufficient_system_resource"])
def test_plain_interrupted_finish_reason_raises_generation_interrupted(monkeypatch, finish):
    payload = {"choices": [{"index": 0, "finish_reason": finish,
                            "message": {"content": "half answer"}}]}
    _install_plain(monkeypatch, payload)
    runner = _runner(stream=False)
    with pytest.raises(ModelCallError) as exc:
        runner.chat(_MSG)
    assert exc.value.code == "model_generation_interrupted", exc.value
    assert exc.value.error_details["finish_reason"] == finish


# ===================================================================
# 非流式：反向 —— stop / length 不得 failed
# ===================================================================
@pytest.mark.parametrize("finish", ["stop", "length", "tool_calls", None])
def test_plain_normal_finish_reason_returns_response(monkeypatch, finish):
    choice = {"index": 0, "message": {"role": "assistant", "content": "fine"}}
    if finish is not None:
        choice["finish_reason"] = finish
    payload = {"choices": [choice]}
    _install_plain(monkeypatch, payload)
    runner = _runner(stream=False)
    response = runner.chat(_MSG)
    assert isinstance(response, ModelResponse)
    assert response.text == "fine"


# ===================================================================
# HTTP 429：非流式错误码分类（重试在执行面，见 test_model_retry.py RED-3）
# ===================================================================
def test_plain_http_429_raises_http_429(monkeypatch):
    monkeypatch.setattr(urllib.request, "urlopen", _http_error(429))
    runner = _runner(stream=False)
    with pytest.raises(ModelCallError) as exc:
        runner.chat(_MSG)
    assert exc.value.code == "model_http_429", exc.value
    assert exc.value.http_status == 429


# ===================================================================
# 流式：RED-2 content_filter 末帧
# ===================================================================
def test_stream_finish_reason_content_filter_raises_filtered(monkeypatch):
    lines = [
        _data({"choices": [{"index": 0, "delta": {"content": "hi"}}]}),
        _data({"choices": [{"index": 0, "delta": {}, "finish_reason": "content_filter"}]}),
        _data({"choices": [], "usage": {"prompt_tokens": 1, "completion_tokens": 1,
                                        "total_tokens": 2}}),
        b"data: [DONE]\n",
    ]
    _install_stream(monkeypatch, lines)
    runner = _runner(stream=True)
    with pytest.raises(ModelCallError) as exc:
        runner.chat(_MSG)
    assert exc.value.code == "model_content_filtered", exc.value
    assert exc.value.error_details["finish_reason"] == "content_filter"


def test_stream_sensitive_flag_mid_stream_raises_filtered(monkeypatch):
    """流中途出现 output_sensitive=true → 即时分类（不等 [DONE]）。"""
    lines = [
        _data({"output_sensitive": True, "choices": []}),
        b"data: [DONE]\n",
    ]
    _install_stream(monkeypatch, lines)
    runner = _runner(stream=True)
    with pytest.raises(ModelCallError) as exc:
        runner.chat(_MSG)
    assert exc.value.code == "model_content_filtered", exc.value


# ===================================================================
# 流式：RED-1 base_resp 1002 中途即时 → model_http_429
# ===================================================================
def test_stream_base_resp_1002_mid_stream_raises_http_429(monkeypatch):
    lines = [
        _data({"base_resp": {"status_code": 1002, "status_msg": "rate limit"},
               "choices": []}),
        b"data: [DONE]\n",
    ]
    _install_stream(monkeypatch, lines)
    runner = _runner(stream=True)
    with pytest.raises(ModelCallError) as exc:
        runner.chat(_MSG)
    assert exc.value.code == "model_http_429", exc.value
    assert exc.value.error_details["base_resp_status"] == 1002


# ===================================================================
# 流式：RED-4 aborted 末帧 → generation_interrupted
# ===================================================================
def test_stream_aborted_finish_reason_raises_generation_interrupted(monkeypatch):
    lines = [
        _data({"choices": [{"index": 0, "delta": {"content": "partial"},
                            "finish_reason": "aborted"}]}),
        b"data: [DONE]\n",
    ]
    _install_stream(monkeypatch, lines)
    runner = _runner(stream=True)
    with pytest.raises(ModelCallError) as exc:
        runner.chat(_MSG)
    assert exc.value.code == "model_generation_interrupted", exc.value
    assert exc.value.error_details["finish_reason"] == "aborted"


# ===================================================================
# 流式：反向 —— stop / length 不得 failed
# ===================================================================
@pytest.mark.parametrize("finish", ["stop", "length"])
def test_stream_normal_finish_reason_returns_response(monkeypatch, finish):
    lines = [
        _data({"choices": [{"index": 0, "delta": {"content": "fine"},
                            "finish_reason": finish}]}),
        _data({"choices": [], "usage": {"prompt_tokens": 1, "completion_tokens": 1,
                                        "total_tokens": 2}}),
        b"data: [DONE]\n",
    ]
    _install_stream(monkeypatch, lines)
    runner = _runner(stream=True)
    response = runner.chat(_MSG)
    assert isinstance(response, ModelResponse)
    assert response.text == "fine"


# ===================================================================
# 归因锚：error_details 结构齐全且无密钥
# ===================================================================
def test_error_details_shape_is_readable_and_secret_free(monkeypatch):
    payload = {"base_resp": {"status_code": 1004, "status_msg": "not authorized"},
               "choices": [{"message": {"content": "x"}}]}
    _install_plain(monkeypatch, payload)
    runner = _runner(stream=False)
    with pytest.raises(ModelCallError) as exc:
        runner.chat(_MSG)
    details = exc.value.error_details
    assert set(["provider", "message", "base_resp_status"]).issubset(details)
    assert details["base_resp_status"] == 1004
    assert "not authorized" in details["message"]
    dumped = json.dumps(details, ensure_ascii=False)
    for leak in ("Authorization", "Bearer", "api_key"):
        assert leak not in dumped
