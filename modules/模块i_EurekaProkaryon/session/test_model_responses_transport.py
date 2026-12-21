"""OpenAI Responses 传输（2026-12-14）：纯函数单测，不触网。

覆盖：
1. provider 契约 ``api`` 字段解析（缺省 chat / 显式 responses / 非法 fail-closed）；
2. chat messages → Responses input/instructions 转换；
3. tools 扁平化与 reasoning_effort → reasoning.effort；
4. Responses SSE 事件 → chat-completions 等价 chunk（文本 / reasoning / function_call）；
5. Responses usage → chat usage 形状。
"""

from __future__ import annotations

import pytest

from model_runner import ModelRunner, ProviderContractError
from provider_runner_pool import _parse_provider_specs


def _runner(api: str = "responses") -> ModelRunner:
    return ModelRunner(api_key="k", base_url="https://api.openai.com/v1",
                       model="gpt-6.3-astra", api=api)


def test_provider_api_field_defaults_chat_and_parses_responses() -> None:
    base = {"base_url": "https://api.openai.com/v1", "api_key_env": "K",
            "models": {"gpt-6.3-astra": "gpt-6.3-astra"}}
    specs = _parse_provider_specs({"providers": {
        "plain": dict(base),
        "rs": {**base, "api": "responses"},
    }})
    assert specs["plain"].api == "chat"
    assert specs["rs"].api == "responses"


def test_provider_api_field_invalid_fails_closed() -> None:
    with pytest.raises(ProviderContractError) as exc:
        _parse_provider_specs({"providers": {
            "bad": {"base_url": "https://api.openai.com/v1", "api_key_env": "K",
                    "models": {"m": "m"}, "api": "grpc"},
        }})
    assert exc.value.code == "provider_contract_invalid_shape"


def test_build_responses_payload_maps_messages_tools_and_effort() -> None:
    runner = _runner()
    messages = [
        {"role": "system", "content": "sys"},
        {"role": "user", "content": [{"type": "text", "text": "hi"}]},
        {"role": "assistant", "content": "ok",
         "tool_calls": [{"id": "call_1", "type": "function",
                         "function": {"name": "bash", "arguments": '{"command":"echo hi"}'}}]},
        {"role": "tool", "tool_call_id": "call_1", "content": "hi\n"},
    ]
    tools = [{"type": "function", "function": {
        "name": "bash", "description": "run", "parameters": {"type": "object"}}}]
    payload = runner._build_responses_payload(
        messages, tools=tools, tool_choice="auto", options={"reasoning_effort": "medium"})

    assert payload["model"] == "gpt-6.3-astra"
    assert payload["stream"] is True
    assert payload["instructions"] == "sys"
    assert payload["input"] == [
        {"role": "user", "content": [{"type": "input_text", "text": "hi"}]},
        {"role": "assistant", "content": [{"type": "output_text", "text": "ok"}]},
        {"type": "function_call", "call_id": "call_1", "name": "bash",
         "arguments": '{"command":"echo hi"}'},
        {"type": "function_call_output", "call_id": "call_1", "output": "hi\n"},
    ]
    assert payload["tools"] == [{"type": "function", "name": "bash",
                                 "description": "run",
                                 "parameters": {"type": "object"}}]
    assert payload["reasoning"] == {"effort": "medium"}


def test_responses_events_translate_to_chat_chunks() -> None:
    runner = _runner()
    state: dict = {"tool_slots": {}, "next_index": 0, "args_seen": {}}

    text = runner._responses_event_to_chat(
        {"type": "response.output_text.delta", "delta": "he"}, state)
    assert text == {"choices": [{"delta": {"content": "he"}}]}

    reasoning = runner._responses_event_to_chat(
        {"type": "response.reasoning_summary_text.delta", "delta": "think"}, state)
    assert reasoning == {"choices": [{"delta": {"reasoning_content": "think"}}]}

    added = runner._responses_event_to_chat(
        {"type": "response.output_item.added", "output_index": 0,
         "item": {"type": "function_call", "id": "fc_1", "call_id": "call_1",
                  "name": "bash", "arguments": ""}}, state)
    slot = added["choices"][0]["delta"]["tool_calls"][0]
    assert slot["index"] == 0 and slot["id"] == "call_1"
    assert slot["function"]["name"] == "bash"

    delta = runner._responses_event_to_chat(
        {"type": "response.function_call_arguments.delta", "item_id": "fc_1",
         "delta": '{"command":"echo hi"}'}, state)
    assert delta["choices"][0]["delta"]["tool_calls"][0]["index"] == 0
    assert state["args_seen"][0] is True

    # 已有 delta 时 output_item.done 不得重复追加 arguments
    assert runner._responses_event_to_chat(
        {"type": "response.output_item.done",
         "item": {"type": "function_call", "id": "fc_1", "call_id": "call_1",
                  "name": "bash", "arguments": '{"command":"echo hi"}'}}, state) is None


def test_finalize_translated_tool_call_shape() -> None:
    runner = _runner()
    state: dict = {"tool_slots": {}, "next_index": 0, "args_seen": {}}
    runner._responses_event_to_chat(
        {"type": "response.output_item.added", "output_index": 0,
         "item": {"type": "function_call", "id": "fc_1", "call_id": "call_1",
                  "name": "bash", "arguments": ""}}, state)
    runner._responses_event_to_chat(
        {"type": "response.function_call_arguments.delta", "item_id": "fc_1",
         "delta": "{}"}, state)
    from model_runner import _finalize_stream_tool_calls
    # 模拟 _chat_stream 的聚合结果（这里只验证 finalize 接受翻译后的槽）
    assert _finalize_stream_tool_calls({0: {"id": "call_1", "name": "bash",
                                            "arguments": "{}"}}) == [
        {"tool_call_id": "call_1", "name": "bash", "arguments": "{}"}]


def test_responses_usage_maps_to_chat_shape() -> None:
    usage = ModelRunner._responses_usage_to_chat({
        "input_tokens": 99,
        "input_tokens_details": {"cached_tokens": 7},
        "output_tokens": 5,
        "output_tokens_details": {"reasoning_tokens": 2},
        "total_tokens": 104,
    })
    assert usage == {
        "prompt_tokens": 99,
        "completion_tokens": 5,
        "total_tokens": 104,
        "prompt_tokens_details": {"cached_tokens": 7},
        "completion_tokens_details": {"reasoning_tokens": 2},
    }
