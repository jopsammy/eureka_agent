# -*- coding: utf-8 -*-
"""通道 A 红先证：ide_panel/baselines 按活跃度分级配额回收。

旧代码无 `--baselines` 模式 / 无 `--protect-active` / 无全局预算 → 本文件在改动前
应整体 FAIL（argparse SystemExit 2 或属性缺失）；改动后 GREEN。

覆盖：
- 非活动目录 200MiB → ≤128MiB 且保留最新 3 会话；
- `.json` 清单永不删除；
- 全局预算（`--global-cap-gb`）把合计压到目标且每目录不低于 3 会话；
- `--protect-active` 保护活动实例目录；未保护时活动目录按 `--active-cap-mb`；
- reparse/junction 不穿越、不删除。
"""

import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_ADAPTER = os.path.join(_REPO_ROOT, 'modules', '模块0_核适配层')
for _p in (_REPO_ROOT, _ADAPTER):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import u0_reclaim_userdata_archives as reclaim  # noqa: E402

MIB = 1024 * 1024


def _sparse(path, size):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as fh:
        fh.truncate(size)


def _baselines_dir(root, name):
    return os.path.join(root, 'runtime', 'instances', name,
                        'userData', 'ide_panel', 'baselines')


def _make_sessions(root, name, count, mib_per_session, base_mtime):
    bdir = _baselines_dir(root, name)
    os.makedirs(bdir)
    for i in range(count):
        sid = 'session_%04d_abcdef%03d' % (i, i)
        snap = os.path.join(bdir, sid + '.snap')
        _sparse(os.path.join(snap, 'pkg', 'file.ts'), mib_per_session * MIB)
        if i % 2 == 0:
            _sparse(os.path.join(bdir, sid + '.round.snap', 'r.ts'), 1024)
        with open(os.path.join(bdir, sid + '.json'), 'w', encoding='utf-8') as fh:
            fh.write('{}')
        t = base_mtime + i
        os.utime(snap, (t, t))
        rnd = os.path.join(bdir, sid + '.round.snap')
        if os.path.isdir(rnd):
            os.utime(rnd, (t, t))
    return bdir


def _dir_bytes(path):
    total = 0
    for dp, dns, fns in os.walk(path, followlinks=False):
        for f in fns:
            try:
                total += os.stat(os.path.join(dp, f), follow_symlinks=False).st_size
            except OSError:
                pass
    return total


def _session_dirs(bdir):
    return sorted(e.name for e in os.scandir(bdir)
                  if e.is_dir(follow_symlinks=False)
                  and e.name.endswith('.snap') and not e.name.endswith('.round.snap'))


class BaselinesQuotaTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = self._tmp.name

    def tearDown(self):
        self._tmp.cleanup()

    def _main(self, *extra):
        argv = ['--root', self.root, '--baselines', '--apply', '--no-live-check',
                '--manifest', os.path.join(self.root, 'MANIFEST_BASELINES_L2.tsv')]
        argv.extend(extra)
        return reclaim.main(argv)

    def test_inactive_dir_trimmed_to_cap_and_keeps_newest_three(self):
        bdir = _make_sessions(self.root, 'dev-1', count=8, mib_per_session=25,
                              base_mtime=1_600_000_000)
        self.assertGreater(_dir_bytes(bdir), 128 * MIB)
        rc = self._main('--inactive-cap-mb', '128', '--global-cap-gb', '100')
        self.assertEqual(rc, 0)
        self.assertLessEqual(_dir_bytes(bdir), 128 * MIB)
        remaining = _session_dirs(bdir)
        for i in (5, 6, 7):
            self.assertIn('session_%04d_abcdef%03d.snap' % (i, i), remaining,
                          '最新 3 会话必须保留')
        self.assertNotIn('session_0000_abcdef000.snap', remaining, '最旧会话应被回收')

    def test_json_manifests_are_never_deleted(self):
        bdir = _make_sessions(self.root, 'dev-2', count=8, mib_per_session=25,
                              base_mtime=1_600_100_000)
        rc = self._main('--inactive-cap-mb', '128', '--global-cap-gb', '100')
        self.assertEqual(rc, 0)
        jsons = [n for n in os.listdir(bdir) if n.endswith('.json')]
        self.assertEqual(len(jsons), 8, '所有 <sid>.json 清单必须保留')

    def test_global_budget_caps_total_and_keeps_three_per_dir(self):
        for idx, name in enumerate(('dev-a', 'dev-b', 'dev-c')):
            _make_sessions(self.root, name, count=8, mib_per_session=1,
                           base_mtime=1_600_000_000 + idx * 100_000)
        rc = self._main('--inactive-cap-mb', '1024', '--global-cap-gb', '0.01')
        self.assertEqual(rc, 0)
        total = sum(_dir_bytes(_baselines_dir(self.root, n))
                    for n in ('dev-a', 'dev-b', 'dev-c'))
        self.assertLessEqual(total, int(0.01 * 10 ** 9))
        for name in ('dev-a', 'dev-b', 'dev-c'):
            self.assertEqual(len(_session_dirs(_baselines_dir(self.root, name))), 3,
                             '全局预算不得把任一目录压到 3 会话以下')

    def test_protect_active_skips_live_instance(self):
        bdir = _make_sessions(self.root, 'dev-live', count=4, mib_per_session=10,
                              base_mtime=1_600_000_000)
        before = _dir_bytes(bdir)
        live = [os.path.join(self.root, 'runtime', 'instances', 'dev-live', 'userData')]
        with mock.patch.object(reclaim, 'live_userdata_dirs', return_value=live):
            rc = reclaim.main(['--root', self.root, '--baselines', '--apply',
                               '--protect-active', '--inactive-cap-mb', '1',
                               '--active-cap-mb', '1', '--global-cap-gb', '100',
                               '--manifest', os.path.join(self.root, 'M.tsv')])
        self.assertEqual(rc, 0)
        self.assertEqual(_dir_bytes(bdir), before, '--protect-active 下活动目录不得被动')
        self.assertEqual(len(_session_dirs(bdir)), 4)

    def test_active_dir_uses_active_cap_without_protect(self):
        bdir = _make_sessions(self.root, 'dev-live2', count=4, mib_per_session=10,
                              base_mtime=1_600_000_000)
        live = [os.path.join(self.root, 'runtime', 'instances', 'dev-live2', 'userData')]
        with mock.patch.object(reclaim, 'live_userdata_dirs', return_value=live):
            rc = reclaim.main(['--root', self.root, '--baselines', '--apply',
                               '--inactive-cap-mb', '1', '--active-cap-mb', '1',
                               '--global-cap-gb', '100',
                               '--manifest', os.path.join(self.root, 'M.tsv')])
        self.assertEqual(rc, 0)
        self.assertNotIn('session_0000_abcdef000.snap', _session_dirs(bdir))
        self.assertEqual(len(_session_dirs(bdir)), 3, '不低于 3 会话')

    def test_junction_is_not_traversed_or_deleted(self):
        bdir = _make_sessions(self.root, 'dev-j', count=4, mib_per_session=1,
                              base_mtime=1_600_000_000)
        outside = os.path.join(self.root, 'outside_target')
        os.makedirs(outside)
        with open(os.path.join(outside, 'keep.txt'), 'w', encoding='utf-8') as fh:
            fh.write('x')
        link = os.path.join(bdir, 'session_9999_junction.snap')
        try:
            cp = subprocess.run(['cmd', '/c', 'mklink', '/J', link, outside],
                                capture_output=True, text=True)
        except OSError:
            self.skipTest('mklink unavailable')
        if cp.returncode != 0 or not os.path.isdir(link):
            self.skipTest('junction creation not permitted')
        rc = self._main('--inactive-cap-mb', '1', '--global-cap-gb', '100')
        self.assertEqual(rc, 0)
        self.assertTrue(os.path.isfile(os.path.join(outside, 'keep.txt')),
                        'junction 目标不得被穿越删除')
        self.assertTrue(os.path.exists(link), 'junction 自身不得被删除')


if __name__ == '__main__':
    unittest.main()
