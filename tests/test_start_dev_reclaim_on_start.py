# -*- coding: utf-8 -*-
"""通道 A 红先证：start_dev spawn 前置的 baselines 自清理接线。

旧代码无 `reclaim_userdata_baselines_on_start` / `_startup_and_wait` 无调用
→ 本文件在改动前 FAIL；改动后 GREEN。

覆盖：成功路径被调用（参数完整）、失败/超时不阻断、`EUREKA_RECLAIM_ON_START=0` 关闭、
工具缺失跳过、接线位于 dev spawn 之前。
"""

import os
import re
import sys
import unittest
from unittest import mock

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _p in (_REPO_ROOT, os.path.join(_REPO_ROOT, 'modules')):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import start_dev  # noqa: E402


class _FakeCompleted:
    def __init__(self, rc=0, stdout='', stderr=''):
        self.returncode = rc
        self.stdout = stdout
        self.stderr = stderr


class ReclaimOnStartWiringTests(unittest.TestCase):
    def setUp(self):
        self.logs = []

    def _log(self, msg, level='INFO'):
        self.logs.append((level, msg))

    def test_success_path_invoked_with_expected_args(self):
        calls = []

        def fake_run(cmd, **kw):
            calls.append((cmd, kw))
            return _FakeCompleted(
                rc=0,
                stdout='[reclaim] freed_bytes=123456 elapsed_s=0.4 skipped=2 '
                       'dirs=3 total_before=900 total_after=700\n')

        with mock.patch.object(start_dev.subprocess, 'run', fake_run):
            res = start_dev.reclaim_userdata_baselines_on_start({}, log_fn=self._log)

        self.assertTrue(res['ran'])
        self.assertTrue(res['ok'])
        self.assertEqual(res['freed_bytes'], 123456)
        self.assertEqual(res['skipped'], 2)
        self.assertEqual(len(calls), 1)
        cmd, kw = calls[0]
        for token in ('--apply', '--baselines', '--protect-active'):
            self.assertIn(token, cmd)
        self.assertEqual(cmd[cmd.index('--keep') + 1], '1')
        self.assertEqual(cmd[cmd.index('--deadline') + 1], '20')
        self.assertEqual(kw.get('creationflags'), start_dev._NO_WINDOW)
        self.assertIn('timeout', kw)
        self.assertTrue(any('freed' in m for _lvl, m in self.logs),
                        '必须记录一行含释放字节的结构化日志')

    def test_failure_does_not_block_startup(self):
        def boom(cmd, **kw):
            raise start_dev.subprocess.TimeoutExpired(cmd, 30)

        with mock.patch.object(start_dev.subprocess, 'run', boom):
            res = start_dev.reclaim_userdata_baselines_on_start({}, log_fn=self._log)

        self.assertTrue(res['ran'])
        self.assertFalse(res['ok'])
        self.assertTrue(any(lvl == 'WARN' for lvl, _m in self.logs),
                        '失败必须 WARN 且不抛出')

    def test_nonzero_exit_is_warn_only(self):
        with mock.patch.object(start_dev.subprocess, 'run',
                               return_value=_FakeCompleted(rc=1, stdout='boom')):
            res = start_dev.reclaim_userdata_baselines_on_start({}, log_fn=self._log)
        self.assertTrue(res['ran'])
        self.assertFalse(res['ok'])
        self.assertTrue(any(lvl == 'WARN' for lvl, _m in self.logs))

    def test_env_zero_disables(self):
        calls = []
        with mock.patch.object(start_dev.subprocess, 'run',
                               side_effect=lambda *a, **k: calls.append(a)):
            res = start_dev.reclaim_userdata_baselines_on_start(
                {'EUREKA_RECLAIM_ON_START': '0'}, log_fn=self._log)
        self.assertFalse(res['ran'])
        self.assertEqual(calls, [])

    def test_missing_tool_is_warn_and_skipped(self):
        calls = []
        with mock.patch.object(start_dev.os.path, 'isfile', return_value=False), \
                mock.patch.object(start_dev.subprocess, 'run',
                                  side_effect=lambda *a, **k: calls.append(a)):
            res = start_dev.reclaim_userdata_baselines_on_start({}, log_fn=self._log)
        self.assertFalse(res['ran'])
        self.assertEqual(calls, [])
        self.assertTrue(any(lvl == 'WARN' for lvl, _m in self.logs))

    def test_wired_before_dev_spawn(self):
        with open(os.path.join(_REPO_ROOT, 'start_dev.py'), 'r', encoding='utf-8') as fh:
            src = fh.read()
        self.assertIn('reclaim_userdata_baselines_on_start(', src)
        wire = src.index('reclaim_userdata_baselines_on_start(os.environ')
        spawn = src.index('dev = subprocess.Popen(')
        self.assertLess(wire, spawn, '自清理必须位于 dev spawn 之前')
        self.assertIn('EUREKA_RECLAIM_ON_START', src)


if __name__ == '__main__':
    unittest.main()
