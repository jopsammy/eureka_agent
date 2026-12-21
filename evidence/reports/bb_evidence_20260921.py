"""blackbox 修正调优轮四项问题取证（2026-09-21，只读）：
区C 事件流分布 / 区D 模块矩阵 / 区E 治理 / TIMELINE 桶分布 —— 两帧间隔 3s。"""
import asyncio
import json
import time
import urllib.request

import websockets

EXPR = r"""
(async () => {
  const r = await window.api.blackbox.getSnapshot();
  const s = r.snapshot;
  return JSON.stringify({
    capturedAtMs: s.meta.capturedAtMs,
    uptimeMs: s.meta.uptimeMs,
    processBus: (s.processBus || []).map((x) => ({ m: x.member, st: x.state, lat: x.latencyMs })),
    sessionRing: { total: s.sessionRing.totalCount, active: s.sessionRing.activeCount,
                   omitted: s.sessionRing.omittedCount, shown: (s.sessionRing.sessions || []).length },
    moduleMatrix: (s.moduleMatrix.cells || []).map((c) => ({ u: c.unitId, st: c.state, r: c.reason ?? null })),
    governance: s.governance,
    events: (s.eventTail.events || []).map((e) => ({ q: e.seq, t: e.atMs, s: e.source, y: e.type, m: e.summary })),
    seqCursor: s.eventTail.seqCursor,
    channelAlive: s.eventTail.channelAlive
  });
})()
"""


def analyze(tag: str, snap: dict) -> None:
    evs = snap["events"]
    cap = snap["capturedAtMs"]
    print(f"\n===== {tag} capturedAt={cap} uptime={snap['uptimeMs']}ms seqCursor={snap.get('seqCursor')} =====")
    print("processBus:", [(x["m"], x["st"], x["lat"]) for x in snap["processBus"]])
    print("sessionRing:", snap["sessionRing"])
    print("moduleMatrix:", [(x["u"], x["st"], x["r"]) for x in snap["moduleMatrix"]])
    print("governance:", json.dumps(snap["governance"], ensure_ascii=False))
    if not evs:
        print("events: (empty)")
        return
    # 源×类型 分布
    from collections import Counter

    dist = Counter((e["s"], e["y"]) for e in evs)
    print(f"events: {len(evs)} 条（可见窗）")
    print("源×类型分布 top15:")
    for (src, typ), n in dist.most_common(15):
        print(f"  {n:4d}  {src} | {typ}")
    # 时间跨度
    t0, t1 = evs[0]["t"], evs[-1]["t"]
    print(f"事件窗时间跨度: {(t1 - t0) / 1000:.1f}s（首→末）")
    # TIMELINE 桶分布模拟（30 桶 × 10s，右端锚 capturedAt）
    W, B = 300_000, 10_000
    counts = [0] * (W // B)
    for e in evs:
        idx = int((e["t"] - (cap - W)) / B)
        if 0 <= idx < len(counts):
            counts[idx] += 1
    nz = [(i, c) for i, c in enumerate(counts) if c > 0]
    print(f"TIMELINE 模拟（快照内归一口径）: 非零桶 {len(nz)}/30 → {nz[:8]}{'...' if len(nz) > 8 else ''}")
    # 样本行（首5 + 末10）
    print("事件样本（首5）:")
    for e in evs[:5]:
        print(f"  #{e['q']} {time.strftime('%H:%M:%S', time.localtime(e['t'] / 1000))} [{e['s']}] {e['y']} | {e['m']}")
    print("事件样本（末10）:")
    for e in evs[-10:]:
        print(f"  #{e['q']} {time.strftime('%H:%M:%S', time.localtime(e['t'] / 1000))} [{e['s']}] {e['y']} | {e['m']}")


async def grab(ws_id: int, ws) -> dict:
    await ws.send(
        json.dumps(
            {
                "id": ws_id,
                "method": "Runtime.evaluate",
                "params": {"expression": EXPR, "awaitPromise": True, "returnByValue": True},
            }
        )
    )
    while True:
        msg = json.loads(await ws.recv())
        if msg.get("id") == ws_id:
            res = msg["result"]
            if "exceptionDetails" in res:
                raise RuntimeError(json.dumps(res["exceptionDetails"])[:800])
            return json.loads(res["result"]["value"])


async def main() -> None:
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json").read())
    pages = [t for t in tabs if t.get("type") == "page" and t.get("url")]
    page = [p for p in pages if "5173" in p["url"]][0]
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=50 * 1024 * 1024) as ws:
        a = await grab(1, ws)
        analyze("帧A（t0）", a)
        await asyncio.sleep(3)
        b = await grab(2, ws)
        analyze("帧B（t0+3s）", b)
        # 3s 内增量
        qa, qb = a.get("seqCursor"), b.get("seqCursor")
        if qa is not None and qb is not None:
            print(f"\n3s 间隔事件增量: {qb - qa} 条（≈{(qb - qa) / 3:.1f}/s）")
        with open(r"d:\eureka_agent\test_reports\bb_evidence_20260921.json", "w", encoding="utf-8") as f:
            json.dump({"frameA": a, "frameB": b}, f, ensure_ascii=False, indent=1)
        print("\n原始两帧已落盘 test_reports/bb_evidence_20260921.json")


asyncio.run(main())
