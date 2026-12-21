"""F16 E3 SubTask 3.1/3.2：paint / LCP / element-timing / LoAF 探针注册与收集。

用法：python e3_render_probes.py [--dur 6] [--tag main]
产出：
  e3_lcp_paint_<tag>.json —— paint / LCP / element-timing 条目 + element-timing 可用性实测
  e3_loaf_<tag>.json     —— LoAF 条目（renderStart / styleAndLayoutStart / blockingDuration + scripts 归因）
纪律：B-1 每步 deadline / B-2 心跳 / B-4 超时显式失败；CDP 锁协议（e3_lock）。
渲染驱动：复用 E1 ANIM_START_JS（import，不重写）。
"""
import argparse
import asyncio
import json
import time

from e1_cdp_lib import ANIM_START_JS, ANIM_STOP_JS, connect_page, log
from e3_lock import acquire, release

# ---- 页内 observer 注册：全部条目暂存 window.__e3log（observer-only 类型无 getEntriesByType 通道） ----
REGISTER_JS = r"""(() => {
  // fresh = 未注册 或 缓冲被消融置空（I8 消融态）⇒ 重建缓冲并重挂 observer
  const fresh = !window.__e3obs || !window.__e3log;
  if (!fresh) return { already: true, supported: {
    paint: PerformanceObserver.supportedEntryTypes.includes('paint'),
    lcp: PerformanceObserver.supportedEntryTypes.includes('largest-contentful-paint'),
    element: PerformanceObserver.supportedEntryTypes.includes('element'),
    loaf: PerformanceObserver.supportedEntryTypes.includes('long-animation-frame') } };
  const logbuf = { paint: [], lcp: [], element: [], loaf: [], errors: [] };
  const serEl = (el) => el ? { id: el.id || null, tag: el.tagName, cls: (el.className || '').toString().slice(0, 80) } : null;
  try {
    new PerformanceObserver((list) => {
      for (const e of list.getEntries()) logbuf.paint.push({ name: e.name, startTime: e.startTime, duration: e.duration });
    }).observe({ type: 'paint', buffered: true });
  } catch (err) { logbuf.errors.push('paint: ' + err); }
  try {
    new PerformanceObserver((list) => {
      for (const e of list.getEntries()) logbuf.lcp.push({
        startTime: e.startTime, renderTime: e.renderTime, loadTime: e.loadTime, size: e.size,
        url: (e.url || '').slice(0, 120), element: serEl(e.element) });
    }).observe({ type: 'largest-contentful-paint', buffered: true });
  } catch (err) { logbuf.errors.push('lcp: ' + err); }
  try {
    new PerformanceObserver((list) => {
      for (const e of list.getEntries()) logbuf.element.push({
        name: e.name, identifier: e.identifier, startTime: e.startTime, renderTime: e.renderTime,
        loadTime: e.loadTime, intersectionRect: e.intersectionRect ? { w: e.intersectionRect.width, h: e.intersectionRect.height } : null,
        element: serEl(e.element) });
    }).observe({ type: 'element', buffered: true });
  } catch (err) { logbuf.errors.push('element: ' + err); }
  try {
    new PerformanceObserver((list) => {
      for (const e of list.getEntries()) logbuf.loaf.push({
        startTime: e.startTime, duration: e.duration, renderStart: e.renderStart,
        styleAndLayoutStart: e.styleAndLayoutStart, firstUIEventTimestamp: e.firstUIEventTimestamp,
        blockingDuration: e.blockingDuration,
        scripts: (e.scripts || []).map(s => ({
          startTime: s.startTime, duration: s.duration, executionStart: s.executionStart,
          forcedStyleAndLayoutDuration: s.forcedStyleAndLayoutDuration, pauseDuration: s.pauseDuration,
          invoker: s.invoker, invokerType: s.invokerType, sourceURL: (s.sourceURL || '').slice(0, 120),
          sourceFunctionName: s.sourceFunctionName, windowAttribution: s.windowAttribution })) });
    }).observe({ type: 'long-animation-frame', buffered: true });
  } catch (err) { logbuf.errors.push('loaf: ' + err); }
  window.__e3log = logbuf;
  window.__e3obs = true;
  return { registered: true, supported: {
    paint: PerformanceObserver.supportedEntryTypes.includes('paint'),
    lcp: PerformanceObserver.supportedEntryTypes.includes('largest-contentful-paint'),
    element: PerformanceObserver.supportedEntryTypes.includes('element'),
    loaf: PerformanceObserver.supportedEntryTypes.includes('long-animation-frame') } };
})()"""

READ_LOG_JS = r"""(() => {
  const l = window.__e3log || null;
  return { counts: l ? { paint: l.paint.length, lcp: l.lcp.length, element: l.element.length, loaf: l.loaf.length } : null,
           errors: l ? l.errors : ['no __e3log'],
           timeOrigin: performance.timeOrigin, now: performance.now() };
})()"""

DUMP_JS = r"""(() => JSON.stringify(window.__e3log || null))()"""

# element-timing 可用性实测：注入带 elementtiming 属性的新元素（文本型）+ 给既有元素补属性后触发重绘
ET_NEWELEM_JS = r"""(() => {
  const d = document.createElement('div');
  d.id = '__e3_et_probe';
  d.setAttribute('elementtiming', 'e3-et-probe');
  d.style.cssText = 'position:fixed;left:40px;bottom:40px;font-size:34px;color:#123;background:rgba(255,255,255,0.85);z-index:2147483647;pointer-events:none;padding:12px;';
  d.textContent = 'E3 element-timing feasibility probe ' + new Date().toISOString();
  document.body.appendChild(d);
  return { appended: true, t: performance.now() };
})()"""

ET_EXISTING_JS = r"""(() => {
  const cands = Array.from(document.querySelectorAll('h1,h2,h3,span,div,p,button'))
    .filter(e => (e.textContent || '').trim().length > 3 && e.offsetWidth > 0 && !e.getAttribute('elementtiming'))
    .slice(0, 12);
  let n = 0;
  for (const el of cands) {
    el.setAttribute('elementtiming', 'e3-existing-' + n);
    // 必须制造真实 paint：transform/translateZ 是合成器层变更不产 paint（首轮实测 0 条目），
    // 改背景色再还原可强制文本/背景重绘。
    const oldBg = el.style.backgroundColor;
    el.style.backgroundColor = 'rgba(1,2,3,0.01)';
    void el.offsetWidth;
    el.style.backgroundColor = oldBg;
    n++;
  }
  return { tagged: n };
})()"""

CLEANUP_JS = r"""(() => { const d = document.getElementById('__e3_et_probe'); if (d) d.remove(); return { cleaned: true }; })()"""

# 制造一次 LoAF：同步忙等 300ms（B 类阻塞帧，含 scripts 归因样本）
BUSY_JS = r"""(() => {
  const t0 = performance.now();
  while (performance.now() - t0 < 300) {}
  return { busyStart: t0, busyEnd: performance.now() };
})()"""


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dur", type=float, default=6.0)
    ap.add_argument("--tag", default=None)
    args = ap.parse_args()
    tag = args.tag or time.strftime("%Y%m%d_%H%M%S")

    if not acquire("e3_render_probes", args.dur + 60, log=log):
        raise SystemExit("lock acquire timeout")
    try:
        async with connect_page() as cdp:
            await cdp.send("Emulation.setFocusEmulationEnabled", {"enabled": True})
            reg = await cdp.eval_js(REGISTER_JS)
            log(f"observers: {reg}")

            anim = await cdp.eval_js(ANIM_START_JS)
            log(f"anim driver: {anim}")

            t0 = time.monotonic()
            half = args.dur / 2
            while time.monotonic() - t0 < half:
                await asyncio.sleep(1.0)
                c = await cdp.eval_js(READ_LOG_JS)
                log(f"collecting... {c['counts']}")

            et_new = await cdp.eval_js(ET_NEWELEM_JS)
            log(f"element-timing new elem: {et_new}")
            et_old = await cdp.eval_js(ET_EXISTING_JS)
            log(f"element-timing existing elems tagged: {et_old}")

            busy = await cdp.eval_js(BUSY_JS)
            log(f"busy block: {busy} (dur={busy['busyEnd'] - busy['busyStart']:.1f}ms)")

            while time.monotonic() - t0 < args.dur:
                await asyncio.sleep(1.0)
            await asyncio.sleep(0.5)

            dump = json.loads(await cdp.eval_js(DUMP_JS))
            stat = await cdp.eval_js(ANIM_STOP_JS)
            log(f"anim stop: rafCount={stat.get('rafCount')} durMs={round(stat.get('durMs', 0), 1)}")
            await cdp.eval_js(CLEANUP_JS)

            counts = {k: len(v) for k, v in dump.items() if isinstance(v, list)}
            log(f"final counts: {counts}")

        meta = {"tag": tag, "dur_s": args.dur, "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
                "supported": reg.get("supported"), "anim": {"scrollerFound": stat.get("scrollerFound"),
                "rafCount": stat.get("rafCount"), "durMs": stat.get("durMs")},
                "et_feasibility": {"new_elem_appended": et_new, "existing_tagged": et_old,
                                   "new_elem_entries": [e for e in dump.get("element", []) if "e3-et-probe" in (e.get("identifier") or "")],
                                   "existing_entries": [e for e in dump.get("element", []) if (e.get("identifier") or "").startswith("e3-existing-")]}}

        with open(f"e3_lcp_paint_{tag}.json", "w", encoding="utf-8") as f:
            json.dump({"meta": meta, "paint": dump.get("paint", []), "lcp": dump.get("lcp", []),
                       "element": dump.get("element", []), "errors": dump.get("errors", [])}, f, ensure_ascii=False, indent=1)
        with open(f"e3_loaf_{tag}.json", "w", encoding="utf-8") as f:
            json.dump({"meta": meta, "busy_block": busy, "loaf": dump.get("loaf", [])}, f, ensure_ascii=False, indent=1)
        log(f"written e3_lcp_paint_{tag}.json / e3_loaf_{tag}.json")
    finally:
        release(log=log)


if __name__ == "__main__":
    asyncio.run(main())
