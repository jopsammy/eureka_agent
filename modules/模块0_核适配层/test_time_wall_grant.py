# -*- coding: utf-8 -*-
"""WP-D 时间墙 grant ledger 单测（spec §5.1 冻结接口）。

覆盖（checklist §2 新增 grant ledger 判据）：
- 状态机 / 单次消费：issue → 首次 consume 命中、第二次 None；
- 过期：TTL 过点 consume/active 均 None；
- 续租：hang 租约 renew 延长 expires，expired 后 renew=False；
- 防伪造：命令指纹不同 → consume None；command_digest 显式给出必须一致；
- 跨进程锁：两进程并发消费同一 grant，恰一个成功；
- 重启持久：先进程发放，后新进程仍能消费（JSON 索引落盘）。

红先证（两跑制）：
- RED（改前 = 无 grant 一律 clamp）：`consume_grant` 未发放时返回 None；
- GREEN（改后 = 按批准 grant 放行）：批准后按同命令指纹消费成功。
本文件未发放的 consume-miss 用例即 RED 侧可红断言（若实现错误地恒放行会红），
发售后命中用例为 GREEN 侧。
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
import unittest

_MODULE_DIR = os.path.dirname(os.path.abspath(__file__))
if _MODULE_DIR not in sys.path:
    sys.path.insert(0, _MODULE_DIR)

import time_wall_grant as twg  # noqa: E402

CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0

_CHILD_CONSUME = (
    "import sys\n"
    "sys.path.insert(0, sys.argv[1])\n"
    "import time_wall_grant as t\n"
    "r = t.consume_grant(session_id=sys.argv[2], wall=sys.argv[3], command_digest=sys.argv[4])\n"
    "print('GRANT' if r else 'NONE')\n"
)


class TimeWallGrantTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self._old_env = os.environ.get(twg.GRANT_PATH_ENV)
        self.grant_path = os.path.join(self._tmp.name, "time_wall_grants.json")
        os.environ[twg.GRANT_PATH_ENV] = self.grant_path

    def tearDown(self) -> None:
        if self._old_env is None:
            os.environ.pop(twg.GRANT_PATH_ENV, None)
        else:
            os.environ[twg.GRANT_PATH_ENV] = self._old_env
        self._tmp.cleanup()

    def _issue(self, command: str = "python long_task.py", *, wall: str = twg.WALL_BASH,
               request_id: str = "req-1", ttl_ms: int = 600000, timeout_s: float = 900.0,
               session_id: str = "sess-1") -> dict:
        digest = "" if wall == twg.WALL_HANG else twg.command_digest(command)
        return twg.issue_grant(
            session_id=session_id,
            wall=wall,
            command_digest=digest,
            timeout_s=timeout_s,
            request_id=request_id,
            ttl_ms=ttl_ms,
            actor="human",
            reason="test",
        )

    # ---- RED 侧：无 grant 一律 clamp -----------------------------------------

    def test_consume_without_grant_is_clamped(self) -> None:
        """RED：未发放 grant 时 consume 必须 None（执行侧据此 clamp 默认墙）。"""
        digest = twg.command_digest("rm -rf /tmp/x")
        self.assertIsNone(
            twg.consume_grant(session_id="sess-1", wall=twg.WALL_BASH, command_digest=digest)
        )

    # ---- GREEN 侧：单次消费 --------------------------------------------------

    def test_issue_then_single_consume(self) -> None:
        grant = self._issue()
        self.assertEqual(grant["wall"], twg.WALL_BASH)
        self.assertEqual(grant["timeout_s"], 900.0)
        digest = twg.command_digest("python long_task.py")
        first = twg.consume_grant(session_id="sess-1", wall=twg.WALL_BASH, command_digest=digest)
        self.assertIsNotNone(first, "批准 grant 后首次消费必须命中")
        self.assertIsNotNone(first["consumed_at_ms"])
        second = twg.consume_grant(session_id="sess-1", wall=twg.WALL_BASH, command_digest=digest)
        self.assertIsNone(second, "单次消费：第二次必须 None")

    # ---- 防伪造：命令指纹不一致 ----------------------------------------------

    def test_consume_wrong_command_digest_miss(self) -> None:
        self._issue(command="echo safe")
        wrong = twg.command_digest("echo evil")
        self.assertIsNone(
            twg.consume_grant(session_id="sess-1", wall=twg.WALL_BASH, command_digest=wrong),
            "不同命令指纹不得命中（防自填绕过）",
        )
        right = twg.command_digest("echo safe")
        self.assertIsNotNone(
            twg.consume_grant(session_id="sess-1", wall=twg.WALL_BASH, command_digest=right)
        )

    def test_issue_is_idempotent_by_request_id(self) -> None:
        a = self._issue(request_id="same")
        b = self._issue(request_id="same")
        self.assertEqual(a["grant_id"], b["grant_id"], "同 request_id 幂等返回同一 grant")

    # ---- 过期 ----------------------------------------------------------------

    def test_expired_grant_is_not_consumable(self) -> None:
        self._issue(ttl_ms=1000)
        digest = twg.command_digest("python long_task.py")
        future = int(time.time() * 1000) + 5000
        self.assertIsNone(
            twg.consume_grant(
                session_id="sess-1", wall=twg.WALL_BASH, command_digest=digest, now_ms=future
            ),
            "过期 grant 必须 None",
        )

    # ---- 续租（hang 租约） ---------------------------------------------------

    def test_hang_lease_active_and_renew(self) -> None:
        self._issue(command="", wall=twg.WALL_HANG, ttl_ms=1000, timeout_s=900)
        active = twg.active_grant(session_id="sess-1", wall=twg.WALL_HANG)
        self.assertIsNotNone(active, "未过期 hang 租约必须 active")
        digest = ""
        self.assertTrue(
            twg.renew_grant(session_id="sess-1", wall=twg.WALL_HANG,
                            command_digest=digest, ttl_ms=60000),
            "租约有效期内续租必须成功",
        )
        renewed = twg.active_grant(session_id="sess-1", wall=twg.WALL_HANG)
        self.assertGreater(renewed["expires_at_ms"], active["expires_at_ms"])
        self.assertEqual(renewed["renew_count"], 1)
        # 过期后续租失败
        future = int(time.time() * 1000) + 120000
        self.assertIsNone(
            twg.active_grant(session_id="sess-1", wall=twg.WALL_HANG, now_ms=future)
        )

    def test_renew_unknown_is_false(self) -> None:
        self.assertFalse(
            twg.renew_grant(session_id="nope", wall=twg.WALL_HANG,
                            command_digest="", ttl_ms=1000)
        )

    # ---- 重启持久 + 跨进程锁 -------------------------------------------------

    def _run_child(self, digest: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, "-c", _CHILD_CONSUME, _MODULE_DIR, "sess-1", twg.WALL_BASH, digest],
            capture_output=True,
            text=True,
            timeout=30,
            creationflags=CREATE_NO_WINDOW,
        )

    def test_restart_persistence_single_consume_across_process(self) -> None:
        """进程发放 → 新进程消费命中（持久化）；再消费 None（单次跨进程）。"""
        self._issue()
        digest = twg.command_digest("python long_task.py")
        first = self._run_child(digest)
        self.assertEqual(first.stdout.strip(), "GRANT", first.stderr)
        second = self._run_child(digest)
        self.assertEqual(second.stdout.strip(), "NONE", second.stderr)

    def test_cross_process_concurrent_consume_exactly_one(self) -> None:
        """两进程同时消费同一 grant：恰一个成功（跨进程锁消除 TOCTOU）。"""
        self._issue()
        digest = twg.command_digest("python long_task.py")
        procs = [
            subprocess.Popen(
                [sys.executable, "-c", _CHILD_CONSUME, _MODULE_DIR, "sess-1", twg.WALL_BASH, digest],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                creationflags=CREATE_NO_WINDOW,
            )
            for _ in range(2)
        ]
        outs = []
        for proc in procs:
            try:
                out, err = proc.communicate(timeout=30)
            except subprocess.TimeoutExpired:
                proc.kill()
                self.fail("子进程消费超时")
            outs.append((out or "").strip())
        self.assertEqual(
            sorted(outs), ["GRANT", "NONE"], "并发消费必须恰一个命中：%s" % outs
        )

    # ---- 审计 ----------------------------------------------------------------

    def test_audit_jsonl_contains_issue_and_consume(self) -> None:
        self._issue()
        digest = twg.command_digest("python long_task.py")
        twg.consume_grant(session_id="sess-1", wall=twg.WALL_BASH, command_digest=digest)
        audit = os.path.splitext(self.grant_path)[0] + ".jsonl"
        with open(audit, encoding="utf-8") as fh:
            actions = [json.loads(line)["action"] for line in fh if line.strip()]
        self.assertIn("issued", actions)
        self.assertIn("consumed", actions)

    def test_not_found_miss_not_audited(self) -> None:
        """H11/H14 防回归：无 grant 的常态 bash clamp 不得落审计（防 ledger 无界增长）。

        RED（改前）：每次无 grant 的 consume 都写一条 consume_miss/not_found，
        25 次 bash 即 25 行 → 断言 [] 失败。GREEN（改后）：not_found 不落审计，
        而真实 grant 生命周期（issued/consumed/consume_miss=already_consumed）仍审计。
        """
        audit = os.path.splitext(self.grant_path)[0] + ".jsonl"
        digest = twg.command_digest("some plain bash command")
        for _ in range(25):
            self.assertIsNone(
                twg.consume_grant(
                    session_id="sess-plain", wall=twg.WALL_BASH, command_digest=digest
                )
            )
        lines = []
        if os.path.isfile(audit):
            with open(audit, encoding="utf-8") as fh:
                lines = [ln for ln in fh if ln.strip()]
        self.assertEqual(lines, [], "not_found miss 不得落审计，实际 %d 行" % len(lines))

        # 真实 grant 生命周期仍必须审计
        self._issue(command="some plain bash command")
        self.assertIsNotNone(
            twg.consume_grant(session_id="sess-1", wall=twg.WALL_BASH, command_digest=digest)
        )
        self.assertIsNone(
            twg.consume_grant(session_id="sess-1", wall=twg.WALL_BASH, command_digest=digest)
        )
        with open(audit, encoding="utf-8") as fh:
            actions = [json.loads(ln)["action"] for ln in fh if ln.strip()]
        self.assertIn("issued", actions)
        self.assertIn("consumed", actions)
        self.assertIn("consume_miss", actions)  # already_consumed 仍审计


if __name__ == "__main__":
    unittest.main()
