"""debug-blackbox-bringup-noise · popper-sword 观测探针。

人类反馈：信号干扰「完全没有效果」（两轮加量后仍不可见）。骨架纪律：先建观测再谈判定。

假设（可证伪）：
- H1 时序归零：演出挂载时链探测已就绪 → convergeFactor≈0 → min(timeFactor,0)=0 → opacity=0
- H2 贴片失效：data URI SVG（含 feTurbulence/feComponentTransfer）在 backgroundImage 中
  不产生视觉输出（Chromium 对 background SVG 的静态渲染可能不执行 filter）
- H3 keyframes 未生效：React 注入 <style> 未解析 → 动画不跑
- H4 演出窗口过短：settled≈立即 → 演出 ~1.2s 收束，2s 灯动画被掐断

Part 1（立即可跑，无需演出）：canvas 绘制贴片 → getImageData 像素方差。
  方差≈0 = 贴片渲染为纯色 = H2 实证（无论 opacity 多大都不可见）。
Part 2（需演出在场）：MutationObserver 捕 bringup ADD → 100ms 采样 computed style 直到 DEL。
  opacity 恒≈0 而 elapsed<2200 = H1 实证；lifecycle 时长 = H4 判据。
"""

import asyncio
import json
import urllib.request

import websockets

# 三版贴片（与源码逐字一致；%23 = #）
TILES = {
    "v1_fractal_gray": "url(\"data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' width='140' height='140'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='2' stitchTiles='stitch'/><feColorMatrix type='saturate' values='0'/></filter><rect width='140' height='140' filter='url(%23n)'/></svg>\")",
    "v2_fractal_srgb": "url(\"data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' width='80' height='80'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='0.92' numOctaves='2' stitchTiles='stitch'/><feColorMatrix type='sRGB'/></filter><rect width='80' height='80' filter='url(%23n)'/></svg>\")",
    "v3_turb_slope4": "url(\"data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' width='120' height='120'><filter id='n'><feTurbulence type='turbulence' baseFrequency='0.85' numOctaves='1' stitchTiles='stitch'/><feColorMatrix type='sRGB'/><feComponentTransfer><feFuncR type='linear' slope='4' intercept='-1.6'/><feFuncG type='linear' slope='4' intercept='-1.6'/><feFuncB type='linear' slope='4' intercept='-1.6'/></feComponentTransfer></filter><rect width='120' height='120' filter='url(%23n)'/></svg>\")",
    "plain_red_rect": "url(\"data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' width='40' height='40'><rect width='40' height='40' fill='red'/></svg>\")",  # 阳性对照：无 filter 的纯 SVG 必须能渲染
}

PART1 = r"""
(() => {
  const tiles = window.__NOISE_TILES;
  const jobs = Object.entries(tiles).map(([name, urlRaw]) => new Promise((resolve) => {
    const url = urlRaw.slice(5, -2); // 剥 url("...") 外壳
    const img = new Image();
    img.onload = () => {
      try {
        const c = document.createElement('canvas');
        c.width = 64; c.height = 64;
        const ctx = c.getContext('2d');
        ctx.drawImage(img, 0, 0, 64, 64);
        const d = ctx.getImageData(0, 0, 64, 64).data;
        let sum = 0, sum2 = 0, n = 0;
        for (let i = 0; i < d.length; i += 4) { sum += d[i]; sum2 += d[i] * d[i]; n++; }
        const mean = sum / n;
        const variance = sum2 / n - mean * mean;
        resolve({ name, loaded: true, w: img.naturalWidth, h: img.naturalHeight, meanLuma: Math.round(mean * 10) / 10, variance: Math.round(variance * 10) / 10 });
      } catch (e) { resolve({ name, loaded: true, err: String(e) }); }
    };
    img.onerror = () => resolve({ name, loaded: false });
    img.src = url;
  }));
  return Promise.all(jobs).then((r) => JSON.stringify(r));
})()
"""

SETUP_OBS = r"""
(() => {
  window.__bbNoiseLog = [];
  window.__bbT0 = performance.now();
  const now = () => Math.round(performance.now() - window.__bbT0);
  const relevant = (n) => n.nodeType === 1 && (n.matches?.('[data-blackbox="bringup"]') || n.querySelector?.('[data-blackbox="bringup"]'));
  const sample = () => {
    const bu = document.querySelector('[data-blackbox="bringup"]');
    if (!bu) return;
    // 噪声层 = bringup 卡片的第一个子 div（style 注入后、fixed inset:0 那层）
    const noiseDiv = bu.querySelector('div[style*="inset"]');
    const cs = noiseDiv ? getComputedStyle(noiseDiv) : null;
    const cardCs = getComputedStyle(bu);
    window.__bbNoiseLog.push({
      t: now(),
      noiseOpacity: cs ? cs.opacity : null,
      noiseBg: cs ? String(cs.backgroundImage).slice(0, 60) : null,
      noiseAnim: cs ? cs.animationName : null,
      noisePos: cs ? cs.position : null,
      cardFilter: cardCs.filter,
      cardAnim: cardCs.animationName,
      rows: bu.querySelectorAll('div[style*="gridTemplateColumns"]').length
    });
  };
  window.__bbSampleTimer = setInterval(sample, 100);
  window.__bbObs = new MutationObserver((muts) => {
    for (const m of muts) {
      for (const n of m.addedNodes) if (relevant(n)) window.__bbNoiseLog.push({ t: now(), ev: 'BRINGUP_ADD' });
      for (const n of m.removedNodes) if (relevant(n)) {
        window.__bbNoiseLog.push({ t: now(), ev: 'BRINGUP_DEL' });
        clearInterval(window.__bbSampleTimer);
        window.__bbObs.disconnect();
      }
    }
  });
  window.__bbObs.observe(document.documentElement, { childList: true, subtree: true });
  return JSON.stringify({ setup: true, bringupNow: !!document.querySelector('[data-blackbox="bringup"]') });
})()
"""

DUMP = r"JSON.stringify({ log: window.__bbNoiseLog })"


async def ev(ws, eid, expr, await_promise=False):
    await ws.send(json.dumps({"id": eid, "method": "Runtime.evaluate",
                              "params": {"expression": expr, "returnByValue": True, "awaitPromise": await_promise}}))
    while True:
        msg = json.loads(await ws.recv())
        if msg.get("id") == eid:
            res = msg["result"]
            if "exceptionDetails" in res:
                return {"__exc": json.dumps(res["exceptionDetails"])[:500]}
            return json.loads(res["result"]["value"])


async def main() -> None:
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json").read())
    page = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")][0]
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=20 * 1024 * 1024) as ws:
        print("== Part 1: 贴片像素方差（variance≈0 = 渲染为纯色 = H2 实证）==")
        await ev(ws, 1, f"(() => {{ window.__NOISE_TILES = {json.dumps(TILES)}; return '\"ok\"' }})()")
        r = await ev(ws, 2, PART1, await_promise=True)
        for row in r:
            print(json.dumps(row, ensure_ascii=False))
        print("== Part 2: 演出期观测已布防（等待下次 bringup 出现自动采样）==")
        print(json.dumps(await ev(ws, 3, SETUP_OBS), ensure_ascii=False))


asyncio.run(main())
