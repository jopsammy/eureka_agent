# -*- coding: utf-8 -*-
"""桥侧压缩对话形状兼容单测（Prokaryon + legacy 双形）。

运行：
    python -m pytest modules/模块0_核适配层/test_u0_summarize_shape.py -q
"""

import os
import sys
import unittest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402


class _FakeKernel:
    def __init__(self, session=None, messages=None):
        self.session = session
        self.messages = messages
        self.calls = []

    async def __call__(self, method, path, body=None):
        self.calls.append((method, path))
        if path.endswith("/message"):
            return self.messages
        return self.session


class TestExtractModelRef(unittest.TestCase):
    def test_legacy_provider_id(self):
        payload = {"model": {"id": "m1", "providerID": "p1"}}
        self.assertEqual(bridge._extract_model_ref(payload),
                         {"providerID": "p1", "modelID": "m1"})

    def test_legacy_model_id_key(self):
        payload = {"info": {"model": {"modelID": "m2", "providerID": "p2"}}}
        self.assertEqual(bridge._extract_model_ref(payload),
                         {"providerID": "p2", "modelID": "m2"})

    def test_prokaryon_shape(self):
        payload = {"id": "ses_1",
                   "model": {"provider": "minimax", "model_id": "MiniMax-M4"}}
        self.assertEqual(bridge._extract_model_ref(payload),
                         {"providerID": "minimax", "modelID": "MiniMax-M4"})

    def test_empty_strings_not_returned(self):
        self.assertIsNone(bridge._extract_model_ref(
            {"model": {"provider": "", "model_id": ""}}))

    def test_prokaryon_string_model_with_provider(self):
        # Prokaryon 消息形：data.model 为字符串 + data.provider（fork 无绑定事件时的兜底）。
        payload = {"data": {"model": "deepseek-flash", "provider": "deepseek"}}
        self.assertEqual(bridge._extract_model_ref(payload),
                         {"providerID": "deepseek", "modelID": "deepseek-flash"})

    def test_prokaryon_string_model_top_level_provider(self):
        payload = {"data": {"model": "deepseek-flash"}, "provider": "deepseek"}
        self.assertEqual(bridge._extract_model_ref(payload),
                         {"providerID": "deepseek", "modelID": "deepseek-flash"})

    def test_prokaryon_string_model_without_provider_is_none(self):
        # 不猜 provider：无 provider 不返回。
        self.assertIsNone(bridge._extract_model_ref({"data": {"model": "deepseek-flash"}}))


class TestResolveSummarizeModel(unittest.TestCase):
    def test_resolve_from_session_prefers_info(self):
        fake = _FakeKernel(session={
            "id": "ses_1",
            "model": {"provider": "minimax", "model_id": "MiniMax-M4"},
        })
        result = bridge._run_async(bridge.resolve_summarize_model("ses_1", request_json=fake))
        self.assertEqual(result, {"providerID": "minimax", "modelID": "MiniMax-M4"})
        self.assertEqual(fake.calls, [("GET", "/session/ses_1")])

    def test_resolve_from_prokaryon_dict_messages(self):
        # Prokaryon /message 返回 dict {session_id, messages, next_cursor}。
        fake = _FakeKernel(
            session={"id": "ses_1"},
            messages={"session_id": "ses_1", "next_cursor": None, "messages": [
                {"model": {"provider": "p_old", "model_id": "old"}},
                {"model": {"provider": "p_new", "model_id": "new"}},
            ]},
        )
        result = bridge._run_async(bridge.resolve_summarize_model("ses_1", request_json=fake))
        self.assertEqual(result, {"providerID": "p_new", "modelID": "new"})
        self.assertEqual(fake.calls[-1], ("GET", "/session/ses_1/message"))

    def test_resolve_message_prokaryon_string_model(self):
        # /session model 缺失 → 消息回退；消息为 Prokaryon 字符串 model + provider。
        fake = _FakeKernel(
            session={"id": "ses_1"},
            messages={"session_id": "ses_1", "next_cursor": None, "messages": [
                {"data": {"model": "deepseek-flash", "provider": "deepseek"}},
            ]},
        )
        result = bridge._run_async(bridge.resolve_summarize_model("ses_1", request_json=fake))
        self.assertEqual(result, {"providerID": "deepseek", "modelID": "deepseek-flash"})

    def test_resolve_message_string_model_without_provider_stays_none(self):
        # 无 provider：保持「无模型 → None」，不得猜 provider。
        fake = _FakeKernel(
            session={"id": "ses_1"},
            messages={"session_id": "ses_1", "next_cursor": None, "messages": [
                {"data": {"model": "deepseek-flash"}},
            ]},
        )
        result = bridge._run_async(bridge.resolve_summarize_model("ses_1", request_json=fake))
        self.assertIsNone(result)


class TestFetchCompactBoundaryTargets(unittest.TestCase):
    def test_dict_shape_equals_list_shape(self):
        rows = [
            {"info": {"id": "m1", "role": "user"}, "parts": [{"type": "text", "text": "a"}]},
            {"info": {"id": "m2", "role": "assistant"}, "parts": [{"type": "text", "text": "b"}]},
        ]
        model_ref = {"providerID": "p1", "modelID": "m1"}

        async def _fetch_list(method, path, body=None):
            return rows

        async def _fetch_dict(method, path, body=None):
            return {"session_id": "ses_1", "messages": rows, "next_cursor": None}

        list_targets = bridge._run_async(
            bridge._fetch_compact_boundary_targets("ses_1", model_ref=model_ref,
                                                   fetch=_fetch_list))
        dict_targets = bridge._run_async(
            bridge._fetch_compact_boundary_targets("ses_1", model_ref=model_ref,
                                                   fetch=_fetch_dict))
        self.assertEqual(dict_targets, list_targets)
        self.assertEqual(dict_targets,
                         bridge.compact_boundary_targets(rows, model_ref=model_ref))


def _boundary_rows(n):
    return [
        {"seq": i, "info": {"id": f"m{i}", "role": "user"},
         "parts": [{"type": "text", "text": f"t{i}"}]}
        for i in range(n)
    ]


class _PagedKernel:
    """模拟核 /message 分页：缺省 limit=50，显式 limit 生效（上限 200）。

    复刻 execution.messages 行为：``after_seq`` 过滤（seq > after）、``limit``
    截断、``next_cursor`` = 本页最后一条 seq（仅当还有更多）。
    """

    def __init__(self, rows):
        self.rows = list(rows)
        self.calls = []

    async def __call__(self, method, path, body=None, params=None):
        p = dict(params or {})
        self.calls.append((method, path, p))
        limit = max(1, min(200, int(p.get("limit", 50))))
        after = int(p.get("after_seq", -1))
        tail = [r for r in self.rows if int(r.get("seq", -1)) > after]
        page = tail[:limit]
        next_cursor = str(page[-1]["seq"]) if len(tail) > limit and page else None
        return {"session_id": "ses_1", "messages": page, "next_cursor": next_cursor}


class _StuckKernel:
    """返回一页但固定广告一个不前进/非法 cursor，模拟分页无法继续的 fail-open 边缘。"""

    def __init__(self, rows, cursor):
        self.rows = list(rows)
        self.cursor = cursor

    async def __call__(self, method, path, body=None, params=None):
        p = dict(params or {})
        after = int(p.get("after_seq", -1))
        tail = [r for r in self.rows if int(r.get("seq", -1)) > after]
        page = tail[:200]
        return {"session_id": "ses_1", "messages": page, "next_cursor": self.cursor}


class TestCompactBoundaryPagination(unittest.TestCase):
    """风险 A：compact 内容边界键必须覆盖全量消息（>50 条会话）。"""

    _REF = {"providerID": "p", "modelID": "m"}

    def test_fetches_all_pages(self):
        rows = _boundary_rows(83)
        targets = bridge._run_async(
            bridge._fetch_compact_boundary_targets("ses_1", model_ref=self._REF,
                                                   fetch=_PagedKernel(rows)))
        self.assertEqual(len(targets), 1)
        # 全量 83 条（旧实现只取第一页 50 条）。
        self.assertIn("content-v2-83-", targets[0])

    def test_key_changes_when_tail_message_added(self):
        rows = _boundary_rows(83)
        before = bridge._run_async(
            bridge._fetch_compact_boundary_targets("ses_1", model_ref=self._REF,
                                                   fetch=_PagedKernel(rows)))[0]
        after = bridge._run_async(
            bridge._fetch_compact_boundary_targets(
                "ses_1", model_ref=self._REF,
                fetch=_PagedKernel(rows + [_boundary_rows(84)[-1]])))[0]
        self.assertNotEqual(before, after, "第二页新增消息必须改变边界键")

    def test_legacy_list_shape_unchanged(self):
        rows = _boundary_rows(3)

        async def _list_fetch(method, path, body=None):
            return rows

        targets = bridge._run_async(
            bridge._fetch_compact_boundary_targets("ses_1", model_ref=self._REF,
                                                   fetch=_list_fetch))
        self.assertEqual(targets, bridge.compact_boundary_targets(rows, model_ref=self._REF))

    def test_non_progressing_cursor_marks_truncated(self):
        # 分页 fail-open 边缘：cursor 不前进时必须标记 truncated（防部分冒充全量）。
        kernel = _StuckKernel(_boundary_rows(3), cursor="-1")
        _rows, truncated, _cursor = bridge._run_async(
            bridge._fetch_all_messages("ses_1", kernel))
        self.assertTrue(truncated)
        targets = bridge._run_async(
            bridge._fetch_compact_boundary_targets("ses_1", model_ref=self._REF,
                                                   fetch=kernel))
        self.assertIn("-truncated-", targets[0])

    def test_illegal_cursor_marks_truncated(self):
        # 非法 cursor（无法转 int）同样不得以部分内容冒充全量。
        kernel = _StuckKernel(_boundary_rows(3), cursor="not-a-cursor")
        _rows, truncated, _cursor = bridge._run_async(
            bridge._fetch_all_messages("ses_1", kernel))
        self.assertTrue(truncated)
        targets = bridge._run_async(
            bridge._fetch_compact_boundary_targets("ses_1", model_ref=self._REF,
                                                   fetch=kernel))
        self.assertIn("-truncated-", targets[0])


class TestResolvePagination(unittest.TestCase):
    """resolve_summarize_model 的 message 回退须能跨页找到模型。"""

    def test_fallback_finds_model_in_later_page(self):
        rows = [{"seq": i, "info": {"id": f"m{i}"}} for i in range(83)]
        rows[-1]["info"]["model"] = {"id": "tail-model", "providerID": "tail-provider"}

        class _Kernel:
            async def __call__(self, method, path, body=None, params=None):
                if path.endswith("/message"):
                    p = dict(params or {})
                    limit = max(1, min(200, int(p.get("limit", 50))))
                    after = int(p.get("after_seq", -1))
                    tail = [r for r in rows if int(r.get("seq", -1)) > after]
                    page = tail[:limit]
                    nc = str(page[-1]["seq"]) if len(tail) > limit and page else None
                    return {"messages": page, "next_cursor": nc}
                return {"id": "ses_1"}  # 会话 info 无 model → 触发回退

        result = bridge._run_async(
            bridge.resolve_summarize_model("ses_1", request_json=_Kernel()))
        self.assertEqual(result, {"providerID": "tail-provider", "modelID": "tail-model"})


class TestCompactModelSegment(unittest.TestCase):
    def test_legacy_shape(self):
        self.assertEqual(
            bridge._compact_model_segment({"providerID": "p1", "modelID": "m1"}),
            "p1_m1")

    def test_prokaryon_shape(self):
        self.assertEqual(
            bridge._compact_model_segment({"provider": "minimax", "model_id": "MiniMax-M4"}),
            "minimax_MiniMax-M4")

    def test_missing_is_nomodel(self):
        self.assertEqual(bridge._compact_model_segment(None), "nomodel")
        self.assertEqual(bridge._compact_model_segment({}), "nomodel")


if __name__ == "__main__":
    unittest.main()
