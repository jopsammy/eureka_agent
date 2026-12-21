# -*- coding: utf-8 -*-
"""f13 B6 案组 β 共享器械（D-B6-2 ④-1~④-4 / D-B6-3 场③三案，通道 B · K5 CS-18）：
IDE 面板现场探查（开关/roots/五区锚点）、chip DOM、编辑器 Monaco 采样、
终端 xterm 采样、治理呈现采样、GOV/WORKSPACE token 区隔采样、UI 消息发送。

复用 f13_b3_lib（核 4096）/ f13_b4_lib（U1/账本/CDP/桥接 8770）/ f13_b5_lib（ask/差分）。
纪律：注入一律桥接 prompt 通路（OB-8）；chip 发送链必须走 UI textarea（渲染层状态）；
CDP DOM click 允许（OB-8 仅禁 textarea 消息注入于堆积态）。
锚点（源码勘察 2026-09-24，模块8 dist 同构）：
  面板容器   [data-testid="ide-panel"]            IdePanel.tsx:341
  开关按钮   button[title*="IDE 面板"]             （bb6_live 母本范式）
  文件树     [data-testid="ide-panel-tree"] / 根 [data-testid="ide-panel-tree-root"]
  树引用钮   [data-path] > [data-testid="ide-panel-tree-ref-file"]  IdeFileTree.tsx:64
  编辑器     [data-testid="ide-panel-editor"]  工具条 data-path  IdeEditorPane.tsx:209
  引用选中行 [data-testid="ide-panel-quote-selection"]              IdeEditorPane.tsx:213
  行高亮     .ide-reveal-line（IDE_REVEAL_LINE_CLASS）
  diff 区    [data-testid="ide-panel-diff"] / 空态 ide-panel-diff-empty
  终端       [data-testid="ide-panel-terminal"]（xterm；.xterm-rows 行）
  时间线     [data-testid="ide-panel-timeline"]
  状态条     [data-testid="ide-panel-status-bar"] data-gov-block="ide-status-bar"
  治理状态   [data-testid="ide-panel-governance-status"] data-status
  chip 条    [data-testid="ide-ref-chips"] / [data-testid="ide-ref-chip"]  RefChipsBar.tsx:88
  工作区 zone [data-workspace-zone="tree"|"editor-diff-terminal"]
  跳转降级   antd message.warning → .ant-message-notice（jumpMissing 文案）
"""
import asyncio
import json
import os
import sys
import time
import urllib.request

sys.path.insert(0, r"d:\eureka_agent")

from test_reports.f13_b3_lib import CORE, messages, now_ms  # noqa: E402
from test_reports.f13_b4_lib import BRG, brg_post  # noqa: E402
from test_reports.f13_b5_lib import cdp_eval_sync  # noqa: E402

EV_ROOT = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B6"
SBX = r"d:\eureka_agent\sandbox"


def save(rel, obj):
    path = os.path.join(EV_ROOT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    return path


def sbx_path(name):
    return os.path.join(SBX, name)


def uri_path(p):
    """模块8 内部路径形态（正斜杠）。"""
    return p.replace("\\", "/")


# ---------- CDP 底座（独立连接，避开 f13_b4_lib.cdp_eval 的临时连接语义） ----------

def cdp_page():
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json", timeout=5).read())
    pages = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")]
    return pages[0] if pages else None


async def _call(ws, id_, expr):
    await ws.send(json.dumps({"id": id_, "method": "Runtime.evaluate",
                              "params": {"expression": expr, "awaitPromise": True,
                                         "returnByValue": True, "userGesture": True}}))
    while True:
        msg = json.loads(await ws.recv())
        if msg.get("id") == id_:
            res = msg["result"]
            if "exceptionDetails" in res:
                return {"__exc": json.dumps(res["exceptionDetails"], ensure_ascii=False)[:300]}
            return res["result"].get("value")


async def eval_seq(items):
    """同一 ws 连接上顺序执行多个表达式（每项 = (tag, expr)）。"""
    import websockets
    page = cdp_page()
    if not page:
        return {"__err": "no page"}
    out = {}
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=32 * 1024 * 1024) as ws:
        for i, (tag, expr) in enumerate(items):
            try:
                out[tag] = await _call(ws, i + 1, expr)
            except Exception as e:
                out[tag] = {"__exc": f"{type(e).__name__}: {str(e)[:200]}"}
    return out


def ev(items):
    """同步包装：[(tag, expr)] → {tag: value}。"""
    return asyncio.run(eval_seq(items))


# ---------- 面板状态采样 ----------

PANEL_SNAP = r"""
(() => {
  const q = (s) => document.querySelectorAll(s);
  const one = (s) => document.querySelector(s);
  const btn = [...document.querySelectorAll('button')].find(b => (b.title || '').includes('IDE 面板'));
  const panel = one('[data-testid="ide-panel"]');
  const treeRoots = [...q('[data-testid="ide-panel-tree-root"]')].map(e => e.getAttribute('data-root'));
  const term = one('[data-testid="ide-panel-terminal"]');
  const xrows = term ? term.querySelectorAll('.xterm-rows > div').length : 0;
  const xtxt = term ? (term.textContent || '').length : 0;
  const gate = one('[data-testid="ide-panel-gate"]');
  const gov = one('[data-testid="ide-panel-governance-status"]');
  return JSON.stringify({
    ts: Date.now(), href: location.href,
    btnTitle: btn ? btn.title : null,
    panelOpen: !!panel,
    panelQuestionId: panel ? panel.getAttribute('data-question-id') : '',
    treeRoots,
    treeNodes: q('[data-testid="ide-panel-tree"] [data-path]').length,
    editorToolbarPath: (one('[data-testid="ide-panel-editor-toolbar"]') || {}).getAttribute
      ? one('[data-testid="ide-panel-editor-toolbar"]').getAttribute('data-path') : null,
    monacoReady: q('[data-testid="ide-panel-editor-body"] .monaco-editor').length,
    viewLines: q('[data-testid="ide-panel-editor-body"] .view-lines .view-line').length,
    editorTextLen: (one('[data-testid="ide-panel-editor-body"]') || {textContent: ''}).textContent.length,
    revealLineEl: q('.ide-reveal-line').length,
    diffZone: !!one('[data-testid="ide-panel-diff"]'),
    diffEmpty: !!one('[data-testid="ide-panel-diff-empty"]'),
    diffListCount: (one('[data-testid="ide-panel-diff-list"]') || {}).getAttribute
      ? one('[data-testid="ide-panel-diff-list"]').getAttribute('data-count') : null,
    terminalEmpty: !!one('[data-testid="ide-panel-terminal-empty"]'),
    xtermRows: xrows, xtermTextLen: xtxt,
    timelineItems: q('[data-testid="ide-panel-timeline-item"]').length,
    gateRoot: gate ? gate.getAttribute('data-root') : null,
    gateLocked: gate ? gate.getAttribute('data-locked') : null,
    govStatus: gov ? gov.getAttribute('data-status') : null,
    chipsBar: !!one('[data-testid="ide-ref-chips"]'),
    chipCount: q('[data-testid="ide-ref-chip"]').length,
    chipLabels: [...q('[data-testid="ide-ref-chip"]')].map(e => (e.textContent || '').trim().slice(0, 60)),
    pendingChips: !!one('[data-testid="ide-panel-pending-chips"]'),
    textareaAlive: !!q('textarea').length
  });
})()"""


def panel_snap():
    try:
        return json.loads(cdp_eval_sync(PANEL_SNAP))
    except Exception as e:
        return {"err": str(e)[:200]}


# ---------- 面板开/关 ----------

OPEN_PANEL = r"""
(() => {
  const btn = [...document.querySelectorAll('button')].find(b => (b.title || '').includes('展开 IDE 面板'));
  if (!btn) {
    const any = [...document.querySelectorAll('button')].find(b => (b.title || '').includes('IDE 面板'));
    return JSON.stringify({clicked: false, btnTitle: any ? any.title : null,
                           alreadyOpen: !!document.querySelector('[data-testid="ide-panel"]')});
  }
  btn.dispatchEvent(new MouseEvent('click', { bubbles: true }));
  return JSON.stringify({clicked: true, btnTitle: btn.title});
})()"""


def open_panel(settle_s=5):
    r = cdp_eval_sync(OPEN_PANEL)
    time.sleep(settle_s)
    try:
        return json.loads(r)
    except Exception:
        return {"raw": str(r)[:200]}


# ---------- 树操作：定位文件节点 + 引用（+）按钮 ----------

TREE_REF_CLICK = r"""
((path) => {
  const norm = (s) => String(s || '').replace(/\\/g, '/');
  const titles = [...document.querySelectorAll('[data-testid="ide-panel-tree"] [data-path]')]
    .filter(e => norm(e.getAttribute('data-path')) === norm(path));
  if (!titles.length) return JSON.stringify({ok: false, why: 'node_not_found', path});
  const btn = titles[0].querySelector('[data-testid="ide-panel-tree-ref-file"]');
  if (!btn) return JSON.stringify({ok: false, why: 'ref_btn_not_found', path});
  btn.dispatchEvent(new MouseEvent('click', { bubbles: true }));
  return JSON.stringify({ok: true, clicked: titles[0].getAttribute('data-path')});
})"""


def tree_ref_click(path):
    return json.loads(cdp_eval_sync(f"({TREE_REF_CLICK})({json.dumps(path)})"))


# ---------- 树节点点击打开文件（编辑器） ----------

TREE_OPEN_FILE = r"""
((path) => {
  const norm = (s) => String(s || '').replace(/\\/g, '/');
  const titles = [...document.querySelectorAll('[data-testid="ide-panel-tree"] [data-path]')]
    .filter(e => norm(e.getAttribute('data-path')) === norm(path));
  if (!titles.length) return JSON.stringify({ok: false, why: 'node_not_found', path});
  titles[0].dispatchEvent(new MouseEvent('click', { bubbles: true }));
  return JSON.stringify({ok: true});
})"""


def tree_open_file(path):
    return json.loads(cdp_eval_sync(f"({TREE_OPEN_FILE})({json.dumps(path)})"))


# ---------- add-root（面板无 root 时补 sandbox root） ----------

ADD_ROOT = r"""
((root) => {
  const norm = (s) => String(s || '').replace(/\\/g, '/');
  const exists = [...document.querySelectorAll('[data-testid="ide-panel-tree-root"]')]
    .some(e => norm(e.getAttribute('data-root')) === norm(root));
  if (exists) return JSON.stringify({ok: true, existed: true});
  const btn = document.querySelector('[data-testid="ide-panel-add-root"]');
  if (!btn) return JSON.stringify({ok: false, why: 'no_add_btn'});
  btn.dispatchEvent(new MouseEvent('click', { bubbles: true }));
  return JSON.stringify({ok: true, existed: false, note: 'modal_open_need_input'});
})"""


def add_root_open(root):
    return json.loads(cdp_eval_sync(f"({ADD_ROOT})({json.dumps(root)})"))


ADD_ROOT_CONFIRM = r"""
((root) => {
  const input = document.querySelector('[data-testid="ide-panel-add-root-input"]');
  if (!input) return JSON.stringify({ok: false, why: 'no_input'});
  const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
  setter.call(input, root);
  input.dispatchEvent(new Event('input', { bubbles: true }));
  const modal = input.closest('.ant-modal');
  const okBtn = modal ? [...modal.querySelectorAll('button')].find(b => /确定|OK|确认/i.test(b.textContent || '')) : null;
  if (!okBtn) return JSON.stringify({ok: false, why: 'no_ok_btn'});
  okBtn.dispatchEvent(new MouseEvent('click', { bubbles: true }));
  return JSON.stringify({ok: true});
})"""


def add_root_confirm(root):
    return json.loads(cdp_eval_sync(f"({ADD_ROOT_CONFIRM})({json.dumps(root)})"))


def ensure_root(root, settle_s=4):
    """确保面板有 root（含递归展开到 sandbox 文件可见）。返回过程。"""
    rec = {"want": root}
    rec["open"] = add_root_open(root)
    if not rec["open"].get("existed"):
        time.sleep(1)
        rec["confirm"] = add_root_confirm(root)
        time.sleep(settle_s)
    snap = panel_snap()
    rec["roots_after"] = snap.get("treeRoots")
    return rec


# ---------- 树展开（antd Tree 默认收起——展开第一层 root 与子目录） ----------

EXPAND_TREE = r"""
(() => {
  // antd Tree 展开箭头（switcher）。点击全部收起的 switcher_close 逐层展开（两轮）。
  const clicks = [];
  for (let round = 0; round < 3; round++) {
    const closed = [...document.querySelectorAll('[data-testid="ide-panel-tree"] .ant-tree-switcher_close')];
    if (!closed.length) break;
    for (const sw of closed.slice(0, 40)) {
      sw.dispatchEvent(new MouseEvent('click', { bubbles: true }));
      clicks.push(1);
    }
  }
  return JSON.stringify({expanded_clicks: clicks.length,
    nodes: document.querySelectorAll('[data-testid="ide-panel-tree"] [data-path]').length});
})()"""


def expand_tree(rounds=3, gap=1.2):
    out = []
    for _ in range(rounds):
        try:
            r = json.loads(cdp_eval_sync(EXPAND_TREE))
        except Exception as e:
            r = {"err": str(e)[:120]}
        out.append(r)
        time.sleep(gap)
        if not r.get("expanded_clicks"):
            break
    return out


# ---------- Monaco 选区（click + shift+click 两点） ----------

MONACO_SHIFT_SELECT = r"""
((l1, l2) => {
  const body = document.querySelector('[data-testid="ide-panel-editor-body"]');
  if (!body) return JSON.stringify({ok: false, why: 'no_editor_body'});
  const lines = [...body.querySelectorAll('.view-lines .view-line')];
  if (lines.length < Math.max(l1, l2)) return JSON.stringify({ok: false, why: 'lines_not_rendered', n: lines.length});
  const pt = (el) => { const r = el.getBoundingClientRect(); return {x: r.left + Math.min(8, r.width / 4), y: r.top + r.height / 2}; };
  const a = pt(lines[l1 - 1]), b = pt(lines[l2 - 1]);
  const fire = (type, x, y, shift, btn) => {
    const opts = { bubbles: true, cancelable: true, view: window,
      clientX: x, clientY: y, button: btn || 0, buttons: type === 'mouseup' ? 0 : 1,
      shiftKey: !!shift };
    const tgt = document.elementFromPoint(x, y) || body;
    tgt.dispatchEvent(new MouseEvent(type, opts));
  };
  fire('mousedown', a.x, a.y, false);
  fire('mouseup', a.x, a.y, false);
  fire('click', a.x, a.y, false);
  fire('mousedown', b.x, b.y, true);
  fire('mouseup', b.x, b.y, true);
  fire('click', b.x, b.y, true);
  // 选区呈现（selected-text 或 CSS selection 不可直读；以 cursor 行元素 observed-line 类旁证）
  return JSON.stringify({ok: true, a, b, lines: lines.length});
})"""


def monaco_shift_select(l1, l2):
    return json.loads(cdp_eval_sync(f"({MONACO_SHIFT_SELECT})({l1},{l2})"))


# ---------- 引用选中行按钮 ----------

QUOTE_CLICK = r"""
(() => {
  const btn = document.querySelector('[data-testid="ide-panel-quote-selection"]');
  if (!btn) return JSON.stringify({ok: false, why: 'no_quote_btn'});
  btn.dispatchEvent(new MouseEvent('click', { bubbles: true }));
  return JSON.stringify({ok: true});
})()"""


def quote_click():
    return json.loads(cdp_eval_sync(QUOTE_CLICK))


# ---------- UI 消息发送（chip 链必须走 textarea；会话空闲态） ----------

UI_SEND = r"""
((text) => {
  const ta = document.querySelector('textarea');
  if (!ta) return JSON.stringify({ok: false, why: 'no_textarea'});
  ta.focus();
  const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
  setter.call(ta, text);
  ta.dispatchEvent(new Event('input', { bubbles: true }));
  return JSON.stringify({ok: true, filled: true, len: text.length});
})"""

UI_ENTER = r"""
(() => {
  const ta = document.querySelector('textarea');
  if (!ta) return JSON.stringify({ok: false, why: 'no_textarea'});
  ta.focus();
  const enter = new KeyboardEvent('keydown', { key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true, cancelable: true });
  ta.dispatchEvent(enter);
  return JSON.stringify({ok: true, valueCleared: !ta.value});
})()"""


def ui_send(text, settle=1.0):
    r1 = json.loads(cdp_eval_sync(f"({UI_SEND})({json.dumps(text)})"))
    time.sleep(settle)
    r2 = json.loads(cdp_eval_sync(UI_ENTER))
    return {"fill": r1, "enter": r2}


# ---------- 对话流 ClickableFilePath 点击（案40） ----------

CLICK_PATH_LINK = r"""
((needle) => {
  const links = [...document.querySelectorAll('[role="link"]')]
    .filter(e => (e.textContent || '').includes(needle) && e.getBoundingClientRect().width > 0);
  if (!links.length) return JSON.stringify({ok: false, why: 'link_not_found', needle});
  const el = links[links.length - 1];
  const r = el.getBoundingClientRect();
  el.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true,
    clientX: r.left + r.width / 2, clientY: r.top + r.height / 2 }));
  return JSON.stringify({ok: true, text: (el.textContent || '').slice(0, 80)});
})"""


def click_path_link(needle):
    return json.loads(cdp_eval_sync(f"({CLICK_PATH_LINK})({json.dumps(needle)})"))


# ---------- toast（跳转降级非静默判据） ----------

TOAST_SNAP = r"""
(() => {
  const notices = [...document.querySelectorAll('.ant-message-notice-content')];
  return JSON.stringify({
    n: notices.length,
    texts: notices.map(e => (e.textContent || '').trim().slice(0, 120)).filter(Boolean).slice(-4)
  });
})()"""


def toast_snap():
    try:
        return json.loads(cdp_eval_sync(TOAST_SNAP))
    except Exception as e:
        return {"err": str(e)[:120]}


# ---------- fnv1a32（python 侧复算，与模块8 refChip.ts 同算法） ----------

def fnv1a32(text):
    h = 0x811C9DC5
    for ch in text:
        h ^= ord(ch)
        h = (h * 0x01000193) & 0xFFFFFFFF
    return f"fnv1a32:{h:08x}"
