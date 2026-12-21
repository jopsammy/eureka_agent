# -*- coding: utf-8 -*-
"""批4症状③复验探针（48h 新鲜窗口过滤 · 红绿对照取证）。

修复③ 顶栏「待裁决 N」恒 12（陈账顶成）→ 消费侧新鲜窗口过滤：
  - 红基线（修复前，前轮已实证）：顶栏含「待裁决 12」
  - 绿判据（本探针机判）：
      G1 顶栏不含「待裁决」字样（新鲜数 0 → 不显示，BlackboxPanel.tsx:228 pendingCount>0 才渲染）
      G2 E 区「E · GATE / HUMAN」extra 显示 待裁决 0 或 —
  - 红侧事实对照（同一探针运行内取）：Python 直拉 8770 N4 账本原文——
    账本侧陈账条数仍在（未动 u0/契约/账本），但面板不再被顶起。
    「账本 pendingCount（若无过滤将显示的数）」vs「面板实际显示」即红绿对照。

用法: python test_reports/bb_verify_batch4_stale_20260921.py
（CDP 连法照抄 bb_verify_batch4_green_20260921.py：127.0.0.1:9333 找 5173 page）

⚠️ 生效前提（2026-09-21 实测定标）：本修复落在 orchestrator（buildGovernance）——它由
cherry 主进程内联加载（electron.vite.config.ts main 段 alias @eureka/blackbox →
dist/index.js；dev bundle 在启动时内联）。dist 重建只触发渲染层 vite 热更（前批①②
UI 修复的路径），主进程不重启则 snapshot.governance.pendingCount 仍出自旧 bundle
（实证：out/main/index.js 含 payload_shape_mismatch 但无 172800000）。跑本探针前
须重启 cherry dev（electron-vite dev 重建主进程）。
"""
import asyncio
import json
import sys
import time
import urllib.request
from datetime import datetime

import websockets

CDP = "http://127.0.0.1:9333"
N4 = "http://127.0.0.1:8770/api/blackbox/pending"
FRESH_WINDOW_MS = 48 * 60 * 60 * 1000

PROBE = r"""
(() => {
  const panel = document.querySelector('[data-blackbox="panel"]');
  if (!panel) return JSON.stringify({panel: false});
  const topbar = (panel.firstElementChild.textContent || '').replace(/\s+/g, ' ').trim();
  // 全面板含「待裁决」的元素（顶栏 span + E 区标题 extra）；取叶子优先，避免祖先容器混入
  const all = [...panel.querySelectorAll('*')].filter(el => (el.textContent || '').includes('待裁决'));
  const leaves = all.filter(el => el.children.length === 0);
  const holders = (leaves.length ? leaves : all).map(el => (el.textContent || '').replace(/\s+/g, ' ').trim());
  const areaE = [...panel.querySelectorAll('*')]
    .map(el => (el.children.length === 0 ? (el.textContent || '').trim() : null))
    .filter(t => t && t.includes('GATE / HUMAN'))
    .join(' | ');
  return JSON.stringify({
    panel: true,
    when: new Date().toISOString(),
    topbar,
    holders,
    areaE,
    // 绿判据（JS 内机判，Python 侧仅打印原文）
    green: {
      g1_topbarNoPending: !topbar.includes('待裁决'),
      g2_areaEZeroOrDash: holders.every(t => /待裁决\s*(0|—|-)\s*$/.test(t))
    }
  });
})()
"""


def ledger_truth() -> dict:
    """红侧事实：N4 账本原文（未过滤的全量陈账真相）。"""
    raw = urllib.request.urlopen(N4, timeout=3).read().decode("utf-8")
    d = json.loads(raw)
    body = d.get("data", d) if isinstance(d, dict) else {}
    pending = body.get("pending", []) if isinstance(body, dict) else []
    now_ms = time.time() * 1000
    parsed = []
    for p in pending:
        t = p.get("updatedAt")
        try:
            ts = datetime.fromisoformat(str(t).replace("Z", "+00:00")).timestamp() * 1000
            parsed.append(ts)
        except Exception:
            parsed.append(float("nan"))
    fresh = sum(1 for ts in parsed if ts != ts or (now_ms - ts) <= FRESH_WINDOW_MS)
    updated_sorted = sorted(ts for ts in parsed if ts == ts)
    return {
        "ledgerPendingCount": body.get("pendingCount", len(pending)),
        "entries": len(pending),
        "freshWithin48h": fresh,
        "newestUpdatedAt": datetime.fromtimestamp(updated_sorted[-1] / 1000).isoformat() if updated_sorted else None,
        "oldestUpdatedAt": datetime.fromtimestamp(updated_sorted[0] / 1000).isoformat() if updated_sorted else None,
        "newestAgeDays": round((now_ms - updated_sorted[-1]) / 86400000, 1) if updated_sorted else None,
    }


ENSURE_OPEN = r"""
(() => {
  const panel = document.querySelector('[data-blackbox="panel"]');
  if (panel) return 'already-open';
  const chain = document.querySelector('[data-blackbox="chain"]');
  if (!chain) return 'no-chain';
  chain.click(); // BlackboxChain.tsx:133 onClick=onOpenPanel（点链开面板）
  return 'clicked-chain';
})()
"""


async def main() -> int:
    # 红侧事实（账本原文，不受本修复影响——消费侧过滤不回写账本）
    try:
        truth = ledger_truth()
        print("[N4-LEDGER 红侧事实] " + json.dumps(truth, ensure_ascii=False))
        print(f"[对照] 若无消费侧过滤，顶栏应显示: 待裁决 {truth['ledgerPendingCount']}"
              f"（其中 48h 新鲜仅 {truth['freshWithin48h']} 条，最新陈账已 {truth['newestAgeDays']} 天）")
    except Exception as e:  # noqa: BLE001
        print(f"[WARN] N4 账本直拉失败（不影响面板侧取证）: {e}")

    targets = json.loads(urllib.request.urlopen(CDP + "/json", timeout=3).read().decode("utf-8"))
    page = next((t for t in targets if t.get("type") == "page" and "5173" in t.get("url", "")), None)
    if page is None:
        print("[ERROR] 无 5173 page target")
        return 1
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=8 * 1024 * 1024) as ws:
        # A 阶段：确保面板展开（面板层探针 N4 仅展开时采样；chain onClick = onOpenPanel）
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                                  "params": {"expression": ENSURE_OPEN, "awaitPromise": True, "returnByValue": True}}))
        while True:
            msg = json.loads(await ws.recv())
            if msg.get("id") == 1:
                print("[ENSURE-OPEN] " + str(msg.get("result", {}).get("result", {}).get("value")))
                break
        # 面板层 500ms 节拍：等待数轮（探针跑完 + 快照渲染）
        await asyncio.sleep(3)
        # B 阶段：取证
        await ws.send(json.dumps({"id": 2, "method": "Runtime.evaluate",
                                  "params": {"expression": PROBE, "awaitPromise": True, "returnByValue": True}}))
        while True:
            msg = json.loads(await ws.recv())
            if msg.get("id") == 2:
                val = msg.get("result", {}).get("result", {}).get("value")
                if val is None:
                    print("[ERROR] CDP 求值失败:", json.dumps(msg.get("result"), ensure_ascii=False))
                    return 1
                print("[PANEL 绿侧结果]")
                print(json.dumps(json.loads(val), ensure_ascii=False, indent=2))
                break
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
