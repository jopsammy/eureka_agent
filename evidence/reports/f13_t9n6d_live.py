# -*- coding: utf-8 -*-
"""f13 T9-N6d 通道 B 活测：真实新建会话 → banner 位 + activeSessionId/messageCount 真值；
构造 U6 裁决卡 → u6Card 卡态（在场/归属/收纳态/hidden 翻转）→ 导出包真值。

独立观测（不得只靠单测合成注入）：
- ① 真实点击「添加会话」按钮（真实后 API/服务 → 真实 store 切换 → 真实组件渲染）→
     断言导出包 rendererProbe.historyUnavailableBannerPresent=false + activeSessionId/messageCount 真值，
     且与 DOM（banner 缺席）/store（activeSessionId）双源一致；
- ② 构造一張归属于当前会话的 question_card（经 store dispatch 真 action → 真实 reducer →
     真实组件 DOM 渲染）→ 点击 dot→hide（真实 DOM 交互）→ 断言导出 u6Card.present/sessionId/level/hidden 翻转；
- ③ 导出新包 new_export4；I7 器械自检（reload 类 + CDP 通道活性）。

产出：evidence/T9N/e29/beta/t9n6d_live.json + new_export4/blackbox_*/
"""
import asyncio, json, sys, time
from pathlib import Path

import requests, websockets

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
CDP = 'http://127.0.0.1:9333'
OUT = Path(r'd:\eureka_agent\evidence\T9N\e29\beta\t9n6d_live.json')
EXPORT_DIR = r'd:\eureka_agent\evidence\T9N\e29\beta\new_export4'
# 唯一 id：u6Adjudication 入 persist（非 blacklist），跨 reload 后旧条目仍在——固定 qid 会与
# 上轮 markIgnored 的持久化条目撞键（extraReducers 键级防重直接跳过）→ 每轮用时间戳唯一键。
_RUN_TAG = str(int(time.time() * 1000))
QID = 't9n6d-q-' + _RUN_TAG
SIGID = 't9n6d-probe-sig-' + _RUN_TAG

NAV_JS = """(() => { const n = performance.getEntriesByType('navigation')[0] || {};
  return { timeOrigin: performance.timeOrigin, navType: n.type || null, href: location.href }; })()"""

OBS_JS = r"""(async () => {
  const bb = (window.api || {}).blackbox;
  if (!bb || typeof bb.getSnapshot !== 'function') return { present: false, why: 'no blackbox api' };
  try {
    const r = await bb.getSnapshot(); const s = r && r.snapshot; if (!s) return { present: true, why: 'no snapshot' };
    const rp = s.rendererProbe || null;
    const st = (window.store && window.store.getState) ? window.store.getState() : null;
    const chat = st ? st.runtime.chat : null;
    const activeAgentId = chat ? chat.activeAgentId : null;
    const storeActive = (chat && activeAgentId) ? (chat.activeSessionIdMap[activeAgentId] || null) : null;
    return {
      present: true, schemaVersion: s.meta && s.meta.schemaVersion,
      rp: rp ? { asOfMs: rp.asOfMs, activeSessionId: rp.activeSessionId, messageCount: rp.messageCount,
                 historyUnavailableBannerPresent: rp.historyUnavailableBannerPresent, u6Card: rp.u6Card,
                 reportAgeMs: rp.reportAgeMs } : null,
      rpKeys: rp ? Object.keys(rp).sort() : [],
      storeActive, activeAgentId,
      dom: { banner: !!document.querySelector('[data-testid="history-unavailable-banner"]'),
             u6Center: !!document.querySelector('[data-testid="u6-adjudication-center"]'),
             u6Dot: !!document.querySelector('[data-testid="u6-adjudication-dot"]'),
             u6Restore: !!document.querySelector('[data-testid="u6-adjudication-restore"]'),
             u6Queue: !!document.querySelector('[data-testid="u6-adjudication-queue"]') },
      nav: { timeOrigin: performance.timeOrigin, navType: (performance.getEntriesByType('navigation')[0]||{}).type || null },
      now: Date.now()
    };
  } catch (e) { return { present: true, why: 'getSnapshot failed: ' + String(e).slice(0, 160) }; }
})()"""

CLICK_ADD_JS = r"""(() => {
  const b = Array.from(document.querySelectorAll('button')).find(x => (x.textContent || '').includes('添加会话'));
  if (!b) return { ok: false, why: 'no add-session button' };
  b.click();
  return { ok: true, at: Date.now() };
})()"""

DISPATCH_CARD_JS = r"""((qid) => {
  const st = window.store && window.store.getState && window.store.getState();
  if (!st) return { ok: false, why: 'no store' };
  const chat = st.runtime.chat; const agentId = chat.activeAgentId;
  const sid = agentId ? (chat.activeSessionIdMap[agentId] || null) : null;
  window.store.dispatch({ type: 'u6Signal/signalReceived', payload: {
    signal_id: 't9n6d-probe-sig-' + qid, signal_type: 'question_card', level: 'L2',
    session_id: 'ses_t9n6d_probe', parent_session_id: null,
    channel_session_id: sid,
    payload: { source: 'governance_submission', question: {
      question_id: qid, context_summary: 'T9-N6d 探针：请选择 A / B',
      options: [{ label: 'A' }, { label: 'B' }],
      submission_id: 't9n6d-sub-1', submission_type: 'contract'
    } },
    created_at: new Date().toISOString()
  }});
  return { ok: true, sid };
})"""

CLICK_TESTID_JS = r"""((tid) => {
  const el = document.querySelector('[data-testid="' + tid + '"]');
  if (!el) return { ok: false, why: 'no el ' + tid };
  el.click();
  return { ok: true, at: Date.now() };
})"""

CLEANUP_JS = r"""((qid) => {
  if (!window.store) return { ok: false };
  window.store.dispatch({ type: 'u6Adjudication/markIgnored', payload: { question_id: qid } });
  return { ok: true };
})"""

EXPORT_JS = r"""(async (dir) => {
  const bb = (window.api || {}).blackbox;
  if (!bb || typeof bb.exportDiagnostics !== 'function') return { ok: false, why: 'no export api' };
  try { const r = await bb.exportDiagnostics(dir); return { ok: true, exportPath: r && r.exportPath, atMs: Date.now() }; }
  catch (e) { return { ok: false, why: String(e).slice(0, 160) }; }
})"""


def save(r):
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding='utf-8')


async def main():
    targets = requests.get(f'{CDP}/json/list', timeout=5).json()
    ws_url = next(t['webSocketDebuggerUrl'] for t in targets if t.get('type') == 'page' and '5173' in t.get('url', ''))
    result = {'ts': time.strftime('%Y-%m-%d %H:%M:%S'), 'verdict': None, 'phase': 'init'}
    save(result)

    async with websockets.connect(ws_url, max_size=80 * 1024 * 1024) as ws:
        async def ev(expr, timeout=60):
            mid = int(time.time() * 1000) % 999999
            await ws.send(json.dumps({'id': mid, 'method': 'Runtime.evaluate',
                                      'params': {'expression': expr, 'returnByValue': True, 'awaitPromise': True}}))
            while True:
                m = json.loads(await asyncio.wait_for(ws.recv(), timeout + 15))
                if m.get('id') == mid:
                    det = m.get('result', {}).get('exceptionDetails')
                    if det:
                        raise RuntimeError('JS: ' + json.dumps(det, ensure_ascii=False)[:300])
                    return m.get('result', {}).get('result', {}).get('value')

        # ---- ⓪-pre 导航到 agents 页（重启后起始页 = home；blackbox host 仅在 agents 页挂载）----
        result['phase'] = 'navigate_agents'
        await ev("(() => { if (!location.hash.startsWith('#/agents')) location.hash = '#/agents'; return location.hash; })()", timeout=30)
        nav_ready = False
        for _ in range(30):
            await asyncio.sleep(1.0)
            try:
                chk = await ev("(() => ({ nav: !!document.querySelector('.agent-navbar') }))()", timeout=30)
                if chk and chk.get('nav'):
                    nav_ready = True
                    break
            except Exception:
                pass
        result['nav_agents_ready'] = nav_ready
        save(result)

        # ---- ⓪ I7 reload 类自检：整页 reload → timeOrigin 变 + nav_type=reload ----
        result['phase'] = 'i7_reload'
        nav_pre = await ev(NAV_JS, timeout=30)
        await ev("(() => { location.reload(); return true; })()", timeout=30)
        await asyncio.sleep(8)
        nav_post = None
        for _ in range(20):
            try:
                nav_post = await ev(NAV_JS, timeout=30)
                if nav_post and nav_post.get('timeOrigin') and nav_post.get('timeOrigin') != (nav_pre or {}).get('timeOrigin'):
                    break
            except Exception:
                pass
            await asyncio.sleep(1)
        result['i7_reload'] = {
            'nav_pre': nav_pre, 'nav_post': nav_post,
            'timeOrigin_changed': bool(nav_pre and nav_post and nav_post.get('timeOrigin') != nav_pre.get('timeOrigin')),
            'nav_type_reload': bool(nav_post and nav_post.get('navType') == 'reload')
        }
        save(result)

        # ---- ① 观测面前置健全性（新键在场：确认 renderer 载新码）----
        result['phase'] = 'observability_precheck'
        need = {'activeSessionId', 'messageCount', 'historyUnavailableBannerPresent', 'u6Card'}
        pre = None
        for _ in range(20):  # 黑盒 host 挂载 + 首帧上报（1Hz）需数秒
            pre = await ev(OBS_JS, timeout=60)
            keys = set((pre or {}).get('rpKeys') or [])
            if pre and pre.get('present') and need.issubset(keys):
                break
            await asyncio.sleep(1.0)
        result['obs_pre'] = pre
        keys = set((pre or {}).get('rpKeys') or [])
        result['precheck_keys_ok'] = need.issubset(keys)
        save(result)
        if not pre or not pre.get('present') or not result['precheck_keys_ok']:
            result['verdict'] = 'FAIL_OBSERVABILITY_PRECONDITION'
            result['missing_keys'] = sorted(need - keys)
            save(result)
            print(json.dumps({'verdict': result['verdict'], 'missing': result['missing_keys']}, ensure_ascii=False))
            return 1

        # ---- ② 新建会话（真实点击「添加会话」）→ 等 activeSessionId 变化 ----
        result['phase'] = 'new_session'
        result['obs_baseline'] = pre
        click = await ev(CLICK_ADD_JS)
        result['click_add'] = click
        save(result)
        new_active = None
        last_cur = None
        for _ in range(30):
            await asyncio.sleep(1.0)
            cur = await ev(OBS_JS, timeout=60)
            last_cur = cur
            cur_active = (cur or {}).get('storeActive')
            if cur_active and cur_active != (pre or {}).get('storeActive'):
                new_active = cur_active
                result['obs_new_session'] = cur
                break
        result['new_active_session'] = new_active
        # 消息计数需等 AgentSessionMessages 加载（confirmed-empty REPLACE 后 topic 键才落）——
        # 轮询至 messageCount 为整数（新会话真值 = 0），最多 ~15s；绝不编造。
        settled = None
        for _ in range(15):
            c = last_cur if last_cur else await ev(OBS_JS, timeout=60)
            rp0 = (c or {}).get('rp') or {}
            if isinstance(rp0.get('messageCount'), int):
                settled = c
                break
            await asyncio.sleep(1.0)
            last_cur = await ev(OBS_JS, timeout=60)
        result['obs_after_new_session'] = settled or last_cur or (result.get('obs_new_session') or await ev(OBS_JS, timeout=60))
        save(result)

        ob = result['obs_after_new_session'] or {}
        rp = ob.get('rp') or {}
        dom = ob.get('dom') or {}
        case1 = {
            'new_session_id': new_active,
            'export_activeSessionId': rp.get('activeSessionId'),
            'store_active': ob.get('storeActive'),
            'active_matches': bool(new_active) and rp.get('activeSessionId') == new_active and ob.get('storeActive') == new_active,
            'messageCount': rp.get('messageCount'),
            'messageCount_is_int': isinstance(rp.get('messageCount'), int),
            'banner_flag': rp.get('historyUnavailableBannerPresent'),
            'banner_flag_false': rp.get('historyUnavailableBannerPresent') is False,
            'dom_banner_absent': dom.get('banner') is False
        }
        result['case1_new_session'] = case1
        save(result)

        # ---- ③ 构造 U6 裁决卡（归属当前会话）→ 等中心在场 ----
        result['phase'] = 'u6_construct'
        result['dispatch_card'] = await ev(DISPATCH_CARD_JS + '(' + json.dumps(QID) + ')')
        save(result)
        u6_present = None
        for _ in range(15):
            await asyncio.sleep(1.0)
            cur = await ev(OBS_JS, timeout=60)
            if ((cur or {}).get('dom') or {}).get('u6Center'):
                u6_present = cur
                break
        result['obs_u6_dot'] = u6_present or await ev(OBS_JS, timeout=60)
        save(result)

        # 点击 dot → bar
        result['click_dot'] = await ev(CLICK_TESTID_JS + '(' + json.dumps('u6-adjudication-dot') + ')')
        await asyncio.sleep(2.5)
        result['obs_u6_bar'] = await ev(OBS_JS, timeout=60)
        # 点击 hide → hidden
        result['click_hide'] = await ev(CLICK_TESTID_JS + '(' + json.dumps('u6-adjudication-hide') + ')')
        await asyncio.sleep(2.5)
        result['obs_u6_hidden'] = await ev(OBS_JS, timeout=60)
        save(result)

        dot_rp = ((result['obs_u6_dot'] or {}).get('rp') or {}).get('u6Card') or {}
        bar_rp = ((result['obs_u6_bar'] or {}).get('rp') or {}).get('u6Card') or {}
        hid_rp = ((result['obs_u6_hidden'] or {}).get('rp') or {}).get('u6Card') or {}
        hid_dom = (result['obs_u6_hidden'] or {}).get('dom') or {}
        result['case2_u6'] = {
            'dot': dot_rp, 'bar': bar_rp, 'hidden': hid_rp,
            'present_true': dot_rp.get('present') is True,
            'sessionId_matches': dot_rp.get('sessionId') == new_active,
            'level_dot': dot_rp.get('level') == 'dot',
            'level_bar': bar_rp.get('level') == 'bar',
            'hidden_true': hid_rp.get('hidden') is True and hid_rp.get('level') == 'hidden',
            'hidden_dom_restore': hid_dom.get('u6Restore') is True,
            'pendingCount': dot_rp.get('pendingCount')
        }
        save(result)

        # ---- ④ 导出取证 ----
        result['phase'] = 'export'
        Path(EXPORT_DIR).mkdir(parents=True, exist_ok=True)
        result['export'] = await ev(EXPORT_JS + '(' + json.dumps(EXPORT_DIR) + ')', timeout=120)
        save(result)

        # ---- ⑤ 清理构造的卡（勿污染）----
        result['cleanup'] = await ev(CLEANUP_JS + '(' + json.dumps(QID) + ')')

        # ---- ⑥ I7 process/通道活性：CDP 仍可达 ----
        result['phase'] = 'verdict'
        try:
            cdp_ok = requests.get(f'{CDP}/json/version', timeout=5).status_code == 200
        except Exception:
            cdp_ok = False
        result['i7_channel_alive'] = cdp_ok

        c1 = result['case1_new_session']
        c2 = result['case2_u6']
        ok = (result['i7_reload']['timeOrigin_changed'] and result['i7_reload']['nav_type_reload']
              and result['precheck_keys_ok']
              and c1['active_matches'] and c1['messageCount_is_int'] and c1['banner_flag_false'] and c1['dom_banner_absent']
              and c2['present_true'] and c2['sessionId_matches'] and c2['level_dot'] and c2['level_bar'] and c2['hidden_true']
              and (result['export'] or {}).get('ok'))
        result['verdict'] = 'PASS' if ok else 'FAIL'
        save(result)
        print(json.dumps({'verdict': result['verdict'], 'case1': c1, 'case2': c2,
                          'i7_reload': result['i7_reload'], 'export': result['export'],
                          'i7_channel_alive': cdp_ok}, ensure_ascii=False, indent=2))
        return 0 if ok else 1


sys.exit(asyncio.run(main()))
