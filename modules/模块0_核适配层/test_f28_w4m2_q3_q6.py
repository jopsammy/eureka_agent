# -*- coding: utf-8 -*-
"""f28 W4-M2 · Q3（map_error 生产消费）/ Q6（compact 键+锁+迁移）/ madoka 令牌消费 自测。

范围（静态，不跑 live）：
- 模块0 U0 桥：`u0_http_bridge`（错误语义化、compact 内容边界键、madoka 门控）；
- 模块0 账本：`u0_capability_ledger`（跨进程锁、旧 compact 键迁移）；
- 模块0 请求描述层：`u0_session_capability_bridge.map_error`（Q3 消费源）。

运行（正式须经 F40 唯一入口）：
    python -m pytest modules/模块0_核适配层/test_f28_w4m2_q3_q6.py -q
红先证：
    set F28_W4M2_RED_FIRST=1 && python -m pytest modules/模块0_核适配层/test_f28_w4m2_q3_q6.py -q -k red_first
"""

import os
import sys
import tempfile
import time
import unittest
from unittest import mock

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_capability_ledger as ledger  # noqa: E402
import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402
import 模块0_核适配层.u0_session_capability_bridge as cap_bridge  # noqa: E402
from 模块0_核适配层.u0_kernel_adapter import KernelConnectionError  # noqa: E402

RED_FIRST = os.environ.get("F28_W4M2_RED_FIRST") == "1"


class _ErrWithCode(Exception):
    error_code = "E_INTERNAL"


# ---------------------------------------------------------------- Q3 ----

class TestQ3ErrorSemantics(unittest.TestCase):
    """Q3=B：生产 handler 消费 map_error；用户可见语义化 + 保留内部错误码。"""

    def test_kernel_status_parsed(self):
        exc = KernelConnectionError("核返回错误状态 GET /session/x/revert: HTTP 404 not found")
        self.assertEqual(bridge._kernel_status_from_exc(exc), 404)
        self.assertIsNone(bridge._kernel_status_from_exc(ValueError("no status here")))

    def test_value_error_semantic_invalid(self):
        payload = bridge._capability_error_payload(ValueError("缺少 message_id"), "revert")
        err = payload["error"]
        self.assertEqual(err["category"], "invalid")
        self.assertFalse(err["retryable"])
        self.assertEqual(err["message"], "请求不合法")  # 语义文案，非原始黑话
        self.assertEqual(err["internal"]["message"], "缺少 message_id")
        self.assertEqual(err["internal"]["name"], "ValueError")
        self.assertEqual(err["status"], 400)

    def test_kernel_404_semantic_not_found_keeps_internal(self):
        exc = KernelConnectionError("核返回错误状态 POST /session/x/fork: HTTP 404 no such session")
        err = bridge._capability_error_payload(exc, "fork")["error"]
        self.assertEqual(err["category"], "not_found")
        self.assertFalse(err["retryable"])
        self.assertEqual(err["message"], "目标资源不存在")  # 不把核 body 直出给用户
        self.assertEqual(err["internal"]["status"], 404)
        self.assertIn("no such session", err["internal"]["message"])

    def test_internal_error_code_retained(self):
        err = bridge._capability_error_payload(_ErrWithCode("boom"), "compact")["error"]
        self.assertIn("code", err["internal"])
        self.assertEqual(err["internal"]["code"], "E_INTERNAL")

    def test_kernel_500_retryable(self):
        exc = KernelConnectionError("核返回错误状态 POST /session/x: HTTP 500 boom")
        err = bridge._capability_error_payload(exc, "title.update")["error"]
        self.assertEqual(err["category"], "server")
        self.assertTrue(err["retryable"])

    def test_connection_error_without_status_is_network(self):
        exc = KernelConnectionError("核不可达 POST /session/x: connection refused")
        err = bridge._capability_error_payload(exc, "revert")["error"]
        self.assertEqual(err["category"], "network")
        self.assertTrue(err["retryable"])

    def test_red_first_raw_message_leaked(self):
        if not RED_FIRST:
            self.skipTest("仅红先证跑收集")
        exc = KernelConnectionError("核返回错误状态 POST /session/x/fork: HTTP 404 no such session")
        err = bridge._capability_error_payload(exc, "fork")["error"]
        # 反事实：若用户可见 message 直接是核黑话，则此断言失败。
        self.assertIn("no such session", err["message"])


# ---------------------------------------------------------------- Q6 ----

def _normal(ids):
    return [{"info": {"id": mid, "role": "user"}, "parts": [{"type": "text", "text": mid}]} for mid in ids]


_MODEL_A = {"providerID": "opencode-go", "modelID": "kimi-k2.7-code"}
_MODEL_B = {"providerID": "opencode-go", "modelID": "gpt-4o"}


class TestQ6CompactKey(unittest.TestCase):
    """Q6=B：内容哈希 + provider-model 入 compact 键。"""

    def test_format_v2(self):
        targets = bridge.compact_boundary_targets(_normal(["m1", "m2"]), model_ref=_MODEL_A)
        self.assertEqual(len(targets), 1)
        self.assertTrue(targets[0].startswith("content-v2-2-"))
        self.assertIn("opencode-go_kimi-k2.7-code", targets[0])
        self.assertNotIn(":", targets[0], "键段不得含 ':'（幂等键歧义）")

    def test_empty_session(self):
        self.assertEqual(bridge.compact_boundary_targets([]), ["content-v2-0-empty"])
        self.assertEqual(bridge.compact_boundary_targets(None), ["content-v2-0-empty"])

    def test_part_edit_changes_key(self):
        base = [{"info": {"id": "m1", "role": "user"}, "parts": [{"type": "text", "text": "hello"}]}]
        edited = [{"info": {"id": "m1", "role": "user"}, "parts": [{"type": "text", "text": "hello!"}]}]
        before = bridge.compact_boundary_targets(base, model_ref=_MODEL_A)
        after = bridge.compact_boundary_targets(edited, model_ref=_MODEL_A)
        self.assertNotEqual(before, after, "编辑既有 part 必须改变 compact 边界键（修 O3 盲区）")

    def test_provider_model_changes_key(self):
        msgs = _normal(["m1", "m2"])
        a = bridge.compact_boundary_targets(msgs, model_ref=_MODEL_A)
        b = bridge.compact_boundary_targets(msgs, model_ref=_MODEL_B)
        self.assertNotEqual(a, b, "provider-model 必须纳入 compact 键")
        self.assertNotEqual(bridge.compact_boundary_targets(msgs), a, "无模型维度必须可与有模型区分")

    def test_same_content_model_stable_across_compaction(self):
        base = _normal(["m1", "m2"])
        compacted = base + [
            {"info": {"id": "c1", "role": "user", "type": "compaction"}, "parts": []},
            {"info": {"id": "s1", "role": "assistant", "summary": True}, "parts": []},
        ]
        self.assertEqual(
            bridge.compact_boundary_targets(base, model_ref=_MODEL_A),
            bridge.compact_boundary_targets(compacted, model_ref=_MODEL_A),
            "压缩追加的 compaction 消息不得改变边界键",
        )

    def test_role_ambiguous_no_colon(self):
        targets = bridge.compact_boundary_targets(
            _normal(["m1"]), model_ref={"providerID": "p:x", "modelID": "m:y"}
        )
        self.assertNotIn(":", targets[0])

    def test_red_first_old_id_only_key(self):
        if not RED_FIRST:
            self.skipTest("仅红先证跑收集")
        # 反事实：若键仍只取 message id 序列（旧口径），编辑 part 不会改键 → 断言失败。
        base = [{"info": {"id": "m1", "role": "user"}, "parts": [{"type": "text", "text": "a"}]}]
        edited = [{"info": {"id": "m1", "role": "user"}, "parts": [{"type": "text", "text": "b"}]}]
        self.assertEqual(
            bridge.compact_boundary_targets(base, model_ref=_MODEL_A),
            bridge.compact_boundary_targets(edited, model_ref=_MODEL_A),
        )


class TestQ6LegacyMigration(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="f28_w4m2_ledger_")
        self.path = os.path.join(self.tmp, "ledger.jsonl")
        ledger.reset_for_tests(self.path)

    def tearDown(self):
        ledger.reset_for_tests(self.path)
        try:
            os.remove(self.path)
        except OSError:
            pass

    def test_legacy_key_detection(self):
        self.assertTrue(ledger.is_legacy_compact_key("cap.compact:ses_1:content-2-5ad100367af56761"))
        self.assertFalse(ledger.is_legacy_compact_key("cap.compact:ses_1:content-v2-2-5ad100367af56761-p_m"))
        self.assertFalse(ledger.is_legacy_compact_key("cap.fork:ses_1:content-2-5ad100367af56761"))

    def test_migrate_tombstones_legacy_keeps_v2(self):
        legacy_key = "cap.compact:ses_1:content-2-5ad100367af56761"
        v2_key = "cap.compact:ses_1:content-v2-2-5ad100367af56761-p_m"
        fork_key = "cap.fork:ses_1:m1:r1"
        ledger.record(legacy_key, "compact", True, session_id="ses_1")
        ledger.record(v2_key, "compact", True, session_id="ses_1")
        ledger.record(fork_key, "fork", {"id": "ses_child"}, session_id="ses_1")
        migrated = ledger.migrate_legacy_compact_keys()
        self.assertEqual(migrated, [legacy_key])
        self.assertIsNone(ledger.lookup(legacy_key))
        self.assertIsNotNone(ledger.lookup(v2_key))
        self.assertIsNotNone(ledger.lookup(fork_key))
        # 幂等：再次迁移不再返回该键
        self.assertEqual(ledger.migrate_legacy_compact_keys(), [])

    def test_lock_acquire_release(self):
        key = "cap.compact:ses_lock:content-v2-0-empty-nomodel"
        lock_dir = ledger._lock_path(key)
        with ledger.interprocess_key_lock(key, timeout_s=2.0) as acquired:
            self.assertTrue(acquired)
            self.assertTrue(os.path.isdir(lock_dir))
        self.assertFalse(os.path.isdir(lock_dir), "释放后锁目录必须消失")

    def test_lock_stale_reclaimed(self):
        key = "cap.compact:ses_stale:content-v2-0-empty-nomodel"
        os.makedirs(ledger.locks_dir(), exist_ok=True)
        lock_dir = ledger._lock_path(key)
        os.mkdir(lock_dir)
        old = time.time() - 3600
        os.utime(lock_dir, (old, old))
        with ledger.interprocess_key_lock(key, timeout_s=2.0, stale_s=60.0) as acquired:
            self.assertTrue(acquired, "stale 锁必须被回收并可获取")
        self.assertFalse(os.path.isdir(lock_dir))

    def test_red_first_legacy_not_migrated(self):
        if not RED_FIRST:
            self.skipTest("仅红先证跑收集")
        legacy_key = "cap.compact:ses_1:content-2-5ad100367af56761"
        ledger.record(legacy_key, "compact", True, session_id="ses_1")
        # 反事实：若迁移未生效，legacy 仍活跃 → lookup 非 None（与断言相反）。
        ledger.migrate_legacy_compact_keys()
        self.assertIsNotNone(ledger.lookup(legacy_key))


# ------------------------------------------------------- madoka token ----

class TestMadokaTokenConsumption(unittest.TestCase):
    """f28 能力端点消费 f26 madoka 门控：chat 态不可达（结构化 503）。"""

    def _handler(self):
        handler = object.__new__(bridge._BridgeHandler)
        captured = []
        handler._send_json = lambda status, payload, extra_headers=None: captured.append((status, payload))
        handler._send_success = lambda result: captured.append((200, result))
        return handler, captured

    def test_chat_mode_rejects_capability(self):
        handler, captured = self._handler()
        with mock.patch.object(bridge._madoka_gate, "is_madoka_enabled", return_value=False):
            handler._forward_capability("revert", "ses_x", message_id="m1")
        self.assertEqual(len(captured), 1)
        status, payload = captured[0]
        self.assertEqual(status, 503)
        self.assertEqual(payload["error"]["code"], "madoka_inactive")
        self.assertEqual(payload["error"]["capability"], "revert")

    def test_eureka_mode_build_error_uses_map_error(self):
        handler, captured = self._handler()
        with mock.patch.object(bridge._madoka_gate, "is_madoka_enabled", return_value=True):
            with mock.patch.object(bridge, "_build_capability_request", side_effect=ValueError("bad build")):
                handler._forward_capability("revert", "ses_x", message_id="m1")
        self.assertEqual(len(captured), 1)
        status, payload = captured[0]
        self.assertEqual(status, 400)
        self.assertEqual(payload["error"]["category"], "invalid")
        self.assertEqual(payload["error"]["internal"]["message"], "bad build")

    def test_red_first_chat_mode_forwards(self):
        if not RED_FIRST:
            self.skipTest("仅红先证跑收集")
        handler, captured = self._handler()
        with mock.patch.object(bridge._madoka_gate, "is_madoka_enabled", return_value=False):
            with mock.patch.object(bridge, "_build_capability_request", side_effect=AssertionError("must not build")):
                handler._forward_capability("revert", "ses_x", message_id="m1")
        # 反事实：若 chat 态仍尝试转发/构造，则上面补丁触发 AssertionError（测试失败）。
        self.assertEqual(captured[0][0], 503)


if __name__ == "__main__":
    unittest.main()
