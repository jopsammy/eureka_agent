"""C6: 流式 tool_call 解析硬化（无 index 回退 / 唯一 id 生成）。

纯函数单测：直接 import ``model_runner`` 的聚合/归并函数，不走网络、不重启核。
红先证：改前 ``_merge_stream_tool_calls`` 在 index 缺失时用 ``len(acc)+position``
落新槽，导致「同 id 分片被拆成两槽」「纯 arguments 分片被拆成新槽」；改前
``_finalize_stream_tool_calls`` / ``_normalize_tool_calls`` 用 ``call_{序号}``。
"""

from __future__ import annotations

from model_runner import (
    _finalize_stream_tool_calls,
    _merge_stream_tool_calls,
    _normalize_tool_calls,
)


def test_merge_missing_index_with_id_stable() -> None:
    """两个分片同 id、均无 index → 合到同一槽（id 作稳定键）。"""
    acc: dict[int, dict] = {}
    _merge_stream_tool_calls(
        acc, [{"id": "call_x", "function": {"name": "foo", "arguments": '{"a":'}}]
    )
    _merge_stream_tool_calls(
        acc, [{"id": "call_x", "function": {"arguments": "1}"}}]
    )
    assert len(acc) == 1, acc
    slot = next(iter(acc.values()))
    assert slot["id"] == "call_x"
    assert slot["name"] == "foo"
    assert slot["arguments"] == '{"a":1}'


def test_merge_missing_index_pure_arguments_appends_last() -> None:
    """先有槽 0（name），再收到无 index/id/name 的纯 arguments 分片 → 追加末槽。"""
    acc: dict[int, dict] = {}
    _merge_stream_tool_calls(
        acc,
        [{"index": 0, "id": "c1", "function": {"name": "foo", "arguments": '{"a":'}}],
    )
    assert len(acc) == 1, acc
    _merge_stream_tool_calls(acc, [{"function": {"arguments": "1}"}}])
    assert len(acc) == 1, acc
    assert acc[0]["arguments"] == '{"a":1}'


def test_merge_missing_index_two_calls_with_ids() -> None:
    """两个不同 id、均无 index → 两个槽，finalize 后两调用均保留且内容正确。"""
    acc: dict[int, dict] = {}
    _merge_stream_tool_calls(
        acc, [{"id": "c1", "function": {"name": "a", "arguments": '{"x":1}'}}]
    )
    _merge_stream_tool_calls(
        acc, [{"id": "c2", "function": {"name": "b", "arguments": '{"y":2}'}}]
    )
    calls = _finalize_stream_tool_calls(acc)
    assert len(calls) == 2, calls
    by_name = {call["name"]: call for call in calls}
    assert set(by_name) == {"a", "b"}
    assert by_name["a"]["tool_call_id"] == "c1"
    assert by_name["b"]["tool_call_id"] == "c2"
    assert by_name["a"]["arguments"] == '{"x":1}'
    assert by_name["b"]["arguments"] == '{"y":2}'


def test_finalize_missing_id_unique() -> None:
    """缺失 id 时生成互异、非纯序号（非 call_0/call_1）的唯一 id。"""
    acc: dict[int, dict] = {
        0: {"id": "", "name": "a", "arguments": "{}"},
        1: {"id": "", "name": "b", "arguments": "{}"},
    }
    finalized = _finalize_stream_tool_calls(acc)
    ids = [call["tool_call_id"] for call in finalized]
    assert len(ids) == 2
    assert ids[0] != ids[1]
    assert "call_0" not in ids and "call_1" not in ids, ids
    assert all(i.startswith("call_") for i in ids), ids

    normalized = _normalize_tool_calls(
        [
            {"function": {"name": "a", "arguments": "{}"}},
            {"function": {"name": "b", "arguments": "{}"}},
        ]
    )
    nids = [call["tool_call_id"] for call in normalized]
    assert len(nids) == 2
    assert nids[0] != nids[1]
    assert "call_0" not in nids and "call_1" not in nids, nids
