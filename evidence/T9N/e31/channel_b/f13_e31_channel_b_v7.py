# -*- coding: utf-8 -*-
"""E31 通道 B 失败注入·终腿 v7（分支 b 闭合）：
  归因链已铁证（v6）：apiServer.enabled=false（渲染层 store）vs 主进程 running=true（双副本分叉）。
  自愈路径：ApiServerSettings 子页（#/settings/api-server）挂载 useApiServer →
  useEffect checkApiServerStatus → running && !enabled → setApiServerEnabled(true)（useApiServer.ts:62-64）。
  流程：导航子页自愈 → 回 #/agents → 复查发送钮解锁 → CDP Input.insertText（真实管线）填字 →
  Fetch.enable 401 → click 发送钮 → 断言 {intent:true,accepted:false,error:'http_401',submitCount:2,failCount:1}
  → Fetch.disable + /health 终验 → 终包B'' 导出 → 隐私/帧预算断言。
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
OUT = EV_DIR / 'channel_b_failleg_v7.json'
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
  return s ? { ariaDisabled: s.getAttribute('aria-disabled'), cursor: window.getComputedStyle(s).cursor,
               domValueLen: ta ? ta.value.length : -1 } : { present: false };
})()"""

FOCUS_JS = r"""(function(){ var t = document.querySelector('textarea'); if (t) { t.focus(); return document.activeElement === t; } return false; })()"""

CLEAR_JS = r"""(function(){
  var t = document.querySelector('textarea'); if (!t) return false;
  var setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
  setter.call(t, ''); t.dispatchEvent(new Event('input', { bubbles: true })); return true;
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
    result = {'ts': time.strftime('%Y-%m-%d %H:%M:%S'), 'verdict': None, 'phase': 'init', 'script_version': 'v7-selfheal-final'}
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
            return (await cmd(mid, 'Runtime.evaluate',
                              {'expression': expr, 'returnByValue': True, 'awaitPromise': True},
                              timeout + 15)).get('result', {}).get('result', {}).get('value')

        async def obs():
            return await ev(OBS_JS)

        async def send_state():
            return await ev(SEND_STATE_JS)

        # ⓪ 基线
        result['phase'] = 'baseline'
        result['send_state_0'] = await send_state()
        result['baseline_ps'] = ((await obs()).get('rp') or {}).get('promptSubmit')
        save(result)

        # ① 自愈：#/settings/api-server（挂载 useApiServer → checkApiServerStatus 自动翻 enabled）
        result['phase'] = 'selfheal_settings_api_server'
        await ev("(() => { location.hash = '#/settings/api-server'; return location.hash; })()")
        await asyncio.sleep(8)
        result['hash_after_nav'] = await ev("(() => location.hash)()")
        # 回 agents 并等 Inputbar 就绪 + 发送钮解锁（30×1s：路由切换+rehydrate 底噪 <5s，×6 余量）
        await ev("(() => { location.hash = '#/agents'; return true; })()")
        unlocked = False
        for _ in range(30):
            await asyncio.sleep(1.0)
            st = await send_state()
            if st.get('ariaDisabled') == 'false':
                unlocked = True
                break
        result['send_state_after_selfheal'] = await send_state()
        result['selfheal_unlocked'] = unlocked
        save(result)
        if not unlocked:
            result['verdict'] = 'FAIL'
            result['why'] = 'settings/api-server selfheal did not unlock send button'
            save(result)
            print(json.dumps({'verdict': 'FAIL', 'send_state_0': result['send_state_0'],
                              'after': result['send_state_after_selfheal']}, ensure_ascii=False))
            pump_task.cancel()
            return 1

        # ② 真实管线填字（focus → 清空 → insertText）
        result['phase'] = 'fill_real_input'
        await ev(FOCUS_JS)
        await ev(CLEAR_JS)
        await cmd(700001, 'Input.insertText', {'text': FAIL_TEXT})
        await asyncio.sleep(1.0)
        result['send_state_filled'] = await send_state()
        save(result)

        # ③ 注入：Fetch.enable → click → 断言 401
        result['phase'] = 'inject_401'
        state['intercept_on'] = True
        state['paused_count'] = 0
        await cmd(800001, 'Fetch.enable', {'patterns': [{'urlPattern': '*messages', 'requestStage': 'Request'}]})
        await asyncio.sleep(0.5)
        result['click'] = await ev(CLICK_SEND_JS)
        obs_c = None
        for _ in range(20):  # 1Hz 节流 ×15 余量（同 v3-v6 标定）
            await asyncio.sleep(1.0)
            obs_c = await obs()
            ps = ((obs_c or {}).get('rp') or {}).get('promptSubmit')
            if ps and (ps.get('accepted') is False or ps.get('submitCount', 0) >= 2):
                break
        result['obs_inject'] = obs_c
        psc = (((obs_c or {}).get('rp') or {}).get('promptSubmit')) or {}
        result['case_fail'] = {
            'promptSubmit': psc,
            'intent_true': psc.get('intent') is True,
            'accepted_false': psc.get('accepted') is False,
            'error_kind': psc.get('error'),
            'submitCount_2': psc.get('submitCount') == 2,
            'failCount_1': psc.get('failCount') == 1
        }
        save(result)

        # ④ 还原 + 终包 + 终判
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
        print(json.dumps({'verdict': result['verdict'], 'selfheal_unlocked': unlocked,
                          'send_states': {'t0': result['send_state_0'], 'after_selfheal': result['send_state_after_selfheal'],
                                          'filled': result['send_state_filled']},
                          'case_fail': cf, 'paused_count': result['paused_count'],
                          'post_release_health_probe': probe, 'export_facts': ef,
                          'privacy_probe': result['privacy_probe']}, ensure_ascii=False, indent=2))
        return 0 if ok else 1


sys.exit(asyncio.run(main()))
