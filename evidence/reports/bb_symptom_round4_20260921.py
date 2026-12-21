# -*- coding: utf-8 -*-
"""批4三症状取证探针（MDLT；先红取证，不作结论——结论走红归因锚）。

症状① 事件流溢出框体 → 量 C 区容器 scrollHeight/clientHeight + 事件行 DOM 数
症状② D区部分格不通   → 面板 D 区各格 state/reason（title）+ snapshot cells
症状③ 待裁决恒 12     → 顶栏文本 + E 区文本

用法: python test_reports/bb_symptom_round4_20260921.py
（N4/N2 数据源取证已在本探针批 1 轮完成：12 条全为 2026-08/09 历史测试陈账）
"""
import asyncio
import json
import sys
import urllib.request

import websockets

CDP = "http://127.0.0.1:9333"

PROBE = r"""
(() => {
  const panel = document.querySelector('[data-blackbox="panel"]');
  if (!panel) return JSON.stringify({panel: false});
  const out = {panel: true};
  // C 区容器：找含 "C · EVENT FLOW" 标题的区（标题 div 的父级链）
  const titleEl = [...panel.querySelectorAll('div')].find(d => (d.textContent || '').startsWith('C · EVENT FLOW'));
  if (titleEl) {
    let box = titleEl.parentElement;      // C 区内容列（flex:1 minWidth:0）
    const outer = box.parentElement;      // C 区容器（height 307 padding 6 8）
    const seqSpans = [...box.querySelectorAll('span')].filter(s => /^#\d+$/.test((s.textContent || '').trim()));
    out.areaC = {
      outer: {clientH: outer.clientHeight, scrollH: outer.scrollHeight,
              overflow: getComputedStyle(outer).overflow,
              rectBottom: Math.round(outer.getBoundingClientRect().bottom)},
      box: {clientH: box.clientHeight, scrollH: box.scrollHeight,
            overflow: getComputedStyle(box).overflow},
      seqRowCount: seqSpans.length,
      lastSeq: seqSpans.length ? seqSpans[seqSpans.length - 1].textContent.trim() : null,
      panelRectBottom: Math.round(panel.getBoundingClientRect().bottom),
      panelClientH: panel.clientHeight
    };
  }
  // D 区格 title（"U0 ACTIVE..." 首行）
  out.areaD = [...panel.querySelectorAll('span')]
    .filter(s => /^U\d/.test(s.getAttribute('title') || ''))
    .map(s => (s.getAttribute('title') || '').split('\n')[0]);
  out.areaD_absent = [...panel.querySelectorAll('span')]
    .filter(s => /^(U5p|U7|M8|M9)/.test(s.getAttribute('title') || ''))
    .map(s => (s.getAttribute('title') || '').split('\n')[0]);
  // 顶栏 + E 区
  out.topbar = (panel.firstElementChild.textContent || '').replace(/\s+/g, ' ').trim();
  const eTitle = [...panel.querySelectorAll('div')].find(d => (d.textContent || '').startsWith('E · GATE'));
  out.areaE = eTitle ? (eTitle.parentElement.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 120) : null;
  return JSON.stringify(out);
})()
"""


async def main() -> int:
    targets = json.loads(urllib.request.urlopen(CDP + "/json", timeout=3).read().decode("utf-8"))
    page = next((t for t in targets if t.get("type") == "page"), None)
    if page is None:
        print("[ERROR] 无 CDP page target")
        return 1
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=8 * 1024 * 1024) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                                  "params": {"expression": PROBE, "returnByValue": True}}))
        while True:
            msg = json.loads(await ws.recv())
            if msg.get("id") == 1:
                val = msg.get("result", {}).get("result", {}).get("value")
                if val is None:
                    print("[ERROR] CDP 求值失败:", json.dumps(msg.get("result"), ensure_ascii=False))
                    return 1
                print(json.dumps(json.loads(val), ensure_ascii=False, indent=2))
                break
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
