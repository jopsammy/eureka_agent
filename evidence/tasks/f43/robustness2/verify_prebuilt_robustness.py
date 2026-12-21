# -*- coding: utf-8 -*-
"""f43 robustness2 复验：prebuilt 自动构建 / 失败降级 / 代码级时间墙 / 相序接线。

顺序即红先证（R 为真红，不靠 fresh 逃生舱）：
  R 临时把某个构建输入源 mtime 置未来 -> 真实判定必为 stale/ok=False，
    关闭 auto-build 决策=error（旧行为拒绝），开启=build；并立刻落不可变 red_evidence.json。
  G 真实执行 electron-vite build -> 必须 ok 且重新判定 fresh。
  F 构建命令失败 -> 必须 ok=False（不得假绿），调用方据此降级 dev。
  F2 构建超时 -> 代码级 deadline 到点 kill，timed_out=True。
  P 相序接线：chatbox+prebuilt 才含 prebuilt_build；dev 默认 13 相。

用法：python verify_prebuilt_robustness.py
输出：red_evidence.json / evidence.json + 构建日志；exit 0=全绿。
"""
import json
import os
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'modules', '模块0_核适配层'))

import start_dev as sd  # noqa: E402

SRC_PROBE = os.path.join(sd.CHERRY_DIR, 'src', 'renderer', 'src', 'hooks',
                         'useLocalModelFallback.ts')


class CaptureEmitter(object):
    def __init__(self):
        self.events = []

    def start_run(self, *a, **k):
        return None

    def emit(self, phase_id, status, detail, evidence_ref=None, **kw):
        self.events.append({'phase_id': phase_id, 'status': status,
                            'detail': detail, 'error_code': kw.get('error_code'),
                            'degraded': kw.get('degraded')})

    def finish(self, *a, **k):
        return None

    def chatbox_ready(self, *a, **k):
        return None


def main():
    out_dir = sd.resolve_prebuilt_out_dir(0)
    result = {}
    ok_all = True
    orig_mtime = os.path.getmtime(SRC_PROBE)
    try:
        # ---- R: 真红（确定性强制 stale）----
        future = time.time() + 30
        os.utime(SRC_PROBE, (future, future))
        check = sd.evaluate_prebuilt_bundle(out_dir, 'block')
        dec_off = sd._prebuilt_recovery_decision(check, False)
        dec_on = sd._prebuilt_recovery_decision(check, True)
        r = {
            'out_dir': out_dir,
            'status': check.get('status'),
            'ok': check.get('ok'),
            'error_code': check.get('error_code'),
            'stale_by_s': check.get('stale_by_s'),
            'source_path': check.get('source_path'),
            'decision_auto_off': dec_off,
            'decision_auto_on': dec_on,
        }
        r['pass'] = bool(check.get('ok') is False and check.get('status') == 'stale'
                         and dec_off == 'error' and dec_on == 'build')
        result['R_red'] = r
        ok_all = ok_all and r['pass']
        # 不可变红证据：先落盘，G 之后不可能再覆写它
        with open(os.path.join(HERE, 'red_evidence.json'), 'w', encoding='utf-8') as fh:
            json.dump({'forced_stale_src': SRC_PROBE, 'orig_mtime': orig_mtime,
                       'R_red': r}, fh, ensure_ascii=False, indent=2)
    finally:
        # R 之后还原源 mtime，避免影响 G 的 post 判定
        try:
            os.utime(SRC_PROBE, (orig_mtime, orig_mtime))
        except Exception:
            pass

    # ---- G: 直接真实构建（G 验构建函数本身；触发条件由 R 决策 + live 证明）----
    os.environ.pop('EUREKA_PREBUILT_BUILD_CMD', None)
    os.environ.pop('EUREKA_PREBUILT_BUILD_TIMEOUT_S', None)
    cap_g = CaptureEmitter()
    build = sd._run_prebuilt_build(out_dir, 'f43robust2', cap_g, 'block')
    post = sd.evaluate_prebuilt_bundle(out_dir, 'block')
    result['G_build'] = {'build': build, 'post_status': post.get('status'),
                         'post_ok': post.get('ok'), 'events': cap_g.events}
    g_pass = bool(build.get('ok') and post.get('ok')
                  and any(e['status'] == 'started' for e in cap_g.events)
                  and any(e['status'] == 'ok' for e in cap_g.events))
    result['G_build']['pass'] = g_pass
    ok_all = ok_all and g_pass

    # ---- F: 构建失败必须不假绿 ----
    tmp_out = tempfile.mkdtemp(prefix='f43robust2_emptyout_')
    pre = sd.evaluate_prebuilt_bundle(tmp_out, 'block')
    dec_f = sd._prebuilt_recovery_decision(pre, True)
    os.environ['EUREKA_PREBUILT_BUILD_CMD'] = (
        '"%s" -c "import sys; sys.exit(3)"' % sys.executable)
    cap_f = CaptureEmitter()
    build_f = sd._run_prebuilt_build(tmp_out, 'f43robust2_fail', cap_f, 'block')
    post_fail = sd.evaluate_prebuilt_bundle(tmp_out, 'block')  # 构建失败后产物仍缺失
    compute_degrade = (not (build_f.get('ok') and post_fail.get('ok')))
    result['F_fail'] = {
        'pre_status': pre.get('status'), 'decision': dec_f, 'build': build_f,
        'post_status': post_fail.get('status'), 'events': cap_f.events,
        'should_degrade': compute_degrade,
    }
    f_pass = bool(dec_f == 'build' and not build_f.get('ok')
                  and post_fail.get('ok') is False and compute_degrade
                  and any(e['status'] == 'fail' for e in cap_f.events))
    result['F_fail']['pass'] = f_pass
    ok_all = ok_all and f_pass

    # ---- F2: 代码级超时 kill ----
    os.environ['EUREKA_PREBUILT_BUILD_CMD'] = (
        '"%s" -c "import time; time.sleep(30)"' % sys.executable)
    os.environ['EUREKA_PREBUILT_BUILD_TIMEOUT_S'] = '2'
    cap_t = CaptureEmitter()
    build_t = sd._run_prebuilt_build(tmp_out, 'f43robust2_timeout', cap_t, 'block')
    result['F2_timeout'] = {'build': build_t, 'events': cap_t.events}
    t_pass = bool(build_t.get('timed_out') and not build_t.get('ok')
                  and 2 <= build_t.get('duration_s', 99) <= 30)
    result['F2_timeout']['pass'] = t_pass
    ok_all = ok_all and t_pass
    os.environ.pop('EUREKA_PREBUILT_BUILD_CMD', None)
    os.environ.pop('EUREKA_PREBUILT_BUILD_TIMEOUT_S', None)

    # ---- P: 相序接线 ----
    em_pre = sd._make_bringup_emitter('f43robust2', 0, include_prebuilt_build=True)
    em_dev = sd._make_bringup_emitter('f43robust2', 0, include_prebuilt_build=False)
    order_pre = list(getattr(em_pre, 'phase_order', []))
    order_dev = list(getattr(em_dev, 'phase_order', []))
    p_pass = ('prebuilt_build' in order_pre
              and order_pre.index('prebuilt_build') == order_pre.index('dev_spawn') - 1
              and 'prebuilt_build' not in order_dev and len(order_dev) == 13)
    result['P_wiring'] = {'prebuilt_order': order_pre, 'dev_order': order_dev,
                          'pass': p_pass}
    ok_all = ok_all and p_pass

    # ---- soft 复核：fresh 时 error_code 不应残留 ----
    fresh_check = sd.evaluate_prebuilt_bundle(out_dir, 'block')
    result['S_soft'] = {'status': fresh_check.get('status'),
                        'ok': fresh_check.get('ok'),
                        'error_code': fresh_check.get('error_code'),
                        'pass': fresh_check.get('ok') is True
                        and fresh_check.get('error_code') is None}
    ok_all = ok_all and result['S_soft']['pass']

    result['ALL_PASS'] = ok_all
    ev_path = os.path.join(HERE, 'evidence.json')
    with open(ev_path, 'w', encoding='utf-8') as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2)
    print(json.dumps({'ALL_PASS': ok_all,
                      'stages': {k: result[k].get('pass') for k in
                                 ('R_red', 'G_build', 'F_fail', 'F2_timeout',
                                  'P_wiring', 'S_soft')},
                      'R_stale_by_s': result['R_red'].get('stale_by_s'),
                      'build_duration_s': result['G_build']['build'].get('duration_s'),
                      'evidence': ev_path}, ensure_ascii=False))
    return 0 if ok_all else 1


if __name__ == '__main__':
    sys.exit(main())
