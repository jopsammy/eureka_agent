# -*- coding: utf-8 -*-
"""E31 通道 B 失败注入·终腿 v8（reload 窗口直击）：

器械特性已实测（v3-v7）：reload 后首次提交有效；「成功提交」后输入区劣化（提交1 后 5.6s 即失效，
textarea/按钮/主进程全正常，sendIcon aria-disabled=true）。persist enabled=true + getStatus
running=true → 劣化机制未定，但不阻塞判据：**成功真值已由 v3 固化，本腿 reload 后跳过成功提交、
首次提交即为 401 失败注入**（probe 随 reload 重置：submitCount=1, failCount=1 即目标终态）。

流程：reload（I7 自证）→ textarea 就绪 → Fetch.enable → fill+Enter → 断言
  {intent:true, accepted:false, error:'http_401', submitCount:1, failCount:1}
→ Fetch.disable + /health 终验 → 终包B'' 导出 → 隐私/帧预算/schemaVersion=1.6.0 断言。
"""
import asyncio
import json
import sys
import time
from pathlib import Path

import requests
import websockets

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
CDP = 'http://127.0.0.1:9333'
EV_DIR = Path(r'd:\eureka_agent\evidence\T9N\e31\channel_b')
OUT = EV_DIR / 'channel_b_failleg_v8.json'
EXPORT_B = str(EV_DIR / 'export_final_fail')
FAIL_TEXT = 'T9-E31 负例：应被 401 拒绝'

NAV_JS = "(() => ({ timeOrigin: performance.timeOrigin, navType: (performance.getEntriesByType('navigation')[0] || {}).type || null, href: location.href }))()"

OBS_JS = r"""(async () => {
  const bb = (window.api || {}).blackbox;
  if (!bb || typeof bb.getSnapshot !== 'function') return { present: false };
  try {
    const r = await bb.getSnapshot(); const s = r && r.snapshot; if (!s) return { present: true, why: 'no snapshot' };
    const rp = s.rendererProbe || null;
    return { present: true, schemaVersion: s.meta && s.meta.schemaVersion,
      rp: rp ? { asOfMs: rp.asOfMs, messageCount: rp.messageCount, promptSubmit: rp.promptSubmit || null } : null };
  } catch (e) { return { present: true, why: String(e).slice(0, 120) }; }
})()"""

TA_JS = "(() => !!document.querySelector('textarea'))()"

SEND_STATE_JS = r"""(function(){
  var s = document.querySelector('.icon-ic_send');
  var ta = document.querySelector('textarea');
  return s ? { ariaDisabled: s.getAttribute('aria-disabled'), domValueLen: ta ? ta.value.length : -1 } : { present: false };
})()"""

FILL_JS = r"""((text) => {
  const ta = document.querySelector('textarea');
  if (!ta) return { ok: false, why: 'no textarea' };
  const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
  setter.call(ta, text);
  ta.dispatchEvent(new Event('input', { bubbles: true }));
  return { ok: true, at: Date.now() };
})"""

FIRE_JS = r"""(() => {
  const ta = document.querySelector('textarea');
  if (!ta) return { ok: false, why: 'no textarea' };
  const enter = new KeyboardEvent('keydown', { key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true });
  ta.dispatchEvent(enter);
  return { ok: true, at: Date.now() };
})()"""

EXPORT_JS = r"""(async (dir) => {
  const bb = (window.api || {}).blackbox;
  try { const r = await bb.exportDiagnostics(dir); return { ok: true, exportPath: r && r.exportPath }; }
  catch (e) { return { ok: false, why: String(e).slice(0, 160) }; }
})"""


def save(r):
    EV_DIR.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding='utf-8')


async def main():
    targets = requests.get(f'{CDP}/json/list', timeout=5).json()
    ws_url = next(t['webSocketDebuggerUrl'] for t in targets if t.get('type') == 'page' and '5173' in t.get('url', ''))
    result = {'ts': time.strftime('%Y-%m-%d %H:%M:%S'), 'verdict': None, 'phase': 'init', 'script_version': 'v8-reload-direct'}
    save(result)

    async with websockets.connect(ws_url, max_size=80 * 1024 * 1024) as ws:
        pending: dict = {}
        state = {'intercept_on': False, 'paused_count': 0}

        async def pump():
            while True:
                m = json.loads(await ws.recv())
                if m.get('id') in pending:
                    pending.pop(m['id']).set_result(m)
                elif m.get('method') == 'Fetch.requestPaused' and state['intercept_on']:
                    state['paused_count'] += 1
                    await ws.send(json.dumps({'id': 900000 + state['paused_count'], 'method': 'Fetch.fulfillRequest',
                                              'params': {'requestId': m['params']['requestId'], 'responseCode': 401,
                                                         'responsePhrase': 'Unauthorized',
                                                         'headers': {'Content-Type': 'application/json'},
                                                         'body': 'ZTMxLXBsdWctZm9yY2UtZmFpbAo='}}))

        pump_task = asyncio.create_task(pump())

        async def cmd(mid, method, params=None, timeout=20):
            fut = asyncio.get_event_loop().create_future()
            pending[mid] = fut
            await ws.send(json.dumps({'id': mid, 'method': method, **({'params': params} if params else {})}))
            return await asyncio.wait_for(fut, timeout)

        async def ev(expr, timeout=60):
            mid = (int(time.time() * 1000) * 7) % 999983
            m = await cmd(mid, 'Runtime.evaluate',
                          {'expression': expr, 'returnByValue': True, 'awaitPromise': True}, timeout + 15)
            det = m.get('result', {}).get('exceptionDetails')
            if det:
                raise RuntimeError('JS: ' + json.dumps(det, ensure_ascii=False)[:300])
            return m.get('result', {}).get('result', {}).get('value')

        # ⓪ I7 reload 自证
        result['phase'] = 'i7_reload'
        nav_pre = await ev(NAV_JS)
        await ev("(() => { location.reload(); return true; })()")
        await asyncio.sleep(8)
        nav_post = None
        for _ in range(20):
            try:
                nav_post = await ev(NAV_JS)
                if nav_post and nav_post.get('timeOrigin') != nav_pre.get('timeOrigin'):
                    break
            except Exception:
                pass
            await asyncio.sleep(1)
        result['i7_reload'] = {
            'timeOrigin_changed': bool(nav_post and nav_post.get('timeOrigin') != nav_pre.get('timeOrigin')),
            'nav_type_reload': bool(nav_post and nav_post.get('navType') == 'reload')
        }
        save(result)

        # ① 等 textarea + 观测面就绪（≤25×1s：v3 同款底噪）
        result['phase'] = 'wait_ready'
        ta_ready = False
        rp_alive = False
        pre = None
        for _ in range(25):
            await asyncio.sleep(1.0)
            if not ta_ready and await ev(TA_JS):
                ta_ready = True
            if ta_ready:
                pre = await ev(OBS_JS)
                if pre and pre.get('rp'):
                    rp_alive = True
                    break
        result['ready'] = {'textarea': ta_ready, 'rendererProbe_alive': rp_alive,
                           'schemaVersion': (pre or {}).get('schemaVersion')}
        save(result)

        # ② reload 后直击：Fetch.enable → fill → fire（首提交即 401）
        result['phase'] = 'inject_first_submit'
        state['intercept_on'] = True
        state['paused_count'] = 0
        await cmd(800001, 'Fetch.enable', {'patterns': [{'urlPattern': '*messages', 'requestStage': 'Request'}]})
        await asyncio.sleep(0.5)
        result['send_state_pre_fill'] = await ev(SEND_STATE_JS)
        result['fill'] = await ev(FILL_JS + '(' + json.dumps(FAIL_TEXT) + ')')
        await asyncio.sleep(0.5)
        result['send_state_post_fill'] = await ev(SEND_STATE_JS)
        result['fire'] = await ev(FIRE_JS)
        obs_f = None
        for _ in range(20):  # 1Hz 节流 ×15 余量（同 v3 标定）
            await asyncio.sleep(1.0)
            obs_f = await ev(OBS_JS)
            ps = ((obs_f or {}).get('rp') or {}).get('promptSubmit')
            if ps and ps.get('submitCount', 0) >= 1 and (ps.get('accepted') is False or ps.get('failCount', 0) >= 1):
                break
        result['obs_inject'] = obs_f
        psf = (((obs_f or {}).get('rp') or {}).get('promptSubmit')) or {}
        result['case_fail'] = {
            'promptSubmit': psf,
            'intent_true': psf.get('intent') is True,
            'accepted_false': psf.get('accepted') is False,
            'error_kind': psf.get('error'),
            'submitCount_1': psf.get('submitCount') == 1,
            'failCount_1': psf.get('failCount') == 1
        }
        save(result)

        # ③ 还原 + 终包 + 终判
        result['phase'] = 'release_export_verdict'
        state['intercept_on'] = False
        await cmd(800002, 'Fetch.disable')
        result['paused_count'] = state['paused_count']
        try:
            probe = await ev(r"""(async () => { try { const r = await fetch('/health'); return { status: r.status }; } catch (e) { return { err: String(e).slice(0,100) }; } })()""", timeout=30)
        except Exception as e:  # noqa: BLE001
            probe = {'err': str(e)[:100]}
        result['post_release_health_probe'] = probe
        Path(EXPORT_B).mkdir(parents=True, exist_ok=True)
        result['export_B'] = await ev(EXPORT_JS + '(' + json.dumps(EXPORT_B) + ')', timeout=120)
        save(result)

        ds = sorted(Path(EXPORT_B).glob('*/snapshot.json'), key=lambda p: p.stat().st_mtime)
        snap = json.loads(ds[-1].read_text(encoding='utf-8')) if ds else None
        rp = (snap or {}).get('rendererProbe') or {}
        result['export_facts'] = {
            'B_promptSubmit': rp.get('promptSubmit', '__absent__'),
            'B_rendererProbe_alive': bool(rp),
            'B_schemaVersion': (snap or {}).get('meta', {}).get('schemaVersion'),
            'B_snapshot_bytes': ds[-1].stat().st_size if ds else None,
            'B_dir': ds[-1].parent.name if ds else None
        }
        raw = (ds[-1].read_text(encoding='utf-8') if ds else '')
        result['privacy_probe'] = {
            'no_prompt_text': ('应被' not in raw) and ('负例' not in raw) and ('回复 ok' not in raw),
            'no_apikey_leak': 'sk-' not in raw
        }
        ef, cf = result['export_facts'], result['case_fail']
        ok = (result['i7_reload']['timeOrigin_changed'] and result['i7_reload']['nav_type_reload']
              and result['ready']['textarea'] and result['ready']['rendererProbe_alive']
              and cf['intent_true'] and cf['accepted_false'] and cf['error_kind'] == 'http_401'
              and cf['submitCount_1'] and cf['failCount_1']
              and isinstance(ef['B_promptSubmit'], dict)
              and ef['B_promptSubmit'].get('accepted') is False
              and ef['B_promptSubmit'].get('error') == 'http_401'
              and ef['B_promptSubmit'].get('submitCount') == 1
              and ef['B_promptSubmit'].get('failCount') == 1
              and ef['B_schemaVersion'] == '1.6.0'
              and (ef['B_snapshot_bytes'] or 0) <= 49152
              and (result['export_B'] or {}).get('ok')
              and result['paused_count'] >= 1
              and result['privacy_probe']['no_prompt_text'] and result['privacy_probe']['no_apikey_leak'])
        result['verdict'] = 'PASS' if ok else 'FAIL'
        save(result)
        pump_task.cancel()
        print(json.dumps({'verdict': result['verdict'], 'i7_reload': result['i7_reload'], 'ready': result['ready'],
                          'send_states': {'pre_fill': result.get('send_state_pre_fill'),
                                          'post_fill': result.get('send_state_post_fill')},
                          'case_fail': cf, 'paused_count': result['paused_count'],
                          'post_release_health_probe': probe, 'export_facts': ef,
                          'privacy_probe': result['privacy_probe']}, ensure_ascii=False, indent=2))
        return 0 if ok else 1


sys.exit(asyncio.run(main()))
