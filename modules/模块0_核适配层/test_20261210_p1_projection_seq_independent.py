# -*- coding: utf-8 -*-
"""独立验证叶 · P1 契约（projectionSeq = max(seq) + message 级 seq 透传）。

独立于实现者（P1）用例；只读源码 + 自有断言。
依据：.trae/documents/20261210_模块0_投影鲁棒性基线.md INV-2/INV-4、第三章版本源。
写面：仅本测试文件；不写产品 / public；不 spawn dev / 不碰端口 / 不碰共享核桥。
时间墙：模块级 watchdog 110s（§4.16 代码级）。
"""
from __future__ import annotations

import os
import sys
import threading
import time
from typing import Optional

import pytest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
for _p in (_PACKAGE_ROOT, _MODULE_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402
import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402

WALL_S = 110.0
_WATCHDOG: Optional[threading.Timer] = None


def setup_module() -> None:
    global _WATCHDOG
    _WATCHDOG = threading.Timer(WALL_S, lambda: os._exit(3))
    _WATCHDOG.daemon = True
    _WATCHDOG.start()


def teardown_module() -> None:
    global _WATCHDOG
    if _WATCHDOG is not None:
        _WATCHDOG.cancel()
        _WATCHDOG = None


class TestProjectionSeqMax:
    def test_max_across_mixed_shapes(self) -> None:
        # 桥投影形（id）与核原生形（message_id）混排；max 取全表最大 seq
        rows = [
            {"id": "a", "seq": 12},
            {"message_id": "b", "seq": 40},
            {"id": "c", "seq": 7},
        ]
        assert bridge._projection_seq_from_messages(rows) == 40

    def test_bool_is_not_seq(self) -> None:
        # bool 是 int 的子类，但不得被当成 seq（True/False）
        assert bridge._projection_seq_from_messages([{"seq": True}, {"seq": False}]) == 0

    def test_float_and_str_rejected(self) -> None:
        assert bridge._projection_seq_from_messages([{"seq": 3.0}, {"seq": "9"}]) == 0

    def test_negative_int_is_valid_seq(self) -> None:
        # per-aggregate seq 从 -1/0 起；负整数仍是合法 int，max 正常
        assert bridge._projection_seq_from_messages([{"seq": -1}, {"seq": 0}, {"seq": 5}]) == 5

    def test_non_list_and_none(self) -> None:
        assert bridge._projection_seq_from_messages(None) == 0
        assert bridge._projection_seq_from_messages({"messages": [{"seq": 5}]}) == 0
        assert bridge._projection_seq_from_messages("[]") == 0

    def test_does_not_mutate_input(self) -> None:
        rows = [{"id": "a", "seq": 5}, {"id": "b"}]
        before = [dict(r) for r in rows]
        bridge._projection_seq_from_messages(rows)
        assert rows == before  # helper 只读，不改消息本身


class TestAdapterSeqPassthrough:
    def test_seq_verbatim_through_normalize_then_project(self) -> None:
        norm = kernel._normalize_prokaryon_message(
            {"message_id": "m1", "role": "assistant", "seq": 12, "created_at_ms": 1000, "parts": []}
        )
        assert norm["info"].get("seq") == 12
        proj = kernel._project_message(norm)
        assert proj.get("seq") == 12

    def test_missing_seq_not_fabricated(self) -> None:
        norm = kernel._normalize_prokaryon_message({"message_id": "m0", "role": "user", "parts": []})
        assert "seq" not in norm["info"]
        proj = kernel._project_message(norm)
        assert "seq" not in proj

    def test_bool_seq_not_written(self) -> None:
        # 核若误送 True 作 seq，不得当作 seq 透传（bool 非 int 语义）
        norm = kernel._normalize_prokaryon_message({"message_id": "mb", "role": "assistant", "seq": True, "parts": []})
        assert "seq" not in norm["info"]

    def test_projection_seq_consistent_with_adapter_output(self) -> None:
        # 端到端一致性：适配器投影出的逐条 seq 的 max == 桥 helper 结果
        raw = [
            {"message_id": "a", "role": "user", "seq": 3, "parts": []},
            {"message_id": "b", "role": "assistant", "seq": 11, "parts": []},
        ]
        projs = [kernel._project_message(kernel._normalize_prokaryon_message(r)) for r in raw]
        assert bridge._projection_seq_from_messages(projs) == 11


if __name__ == "__main__":  # pragma: no cover
    sys.exit(pytest.main([__file__, "-q"]))
