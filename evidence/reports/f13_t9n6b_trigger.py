# -*- coding: utf-8 -*-
"""f13 T9-N6b 备选真实 reveal 触发 + 双源取证：程序化 requestJump（应用同实例）→ 树/编辑器 DOM + 观测面真值。

背景（已勘察，见 f13_t9n6b_live.json FAIL_NO_LINK_AFTER_AGENT + f13_t9n6b_inspect.py）：
  本回合 agent 的 edit 工具成功（文件已改），但工具名小写（'edit'）不匹配 Cherry 渲染枚举
  （AgentToolsType.Edit='Edit'）→ 走 UnknownToolRenderer（ArgsTable 泛表）→ ClickableFilePath
  未渲染 → 无 span[role=link]。属 Cherry 本体渲染面（非 eureka-blackbox 面，不在白名单）。
  故本器械以「取应用同实例模块8 store → requestJump(chat_ref 等价载荷)」程序化触发真实 reveal
  ——同一代码路径（store 收口 → 面板 reveal effect → reveal IPC → 树展开/高亮/编辑器打开）→
  五指标经真实渲染层上报链入快照/导出包（独立观测，非单测合成注入）。
"""
import asyncio, json, sys, time
from pathlib import Path
import requests, websockets

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
CDP = 'http://127.0.0.1:9333'
OUT = Path(r'd:\eureka_agent\evidence\T9N\e29\beta\t9n6b_live_trigger.json')
EXPORT_DIR = r'd:\eureka_agent\evidence\T9N\e29\beta\new_export3'
FNAME = 't9n6b_probe.md'
PROBE_PATH = 'd:\\eureka_agent\\test_reports\\t9n6b_probe.md'

TRIGGER_JS = r"""((probePath) => {
  return import('/@fs/D:/eureka_agent/modules/模块8_IDE协同面/dist/index.js').then((m) => {
    if (!m || !m.idePanelStore) return { ok: false, why: 'module8 store absent' };
    const before = m.ideActivityProbe.snapshot();
    m.idePanelStore.requestJump({ path: probePath, line: 1, source: 'chat_ref' });
    const after = m.ideActivityProbe.snapshot();
    return { ok: true, before, after, isHostActive: m.idePanelStore.isHostActive() };
  }).catch((e) => ({ ok: false, why: String(e).slice(0, 200) }));
})"""

EVIDENCE_JS = r"""((targetFileLower) => {
  const tree = document.querySelector('[data-testid=ide-panel-tree]');
  if (!tree) return { tree: false, panel: !!document.querySelector('[data-testid=ide-panel]') };
  let node = null;
  for (const el of tree.querySelectorAll('[data-path]')) {
    const p = (el.getAttribute('data-path') || '').toLowerCase();
    if (p.endsWith(targetFileLower)) { node = el; break; }
  }
  if (!node) return { tree: true, node: false };
  const wrapper = node.closest('.ant-tree-node-content-wrapper');
  const selected = !!(wrapper && wrapper.classList.contains('ant-tree-node-selected'));
  const toolbar = document.querySelector('[data-testid=ide-panel-editor-toolbar]');
  const editorPath = toolbar ? (toolbar.getAttribute('data-path') || '') : '';
  return { tree: true, node: true, nodePath: node.getAttribute('data-path'), selected,
           editorPath: toolbar ? toolbar.getAttribute('data-path') : null,
           editorPathMatch: editorPath.toLowerCase().endsWith(targetFileLower),
           ideMonaco: !!document.querySelector('.monaco-editor') };
})"""

OBS_JS = r"""(async () => {
  const bb = (window.api || {}).blackbox;
  if (!bb) return { present: false };
  const r = await bb.getSnapshot(); const s = r && r.snapshot; if (!s) return { present: true, why: 'no snapshot' };
  const rp = s.rendererProbe || null;
  return { present: true, rp, m8: (s.moduleMatrix.cells || []).filter(c => c.unitId === 'M8'),
           idePanelMd5: s.meta.distMd5.idePanel, blackboxMd5: s.meta.distMd5.blackbox, schemaVersion: s.meta.schemaVersion };
})()"""

EXPORT_JS = r"""(async (dir) => {
  const bb = (window.api || {}).blackbox;
  try { const r = await bb.exportDiagnostics(dir); return { ok: true, exportPath: r && r.exportPath }; }
  catch (e) { return { ok: false, why: String(e).slice(0, 160) }; }
})"""


async def main():
    targets = requests.get(f'{CDP}/json/list', timeout=5).json()
    ws_url = next(t['webSocketDebuggerUrl'] for t in targets if t.get('type') == 'page' and '5173' in t.get('url', ''))
    result = {'ts': time.strftime('%Y-%m-%d %H:%M:%S'), 'verdict': None, 'phase': 'init'}
    async with websockets.connect(ws_url, max_size=80 * 1024 * 1024) as ws:
        async def ev(expr, timeout=60):
            mid = int(time.time() * 1000) % 999999
            await ws.send(json.dumps({'id': mid, 'method': 'Runtime.evaluate',
                                      'params': {'expression': expr, 'returnByValue': True, 'awaitPromise': True}}))
            while True:
                m = json.loads(await asyncio.wait_for(ws.recv(), timeout + 15))
                if m.get('id') == mid:
                    det = m.get('result', {}).get('exceptionDetails')
                    if det: raise RuntimeError('JS: ' + json.dumps(det, ensure_ascii=False)[:300])
                    return m.get('result', {}).get('result', {}).get('value')

        result['obs_before'] = await ev(OBS_JS, timeout=60)
        result['phase'] = 'trigger'
        result['trigger'] = await ev(TRIGGER_JS + '(' + json.dumps(PROBE_PATH) + ')')
        OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')

        # 树/编辑器 DOM 证据窗
        deadline = time.time() + 15
        final = None
        polls = 0
        while time.time() < deadline:
            await asyncio.sleep(0.5)
            polls += 1
            snap = await ev(EVIDENCE_JS + '(' + json.dumps(FNAME) + ')')
            final = snap
            if snap.get('node') and snap.get('selected') and snap.get('editorPathMatch'):
                break
        result['dom_final'] = final
        result['dom_polls'] = polls

        await asyncio.sleep(3.0)  # 等 1Hz 上报帧刷新
        result['phase'] = 'obs_after'
        result['obs_after'] = await ev(OBS_JS, timeout=60)

        result['phase'] = 'export'
        Path(EXPORT_DIR).mkdir(parents=True, exist_ok=True)
        result['export'] = await ev(EXPORT_JS + '(' + json.dumps(EXPORT_DIR) + ')', timeout=120)

        rp = (result['obs_after'] or {}).get('rp') or {}
        m8 = ((result['obs_after'] or {}).get('m8') or [{}])[0]
        d = result['dom_final'] or {}
        five = {k: rp.get(k) for k in ['revealRequests', 'treeNodesLoaded', 'editorOpenCount', 'lastRevealPathTail', 'lastRevealSource']}
        result['verdict'] = 'PASS' if (
            d.get('node') and d.get('selected') and d.get('editorPathMatch')
            and isinstance(five['revealRequests'], int) and five['revealRequests'] >= 1
            and isinstance(five['editorOpenCount'], int) and five['editorOpenCount'] >= 1
            and (five['lastRevealPathTail'] or '').lower() == FNAME
            and (result['export'] or {}).get('ok')
        ) else 'FAIL'
        result['five'] = five
        result['dom_evidence'] = {'node': d.get('node'), 'selected': d.get('selected'), 'inView': d.get('inView'), 'editorPathMatch': d.get('editorPathMatch'), 'nodePath': d.get('nodePath')}
        result['m8_state'] = m8.get('state')
        OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
        print(json.dumps({'verdict': result['verdict'], 'trigger': result['trigger'], 'five': five,
                          'dom': result['dom_evidence'], 'm8': result['m8_state'], 'export': result['export']},
                         ensure_ascii=False, indent=2))
        return 0 if result['verdict'] == 'PASS' else 1


sys.exit(asyncio.run(main()))
