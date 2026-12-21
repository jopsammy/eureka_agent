# -*- coding: utf-8 -*-
"""窗口/视口几何 + 暂停按钮可达性 + 可滚动性探针（只读，CDP 9333）。"""
import sys

sys.stdout.reconfigure(encoding="utf-8")
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    b = pw.chromium.connect_over_cdp("http://127.0.0.1:9333")
    page = None
    for ctx in b.contexts:
        for pg in ctx.pages:
            if "5173" in (pg.url or ""):
                page = pg
                break
        if page:
            break
    page.set_default_timeout(15000)
    r = page.evaluate("""(() => {
      const out = {};
      out.inner = [window.innerWidth, window.innerHeight];
      out.outer = [window.outerWidth, window.outerHeight];
      out.dpr = window.devicePixelRatio;
      out.screen = [screen.width, screen.height, screen.availHeight];
      const de = document.documentElement;
      out.docScroll = [de.scrollHeight, de.clientHeight, de.scrollTop];
      const se = document.scrollingElement;
      out.scrollingElement = se ? [se.scrollHeight, se.clientHeight, se.scrollTop] : null;
      // 找暂停/停止按钮候选
      const cands = [];
      for (const el of document.querySelectorAll('[data-testid],[aria-label],button')) {
        const t = (el.textContent || '').trim();
        const a = el.getAttribute('aria-label') || '';
        const dt = el.getAttribute('data-testid') || '';
        if (/停止|暂停|终止|stop|pause|abort/i.test(t + ' ' + a + ' ' + dt)) {
          const rc = el.getBoundingClientRect();
          cands.push({tag: el.tagName, dt, a, text: t.slice(0, 20),
                      rect: [Math.round(rc.x), Math.round(rc.y), Math.round(rc.width), Math.round(rc.height)]});
        }
      }
      out.stopCands = cands.slice(0, 8);
      // 视口底部元素命中
      const probeY = Math.min(window.innerHeight - 2, 600);
      const el = document.elementFromPoint(500, probeY);
      out.bottomEl = el ? (el.tagName + '.' + (el.className || '').toString().slice(0, 60)) : null;
      return out; })()""")
    for k, v in r.items():
        print(k, "=", v)
    b.close()
