# -*- coding: utf-8 -*-
"""f13 T9-N3 E25 通道B 活测 v2：构造真实工具消息 → 点击对话流文件链接 → DOM 三证据。

与 v1 差异：历史会话无工具消息 → 现场构造（发消息让 agent edit 一个 md 文件——
file_path 载荷即 ClickableFilePath 的真实数据源，Windows 反斜杠形态 = 人类世界线）。

窗口标定：
  - agent 响应窗 150s = 核首启 ~25s（STARTUP.md F11-C 实测）+ 模型响应 30-90s
    （deepseek-flash 同工程前序活测实测档）+ 工具执行渲染 ~5s，取上界合并；
  - 点击后树链窗 15s = E21 实测秒级 ×10 余量；轮询均 0.5s。
产出：evidence/T9N/e25/live_chat_ref_reveal.json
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
OUT = Path(r'd:\eureka_agent\evidence\T9N\e25\live_chat_ref_reveal.json')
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
  const hit = links.find(el => /e25_live_probe/i.test(el.textContent || '') || /e25_live_probe/i.test(el.closest('[title]') ? el.closest('[title]').getAttribute('title') || '' : ''));
  if (!hit) return null;
  const tip = hit.closest('[title]');
  return { text: (hit.textContent || '').trim().slice(0, 120), title: tip ? tip.getAttribute('title') : null };
})()"""

CLICK_LINK_JS = """(() => {
  const links = Array.from(document.querySelectorAll('span[role=link]'));
  const hit = links.find(el => /e25_live_probe/i.test(el.textContent || '') || /e25_live_probe/i.test(el.closest('[title]') ? el.closest('[title]').getAttribute('title') || '' : ''));
  if (!hit) return { clicked: false };
  hit.click();
  return { clicked: true, at: Date.now(), text: (hit.textContent || '').trim().slice(0, 120) };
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

MSG = '请用 edit 工具编辑文件 d:\\eureka_agent\\test_reports\\e25_live_probe.md：把内容写为「E25 live probe」（文件不存在就创建）。只做这一件事，不要做别的。'


async def main():
    targets = requests.get(f'{CDP}/json/list', timeout=5).json()
    ws_url = next(t['webSocketDebuggerUrl'] for t in targets if t.get('type') == 'page' and '5173' in t.get('url', ''))
    result = {'ts': time.strftime('%Y-%m-%d %H:%M:%S'), 'verdict': None}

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

        # ---- ① 发消息（构造工具调用 → ClickableFilePath 数据源）----
        sent = await ev(SEND_JS + '(' + json.dumps(MSG) + ')')
        result['send_typed'] = sent
        if not sent.get('ok'):
            result['verdict'] = 'FAIL_TYPE'
            OUT.parent.mkdir(parents=True, exist_ok=True)
            OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 1
        await asyncio.sleep(1.2)
        sent = await ev(SEND_CLICK_JS)
        result['send'] = sent
        if not sent.get('ok'):
            result['verdict'] = 'FAIL_SEND'
            OUT.parent.mkdir(parents=True, exist_ok=True)
            OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 1

        # ---- ② 等工具消息渲染出链接（agent 窗 150s）----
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
            OUT.parent.mkdir(parents=True, exist_ok=True)
            OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 1

        raw_title = (link_payload.get('title') or link_payload.get('text') or '').strip()
        # DOM 面只有文件名（antd Tooltip 不落 DOM title 属性）——断言锚 = 文件名小写
        fname_lower = 'e25_live_probe.md'
        result['link_payload_raw'] = link_payload
        result['payload_anchor'] = fname_lower

        # ---- ③ 真实点击 → 三证据窗口 ----
        ck = await ev(CLICK_LINK_JS)
        result['click'] = ck
        deadline = time.time() + DOM_WINDOW_S
        final = None
        poll_log = []
        while time.time() < deadline:
            await asyncio.sleep(POLL_S)
            snap = await ev(EVIDENCE_JS + '(' + json.dumps(fname_lower) + ')')
            poll_log.append(snap)
            # 收敛 = 四证据齐（node+selected+inView+editorPathMatch）；早停于 node+selected
            # 会在布局/scrollTo 未完成时给出假 inView=false
            if snap.get('node') and snap.get('selected') and snap.get('inView') and snap.get('editorPathMatch'):
                final = snap
                break
            final = snap
        if final is None:
            final = poll_log[-1] if poll_log else None
        result['final'] = final
        result['dom_polls'] = len(poll_log)

        ok = bool(final and final.get('node') and final.get('selected') and final.get('inView')
                  and final.get('editorPathMatch'))
        result['verdict'] = 'PASS' if ok else 'FAIL'

        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
        print(json.dumps({k: result.get(k) for k in ('verdict', 'send', 'agent_polls', 'link_payload_raw',
                                                     'payload_has_backslash', 'final', 'dom_polls')},
                         ensure_ascii=False, indent=2))
        return 0 if ok else 1


sys.exit(asyncio.run(main()))
