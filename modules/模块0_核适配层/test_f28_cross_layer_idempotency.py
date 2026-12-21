# -*- coding: utf-8 -*-
"""f28 WP5 · 跨层幂等贯通（机制层键派生 ↔ 桥层请求）自测。

范围：机制层 `modules/模块3_控制面闸门/capability_keys.py` + 桥层
`modules/模块0_核适配层/u0_session_capability_bridge.py`。
渲染层（WP3/WP4）本轮无授权写面 → 三处同源只覆盖两处，登记未闭合。

运行：``python -m pytest modules/模块0_核适配层/test_f28_cross_layer_idempotency.py -q``
红先证：``F28_WP5_RED_FIRST=1 python -m pytest ... -k red_first -q``
"""

import os
import pathlib
import sys
import tempfile
import unittest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_capability_ledger as ledger  # noqa: E402
import 模块0_核适配层.u0_http_bridge as http_bridge  # noqa: E402
import 模块0_核适配层.u0_session_capability_bridge as bridge  # noqa: E402
import 模块3_控制面闸门.capability_keys as keys  # noqa: E402

RED_FIRST = os.environ.get("F28_WP5_RED_FIRST") == "1"
_BRIDGE_SRC = pathlib.Path(bridge.__file__).read_text(encoding="utf-8")


def _derive(capability, session_id, targets=(), request_id=None):
    return keys.idempotency_key(capability, session_id, targets, request_id=request_id)


class TestCrossLayerIdempotency(unittest.TestCase):
    def setUp(self):
        bridge.reset_key_deriver()
        bridge.register_key_deriver(_derive)

    def tearDown(self):
        bridge.reset_key_deriver()

    # T1 机制层/桥层能力清单同源（无漏无余）
    def test_capability_sets_equal(self):
        self.assertEqual(set(bridge.CAPABILITIES), set(keys.CAPABILITIES))

    # T2 桥层不自拼幂等键（静态：源码不出现 "cap." 前缀字面量）
    def test_bridge_does_not_assemble_keys(self):
        self.assertNotIn("cap.", _BRIDGE_SRC, "桥层不得自行拼串幂等键（三处同源）")

    # T3 桥层请求键 == 机制层派生键（同一函数结果）
    def test_bridge_key_equals_mechanism_key(self):
        req = bridge.build_request("revert", "ses_1", message_id="m1", part_id="p1")
        self.assertEqual(req["idempotency_key"], keys.idempotency_key("revert", "ses_1", ["m1", "p1"]))

    # T4 重复请求幂等（同输入 → 同键同路径）
    def test_duplicate_request_is_idempotent(self):
        a = bridge.build_request("compact", "ses_2", message_id="m9")
        b = bridge.build_request("compact", "ses_2", message_id="m9")
        self.assertEqual(a["idempotency_key"], b["idempotency_key"])
        self.assertEqual(a["path"], b["path"])

    # T5 创造型能力：同 request_id 收敛、不同 request_id 分叉
    def test_creative_convergence(self):
        a = bridge.build_request("fork", "ses_3", message_id="m1", request_id="r1")
        b = bridge.build_request("fork", "ses_3", message_id="m1", request_id="r1")
        c = bridge.build_request("fork", "ses_3", message_id="m1", request_id="r2")
        self.assertEqual(a["idempotency_key"], b["idempotency_key"])
        self.assertNotEqual(a["idempotency_key"], c["idempotency_key"])

    # T6 compact 核路由名 = summarize，但幂等键能力 id 保持 compact
    def test_compact_maps_to_summarize_but_key_stays_compact(self):
        req = bridge.build_request("compact", "ses_4", message_id="m2")
        expected_path = "/session/ses_4/compact" if RED_FIRST else "/session/ses_4/summarize"
        self.assertEqual(req["path"], expected_path)
        self.assertTrue(req["idempotency_key"].startswith("cap.compact:"))

    # T7 未注入派生器且未显式给键 → 抛错（不静默兜底）
    def test_missing_deriver_raises(self):
        bridge.reset_key_deriver()
        with self.assertRaises(bridge.BridgeCapabilityError):
            bridge.build_request("revert", "ses_5", message_id="m1")

    # T8 显式键与派生器同源校验（不一致 → 抛错）
    def test_explicit_key_mismatch_raises(self):
        with self.assertRaises(bridge.BridgeCapabilityError):
            bridge.build_request(
                "revert", "ses_6", message_id="m1", idempotency_key="cap.revert:other:m1"
            )

    # 红先证反事实
    def test_red_first_wrong_compact_route(self):
        if not RED_FIRST:
            self.skipTest("仅红先证跑收集")
        req = bridge.build_request("compact", "ses_4", message_id="m2")
        self.assertTrue(req["path"].endswith("/compact"))


class TestCompactBoundaryKey(unittest.TestCase):
    """f28-C6：compact 内容边界键（排除 compaction 消息的稳定内容指纹）。"""

    def setUp(self):
        bridge.reset_key_deriver()
        bridge.register_key_deriver(_derive)

    def tearDown(self):
        bridge.reset_key_deriver()

    @staticmethod
    def _normal(ids):
        return [{"info": {"id": mid, "role": "user"}, "parts": []} for mid in ids]

    def test_boundary_stable_after_compaction_appended(self):
        base = self._normal(["m1", "m2"])
        compacted = base + [
            {"info": {"id": "m3", "role": "user"}, "parts": [{"type": "compaction"}]},
            {"info": {"id": "m4", "role": "assistant", "summary": True}, "parts": []},
        ]
        self.assertEqual(
            http_bridge.compact_boundary_targets(base),
            http_bridge.compact_boundary_targets(compacted),
            "压缩追加的 compaction 消息不得改变边界键",
        )

    def test_boundary_changes_with_new_message(self):
        before = http_bridge.compact_boundary_targets(self._normal(["m1", "m2"]))
        after = http_bridge.compact_boundary_targets(self._normal(["m1", "m2", "m5"]))
        self.assertNotEqual(before, after)

    def test_boundary_excludes_v2_compaction_type(self):
        messages = [
            {"info": {"id": "m1", "role": "user"}, "parts": []},
            {"info": {"id": "c1", "type": "compaction"}, "parts": []},
        ]
        self.assertEqual(
            http_bridge.compact_boundary_targets(messages),
            http_bridge.compact_boundary_targets(self._normal(["m1"])),
        )

    def test_boundary_empty_session(self):
        # f28 Q6（2026-11-08）：键格式升级 content-v2（内容哈希 + provider-model）。
        self.assertEqual(http_bridge.compact_boundary_targets([]), ["content-v2-0-empty"])
        self.assertEqual(
            http_bridge.compact_boundary_targets(None), ["content-v2-0-empty"]
        )

    def test_explicit_targets_override_session_default(self):
        targets = ["content-2-abcdef"]
        req = bridge.build_request("compact", "ses_4", targets=targets)
        self.assertEqual(
            req["idempotency_key"],
            keys.idempotency_key("compact", "ses_4", targets),
        )
        again = bridge.build_request("compact", "ses_4", targets=targets)
        self.assertEqual(req["idempotency_key"], again["idempotency_key"])
        changed = bridge.build_request("compact", "ses_4", targets=["content-3-xyz"])
        self.assertNotEqual(req["idempotency_key"], changed["idempotency_key"])

    def test_same_boundary_replays_true_in_ledger_semantics(self):
        # 边界键相同 → 同一 canonical key；桥层 dedupe 命中即回放（静态接线）。
        req = bridge.build_request("compact", "ses_4", targets=["content-2-abcdef"])
        self.assertEqual(req["idempotency_key"].split(":")[-1], "content-2-abcdef")

    def test_production_wiring_compact_and_delete(self):
        summarize_src = pathlib.Path(
            http_bridge._BridgeHandler._handle_session_summarize.__code__.co_filename
        ).read_text(encoding="utf-8")
        self.assertIn("_fetch_compact_boundary_targets", summarize_src)
        self.assertIn("dedupe=True", summarize_src)
        delete_src = pathlib.Path(
            http_bridge._BridgeHandler._handle_session_delete.__code__.co_filename
        ).read_text(encoding="utf-8")
        self.assertIn("invalidate_session_id", delete_src)
        forward_src = pathlib.Path(
            http_bridge._BridgeHandler._forward_kernel.__code__.co_filename
        ).read_text(encoding="utf-8")
        self.assertIn("is_replayable", forward_src)
        self.assertIn("_replay_is_alive", forward_src)
        self.assertIn("invalidate_session", forward_src)

    def test_replay_liveness_gate(self):
        seen = []

        def alive(session_id):
            seen.append(session_id)
            return session_id != "ses_dead"

        self.assertTrue(
            http_bridge._replay_is_alive("fork", {"resource_ids": ["ses_live"]}, probe=alive)
        )
        self.assertFalse(
            http_bridge._replay_is_alive("fork", {"resource_ids": ["ses_dead"]}, probe=alive)
        )
        self.assertEqual(seen, ["ses_live", "ses_dead"])
        # 非会话型资源（compact）不探活
        self.assertTrue(
            http_bridge._replay_is_alive("compact", {"resource_ids": ["x"]}, probe=alive)
        )
        # 旧行无 resource_ids → 从 response 衍生
        self.assertFalse(
            http_bridge._replay_is_alive("branch", {"response": {"id": "ses_dead"}}, probe=alive)
        )
        # 无资源 id → 放行（兼容）
        self.assertTrue(http_bridge._replay_is_alive("fork", {"response": True}, probe=alive))

        def boom(_session_id):
            raise RuntimeError("kernel down")

        self.assertFalse(
            http_bridge._replay_is_alive("fork", {"resource_ids": ["ses_live"]}, probe=boom),
            "探活失败按不存活处理（fail-closed）",
        )

    def test_red_first_boundary_unstable(self):
        if not RED_FIRST:
            self.skipTest("仅红先证跑收集")
        base = self._normal(["m1", "m2"])
        compacted = base + [
            {"info": {"id": "m3", "role": "user"}, "parts": [{"type": "compaction"}]},
        ]
        # 反事实：若边界把 compaction 消息计入，压缩后边界必变。
        self.assertNotEqual(
            http_bridge.compact_boundary_targets(base),
            http_bridge.compact_boundary_targets(compacted),
        )


class _FakeKernel:
    """最小核替身：fork 造子会话；GET /session/:id 按存活集返回。"""

    def __init__(self):
        self.alive = set()
        self.calls = []
        self._fork_seq = 0

    async def _request_json(self, method, path, body=None, **_kwargs):
        self.calls.append((method, path))
        if method == "GET" and path.startswith("/session/"):
            session_id = path.rsplit("/", 1)[-1]
            return {"id": session_id} if session_id in self.alive else None
        if method == "POST" and path.endswith("/fork"):
            self._fork_seq += 1
            child = f"ses_child_{self._fork_seq}"
            self.alive.add(child)
            return {"id": child}
        if method == "DELETE" and path.startswith("/session/"):
            session_id = path.rsplit("/", 1)[-1]
            self.alive.discard(session_id)
            return None
        return {"ok": True}


class TestForwardKernelReplay(unittest.TestCase):
    """f28-C6：桥层真实 forward 路径（回放 / 存活失效 / 删除 tombstone）。"""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="f28_forward_")
        self.path = os.path.join(self.tmp, "ledger.jsonl")
        ledger.reset_for_tests(self.path)
        self.fake = _FakeKernel()
        self._orig_kernel = http_bridge._kernel_cfg
        http_bridge._kernel_cfg = self.fake
        self.handler = object.__new__(http_bridge._BridgeHandler)
        self.sent = []
        self.handler._send_success = lambda result: self.sent.append(result)

    def tearDown(self):
        http_bridge._kernel_cfg = self._orig_kernel
        ledger.reset_for_tests(self.path)
        try:
            os.remove(self.path)
        except OSError:
            pass

    def _fork(self, key):
        self.handler._forward_kernel(
            "POST",
            "/session/ses_parent/fork",
            {"messageID": "m1"},
            capability="fork",
            canonical_key=key,
            request_id="r1",
            session_id="ses_parent",
            dedupe=True,
        )
        return self.sent[-1]

    def test_replay_then_liveness_then_delete_invalidation(self):
        key = ledger.canonical_key("fork", "ses_parent", ["m1"], "r1")
        first = self._fork(key)
        second = self._fork(key)
        self.assertEqual(first, second, "同 key 第二次必须回放同一子会话")
        fork_calls = [c for c in self.fake.calls if c[1].endswith("/fork")]
        self.assertEqual(len(fork_calls), 1)

        # 绕过桥直接删除子会话（核侧 404）→ 回放前存活校验必须失效并重执行
        self.fake.alive.discard(first["id"])
        third = self._fork(key)
        self.assertNotEqual(third["id"], first["id"])
        active = ledger.lookup(key)
        self.assertIsNotNone(active, "重执行后应重新记录")
        self.assertEqual(active["resource_ids"], [third["id"]])

        # 经桥删除当前子会话 → 按 resource 失效所有引用行
        self.handler._forward_kernel(
            "DELETE",
            f"/session/{third['id']}",
            None,
            capability="session.delete",
            canonical_key=ledger.canonical_key("session.delete", third["id"]),
            session_id=third["id"],
            invalidate_session_id=third["id"],
        )
        self.assertIsNone(ledger.lookup(key))
        fourth = self._fork(key)
        self.assertNotEqual(fourth["id"], third["id"])

    def test_compact_replay_does_not_hit_kernel_twice(self):
        key = ledger.canonical_key("compact", "ses_parent", ["content-2-abc"])
        for _ in range(2):
            self.handler._forward_kernel(
                "POST",
                "/session/ses_parent/summarize",
                {"providerID": "p", "modelID": "m"},
                capability="compact",
                canonical_key=key,
                session_id="ses_parent",
                dedupe=True,
            )
        summarize_calls = [c for c in self.fake.calls if c[1].endswith("/summarize")]
        self.assertEqual(len(summarize_calls), 1, "同边界重复 compact 只允许一次核调用")
        self.assertEqual(self.sent[0], self.sent[1])


if __name__ == "__main__":
    unittest.main()
