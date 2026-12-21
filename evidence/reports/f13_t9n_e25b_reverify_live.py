# -*- coding: utf-8 -*-
"""f13 T9-N5 批 E25 复验（借 E29-α 新观测面）：双源对照活测。

源1（行为源·DOM）＝ 复跑 T9-N3 通道 B 手法：真实工具消息（反斜杠 md 载荷）→ 点击 →
  树展开/高亮/滚动到位/编辑器 Monaco 四证据。
源2（观测面源·E29-α）＝ blackbox 导出包 rendererProbe / moduleMatrix.M8 / WCH detail /
  meta.distMd5.idePanel 真值 + 活测前后 getSnapshot 双点采样（rendererProbe 活性对照）。

窗口标定（承 T9-N3 实测）：agent 响应窗 150s = 核首启 ~25s + 模型响应 30-90s + 渲染 ~5s
（上界合并）；点击后树链窗 15s = E21 实测秒级 ×10 余量；轮询 0.5s / 观测面采样 3s。

产出：evidence/T9N/e25/reverify_live.json + evidence/T9N/e25/export/blackbox_*/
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
OUT = Path(r'd:\eureka_agent\evidence\T9N\e25\reverify_live.json')
EXPORT_DIR = r'd:\eureka_agent\evidence\T9N\e25\export'
FNAME = 'e25b2_probe.md'
AGENT_WINDOW_S = 150
DOM_WINDOW_S = 15
POLL_S = 0.5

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
  const hit = links.find(el => /e25b2_probe/i.test(el.textContent || '') || /e25b2_probe/i.test(el.closest('[title]') ? el.closest('[title]').getAttribute('title') || '' : ''));
  if (!hit) return null;
  const tip = hit.closest('[title]');
  return { text: (hit.textContent || '').trim().slice(0, 140), title: tip ? tip.getAttribute('title') : null };
})()"""

CLICK_LINK_JS = """(() => {
  const links = Array.from(document.querySelectorAll('span[role=link]'));
  const hit = links.find(el => /e25b2_probe/i.test(el.textContent || '') || /e25b2_probe/i.test(el.closest('[title]') ? el.closest('[title]').getAttribute('title') || '' : ''));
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

# ---- E29-α 观测面探针（渲染层 api → 主进程快照真值）----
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
    const wch = (s.processBus || []).filter((p) => p.member === 'WCH').map((p) => p.detail || null);
    return {
      present: true,
      navPresent: !!document.querySelector('.agent-navbar'),
      bbNodes: document.querySelectorAll('[data-blackbox]').length,
      schemaVersion: s.meta && s.meta.schemaVersion,
      idePanelMd5: s.meta && s.meta.distMd5 && s.meta.distMd5.idePanel,
      blackboxMd5: s.meta && s.meta.distMd5 && s.meta.distMd5.blackbox,
      rp: rp ? { asOfMs: rp.asOfMs, visibility: rp.visibility, pulseAgeMs: rp.pulseAgeMs, lineState: rp.lineState,
                 longTaskCount: rp.longTaskCount, longTaskMaxMs: rp.longTaskMaxMs, blankSuspected: rp.blankSuspected,
                 reportAgeMs: rp.reportAgeMs } : null,
      m8, wch,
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

MSG = ('请用 edit 工具编辑文件 d:\\eureka_agent\\test_reports\\e25b2_probe.md：'
       '把全部内容替换为「E25b reverify probe v2」。该文件已存在，直接用 edit 即可，不要用其他工具。只做这一件事，不要做别的。')


def save(result):
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')


async def main():
    targets = requests.get(f'{CDP}/json/list', timeout=5).json()
    ws_url = next(t['webSocketDebuggerUrl'] for t in targets if t.get('type') == 'page' and '5173' in t.get('url', ''))
    result = {'ts': time.strftime('%Y-%m-%d %H:%M:%S'), 'verdict': None, 'phase': 'init'}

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

        # ---- ⓪ 观测面前置健全性（E29-α 第一轮教训：挂点缺席 → rendererProbe=null 假阴性）----
        result['phase'] = 'observability_precheck'
        pre = await ev(OBS_JS, timeout=60)
        result['obs_pre'] = pre
        save(result)
        if not pre or not pre.get('present'):
            result['verdict'] = 'FAIL_OBSERVABILITY_PRECONDITION'
            save(result)
            return 1

        # ---- ① reveal 前观测面基线 ----
        result['phase'] = 'baseline'
        result['obs_baseline'] = await ev(OBS_JS, timeout=60)
        save(result)

        # ---- ② 构造工具载荷（发消息令 agent edit 反斜杠路径文件）----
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

        # ---- ③ 等工具消息渲染出链接（agent 窗 150s）----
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

        # ---- ④ 点击 → DOM 三证据窗口（源1：行为源）----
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

        # DOM 收敛后再等 2s 让渲染层上报帧刷新（1Hz 节流），采 reveal 后观测面
        await asyncio.sleep(2.5)

        # ---- ⑤ reveal 后观测面采样（源2：观测面源·活测双点对照）----
        result['phase'] = 'obs_after'
        result['obs_after'] = await ev(OBS_JS, timeout=60)
        save(result)

        # ---- ⑥ 导出取证（真实导出包）----
        result['phase'] = 'export'
        Path(EXPORT_DIR).mkdir(parents=True, exist_ok=True)
        ex = await ev(EXPORT_JS + '(' + json.dumps(EXPORT_DIR) + ')', timeout=120)
        result['export'] = ex
        save(result)

        # ---- ⑦ 双源对照判定 ----
        result['phase'] = 'verdict'
        d = result['dom_final'] or {}
        dom_ok = bool(d.get('node') and d.get('selected') and d.get('inView') and d.get('editorPathMatch'))
        node_path = (d.get('nodePath') or '')
        normalized_ok = ('\\\\' not in node_path and node_path.lower().endswith(FNAME))
        ob = result['obs_after'] or {}
        rp = ob.get('rp') or {}
        obs_alive = bool(rp and isinstance(rp.get('pulseAgeMs'), int) and rp.get('reportAgeMs') is not None
                         and rp.get('reportAgeMs') < 4000)
        m8 = (ob.get('m8') or [{}])[0]
        m8_active = m8.get('state') in ('ACTIVE', 'IDLE')
        result['dual_source'] = {
            'dom_behavior_ok': dom_ok,
            'dom_node_path_normalized_posix': normalized_ok,
            'dom_node_path': node_path,
            'obs_renderer_alive': obs_alive,
            'obs_rp_pulseAgeMs': rp.get('pulseAgeMs'),
            'obs_rp_reportAgeMs': rp.get('reportAgeMs'),
            'obs_longTask_before': (result['obs_baseline'] or {}).get('rp', {}).get('longTaskCount') if (result['obs_baseline'] or {}).get('rp') else None,
            'obs_longTask_after': rp.get('longTaskCount'),
            'obs_m8_state': m8.get('state'),
            'obs_m8_sane': m8_active,
            'obs_idePanel_md5': ob.get('idePanelMd5'),
            'export_ok': bool(ex and ex.get('ok'))
        }
        ok = dom_ok and normalized_ok and obs_alive and m8_active and (ex or {}).get('ok')
        result['verdict'] = 'PASS' if ok else 'FAIL'
        save(result)
        print(json.dumps({'verdict': result['verdict'], 'dual_source': result['dual_source']},
                         ensure_ascii=False, indent=2))
        return 0 if ok else 1


sys.exit(asyncio.run(main()))
