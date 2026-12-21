# -*- coding: utf-8 -*-
"""f13 T9-O/E31 通道 B 活测 v3：promptSubmit 三值真值取证。

v3 变更（相对 v2）：
- 失败注入改 **CDP Fetch 域拦截**（fulfillRequest 401）——浏览器层结构性注入，零 store/persist 污染。
  v2 教训（登记）：settings/setApiServerApiKey 注入在 persist 层残留坏值 → reload 后 rehydrate
  载回 → 「Failed to list agents」；已双还原（fix_apikey.py，evidence = apikey_restore.json）。
- 消息泵单消费者：pending futures + Fetch.requestPaused 自动响应器（拦截期 POST */messages → 401）。

流程（同一 reload 生命周期内）：
  ⓪ 导航 agents + I7 reload 自证 → ① 观测面预检（rendererProbe 在场；promptSubmit 缺席 = 未提交）
  ② S1 新会话（topic loading 隔离）→ 导出包A（未提交态）
  ③ S1 真实提交1 → promptSubmit={intent:true, accepted:true, error:null, submitCount:1}
  ④ Fetch.enable 拦截 → S2 新会话 → 真实提交2（结构性 401）→ promptSubmit={accepted:false, error:'http_401', submitCount:2, failCount:1}
  ⑤ Fetch.disable（还原 = 零残留）→ 验证后续提交通道恢复（可选：fetch /health 不拦截）
  ⑥ 导出包B（终态 + 计数——同包内成功与失败并存可判）→ ⑦ 三值并排判定 + 帧预算/隐私核验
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
EV_DIR = Path(r'd:\eureka_agent\evidence\T9N\e31')
OUT = EV_DIR / 't9e31_live.json'
EXPORT_A = str(EV_DIR / 'export_no_submit')
EXPORT_B = str(EV_DIR / 'export_final')

NAV_JS = """(() => { const n = performance.getEntriesByType('navigation')[0] || {};
  return { timeOrigin: performance.timeOrigin, navType: n.type || null, href: location.href }; })()"""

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
      rpKeys: rp ? Object.keys(rp).sort() : [],
      nav: { timeOrigin: performance.timeOrigin, navType: (performance.getEntriesByType('navigation')[0]||{}).type || null },
      now: Date.now()
    };
  } catch (e) { return { present: true, why: 'getSnapshot failed: ' + String(e).slice(0, 160) }; }
})()"""

TA_JS = "(() => !!document.querySelector('textarea'))()"

CLICK_ADD_JS = r"""(() => {
  const b = Array.from(document.querySelectorAll('button')).find(x => (x.textContent || '').includes('添加会话'));
  if (!b) return { ok: false, why: 'no add-session button' };
  b.click();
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
    result = {'ts': time.strftime('%Y-%m-%d %H:%M:%S'), 'verdict': None, 'phase': 'init', 'script_version': 'v3'}
    save(result)

    async with websockets.connect(ws_url, max_size=80 * 1024 * 1024) as ws:
        # ---- 单消费者消息泵：pending futures + Fetch.requestPaused 自动响应 ----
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
                                                         'body': 'ZTMxLXBsdWctZm9yY2UtZmFpbAo='}}))  # base64 "e31-plug-force-fail\n"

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
            state['paused_count_final'] = state['paused_count']
            return r

        # ⓪ 导航 + I7 reload
        result['phase'] = 'navigate_agents'
        await ev("(() => { if (!location.hash.startsWith('#/agents')) location.hash = '#/agents'; return location.hash; })()")
        for _ in range(30):
            await asyncio.sleep(1.0)
            try:
                if (await ev("(() => !!document.querySelector('.agent-navbar'))()")):
                    break
            except Exception:
                pass
        result['phase'] = 'i7_reload'
        nav_pre = await ev(NAV_JS)
        await ev("(() => { location.reload(); return true; })()")
        await asyncio.sleep(8)
        nav_post = None
        for _ in range(20):
            try:
                nav_post = await ev(NAV_JS)
                if nav_post and nav_post.get('timeOrigin') != (nav_pre or {}).get('timeOrigin'):
                    break
            except Exception:
                pass
            await asyncio.sleep(1)
        result['i7_reload'] = {
            'timeOrigin_changed': bool(nav_pre and nav_post and nav_post.get('timeOrigin') != nav_pre.get('timeOrigin')),
            'nav_type_reload': bool(nav_post and nav_post.get('navType') == 'reload')
        }
        save(result)

        # ① 预检 + 会话就绪（agent 列表须加载成功——若 store 仍坏会在此暴露）
        result['phase'] = 'observability_precheck'
        pre = None
        for _ in range(20):
            pre = await ev(OBS_JS)
            if pre and pre.get('present') and 'asOfMs' in set((pre or {}).get('rpKeys') or []):
                break
            await asyncio.sleep(1.0)
        ta_ready = False
        for _ in range(25):
            if await ev(TA_JS):
                ta_ready = True
                break
            await asyncio.sleep(1.0)
        result['precheck'] = {
            'rendererProbe_alive': bool((pre or {}).get('rp')),
            'schemaVersion': (pre or {}).get('schemaVersion'),
            'promptSubmit_absent_after_reload': 'promptSubmit' not in set((pre or {}).get('rpKeys') or []),
            'textarea_ready': ta_ready
        }
        save(result)

        # ② S1 → 包A（未提交态）
        result['phase'] = 'S1_export_A'
        result['add_session_1'] = await ev(CLICK_ADD_JS)
        pre = await ev(OBS_JS)  # S1 建立前基线
        s1_active = None
        for _ in range(20):
            await asyncio.sleep(1.0)
            cur = await ev(OBS_JS)
            a = ((cur or {}).get('rp') or {}).get('activeSessionId')
            if a and a != (((pre or {}).get('rp') or {}).get('activeSessionId')):
                s1_active = a
                break
        result['s1_session'] = s1_active
        Path(EXPORT_A).mkdir(parents=True, exist_ok=True)
        result['export_A'] = await ev(EXPORT_JS + '(' + json.dumps(EXPORT_A) + ')', timeout=120)
        save(result)

        # ③ 真实提交1（成功黄金路径）
        result['phase'] = 'submit_1_success'
        result['fill_1'] = await ev(FILL_JS + '(' + json.dumps('T9-E31 观测面探针：请只回复 ok') + ')')
        await asyncio.sleep(0.5)
        result['fire_1'] = await ev(FIRE_JS)
        obs1 = None
        for _ in range(20):  # 窗口标定：1Hz 节流 median 1027ms + POST 往返 → 20×1s ≈ ×15 安全系数
            await asyncio.sleep(1.0)
            obs1 = await ev(OBS_JS)
            ps = ((obs1 or {}).get('rp') or {}).get('promptSubmit')
            if ps and ps.get('accepted') is True:
                break
        result['obs_submit1'] = obs1
        ps1 = (((obs1 or {}).get('rp') or {}).get('promptSubmit')) or {}
        result['case_success'] = {
            'promptSubmit': ps1,
            'accepted_true': ps1.get('accepted') is True,
            'intent_true': ps1.get('intent') is True,
            'error_null': ps1.get('error') is None,
            'submitCount_1': ps1.get('submitCount') == 1,
            'failCount_0': ps1.get('failCount') == 0
        }
        save(result)

        # ④ CDP Fetch 拦截（结构性 401）→ S2 → 提交2
        result['phase'] = 'intercept_S2_submit_2'
        await fetch_enable()  # v3 修正：await（v3 首跑漏 await → 拦截未启用 paused_count=0）
        await asyncio.sleep(0.5)
        result['add_session_2'] = await ev(CLICK_ADD_JS)
        s2_active = None
        for _ in range(20):
            await asyncio.sleep(1.0)
            cur = await ev(OBS_JS)
            a = ((cur or {}).get('rp') or {}).get('activeSessionId')
            if a and a != s1_active:
                s2_active = a
                break
        result['s2_session'] = s2_active
        result['fill_2'] = await ev(FILL_JS + '(' + json.dumps('T9-E31 负例：应被 401 拒绝') + ')')
        await asyncio.sleep(0.5)
        result['fire_2'] = await ev(FIRE_JS)
        obs2 = None
        for _ in range(20):
            await asyncio.sleep(1.0)
            obs2 = await ev(OBS_JS)
            ps = ((obs2 or {}).get('rp') or {}).get('promptSubmit')
            if ps and ps.get('accepted') is False and ps.get('error'):
                break
        result['obs_submit2'] = obs2
        ps2 = (((obs2 or {}).get('rp') or {}).get('promptSubmit')) or {}
        result['case_fail'] = {
            'promptSubmit': ps2,
            'accepted_false': ps2.get('accepted') is False,
            'error_present': bool(ps2.get('error')),
            'error_kind': ps2.get('error'),
            'submitCount_2': ps2.get('submitCount') == 2,
            'failCount_1': ps2.get('failCount') == 1
        }
        save(result)

        # ⑤ 还原（Fetch.disable——浏览器层零残留）+ 通道恢复验证
        result['phase'] = 'release_intercept'
        await fetch_disable()
        result['paused_count'] = state.get('paused_count_final')
        try:
            probe_get = await ev(r"""(async () => { try { const r = await fetch('/health'); return { status: r.status }; } catch (e) { return { err: String(e).slice(0,100) }; } })()""", timeout=30)
        except Exception as e:  # noqa: BLE001
            probe_get = {'err': str(e)[:100]}
        result['post_release_health_probe'] = probe_get
        save(result)

        # ⑥ 包B（终态）
        result['phase'] = 'export_B'
        Path(EXPORT_B).mkdir(parents=True, exist_ok=True)
        result['export_B'] = await ev(EXPORT_JS + '(' + json.dumps(EXPORT_B) + ')', timeout=120)
        save(result)

        # ⑦ 终判
        result['phase'] = 'verdict'
        try:
            cdp_ok = requests.get(f'{CDP}/json/version', timeout=5).status_code == 200
        except Exception:
            cdp_ok = False
        result['i7_channel_alive'] = cdp_ok

        def latest_snapshot(base):
            ds = sorted(Path(base).glob('*/snapshot.json'), key=lambda p: p.stat().st_mtime)
            return json.loads(ds[-1].read_text(encoding='utf-8')) if ds else None, (ds[-1] if ds else None)

        snap_a, path_a = latest_snapshot(EXPORT_A)
        snap_b, path_b = latest_snapshot(EXPORT_B)
        rp_a = (snap_a or {}).get('rendererProbe') or {}
        rp_b = (snap_b or {}).get('rendererProbe') or {}
        result['export_facts'] = {
            'A_promptSubmit': rp_a.get('promptSubmit', '__absent__'),
            'B_promptSubmit': rp_b.get('promptSubmit', '__absent__'),
            'A_rendererProbe_alive': bool(rp_a),
            'B_schemaVersion': (snap_b or {}).get('meta', {}).get('schemaVersion'),
            'B_snapshot_bytes': path_b.stat().st_size if path_b else None,
            'A_snapshot_bytes': path_a.stat().st_size if path_a else None,
            'A_dir': path_a.parent.name if path_a else None,
            'B_dir': path_b.parent.name if path_b else None
        }
        ef = result['export_facts']
        cs, cf = result['case_success'], result['case_fail']
        ok = (result['i7_reload']['timeOrigin_changed'] and result['i7_reload']['nav_type_reload']
              and result['precheck']['rendererProbe_alive'] and result['precheck']['promptSubmit_absent_after_reload']
              and result['precheck']['textarea_ready']
              and ef['A_promptSubmit'] == '__absent__'
              and all(cs.values())
              and cf['accepted_false'] and cf['error_present'] and cf['submitCount_2'] and cf['failCount_1']
              and isinstance(ef['B_promptSubmit'], dict) and ef['B_promptSubmit'].get('accepted') is False
              and ef['B_promptSubmit'].get('submitCount') == 2 and ef['B_promptSubmit'].get('failCount') == 1
              and (result['export_A'] or {}).get('ok') and (result['export_B'] or {}).get('ok')
              and cdp_ok)
        result['verdict'] = 'PASS' if ok else 'FAIL'
        save(result)
        pump_task.cancel()
        print(json.dumps({'verdict': result['verdict'], 'i7_reload': result['i7_reload'],
                          'precheck': result['precheck'], 'case_success': cs, 'case_fail': cf,
                          'export_facts': ef, 'paused_count': result.get('paused_count'),
                          'post_release_health_probe': result.get('post_release_health_probe'),
                          'i7_channel_alive': cdp_ok}, ensure_ascii=False, indent=2))
        return 0 if ok else 1


sys.exit(asyncio.run(main()))
