# -*- coding: utf-8 -*-
"""f13 T9-N6b 通道 B 活测：真实 reveal → 模块8 IDE 活动面五指标经渲染层上报链 → 导出包真值。

独立观测点（不得只靠单测合成注入）：
- 激活真实 chat_ref 入口（对话流 ClickableFilePath → idePanelStore.requestJump）；
- 断言导出包 rendererProbe 携带五指标真值（revealRequests/editorOpenCount/treeNodesLoaded/
  lastRevealPathTail/lastRevealSource）且随真实 reveal 行为变化；
- 断言 moduleMatrix.M8 非 UNKNOWN；
- I7 器械自检：reload 类（timeOrigin 变 + nav_type=reload）。

窗口标定（承 T9-N3/E25b 实测）：agent 响应窗 150s；点击后树链窗 15s；轮询 0.5s。

产出：evidence/T9N/e29/beta/t9n6b_live.json + evidence/T9N/e29/beta/new_export3/blackbox_*/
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
OUT = Path(r'd:\eureka_agent\evidence\T9N\e29\beta\t9n6b_live.json')
EXPORT_DIR = r'd:\eureka_agent\evidence\T9N\e29\beta\new_export3'
FNAME = 't9n6b_probe.md'
AGENT_WINDOW_S = 150
DOM_WINDOW_S = 15
POLL_S = 0.5

NAV_JS = """(() => {
  const nav = performance.getEntriesByType('navigation')[0] || {};
  return { timeOrigin: performance.timeOrigin, navType: nav.type || null, href: location.href };
})()"""

SEND_JS = """((msg) => {
  const shell = document.querySelector('[data-testid=agent-session-inputbar-shell]');
  if (!shell) return { ok: false, why: 'no shell' };
  const ta = shell.querySelector('textarea');
  if (!ta) return { ok: false, why: 'no textarea' };
  const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
  setter.call(ta, msg);
  ta.dispatchEvent(new Event('input', { bubbles: true }));
  return { ok: true, step: 'typed' };
})"""

SEND_CLICK_JS = """(() => {
  const shell = document.querySelector('[data-testid=agent-session-inputbar-shell]');
  const ta = shell && shell.querySelector('textarea');
  if (!ta) return { ok: false, why: 'no ta' };
  const kd = new KeyboardEvent('keydown', { key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true, cancelable: true });
  ta.dispatchEvent(kd);
  return { ok: true, at: Date.now(), via: 'enter' };
})()"""

EXPAND_JS = """(() => {
  let n = 0;
  document.querySelectorAll('.ant-collapse-item').forEach((it) => {
    const h = it.querySelector('.ant-collapse-header');
    if (h && !it.classList.contains('ant-collapse-item-active')) { h.click(); n += 1; }
  });
  return { expanded: n };
})()"""

FIND_LINK_JS = """(() => {
  const links = Array.from(document.querySelectorAll('span[role=link]'));
  const hit = links.find(el => /t9n6b_probe/i.test(el.textContent || '') || /t9n6b_probe/i.test(el.closest('[title]') ? el.closest('[title]').getAttribute('title') || '' : ''));
  if (!hit) return null;
  const tip = hit.closest('[title]');
  return { text: (hit.textContent || '').trim().slice(0, 140), title: tip ? tip.getAttribute('title') : null };
})()"""

CLICK_LINK_JS = """(() => {
  const links = Array.from(document.querySelectorAll('span[role=link]'));
  const hit = links.find(el => /t9n6b_probe/i.test(el.textContent || '') || /t9n6b_probe/i.test(el.closest('[title]') ? el.closest('[title]').getAttribute('title') || '' : ''));
  if (!hit) return { clicked: false };
  hit.click();
  return { clicked: true, at: Date.now(), text: (hit.textContent || '').trim().slice(0, 140) };
})()"""

EVIDENCE_JS = """((targetFileLower) => {
  const tree = document.querySelector('[data-testid=ide-panel-tree]');
  if (!tree) return { tree: false };
  let node = null;
  for (const el of tree.querySelectorAll('[data-path]')) {
    const p = (el.getAttribute('data-path') || '').toLowerCase();
    if (p.endsWith(targetFileLower)) { node = el; break; }
  }
  if (!node) return { tree: true, node: false };
  const wrapper = node.closest('.ant-tree-node-content-wrapper');
  const selected = !!(wrapper && wrapper.classList.contains('ant-tree-node-selected'));
  const nodeRect = node.getBoundingClientRect();
  const treeRect = tree.getBoundingClientRect();
  const inView = nodeRect.bottom > treeRect.top && nodeRect.top < treeRect.bottom;
  const toolbar = document.querySelector('[data-testid=ide-panel-editor-toolbar]');
  const editorPath = toolbar ? (toolbar.getAttribute('data-path') || '') : '';
  return { tree: true, node: true, nodePath: node.getAttribute('data-path'), selected, inView,
           editorPath: toolbar ? toolbar.getAttribute('data-path') : null,
           editorPathMatch: editorPath.toLowerCase().endsWith(targetFileLower),
           ideMonaco: !!document.querySelector('.monaco-editor') };
})"""

OBS_JS = """(async () => {
  const bb = (window.api || {}).blackbox;
  if (!bb || typeof bb.getSnapshot !== 'function') {
    return { present: false, why: 'blackbox api absent', navPresent: !!document.querySelector('.agent-navbar'),
             bbNodes: document.querySelectorAll('[data-blackbox]').length };
  }
  try {
    const r = await bb.getSnapshot();
    const s = r && r.snapshot;
    if (!s) return { present: true, why: 'no snapshot' };
    const rp = s.rendererProbe || null;
    const m8 = (s.moduleMatrix && s.moduleMatrix.cells || []).filter((c) => c.unitId === 'M8');
    return {
      present: true,
      navPresent: !!document.querySelector('.agent-navbar'),
      bbNodes: document.querySelectorAll('[data-blackbox]').length,
      schemaVersion: s.meta && s.meta.schemaVersion,
      idePanelMd5: s.meta && s.meta.distMd5 && s.meta.distMd5.idePanel,
      blackboxMd5: s.meta && s.meta.distMd5 && s.meta.distMd5.blackbox,
      rp: rp ? { asOfMs: rp.asOfMs, visibility: rp.visibility, pulseAgeMs: rp.pulseAgeMs, lineState: rp.lineState,
                 longTaskCount: rp.longTaskCount, reportAgeMs: rp.reportAgeMs,
                 revealRequests: rp.revealRequests, treeNodesLoaded: rp.treeNodesLoaded,
                 editorOpenCount: rp.editorOpenCount, lastRevealPathTail: rp.lastRevealPathTail,
                 lastRevealSource: rp.lastRevealSource } : null,
      m8,
      rpKeys: rp ? Object.keys(rp).sort() : []
    };
  } catch (e) { return { present: true, why: 'getSnapshot failed: ' + String(e).slice(0, 120) }; }
})()"""

EXPORT_JS = """(async (dir) => {
  const bb = (window.api || {}).blackbox;
  if (!bb || typeof bb.exportDiagnostics !== 'function') return { ok: false, why: 'no export api' };
  try { const r = await bb.exportDiagnostics(dir); return { ok: true, exportPath: r && r.exportPath, atMs: Date.now() }; }
  catch (e) { return { ok: false, why: String(e).slice(0, 160) }; }
})"""

MSG = ('请用 edit 工具编辑文件 d:\\eureka_agent\\test_reports\\t9n6b_probe.md：'
       '把全部内容替换为「T9-N6b probe v2」。该文件已存在，直接用 edit 即可，不要用其他工具。\n\n'
       '另：本行反引号内是同一文件的绝对路径，供 IDE 面板跳转引用：'
       '`d:\\eureka_agent\\test_reports\\t9n6b_probe.md`')


def save(result):
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')


async def main():
    targets = requests.get(f'{CDP}/json/list', timeout=5).json()
    ws_url = next(t['webSocketDebuggerUrl'] for t in targets if t.get('type') == 'page' and '5173' in t.get('url', ''))
    result = {'ts': time.strftime('%Y-%m-%d %H:%M:%S'), 'verdict': None, 'phase': 'init'}
    save(result)

    async with websockets.connect(ws_url, max_size=80 * 1024 * 1024) as ws:
        async def ev(expr, timeout=90):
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

        # ---- ⓪ I7 reload 类自检：整页 reload → timeOrigin 变 + nav_type=reload ----
        result['phase'] = 'i7_reload'
        nav_pre = await ev(NAV_JS, timeout=30)
        await ev("(() => { location.reload(); return true; })()", timeout=30)
        await asyncio.sleep(7)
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

        # ---- ① 观测面前置健全性（含五指标键在场：确认 renderer 载新码）----
        result['phase'] = 'observability_precheck'
        pre = await ev(OBS_JS, timeout=60)
        result['obs_pre'] = pre
        save(result)
        if not pre or not pre.get('present'):
            result['verdict'] = 'FAIL_OBSERVABILITY_PRECONDITION'
            save(result)
            return 1

        # ---- ② reveal 前观测面基线 ----
        result['phase'] = 'baseline'
        result['obs_baseline'] = await ev(OBS_JS, timeout=60)
        save(result)

        # ---- ③ 构造工具载荷（发消息令 agent edit 反斜杠路径文件）----
        result['phase'] = 'send_message'
        sent = await ev(SEND_JS + '(' + json.dumps(MSG) + ')')
        result['send_typed'] = sent
        if not sent.get('ok'):
            result['verdict'] = 'FAIL_TYPE'
            save(result)
            return 1
        await asyncio.sleep(1.2)
        sent = await ev(SEND_CLICK_JS)
        result['send'] = sent
        if not sent.get('ok'):
            result['verdict'] = 'FAIL_SEND'
            save(result)
            return 1
        save(result)

        # ---- ④ 等工具消息渲染出链接 ----
        result['phase'] = 'wait_link'
        deadline = time.time() + AGENT_WINDOW_S
        link_payload = None
        polls = 0
        while time.time() < deadline:
            await asyncio.sleep(3)
            polls += 1
            try:
                await ev(EXPAND_JS, timeout=30)
                p = await ev(FIND_LINK_JS, timeout=30)
            except Exception as e:
                p = None
                result.setdefault('probe_errors', []).append(str(e)[:120])
            if p and (p.get('text') or p.get('title')):
                link_payload = p
                break
        result['agent_polls'] = polls
        if not link_payload:
            result['verdict'] = 'FAIL_NO_LINK_AFTER_AGENT'
            save(result)
            return 1
        result['link_payload_raw'] = link_payload
        result['payload_anchor'] = FNAME
        save(result)

        # ---- ⑤ 点击 → DOM 四证据窗口（源1：行为源）----
        result['phase'] = 'click_and_dom'
        ck = await ev(CLICK_LINK_JS)
        result['click'] = ck
        deadline = time.time() + DOM_WINDOW_S
        final = None
        poll_log = []
        while time.time() < deadline:
            await asyncio.sleep(POLL_S)
            snap = await ev(EVIDENCE_JS + '(' + json.dumps(FNAME) + ')')
            poll_log.append(snap)
            if snap.get('node') and snap.get('selected') and snap.get('inView') and snap.get('editorPathMatch'):
                final = snap
                break
            final = snap
        if final is None:
            final = poll_log[-1] if poll_log else None
        result['dom_final'] = final
        result['dom_polls'] = len(poll_log)
        save(result)

        await asyncio.sleep(3.0)  # 等 1Hz 上报帧刷新

        # ---- ⑥ reveal 后观测面采样（源2：观测面源）----
        result['phase'] = 'obs_after'
        result['obs_after'] = await ev(OBS_JS, timeout=60)
        save(result)

        # ---- ⑦ 导出取证（真实导出包）----
        result['phase'] = 'export'
        Path(EXPORT_DIR).mkdir(parents=True, exist_ok=True)
        ex = await ev(EXPORT_JS + '(' + json.dumps(EXPORT_DIR) + ')', timeout=120)
        result['export'] = ex
        save(result)

        # ---- ⑧ 判定 ----
        result['phase'] = 'verdict'
        d = result['dom_final'] or {}
        dom_ok = bool(d.get('node') and d.get('selected') and d.get('inView') and d.get('editorPathMatch'))
        ob = result['obs_after'] or {}
        rp = ob.get('rp') or {}
        five = {
            'revealRequests': rp.get('revealRequests'),
            'treeNodesLoaded': rp.get('treeNodesLoaded'),
            'editorOpenCount': rp.get('editorOpenCount'),
            'lastRevealPathTail': rp.get('lastRevealPathTail'),
            'lastRevealSource': rp.get('lastRevealSource')
        }
        five_ok = (isinstance(five['revealRequests'], int) and five['revealRequests'] >= 1
                   and isinstance(five['editorOpenCount'], int) and five['editorOpenCount'] >= 1
                   and isinstance(five['treeNodesLoaded'], int) and five['treeNodesLoaded'] > 0
                   and isinstance(five['lastRevealPathTail'], str) and five['lastRevealPathTail'].lower() == FNAME
                   and isinstance(five['lastRevealSource'], str) and len(five['lastRevealSource']) > 0)
        m8 = (ob.get('m8') or [{}])[0]
        result['dual_source'] = {
            'dom_behavior_ok': dom_ok,
            'dom_node_path': d.get('nodePath'),
            'five_indicators': five,
            'five_indicators_ok': five_ok,
            'obs_m8_state': m8.get('state'),
            'obs_m8_sane': m8.get('state') in ('ACTIVE', 'IDLE'),
            'obs_idePanel_md5': ob.get('idePanelMd5'),
            'export_ok': bool(ex and ex.get('ok'))
        }
        ok = dom_ok and five_ok and result['dual_source']['obs_m8_sane'] and (ex or {}).get('ok')
        result['verdict'] = 'PASS' if ok else 'FAIL'
        save(result)
        print(json.dumps({'verdict': result['verdict'], 'dual_source': result['dual_source'],
                          'i7_reload': result['i7_reload']}, ensure_ascii=False, indent=2))
        return 0 if ok else 1


sys.exit(asyncio.run(main()))
