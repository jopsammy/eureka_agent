# -*- coding: utf-8 -*-
"""f13 T9-O/E31 通道 B 失败注入补腿 v4（在同一渲染层生命周期内，紧接 v3 运行）。

v3 判定（t9e31_live.json 04:37-04:38）：成功真值全绿 + schemaVersion 1.6.0；失败腿未达——
fire_2 撞上「核回复流进行中」的 sendDisabled 窗口（add_session_2 两次 no add-session button →
S2 未建立，提交2 落到同会话；probe 无新 intent、paused_count=0 = 请求未发出，非拦截器失效）。

本补腿：不 reload（probe 单例计数自提交1 续算，submitCount 1→2）：
  ① 连 CDP → Fetch.enable（pattern=*messages, Request 阶段，401 fulfill）
  ② 等回复流静止（messageCount 连续 3×3s 采样不变；上限 90s——标定：回复「ok」流 <30s，×3 余量）
  ③ fill+fire（sendDisabled 未解除则 intent 不来：5s 无新 submitCount → 等10s 重试，≤3 次）
  ④ 轮询 promptSubmit → {accepted:false, error:'http_401', submitCount:2, failCount:1}
  ⑤ Fetch.disable + /health 200 终验（零残留）→ 导出终包B'（channel_b/export_final_fail/）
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
OUT = EV_DIR / 'channel_b_failleg.json'
EXPORT_B = str(EV_DIR / 'export_final_fail')

OBS_JS = r"""(async () => {
  const bb = (window.api || {}).blackbox;
  if (!bb || typeof bb.getSnapshot !== 'function') return { present: false, why: 'no blackbox api' };
  try {
    const r = await bb.getSnapshot(); const s = r && r.snapshot; if (!s) return { present: true, why: 'no snapshot' };
    const rp = s.rendererProbe || null;
    return {
      present: true, schemaVersion: s.meta && s.meta.schemaVersion,
      rp: rp ? { asOfMs: rp.asOfMs, activeSessionId: rp.activeSessionId, messageCount: rp.messageCount,
                 promptSubmit: rp.promptSubmit || null } : null,
      now: Date.now()
    };
  } catch (e) { return { present: true, why: 'getSnapshot failed: ' + String(e).slice(0, 160) }; }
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
    result = {'ts': time.strftime('%Y-%m-%d %H:%M:%S'), 'verdict': None, 'phase': 'init', 'script_version': 'v4-failleg'}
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

        # ⓪ 基线（应携带 v3 提交1 终态：submitCount=1, accepted=true）
        result['phase'] = 'baseline'
        base = None
        for _ in range(10):
            base = await obs()
            if base and base.get('rp') and (base['rp'].get('promptSubmit') or {}).get('submitCount') == 1:
                break
            await asyncio.sleep(1.0)
        result['baseline'] = {'rp': (base or {}).get('rp'), 'schemaVersion': (base or {}).get('schemaVersion')}
        save(result)

        # ① Fetch.enable（结构性 401 拦截：pattern=*messages Request 阶段）
        result['phase'] = 'fetch_enable'
        state['intercept_on'] = True
        state['paused_count'] = 0
        mid = 800001
        fut = asyncio.get_event_loop().create_future()
        pending[mid] = fut
        await ws.send(json.dumps({'id': mid, 'method': 'Fetch.enable', 'params': {
            'patterns': [{'urlPattern': '*messages', 'requestStage': 'Request'}]}}))
        en = await asyncio.wait_for(fut, 15)
        result['fetch_enable_resp'] = {'has_error': 'error' in en, 'error': (en.get('error') or {}).get('message')}
        save(result)

        # ② 等回复流静止（messageCount 连续 3 次采样(3s 间隔)不变；上限 90s = 流实测<30s ×3）
        result['phase'] =wait_stream_quiet = 'wait_stream_quiet'
        mc = None
        stable = 0
        quiet = False
        for _ in range(30):
            cur = await obs()
            c = ((cur or {}).get('rp') or {}).get('messageCount')
            if c is not None and c == mc:
                stable += 1
            else:
                stable = 0
                mc = c
            if stable >= 3:
                quiet = True
                break
            await asyncio.sleep(3.0)
        result['stream_quiet'] = {'quiet': quiet, 'messageCount': mc}
        save(result)

        # ③ fill+fire（≤3 次尝试：5s 内 submitCount 未增 = 仍 sendDisabled → 等 10s 重试）
        result['phase'] = 'fill_fire'
        attempts = []
        fired = False
        for i in range(3):
            f = await ev(FILL_JS + '(' + json.dumps('T9-E31 负例补腿：应被 401 拒绝') + ')')
            await asyncio.sleep(0.5)
            r = await ev(FIRE_JS)
            fired = True
            new_submit = False
            for _ in range(5):
                await asyncio.sleep(1.0)
                o = await obs()
                ps = ((o or {}).get('rp') or {}).get('promptSubmit') or {}
                if ps.get('submitCount', 0) >= 2 or ps.get('atMs', 0) > (r or {}).get('at', 0):
                    new_submit = True
                    break
            attempts.append({'try': i + 1, 'fill': f, 'fire': r, 'new_intent': new_submit})
            if new_submit:
                break
            await asyncio.sleep(10.0)
        result['fill_fire_attempts'] = attempts
        result['intent_triggered'] = fired and any(a['new_intent'] for a in attempts)
        save(result)

        # ④ 轮询失败终态（20×1s——1Hz 上报节流 median ~1s + 401 即时往返，×15 余量同 v3 标定）
        result['phase'] = 'await_fail_terminal'
        obs_f = None
        for _ in range(20):
            await asyncio.sleep(1.0)
            obs_f = await obs()
            ps = ((obs_f or {}).get('rp') or {}).get('promptSubmit')
            if ps and ps.get('accepted') is False and ps.get('error'):
                break
        result['obs_fail'] = obs_f
        psf = (((obs_f or {}).get('rp') or {}).get('promptSubmit')) or {}
        result['case_fail'] = {
            'promptSubmit': psf,
            'accepted_false': psf.get('accepted') is False,
            'error_present': bool(psf.get('error')),
            'error_kind': psf.get('error'),
            'submitCount_2': psf.get('submitCount') == 2,
            'failCount_1': psf.get('failCount') == 1
        }
        save(result)

        # ⑤ Fetch.disable + /health 终验（零残留）→ 包B'
        result['phase'] = 'release_and_export'
        state['intercept_on'] = False
        mid = 800002
        fut = asyncio.get_event_loop().create_future()
        pending[mid] = fut
        await ws.send(json.dumps({'id': mid, 'method': 'Fetch.disable'}))
        await asyncio.wait_for(fut, 15)
        result['paused_count'] = state['paused_count']
        try:
            probe = await ev(r"""(async () => { try { const r = await fetch('/health'); return { status: r.status }; } catch (e) { return { err: String(e).slice(0,100) }; } })()""", timeout=30)
        except Exception as e:  # noqa: BLE001
            probe = {'err': str(e)[:100]}
        result['post_release_health_probe'] = probe

        Path(EXPORT_B).mkdir(parents=True, exist_ok=True)
        result['export_B'] = await ev(EXPORT_JS + '(' + json.dumps(EXPORT_B) + ')', timeout=120)
        save(result)

        # ⑥ 终判（含包B' 内三值+计数+schemaVersion+帧预算+隐私）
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
        ok = (result['intent_triggered']
              and result['stream_quiet']['quiet']
              and cf['accepted_false'] and cf['error_present'] and cf['error_kind'] == 'http_401'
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
        print(json.dumps({'verdict': result['verdict'], 'baseline_ps': (result['baseline']['rp'] or {}).get('promptSubmit'),
                          'fetch_enable_resp': result['fetch_enable_resp'], 'stream_quiet': result['stream_quiet'],
                          'intent_triggered': result['intent_triggered'], 'case_fail': cf,
                          'paused_count': result['paused_count'], 'post_release_health_probe': probe,
                          'export_facts': ef, 'privacy_probe': result['privacy_probe']},
                         ensure_ascii=False, indent=2))
        return 0 if ok else 1


sys.exit(asyncio.run(main()))
