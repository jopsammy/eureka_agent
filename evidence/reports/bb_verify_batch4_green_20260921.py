# -*- coding: utf-8 -*-
"""批4修复复验探针（绿取证；逐层量，不预设旧探针的层级假设）。

修复① C 区：事件行(#seq) → 裁剪容器(flex:1 minHeight:0 overflow:hidden column flex-end)
           → 内容列 → C 区外容器(padding 6 8, overflow:hidden)
           绿判据：clipper.overflow==='hidden' 且 column+flex-end；
                  最后一行 rect.bottom <= 外容器 rect.bottom + 1；
                  外容器 overflow==='hidden'
           补修（SB-B，2026-09-21）：+ c4 行高未压缩（首个事件行 clientHeight>=18）
                        + c5 真溢出（clipper scrollH>clientH；行数不足以溢出则记 n/a）
修复② D 区：UNKNOWN 格 title span 内常驻 reasonLabel 小字（未自报/无真相面/...）

用法: python test_reports/bb_verify_batch4_green_20260921.py
（旧探针 bb_symptom_round4 在 FULL 面板下 titleEl 命中最外层容器致层级错位，
  outer clientH=16 即其证据；本探针按 #seq 事件行反查真实层级。）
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
  const out = {panel: true, when: new Date().toISOString()};
  const r = el => { const b = el.getBoundingClientRect();
    return {clientH: el.clientHeight, scrollH: el.scrollHeight,
            rectTop: Math.round(b.top), rectBottom: Math.round(b.bottom), h: Math.round(b.height)}; };
  const cs = el => { const s = getComputedStyle(el);
    return {overflow: s.overflow, display: s.display, flexDirection: s.flexDirection,
            justifyContent: s.justifyContent, flexGrow: s.flexGrow, minHeight: s.minHeight}; };

  // ---- C 区：以事件行 #seq span 为锚反查层级 ----
  const seqSpans = [...panel.querySelectorAll('span')].filter(s => /^#\d+$/.test((s.textContent || '').trim()));
  out.seqRowCount = seqSpans.length;
  out.lastSeq = seqSpans.length ? seqSpans[seqSpans.length - 1].textContent.trim() : null;
  if (seqSpans.length) {
    const firstRow = seqSpans[0].parentElement;                     // 首个事件行 div
    const lastRow = seqSpans[seqSpans.length - 1].parentElement;   // 事件行 div
    const clipper = lastRow.parentElement;                          // 尾贴裁剪容器(:264)
    const contentCol = clipper.parentElement;                       // 内容列(:257)
    const outerC = contentCol.parentElement;                        // C 区外容器(:255)
    out.firstRowH = firstRow.clientHeight;
    out.lastRowRectBottom = Math.round(lastRow.getBoundingClientRect().bottom);
    out.clipper = {...r(clipper), ...cs(clipper)};
    out.contentCol = {...r(contentCol), ...cs(contentCol)};
    out.outerC = {...r(outerC), ...cs(outerC)};
    // 补修（SB-B）：区分「压缩」与「裁剪」——仅测「末行在容器内」会恒真而漏判压缩态
    const needH = seqSpans.length * firstRow.clientHeight;          // 全行未压缩所需高
    out.rowsNeedPx = needH;
    const overflowed = out.clipper.scrollH > out.clipper.clientH;
    let c5;
    if (needH <= out.clipper.clientH) {
      c5 = 'n/a';   // 行数不足以溢出（rows×行高 <= 容器高），裁剪语义不适用
      out.c5_reason = 'rows(' + seqSpans.length + ')×' + firstRow.clientHeight + 'px=' + needH
        + ' <= clipper ' + out.clipper.clientH + 'px（不溢出）';
    } else if (overflowed) {
      c5 = true;
      out.c5_reason = 'scrollH ' + out.clipper.scrollH + ' > clientH ' + out.clipper.clientH;
    } else {
      // flex-end 下顶部溢出不计入 scrollHeight（Chrome 行为）→ 回落需高比较
      c5 = needH > out.clipper.clientH;
      out.c5_reason = 'scrollH==clientH（flex-end 顶部溢出）；需高 ' + needH + ' > clientH ' + out.clipper.clientH;
    }
    // 绿判据（JS 内机判，Python 侧仅打印原文）
    out.green = {
      c1_clipperHiddenColumnFlexEnd: out.clipper.overflow === 'hidden'
        && out.clipper.flexDirection === 'column'
        && /flex-end|^end$/.test(out.clipper.justifyContent),
      c2_lastRowWithinOuter: out.lastRowRectBottom <= out.outerC.rectBottom + 1,
      c3_outerHidden: out.outerC.overflow === 'hidden',
      c4_rowFullHeight: firstRow.clientHeight >= 18,
      c5_overflowOccurs: c5
    };
  }

  // ---- D 区：title span（格容器）文本含 reasonLabel ----
  out.areaD = [...panel.querySelectorAll('span')]
    .filter(s => /^(U\d|U5p|M\d)/.test(s.getAttribute('title') || ''))
    .map(s => ({t: (s.getAttribute('title') || '').split('\n')[0],
                txt: (s.textContent || '').replace(/\s+/g, ' ').trim()}));
  out.labels = {};
  for (const w of ['未自报', '无真相面', '探针未跑', '字段缺', '探针自败']) {
    out.labels[w] = [...panel.querySelectorAll('span')]
      .filter(s => (s.textContent || '').trim() === w).length;
  }

  out.topbar = (panel.firstElementChild.textContent || '').replace(/\s+/g, ' ').trim();
  return JSON.stringify(out);
})()
"""


async def main() -> int:
    targets = json.loads(urllib.request.urlopen(CDP + "/json", timeout=3).read().decode("utf-8"))
    page = next((t for t in targets if t.get("type") == "page" and "5173" in t.get("url", "")), None)
    if page is None:
        print("[ERROR] 无 5173 page target")
        return 1
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=8 * 1024 * 1024) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                                  "params": {"expression": PROBE, "awaitPromise": True, "returnByValue": True}}))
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
