# -*- coding: utf-8 -*-
"""f13 B6 案40 · ④-3 对话流→IDE 跳转（含断链降级）（D-B6-2，CS-18/E5）。
判据①正确打开文件与行范围（等值：面板打开态）；②断链降级非静默（结构：降级提示可见）。
实机发现（r1）：对话流跳转入口生产不可达——①read/edit/write 工具卡路径 chip 因核参数名
camelCase（filePath）↔ 渲染层 snake_case（file_path）失配不渲染（ReadTool.tsx:62/74）；
②正文 inline code 路径在 Windows 被 CodeBlock !isWin 分支显式跳过（CodeBlock.tsx:72）。
→ 本探针 = 入口扫描两轮 + 对照面（E19 搜索命中点击 → requestJump → reveal，验证
跳转协议链本身），区分「入口缺陷」vs「跳转链全断」。
用法：python f13_b6_case40.py r1|r2|contrast
证据 → evidence/B6/case40_chat_jump/
"""
import json
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b5_lib import cdp_eval_sync  # noqa: E402
from test_reports.f13_b6_lib import panel_snap, save, toast_snap  # noqa: E402

CHAT_LINK_SCAN = r"""
(() => {
  const links = [...document.querySelectorAll('[role="link"]')]
    .filter(e => e.getBoundingClientRect().width > 0);
  const chatRoot = document.querySelector('#root');
  const allPathLeaves = [...document.querySelectorAll('span,code')]
    .filter(e => e.children.length === 0 && /STARTUP\.md|b6_case/i.test(e.textContent || ''));
  // 展开全部折叠工具卡（两级）后复扫
  const headers = [...document.querySelectorAll('.ant-collapse-header')];
  for (const h of headers) h.dispatchEvent(new MouseEvent('click', {bubbles: true}));
  return JSON.stringify({
    roleLinks: links.length,
    linkTexts: links.map(e => (e.textContent || '').trim().slice(0, 40)).slice(-5),
    pathLeaves: allPathLeaves.length,
    pathLeafClickable: allPathLeaves.some(e => e.closest('[role="link"]') !== null),
    collapseHeaders: headers.length,
    isWin: true
  });
})()"""


def scan(run):
    rec = {"run": run, "ts": time.strftime("%H:%M:%S")}
    try:
        rec["scan_raw"] = json.loads(cdp_eval_sync(CHAT_LINK_SCAN))
    except Exception as e:
        rec["scan_raw"] = {"err": str(e)[:150]}
    time.sleep(1)
    # 展开后再扫一次（click 展开后 label 若渲染会出现）
    try:
        rec["scan_after_expand"] = json.loads(cdp_eval_sync(
            r"""JSON.stringify({
  roleLinks: [...document.querySelectorAll('[role="link"]')].filter(e => e.getBoundingClientRect().width > 0).length,
  startupClickableLeaves: [...document.querySelectorAll('span,code')]
    .filter(e => e.children.length === 0 && /STARTUP\.md/.test(e.textContent || '') && e.closest('[role="link"]')).length
})"""))
    except Exception as e:
        rec["scan_after_expand"] = {"err": str(e)[:150]}
    rec["verdict_entry"] = ("红：对话流跳转入口不可达"
                            if rec["scan_after_expand"].get("roleLinks") == 0
                            else "入口存在（需复验）")
    path = save(f"case40_chat_jump/{run}_entry_scan.json", rec)
    print(json.dumps(rec, ensure_ascii=False, indent=1))
    print("saved:", path)


SEARCH_FILL = r"""
((q) => {
  const input = document.querySelector('[data-testid="ide-panel-search-input"]');
  if (!input) return JSON.stringify({ok: false, why: 'no_search_input'});
  const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
  setter.call(input, q);
  input.dispatchEvent(new Event('input', {bubbles: true}));
  input.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true, cancelable: true}));
  return JSON.stringify({ok: true});
})"""


def contrast():
    """对照面：E19 搜索命中点击 → requestJump → reveal → 面板打开+行高亮。"""
    rec = {"mode": "contrast", "ts": time.strftime("%H:%M:%S")}
    rec["search_fill"] = json.loads(cdp_eval_sync(f"({SEARCH_FILL})({json.dumps('B6C39-L2-alpha')})"))
    # 等搜索结果（rg 子进程）
    hit = None
    for _ in range(15):
        time.sleep(1.5)
        try:
            st = json.loads(cdp_eval_sync(r"""JSON.stringify({
  hits: [...document.querySelectorAll('[data-testid="ide-panel-search-hit"]')].map(e => (e.textContent || '').trim().slice(0, 80)),
  truncated: !!document.querySelector('[data-testid="ide-panel-search-truncated"]')
})"""))
        except Exception as e:
            st = {"err": str(e)[:120]}
        if st.get("hits"):
            hit = st
            break
    rec["search_results"] = hit
    if hit and hit.get("hits"):
        # 点击第一个命中 → onJump → requestJump
        click = None
        try:
            click = json.loads(cdp_eval_sync(r"""
(() => {
  const h = document.querySelector('[data-testid="ide-panel-search-hit"]');
  if (!h) return JSON.stringify({ok: false});
  const r = h.getBoundingClientRect();
  h.dispatchEvent(new MouseEvent('click', {bubbles: true, cancelable: true, clientX: r.left + r.width/2, clientY: r.top + r.height/2}));
  return JSON.stringify({ok: true, text: (h.textContent || '').slice(0, 60)});
})()"""))
        except Exception as e:
            click = {"err": str(e)[:120]}
        rec["hit_click"] = click
        time.sleep(4)
        snap = panel_snap()
        rec["panel_after_jump"] = {k: snap.get(k) for k in
                                   ("panelOpen", "editorToolbarPath", "monacoReady", "viewLines",
                                    "revealLineEl", "gateLocked")}
        rec["toast_after_jump"] = toast_snap()
        rec["judgement"] = {
            "jump_chain_ok": (snap.get("editorToolbarPath") or "").endswith("b6_case39_lineref.txt"),
            "reveal_highlight": snap.get("revealLineEl", 0) > 0,
            "note": "reveal 行高亮依赖 Monaco 挂载（当前 Monaco 零资源请求——编辑器面缺陷另登记）",
        }
    path = save("case40_chat_jump/contrast_search_jump.json", rec)
    print(json.dumps(rec, ensure_ascii=False, indent=1))
    print("saved:", path)


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "r1"
    if mode == "contrast":
        contrast()
    else:
        scan(mode)
