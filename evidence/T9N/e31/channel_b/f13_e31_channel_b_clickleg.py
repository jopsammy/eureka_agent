# -*- coding: utf-8 -*-
"""E31 通道 B 失败注入·最终腿 v5：SendMessageButton 是 <i.icon-ic_send role=button>（非 <button>）——
此前按钮清单选错分析面。本腿：读其 aria-disabled 真值 → Fetch.enable 401 → click（onClick 直连 sendMessage，
绕过 Enter keydown 链）→ 断言失败三值 → disable+health 终验 → 导出终包B''。

判读：
  aria-disabled=true  → isSendDisabled=true 实锤（Enter 短路与 click 短路同源）→ 转归因（apiServer.enabled / inputEmpty）
  click 触发 intent+401 → Enter 链器械失效但 sendMessage 通路健康 → 失败三值闭合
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
OUT = EV_DIR / 'channel_b_failleg_v5.json'
EXPORT_B = str(EV_DIR / 'export_final_fail')

OBS_JS = r"""(async () => {
  const bb = (window.api || {}).blackbox;
  if (!bb || typeof bb.getSnapshot !== 'function') return { present: false };
  try {
    const r = await bb.getSnapshot(); const s = r && r.snapshot; if (!s) return { present: true, why: 'no snapshot' };
    const rp = s.rendererProbe || null;
    return { present: true, schemaVersion: s.meta && s.meta.schemaVersion,
      rp: rp ? { asOfMs: rp.asOfMs, messageCount: rp.messageCount, promptSubmit: rp.promptSubmit || null } : null,
      now: Date.now() };
  } catch (e) { return { present: true, why: String(e).slice(0, 120) }; }
})()"""

SEND_BTN_JS = r"""(function(){
  var els = document.querySelectorAll('i[role="button"], .icon-ic_send');
  var found = null;
  for (var i = 0; i < els.length; i++) {
    var e = els[i];
    if (String(e.className).indexOf('icon-ic_send') >= 0) { found = e; break; }
  }
  if (!found) return { present: false, roleBtnCount: els.length };
  var st = window.getComputedStyle(found);
  return { present: true, ariaDisabled: found.getAttribute('aria-disabled'), cls: String(found.className).slice(0, 60),
           color: st.color, cursor: st.cursor, tabIndex: found.tabIndex };
})()"""

CLICK_SEND_JS = r"""(function(){
  var els = document.querySelectorAll('.icon-ic_send');
  if (!els.length) return { ok: false, why: 'no send icon' };
  els[0].click();
  return { ok: true, at: Date.now() };
})()"""

FILL_JS = r"""((text) => {
  const ta = document.querySelector('textarea');
  if (!ta) return { ok: false, why: 'no textarea' };
  const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
  setter.call(ta, text);
  ta.dispatchEvent(new Event('input', { bubbles: true }));
  return { ok: true, at: Date.now() };
})"""

EXPORT_JS = r"""(async (dir) => {
  const bb = (window.api || {}).blackbox;
  if (!bb || typeof bb.exportDiagnostics !== 'function') return { ok: false, why: 'no export api' };
  try { const r = await bb.exportDiagnostics(dir); return { ok: true, exportPath: r && r.exportPath, atMs: Date.now() }; }
  catch (e) { return { ok: false, why: String(e).slice(0, 160) }; }
})"""


def save(r):
    EV_DIR.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding='utf-8')


async def main():
    targets = requests.get(f'{CDP}/json/list', timeout=5).json()
    ws_url = next(t['webSocketDebuggerUrl'] for t in targets if t.get('type') == 'page' and '5173' in t.get('url', ''))
    result = {'ts': time.strftime('%Y-%m-%d %H:%M:%S'), 'verdict': None, 'phase': 'init', 'script_version': 'v5-clickleg'}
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

        async def ev(expr, timeout=60):
            mid = (int(time.time() * 1000) * 7) % 999983
            fut = asyncio.get_event_loop().create_future()
            pending[mid] = fut
            await ws.send(json.dumps({'id': mid, 'method': 'Runtime.evaluate',
                                      'params': {'expression': expr, 'returnByValue': True, 'awaitPromise': True}}))
            m = await asyncio.wait_for(fut, timeout + 15)
            det = m.get('result', {}).get('exceptionDetails')
            if det:
                raise RuntimeError('JS: ' + json.dumps(det, ensure_ascii=False)[:300])
            return m.get('result', {}).get('result', {}).get('value')

        async def obs():
            return await ev(OBS_JS)

        async def fetch_enable():
            state['intercept_on'] = True
            state['paused_count'] = 0
            mid = 800001
            fut = asyncio.get_event_loop().create_future()
            pending[mid] = fut
            await ws.send(json.dumps({'id': mid, 'method': 'Fetch.enable', 'params': {
                'patterns': [{'urlPattern': '*messages', 'requestStage': 'Request'}]}}))
            return await asyncio.wait_for(fut, 15)

        async def fetch_disable():
            state['intercept_on'] = False
            mid = 800002
            fut = asyncio.get_event_loop().create_future()
            pending[mid] = fut
            await ws.send(json.dumps({'id': mid, 'method': 'Fetch.disable'}))
            r = await asyncio.wait_for(fut, 15)
            result['paused_count'] = state['paused_count']
            return r

        # ⓪ 发送钮真态（aria-disabled = isSendDisabled 直接投影）
        result['phase'] = 'send_button_state'
        result['send_button'] = await ev(SEND_BTN_JS)
        base = await obs()
        result['baseline_ps'] = ((base or {}).get('rp') or {}).get('promptSubmit')
        save(result)

        sb = result['send_button']
        if not sb.get('present'):
            result['verdict'] = 'FAIL'
            result['why'] = 'send icon not found'
            save(result)
            print(json.dumps(result, ensure_ascii=False)[:800])
            return 1

        # ① 重新 fill（防草稿被清）+ Fetch.enable
        result['phase'] = 'prepare'
        result['fill'] = await ev(FILL_JS + '(' + json.dumps('T9-E31 负例：应被 401 拒绝') + ')')
        en = await fetch_enable()
        result['fetch_enable_error'] = (en.get('error') or {}).get('message')
        save(result)

        # ② click 发送钮（onClick 直连 sendMessage；disabled 时 onClick=undefined 不触发）
        result['phase'] = 'click_send'
        result['click'] = await ev(CLICK_SEND_JS)
        obs_c = None
        for _ in range(20):  # 1Hz 节流 median ~1s + 401 即时往返，20×1s=×15 余量（同 v3/v4 标定）
            await asyncio.sleep(1.0)
            obs_c = await obs()
            ps = ((obs_c or {}).get('rp') or {}).get('promptSubmit')
            if ps and (ps.get('accepted') is False or ps.get('submitCount', 0) >= 2):
                break
        result['obs_click'] = obs_c
        psc = (((obs_c or {}).get('rp') or {}).get('promptSubmit')) or {}
        result['case_fail'] = {
            'promptSubmit': psc,
            'accepted_false': psc.get('accepted') is False,
            'error_present': bool(psc.get('error')),
            'error_kind': psc.get('error'),
            'submitCount_2': psc.get('submitCount') == 2,
            'failCount_1': psc.get('failCount') == 1,
            'intent_true': psc.get('intent') is True
        }
        save(result)

        # ③ 还原 + 包B''
        result['phase'] = 'release_and_export'
        await fetch_disable()
        try:
            probe = await ev(r"""(async () => { try { const r = await fetch('/health'); return { status: r.status }; } catch (e) { return { err: String(e).slice(0,100) }; } })()""", timeout=30)
        except Exception as e:  # noqa: BLE001
            probe = {'err': str(e)[:100]}
        result['post_release_health_probe'] = probe
        Path(EXPORT_B).mkdir(parents=True, exist_ok=True)
        result['export_B'] = await ev(EXPORT_JS + '(' + json.dumps(EXPORT_B) + ')', timeout=120)
        save(result)

        # ④ 终判
        result['phase'] = 'verdict'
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
            'no_prompt_text': ('应被' not in raw) and ('回复 ok' not in raw) and ('负例' not in raw),
            'no_apikey_leak': 'sk-' not in raw
        }
        ef = result['export_facts']
        cf = result['case_fail']
        ok = (cf['intent_true'] and cf['accepted_false'] and cf['error_present'] and cf['error_kind'] == 'http_401'
              and cf['submitCount_2'] and cf['failCount_1']
              and isinstance(ef['B_promptSubmit'], dict)
              and ef['B_promptSubmit'].get('accepted') is False
              and ef['B_promptSubmit'].get('error') == 'http_401'
              and ef['B_promptSubmit'].get('submitCount') == 2
              and ef['B_promptSubmit'].get('failCount') == 1
              and ef['B_schemaVersion'] == '1.6.0'
              and (ef['B_snapshot_bytes'] or 0) <= 49152
              and (result['export_B'] or {}).get('ok')
              and result['paused_count'] >= 1
              and result['privacy_probe']['no_prompt_text'] and result['privacy_probe']['no_apikey_leak'])
        result['verdict'] = 'PASS' if ok else 'FAIL'
        save(result)
        pump_task.cancel()
        print(json.dumps({'verdict': result['verdict'], 'send_button': sb, 'baseline_ps': result['baseline_ps'],
                          'click': result['click'], 'case_fail': cf, 'paused_count': result['paused_count'],
                          'post_release_health_probe': probe, 'export_facts': ef,
                          'privacy_probe': result['privacy_probe']}, ensure_ascii=False, indent=2))
        return 0 if ok else 1


sys.exit(asyncio.run(main()))
