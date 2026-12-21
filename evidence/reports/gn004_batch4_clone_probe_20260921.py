# -*- coding: utf-8 -*-
"""GN-004 批4补修独立复核器械：行高「压缩 vs 裁剪」克隆实验（一次性审查器械）。

在运行实例内把事件行克隆至 220 行，测原始首行行高（真修 = 恒 ~19px；压缩态 = 被压扁），
测后移除克隆节点还原 DOM。仅读 DOM + 瞬时克隆，不改任何产品代码。
用法: python test_reports/gn004_batch4_clone_probe_20260921.py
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
  const seqSpans = [...panel.querySelectorAll('span')].filter(s => /^#\d+$/.test((s.textContent || '').trim()));
  if (!seqSpans.length) { out.rows = 0; return JSON.stringify(out); }
  const rowOf = sp => sp.parentElement;
  const firstRow = rowOf(seqSpans[0]);
  const lastRow = rowOf(seqSpans[seqSpans.length - 1]);
  const clipper = lastRow.parentElement;
  const rectH = el => Math.round(el.getBoundingClientRect().height);
  const rowHs = seqSpans.map(s => rowOf(s).clientHeight);
  out.before = {
    rows: seqSpans.length,
    firstRowClientH: firstRow.clientHeight,
    firstRowRectH: rectH(firstRow),
    clipperClientH: clipper.clientHeight,
    clipperScrollH: clipper.scrollHeight,
    minRowClientH: Math.min.apply(null, rowHs),
    maxRowClientH: Math.max.apply(null, rowHs)
  };
  // 克隆实验：复制首个事件行直至 >= 220 行（瞬时），测行高，测后还原
  const added = [];
  const target = 220;
  let cur = seqSpans.length;
  while (cur < target) { const c = firstRow.cloneNode(true); clipper.appendChild(c); added.push(c); cur++; }
  const clonedHs = added.map(n => n.clientHeight);
  out.during_clone = {
    rows: seqSpans.length + added.length,
    origFirstRowClientH: firstRow.clientHeight,
    origFirstRowRectH: rectH(firstRow),
    clonedRowClientH_sample: clonedHs.slice(0, 3),
    clonedRowMin: Math.min.apply(null, clonedHs),
    clonedRowMax: Math.max.apply(null, clonedHs),
    clipperClientH: clipper.clientHeight,
    clipperScrollH: clipper.scrollHeight
  };
  added.forEach(n => n.remove());
  out.after_restore = {
    rows: seqSpans.length,
    firstRowClientH: firstRow.clientHeight,
    clipperScrollH: clipper.scrollHeight
  };
  const frozen = [...clipper.children].find(el => (el.textContent || '').indexOf('定格') >= 0);
  out.frozenRowClientH = frozen ? frozen.clientHeight : null;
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
