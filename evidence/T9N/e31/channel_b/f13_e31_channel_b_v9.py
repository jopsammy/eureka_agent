# -*- coding: utf-8 -*-
"""E31 通道 B 失败注入·终腿 v9（设置页开关 UI 拨开 → 直击 401）：
归因已闭合：运行期 settings.apiServer.enabled=false（三面夹逼：sendDisabled=true + inputEmpty=false[fiber value=19] + L347 排除法）
vs persist=true / 主进程 running=true。翻转仅存于运行期 store。
本腿：导航 #/settings/api-server → 读/拨 role="switch" 开关（用户级 UI 动作）→ 回 #/agents 验证解锁
→ Fetch.enable + fill + Enter/click → 断言 http_401 三值 → 还原 + 终包 + 终判。
败则判「当前不可判定」落盘。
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
OUT = EV_DIR / 'channel_b_failleg_v9.json'
EXPORT_B = str(EV_DIR / 'export_final_fail')
FAIL_TEXT = 'T9-E31 负例：应被 401 拒绝'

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

SEND_STATE_JS = r"""(function(){
  var s = document.querySelector('.icon-ic_send');
  var ta = document.querySelector('textarea');
  return s ? { ariaDisabled: s.getAttribute('aria-disabled'), domValueLen: ta ? ta.value.length : -1 } : { present: false };
})()"""

SWITCH_READ_JS = r"""(function(){
  var sws = Array.from(document.querySelectorAll('[role="switch"]'));
  return sws.map(function(s, i){ return { i: i, checked: s.getAttribute('aria-checked'), cls: String(s.className).slice(0, 50),
    nearby: (s.closest('div[class]') ? s.closest('div[class]').textContent : '').trim().slice(0, 40) }; });
})()"""

SWITCH_TOGGLE_JS = r"""(function(idx){
  var sws = document.querySelectorAll('[role="switch"]');
  if (!sws.length || !sws[idx]) return { ok: false, why: 'no switch ' + idx };
  sws[idx].click();
  return { ok: true, clickedChecked: sws[idx].getAttribute('aria-checked'), at: Date.now() };
})"""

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
  if (!ta) return { ok: false };
  ta.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true }));
  return { ok: true, at: Date.now() };
})()"""

CLICK_SEND_JS = r"""(function(){ var e = document.querySelector('.icon-ic_send'); if (!e) return { ok: false }; e.click(); return { ok: true, at: Date.now() }; })()"""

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
    result = {'ts': time.strftime('%Y-%m-%d %H:%M:%S'), 'verdict': None, 'phase': 'init', 'script_version': 'v9-switch-toggle'}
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

        async def obs():
            return await ev(OBS_JS)

        async def send_state():
            return await ev(SEND_STATE_JS)

        # ⓪ 基线
        result['phase'] = 'baseline'
        result['send_state_0'] = await send_state()
        save(result)

        # ① 导航设置子页 → 读开关
        result['phase'] = 'settings_switch'
        await ev("(() => { location.hash = '#/settings/api-server'; return true; })()")
        await asyncio.sleep(8)
        sws = await ev(SWITCH_READ_JS)
        result['switches_on_settings'] = sws
        save(result)

        # ② 找 checked=false 的开关（= store enabled=false 的 UI 投影）拨开；若无开关或全 true，试拨第一个
        idx = None
        for s in (sws or []):
            if s.get('checked') == 'false':
                idx = s['i']
                break
        if idx is None and sws:
            idx = 0
            result['switch_note'] = 'no checked=false switch found; toggling first (may need toggle back)'
        if idx is None:
            result['verdict'] = 'FAIL'
            result['why'] = 'no role=switch on settings page'
            save(result)
            print(json.dumps({'verdict': 'FAIL', 'switches': sws}, ensure_ascii=False))
            pump_task.cancel()
            return 1
        result['switch_toggle'] = await ev(SWITCH_TOGGLE_JS + '(' + json.dumps(idx) + ')')
        await asyncio.sleep(3)
        result['switches_after'] = await ev(SWITCH_READ_JS)
        save(result)

        # ③ 回 agents 验证解锁
        result['phase'] = 'back_and_check'
        await ev("(() => { location.hash = '#/agents'; return true; })()")
        unlocked = False
        for _ in range(20):
            await asyncio.sleep(1.0)
            st = await send_state()
            if st.get('ariaDisabled') == 'false':
                unlocked = True
                break
        result['send_state_after_toggle'] = await send_state()
        result['unlocked'] = unlocked
        save(result)
        if not unlocked:
            result['verdict'] = 'FAIL'
            result['why'] = 'switch toggle did not unlock send button'
            save(result)
            print(json.dumps({'verdict': 'FAIL', 'switches': sws, 'after': result['send_state_after_toggle']}, ensure_ascii=False))
            pump_task.cancel()
            return 1

        # ④ 注入：Fetch.enable → fill → fire → （兜底 click）
        result['phase'] = 'inject_401'
        state['intercept_on'] = True
        state['paused_count'] = 0
        await cmd(800001, 'Fetch.enable', {'patterns': [{'urlPattern': '*messages', 'requestStage': 'Request'}]})
        await asyncio.sleep(0.5)
        result['fill'] = await ev(FILL_JS + '(' + json.dumps(FAIL_TEXT) + ')')
        await asyncio.sleep(0.5)
        result['fire'] = await ev(FIRE_JS)
        # 3s 无 intent 则 click 兜底（同一次拦截窗口内的第二触发路径）
        early = None
        for _ in range(3):
            await asyncio.sleep(1.0)
            early = await obs()
            if (((early or {}).get('rp') or {}).get('promptSubmit') or {}).get('submitCount', 0) >= 1:
                break
        ps_early = (((early or {}).get('rp') or {}).get('promptSubmit') or {})
        if not ps_early.get('submitCount'):
            result['click_fallback'] = await ev(CLICK_SEND_JS)
        obs_f = None
        for _ in range(20):  # 1Hz 节流 ×15 余量（同 v3-v8 标定）
            await asyncio.sleep(1.0)
            obs_f = await obs()
            ps = ((obs_f or {}).get('rp') or {}).get('promptSubmit')
            if ps and (ps.get('accepted') is False or ps.get('submitCount', 0) >= 1):
                break
        result['obs_inject'] = obs_f
        psf = (((obs_f or {}).get('rp') or {}).get('promptSubmit')) or {}
        result['case_fail'] = {
            'promptSubmit': psf,
            'intent_true': psf.get('intent') is True,
            'accepted_false': psf.get('accepted') is False,
            'error_kind': psf.get('error'),
            'failCount_ge1': (psf.get('failCount') or 0) >= 1,
            'submitCount_ge1': (psf.get('submitCount') or 0) >= 1
        }
        save(result)

        # ⑤ 还原 + 终包 + 终判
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
        ok = (cf['intent_true'] and cf['accepted_false'] and cf['error_kind'] == 'http_401'
              and cf['submitCount_ge1'] and cf['failCount_ge1']
              and isinstance(ef['B_promptSubmit'], dict)
              and ef['B_promptSubmit'].get('accepted') is False
              and ef['B_promptSubmit'].get('error') == 'http_401'
              and ef['B_schemaVersion'] == '1.6.0'
              and (ef['B_snapshot_bytes'] or 0) <= 49152
              and (result['export_B'] or {}).get('ok')
              and result['paused_count'] >= 1
              and result['privacy_probe']['no_prompt_text'] and result['privacy_probe']['no_apikey_leak'])
        result['verdict'] = 'PASS' if ok else 'FAIL'
        save(result)
        pump_task.cancel()
        print(json.dumps({'verdict': result['verdict'], 'switches': result.get('switches_on_settings'),
                          'switch_toggle': result.get('switch_toggle'), 'unlocked': unlocked,
                          'case_fail': cf, 'paused_count': result['paused_count'],
                          'post_release_health_probe': probe, 'export_facts': ef,
                          'privacy_probe': result['privacy_probe']}, ensure_ascii=False, indent=2))
        return 0 if ok else 1


sys.exit(asyncio.run(main()))
