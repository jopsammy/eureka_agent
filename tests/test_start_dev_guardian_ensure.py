# -*- coding: utf-8 -*-
"""A′ W3：start_dev 守卫的守卫（ensure）与桥 standalone-attach 纯 helper 测试。

覆盖（无副作用，不启真实 dev/核/桥）：
- `_build_kernel_guard_args`：backend/port + prokaryon 三件套 + 隔离 env 转发；
- `_kernel_guard_paths_from_env`：隔离路径覆盖 / 缺省回落；
- `ensure_kernel_guardian`：已在线（backend 一致）不重复拉起、backend 不一致 fail-loud、
  未在线经注入 launch_detached 拉起；
- `ensure_bridge_standalone`：already_running + 有界健康等待。
"""

import json
import os
import sys
import tempfile
import unittest
from unittest import mock

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_MODULES_DIR = os.path.join(_REPO_ROOT, 'modules')
for _p in (_REPO_ROOT, _MODULES_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import start_dev  # noqa: E402


class TestKernelGuardArgs(unittest.TestCase):
    def test_prokaryon_args_core(self) -> None:
        args = start_dev._build_kernel_guard_args(
            {}, 'prokaryon', 23336, truth_db='D:/db.sqlite',
            provider_contract='D:/contract.json', model_ref='m/ref')
        joined = ' '.join(args)
        self.assertEqual(args[:4], ['--backend', 'prokaryon', '--port', '23336'])
        self.assertIn('--truth-db', args)
        self.assertIn('D:/db.sqlite', args)
        self.assertIn('--provider-contract', args)
        self.assertIn('--model-ref', args)
        self.assertNotIn('--lease', joined, '缺省不得转发隔离路径')

    def test_opencode_args_skip_prokaryon_extras(self) -> None:
        args = start_dev._build_kernel_guard_args(
            {}, 'opencode', 4096, truth_db='D:/x', model_ref='m/ref')
        self.assertEqual(args, ['--backend', 'opencode', '--port', '4096'])

    def test_isolation_env_forwarded(self) -> None:
        env = {
            'EUREKA_KERNEL_LEASE_PATH': 'D:/iso/lease.json',
            'EUREKA_KERNEL_STANDALONE_GUARD_PATH': 'D:/iso/guard.json',
            'EUREKA_KERNEL_LOCK_PATH': 'D:/iso/k.lock',
            'EUREKA_KERNEL_LAUNCH_LOCK_PATH': 'D:/iso/launch.lock',
        }
        args = start_dev._build_kernel_guard_args(env, 'opencode', 4096)
        for flag, value in (('--lease', 'D:/iso/lease.json'),
                            ('--guard-path', 'D:/iso/guard.json'),
                            ('--lock', 'D:/iso/k.lock'),
                            ('--launch-lock', 'D:/iso/launch.lock')):
            self.assertIn(flag, args)
            self.assertIn(value, args)


class TestGuardPaths(unittest.TestCase):
    def test_override_and_default(self) -> None:
        paths = start_dev._kernel_guard_paths_from_env(
            {'EUREKA_KERNEL_STANDALONE_GUARD_PATH': 'D:/iso/guard.json'})
        self.assertEqual(paths.guard_record, 'D:/iso/guard.json')

        paths2 = start_dev._kernel_guard_paths_from_env({})
        self.assertTrue(paths2.guard_record.endswith('kernel_standalone_guard.json'))


class TestEnsureKernelGuardian(unittest.TestCase):
    def _write_guard(self, path, backend):
        with open(path, 'w', encoding='utf-8') as f:
            json.dump({'kind': 'kernel_standalone_guard', 'pid': 1234,
                       'backend': backend}, f)

    def test_alive_matching_backend_does_not_launch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            guard = os.path.join(tmp, 'guard.json')
            self._write_guard(guard, 'prokaryon')

            def _boom(**kwargs):
                raise AssertionError('不得重复拉起已有 guard')

            with mock.patch.dict(os.environ,
                                 {'EUREKA_KERNEL_STANDALONE_GUARD_PATH': guard}):
                res = start_dev.ensure_kernel_guardian(
                    {}, 'prokaryon', 23336,
                    probe_fn=lambda log_fn=None: {'present': True, 'alive': True, 'pid': 1234},
                    launch_fn=_boom)
        self.assertTrue(res['ok'])
        self.assertEqual(res['reason'], 'already_running')

    def test_backend_mismatch_fail_loud(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            guard = os.path.join(tmp, 'guard.json')
            self._write_guard(guard, 'opencode')
            with mock.patch.dict(os.environ,
                                 {'EUREKA_KERNEL_STANDALONE_GUARD_PATH': guard}):
                res = start_dev.ensure_kernel_guardian(
                    {}, 'prokaryon', 23336,
                    probe_fn=lambda log_fn=None: {'present': True, 'alive': True, 'pid': 1234})
        self.assertFalse(res['ok'])
        self.assertIn('u0_kernel_standalone --stop', res['reason'])

    def test_absent_launches_detached(self) -> None:
        calls = {}

        def _launch(**kwargs):
            calls.update(kwargs)
            return {'launched': True, 'reason': 'ready', 'guardPid': 4321}

        res = start_dev.ensure_kernel_guardian(
            {}, 'opencode', 4096,
            probe_fn=lambda log_fn=None: {'present': False, 'alive': False},
            launch_fn=_launch)
        self.assertTrue(res['ok'])
        self.assertEqual(res['guardPid'], 4321)
        self.assertEqual(calls['guard_args'][:4], ['--backend', 'opencode', '--port', '4096'])
        self.assertEqual(calls['wait_ready_s'], 8.0)


class TestEnsureBridgeStandalone(unittest.TestCase):
    def test_already_running_waits_healthy(self) -> None:
        from 模块0_核适配层 import u0_bridge_standalone as ubridge

        def _launch(**kwargs):
            return {'launched': False, 'reason': 'already_running', 'guardPid': 999}

        with mock.patch.object(ubridge, 'launch_detached', _launch):
            res = start_dev.ensure_bridge_standalone(
                {'EUREKA_KERNEL_BACKEND': 'opencode'}, 8770, 'D:/side.json',
                health_fn=lambda port: {'ok': True})
        self.assertTrue(res['ok'])
        self.assertEqual(res['guardPid'], 999)

    def test_timeout_fail_loud(self) -> None:
        from 模块0_核适配层 import u0_bridge_standalone as ubridge

        def _launch(**kwargs):
            return {'launched': True, 'reason': 'spawned_detached', 'guardPid': 5}

        with mock.patch.object(ubridge, 'launch_detached', _launch):
            res = start_dev.ensure_bridge_standalone(
                {'EUREKA_KERNEL_BACKEND': 'prokaryon'}, 8770, 'D:/side.json',
                wait_health_s=0.0, health_fn=lambda port: None)
        self.assertFalse(res['ok'])
        self.assertEqual(res['reason'], 'bridge_healthz_timeout')


    def test_full_isolation_passes_instance_ledger_in_env_extra(self) -> None:
        """D1（2026-11-28）：生产默认路径必须把本实例账本回注到 env_extra（不回落全局）。"""
        from 模块0_核适配层 import u0_bridge_standalone as ubridge

        captured = {}

        def _launch(**kwargs):
            captured.update(kwargs)
            return {'launched': True, 'reason': 'spawned_detached', 'guardPid': 7}

        env = {
            'EUREKA_KERNEL_BACKEND': 'opencode',
            'EUREKA_ISOLATION': 'full',
            'EUREKA_SUBMISSION_LEDGER_PATH': 'D:/inst/dev-150/submission_events.jsonl',
            'EUREKA_LEDGER_PATH': 'D:/inst/dev-150/events.jsonl',
            'EUREKA_INSTANCE_TAG': 'dev-150',
        }
        with mock.patch.object(ubridge, 'launch_detached', _launch):
            start_dev.ensure_bridge_standalone(
                env, 8920, 'D:/side.json', wait_health_s=0.0,
                health_fn=lambda port: None)
        extra = captured.get('env_extra') or {}
        self.assertEqual(extra.get('EUREKA_SUBMISSION_LEDGER_PATH'),
                         'D:/inst/dev-150/submission_events.jsonl',
                         'D1：ensure 默认路径必须回注每实例 submission 账本')
        self.assertEqual(extra.get('EUREKA_LEDGER_PATH'), 'D:/inst/dev-150/events.jsonl')
        self.assertEqual(extra.get('EUREKA_INSTANCE_TAG'), 'dev-150')

        captured.clear()
        env_shared = {
            'EUREKA_KERNEL_BACKEND': 'opencode',
            'EUREKA_SUBMISSION_LEDGER_PATH': 'D:/inst/dev-150/submission_events.jsonl',
        }
        with mock.patch.object(ubridge, 'launch_detached', _launch):
            start_dev.ensure_bridge_standalone(
                env_shared, 8770, 'D:/side.json', wait_health_s=0.0,
                health_fn=lambda port: None)
        self.assertNotIn('EUREKA_SUBMISSION_LEDGER_PATH', captured.get('env_extra') or {},
                         'D1：共享桥不得回注实例账本')


if __name__ == '__main__':
    unittest.main(verbosity=2)
