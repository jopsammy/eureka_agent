# -*- coding: utf-8 -*-
"""f43 Track S · prebuilt 壳 staleness / renderer 选择 红先证（L1 逻辑自检）。

用途
----
开发期逻辑自检 + 未来永久回归资产。**不是通道 A/B 正式证据**——正式执行须经
`test_reports/_harness/test_entry_adapter.py`（rules-MDLT）。真实 live 启动与 Step 1
测量待 dev-307 结束后执行。

判据（红先证，两跑成立才算判据非恒真）
-------------------------------------
- RED：缺失产物 → ok False / error_code=prebuilt_missing；
      合成「旧产物」→ ok False / status=stale / error_code=prebuilt_stale。
- GREEN：合成「新产物」→ ok True / status=fresh；
        `EUREKA_PREBUILT_STALENESS=off` / `warn` 在旧产物上放行（off→status=off，warn→status=stale）。
- 选择默认：resolve_renderer(None)='dev'；'prebuilt' 透传；非法值抛 ValueError。
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'modules'))


def _make_bundle(base, mtime):
    want = os.path.join(base, 'main', 'index.js'), os.path.join(base, 'preload', 'index.js'), \
        os.path.join(base, 'renderer', 'index.html')
    for rel in ('main/index.js', 'preload/index.js', 'renderer/index.html'):
        p = os.path.join(base, *rel.split('/'))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w', encoding='utf-8') as fh:
            fh.write('x')
        os.utime(p, (mtime, mtime))
    return base


def main():
    import start_dev as sd

    checks = []

    def check(name, ok, detail=''):
        checks.append({'name': name, 'ok': bool(ok), 'detail': str(detail)})
        return ok

    # --- resolve_renderer 默认 / 非法 ---
    check('default renderer=dev', sd.resolve_renderer(None, {}) == 'dev')
    check('prebuilt passthrough', sd.resolve_renderer('prebuilt', {}) == 'prebuilt')
    try:
        sd.resolve_renderer('bogus', {})
        check('invalid renderer raises', False)
    except ValueError:
        check('invalid renderer raises', True)

    now = time.time()
    old = 946684800.0  # 2000-01-01，必然早于真实 renderer 源
    with tempfile.TemporaryDirectory() as tmp:
        missing_dir = os.path.join(tmp, 'missing')
        r_missing = sd.evaluate_prebuilt_bundle(missing_dir, 'block')
        check('RED missing -> not ok', r_missing['ok'] is False and
              r_missing['error_code'] == 'prebuilt_missing', r_missing['error_code'])

        old_dir = _make_bundle(os.path.join(tmp, 'old'), old)
        r_block = sd.evaluate_prebuilt_bundle(old_dir, 'block')
        check('RED stale(block) -> not ok', r_block['ok'] is False and
              r_block['status'] == 'stale' and r_block['error_code'] == 'prebuilt_stale',
              json.dumps({k: r_block[k] for k in ('status', 'stale_by_s', 'source_path')}))

        r_warn = sd.evaluate_prebuilt_bundle(old_dir, 'warn')
        check('GREEN stale(warn) -> ok', r_warn['ok'] is True and r_warn['status'] == 'stale')

        r_off = sd.evaluate_prebuilt_bundle(old_dir, 'off')
        check('GREEN off -> ok', r_off['ok'] is True and r_off['status'] == 'off')

        new_dir = _make_bundle(os.path.join(tmp, 'new'), now + 100000)
        r_fresh = sd.evaluate_prebuilt_bundle(new_dir, 'block')
        check('GREEN fresh -> ok', r_fresh['ok'] is True and r_fresh['status'] == 'fresh',
              'source=%s' % r_fresh.get('source_path'))

        # --- 集成失败路径：实际调用 _run_chatbox_prebuilt（不 spawn），断言拒绝 + runtime 收口 ---
        class _Em:
            def __init__(self):
                self.events = []

            def emit(self, *a, **k):
                self.events.append((a, k))

        class _St:
            def __init__(self):
                self.failed = None
                self.data = {}

            def update(self, **k):
                self.data.update(k)

            def fail(self, m):
                self.failed = m
                self.data['status'] = 'failed'

            def warn(self, m):
                pass

        class _Rt:
            def __init__(self):
                self.fin = None

            def start_run(self):
                pass

            def finish(self, status, detail, refs=None, error_code=None, **k):
                self.fin = (status, error_code)

        _orig = sd.resolve_prebuilt_out_dir
        _prev_policy = os.environ.get('EUREKA_PREBUILT_STALENESS')
        try:
            sd.resolve_prebuilt_out_dir = lambda offset: old_dir
            os.environ['EUREKA_PREBUILT_STALENESS'] = 'block'
            st_, em_, rt_ = _St(), _Em(), _Rt()
            rc = sd._run_chatbox_prebuilt(None, st_, em_, {}, {'cdp': 1, 'api': 2},
                                          'f43-p3b-selftest', rt_, 'present')
            check('RED integrated stale -> rc=1 / prebuilt_unavailable',
                  rc == 1 and st_.failed and 'prebuilt_unavailable' in st_.failed)
            check('RED integrated runtime closeout prebuilt_stale',
                  rt_.fin == ('fail', 'prebuilt_stale'), str(rt_.fin))
        finally:
            sd.resolve_prebuilt_out_dir = _orig
            if _prev_policy is None:
                os.environ.pop('EUREKA_PREBUILT_STALENESS', None)
            else:
                os.environ['EUREKA_PREBUILT_STALENESS'] = _prev_policy

    # --- 真实 out/ 现状（信息项，不参与 PASS/FAIL） ---
    real_out = sd.resolve_prebuilt_out_dir(0)
    real = sd.evaluate_prebuilt_bundle(real_out, 'warn')
    info = {'real_out_dir': real_out, 'status': real.get('status'),
            'renderer_out_mtime': real.get('renderer_out_mtime'),
            'source_mtime': real.get('source_mtime'),
            'source_path': real.get('source_path'),
            'stale_by_s': real.get('stale_by_s')}

    ok = all(c['ok'] for c in checks)
    result = {'status': 'PASS' if ok else 'FAIL', 'checks': checks, 'real_out': info,
              'note': 'L1 dev sanity only; not channel A/B formal evidence'}
    out_path = os.path.join(HERE, 'prebuilt_staleness_result.json')
    try:
        with open(out_path, 'w', encoding='utf-8') as fh:
            json.dump(result, fh, ensure_ascii=False, indent=2)
    except OSError:
        pass
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
