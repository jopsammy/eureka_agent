# -*- coding: utf-8 -*-
"""E31 通道 B 失败注入·终腿 v6：分叉实测 + 401 注入闭合。

分叉（均可解释 sendIcon aria-disabled=true + DOM value=21 + 无 intent）：
  (a) inputEmpty：React value-tracker 吃掉合成 input event → state 空 → sendDisabled
  (b) apiServer.enabled=false：store 分叉（restart 失败翻转，useApiServer.ts:115）

v6 路径：
  A. CDP Input.insertText（真实输入管线）填字 → 复查 sendIcon：
     解锁 → (a) 实锤 → Fetch.enable → click 发送钮 → 断言 http_401 三值
     仍锁 → (b) → 导航 #/settings 触发 checkApiServerStatus 自愈（useApiServer.ts:62-64
              running=true&&!enabled → 自动翻 true）→ 回 #/agents → 复查 → 解锁则注入
  B. Fetch.disable + /health 终验 + 导出终包B'' + 隐私/帧预算断言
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
OUT = EV_DIR / 'channel_b_failleg_v6.json'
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
    result = {'ts': time.strftime('%Y-%m-%d %H:%M:%S'), 'verdict': None, 'phase': 'init', 'script_version': 'v6-final'}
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

        async def fetch_enable():
            state['intercept_on'] = True
            state['paused_count'] = 0
            return await cmd(800001, 'Fetch.enable', {'patterns': [{'urlPattern': '*messages', 'requestStage': 'Request'}]})

        async def fetch_disable():
            state['intercept_on'] = False
            r = await cmd(800002, 'Fetch.disable')
            result['paused_count'] = state['paused_count']
            return r

        # ⓪ 基线
        result['phase'] = 'baseline'
        result['send_state_0'] = await send_state()
        result['baseline_ps'] = ((await obs()).get('rp') or {}).get('promptSubmit')
        save(result)

        # A. 真实输入管线（focus → 全选清空 → insertText）
        result['phase'] = 'insertText'
        await ev(FOCUS_JS)
        await ev(CLEAR_JS)
        await cmd(700001, 'Input.insertText', {'text': FAIL_TEXT})
        await asyncio.sleep(1.0)
        st1 = await send_state()
        result['send_state_after_insertText'] = st1
        result['branch'] = 'a_inputEmpty' if st1.get('ariaDisabled') == 'false' else 'b_apiServer_or_other'
        save(result)

        # B2 分支：设置页自愈（checkApiServerStatus：running && !enabled → 翻 true）
        if st1.get('ariaDisabled') != 'false':
            result['phase'] = 'settings_selfheal'
            await ev("(() => { location.hash = '#/settings'; return location.hash; })()")
            await asyncio.sleep(6)
            await ev("(() => { location.hash = '#/agents'; return location.hash; })()")
            for _ in range(15):
                await asyncio.sleep(1.0)
                st = await send_state()
                if st.get('ariaDisabled') == 'false':
                    break
            result['send_state_after_selfheal'] = await send_state()
            # 自愈后重新聚焦并确保文本在（真实管线）
            await ev(FOCUS_JS)
            st2 = await send_state()
            if st2.get('domValueLen', 0) == 0:
                await ev(CLEAR_JS)
                await cmd(700002, 'Input.insertText', {'text': FAIL_TEXT})
                await asyncio.sleep(1.0)
            result['send_state_final'] = await send_state()
            save(result)

        stf = result.get('send_state_final') or result.get('send_state_after_insertText')
        if (stf or {}).get('ariaDisabled') != 'false':
            result['verdict'] = 'FAIL'
            result['why'] = 'send button still disabled after both branches'
            save(result)
            print(json.dumps({'verdict': 'FAIL', 'branch': result.get('branch'),
                              'send_state_0': result['send_state_0'], 'st_insert': st1,
                              'st_selfheal': result.get('send_state_after_selfheal')}, ensure_ascii=False, indent=2))
            pump_task.cancel()
            return 1

        # B1. 注入：Fetch.enable → click 发送钮 → 断言 401
        result['phase'] = 'inject_401'
        await fetch_enable()
        await asyncio.sleep(0.5)
        result['click'] = await ev(CLICK_SEND_JS)
        obs_c = None
        for _ in range(20):  # 20×1s = 1Hz 节流 ×15 余量（同 v3/v4/v5 标定）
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

        # C. 还原 + 终包 + 终判
        result['phase'] = 'release_export_verdict'
        await fetch_disable()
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
        print(json.dumps({'verdict': result['verdict'], 'branch': result.get('branch'),
                          'send_states': {'t0': result['send_state_0'], 'insert': st1,
                                          'selfheal': result.get('send_state_after_selfheal'),
                                          'final': result.get('send_state_final')},
                          'case_fail': cf, 'paused_count': result['paused_count'],
                          'post_release_health_probe': probe, 'export_facts': ef,
                          'privacy_probe': result['privacy_probe']}, ensure_ascii=False, indent=2))
        return 0 if ok else 1


sys.exit(asyncio.run(main()))
