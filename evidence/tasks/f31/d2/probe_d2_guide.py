# -*- coding: utf-8 -*-
"""f31 D2 引导切除验证探针（fresh offset-33 实例；CDP 9366；vite 5206）。

用法：python probe_d2_guide.py red|green
  RED   = 改前旧码（期望断言失败——反事实，证明判据能红）；
  GREEN = 改后（期望断言全过）。
判据（「不碍 MDLT」）：
  g1 主 UI 在场（#app-sidebar 或 .tabs-sortable；无整页引导）
  g2 无 onboarding 文案（跳过引导/Skip/欢迎使用/onboarding.*）
  g3 textarea >= 1
  g4 localStorage['onboarding-completed'] 缺席（fresh 语义——键仍是空时主 UI 即可见）
  g5 注入链 FILLED（原生 setter + input）
  g6 注入链 ENTER_SENT（Enter keydown）
输出：test_reports/f31/d2/probe_red.json / probe_green.json
"""
import asyncio
import json
import pathlib
import sys
import time
import urllib.request

CDP = 'http://127.0.0.1:9366'
VITE_TOKEN = '127.0.0.1:5206'
OUT = pathlib.Path(r'D:/eureka_agent/test_reports/f31/d2')
DEADLINE = 240

FACTS = """({
  url: location.href,
  hash: location.hash,
  key: localStorage.getItem('onboarding-completed'),
  mainUi: !!(document.querySelector('#app-sidebar') || document.querySelector('.tabs-sortable')),
  textareaCount: document.querySelectorAll('textarea').length,
  bodyLen: (document.body && document.body.innerText || '').length,
  onboardingTexts: ['跳过引导','Skip','欢迎使用 Cherry Studio','onboarding.welcome','onboarding.select_model','欢迎'].filter(function(k){ return (document.body && document.body.innerText || '').indexOf(k) >= 0; })
})"""

FILL = """(() => { const ta = document.querySelector('textarea'); if (!ta) return 'NO_TEXTAREA';
const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value').set;
setter.call(ta, 'D2-GUIDE-PROBE 1+1=?（自动化验证探针）'); ta.dispatchEvent(new Event('input',{bubbles:true})); return 'FILLED'; })()"""

FIRE = """(() => { const ta = document.querySelector('textarea'); if (!ta) return 'NO_TEXTAREA';
const enter = new KeyboardEvent('keydown',{key:'Enter',code:'Enter',keyCode:13,which:13,bubbles:true});
ta.dispatchEvent(enter); return 'ENTER_SENT'; })()"""


def list_targets():
    return json.load(urllib.request.urlopen(CDP + '/json/list', timeout=5))


def page_target():
    pages = [t for t in list_targets() if t.get('type') == 'page' and VITE_TOKEN in (t.get('url') or '')]
    return pages[0] if pages else None


def evaluate(ws, expr, timeout=30):
    import websockets

    async def _run():
        async with websockets.connect(ws, max_size=1 << 24, open_timeout=10) as sock:
            await sock.send(json.dumps({'id': 1, 'method': 'Runtime.evaluate',
                                        'params': {'expression': expr, 'returnByValue': True, 'awaitPromise': True}}))
            dl = time.time() + timeout
            while True:
                remain = max(0.5, dl - time.time())
                reply = json.loads(await asyncio.wait_for(sock.recv(), timeout=remain))
                if reply.get('id') == 1:
                    res = reply.get('result', {})
                    if 'exceptionDetails' in res:
                        raise RuntimeError(json.dumps(res['exceptionDetails'])[:300])
                    return res.get('result', {}).get('value')

    return asyncio.run(_run())


def wait_target(deadline):
    last_err = None
    while time.time() < deadline:
        try:
            t = page_target()
            if t:
                return t
        except Exception as e:
            last_err = str(e)[:120]
        time.sleep(3)
    print('no target; last_err=', last_err)
    return None


def main():
    phase = sys.argv[1] if len(sys.argv) > 1 else 'green'
    OUT.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    out = {'phase': phase, 'cdp': CDP, 'vite': VITE_TOKEN, 'facts': None,
           'injection': {}, 'assertions': [], 'verdict': 'pending'}
    t = wait_target(t0 + DEADLINE)
    if not t:
        out['verdict'] = 'inconclusive-no-target'
        _write(out)
        print('NO TARGET')
        return 2
    ws = t['webSocketDebuggerUrl']
    # 等 React 挂载（主 UI 或 onboarding 文案出现，最多 90s）
    facts = None
    dl = time.time() + 90
    while time.time() < dl:
        try:
            facts = evaluate(ws, FACTS)
        except Exception:
            time.sleep(2)
            continue
        if facts and (facts.get('mainUi') or facts.get('onboardingTexts') or (facts.get('bodyLen') or 0) > 50):
            break
        time.sleep(3)
    out['facts'] = facts
    out['facts_first'] = facts
    out['instrument'] = {'target_url': (facts or {}).get('url'),
                         'url_token_ok': VITE_TOKEN in ((facts or {}).get('url') or ''),
                         'body_len': (facts or {}).get('bodyLen')}
    # GREEN 容错：主 UI 在场但首屏无 textarea 时，尝试 /agents 落位后再采集（记录 fallback）
    if phase == 'green' and facts and facts.get('mainUi') and (facts.get('textareaCount') or 0) == 0:
        try:
            evaluate(ws, "(async () => { location.hash = '#/agents'; await new Promise(r => setTimeout(r, 1600)); return location.hash; })()")
            facts = evaluate(ws, FACTS)
            out['facts'] = facts
            out['nav_fallback'] = '#/agents'
        except Exception:
            pass
    try:
        fill = evaluate(ws, FILL)
        time.sleep(0.4)
        fire = evaluate(ws, FIRE)
    except Exception as e:
        fill = 'ERR:%s' % str(e)[:80]
        fire = 'ERR'
    out['injection'] = {'fill': fill, 'fire': fire}
    f = facts or {}
    checks = [
        ('g1 主 UI 在场（无整页引导）', f.get('mainUi') is True),
        ('g2 无 onboarding 文案', len(f.get('onboardingTexts') or []) == 0),
        ('g3 textarea>=1', (f.get('textareaCount') or 0) >= 1),
        ('g4 onboarding-completed 键缺席（fresh 语义）', f.get('key') is None),
        ('g5 注入链 FILLED', fill == 'FILLED'),
        ('g6 注入链 ENTER_SENT', fire == 'ENTER_SENT'),
    ]
    ok = all(v for _, v in checks)
    out['assertions'] = [{'name': n, 'pass': v} for n, v in checks]
    out['elapsed_s'] = round(time.time() - t0, 1)
    # 器械自检门（GN-004 建议 5）：instrument 不达标不得给 RED_OK/GREEN
    inst_ok = bool(facts) and VITE_TOKEN in ((facts or {}).get('url') or '') and ((facts or {}).get('bodyLen') or 0) > 20
    out['instrument_gate'] = inst_ok
    if not inst_ok:
        out['verdict'] = 'INSTRUMENT_FAIL'
        _write(out)
        print('INSTRUMENT_FAIL')
        return 4
    if phase == 'red':
        out['verdict'] = 'RED_OK(assertion failed as expected)' if not ok else 'RED_UNEXPECTED_PASS'
        _write(out)
        print(out['verdict'])
        return 0 if not ok else 3
    out['verdict'] = 'GREEN_OK' if ok else 'GREEN_FAIL'
    _write(out)
    print(json.dumps(out, ensure_ascii=False, indent=1)[:2400])
    return 0 if ok else 1


def _write(out):
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / ('probe_%s.json' % out['phase'])
    p.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
    print('wrote', p)


if __name__ == '__main__':
    sys.exit(main())
