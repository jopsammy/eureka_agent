# -*- coding: utf-8 -*-
"""F18 B2 · CP-F18-3 勘测探针：真实 dev 打开目标会话 → 委派区 DOM 全景。

目标会话 = session_1790511177578_y9ic1nt3d（12 直接子 + 孙辈 2，2026-09-27）。
只读勘测（不点击、不展开、不滚动除「找到并切换目标会话」外）。
产物：test_reports/f18_b2_recon.json
"""
import asyncio
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "f16_live", "pw_probe"))
sys.path.insert(0, os.path.join(HERE, "f16_live"))

from e5_case_lib import ensure_dev_window_visible  # noqa: E402
from pw_e2lib import GET_ACTIVE_JS, cdp_lock, ensure_sessions_tab, ev, log, wait_for  # noqa: E402
from pw_lib import pw_connect  # noqa: E402

TARGET = "session_1790511177578_y9ic1nt3d"

SESSION_SCROLL_JS = r"""(() => {
  // 会话列表滚动容器：.sessions-tab 或其内部 scroller
  const el = document.querySelector('.sessions-tab');
  if (!el) return { found: false };
  // 找真正可滚动祖先/自身
  let node = el, scroller = null;
  for (let i = 0; i < 8 && node; i++) {
    if (node.scrollHeight > node.clientHeight + 40) { scroller = node; break; }
    node = node.parentElement;
  }
  if (!scroller) scroller = el;
  return { found: true, cls: (scroller.className || '').toString().slice(0, 80),
           sh: scroller.scrollHeight, ch: scroller.clientHeight, st: scroller.scrollTop,
           x: scroller.getBoundingClientRect().x + scroller.getBoundingClientRect().width / 2,
           y: scroller.getBoundingClientRect().y + Math.min(60, scroller.clientHeight / 2) };
})()"""

DELEG_PANORAMA_JS = r"""(() => {
  const qa = (s) => Array.from(document.querySelectorAll(s));
  const sec = qa('[data-delegation-section]').map(e => ({
    role: e.getAttribute('data-delegation-section'),
    items: e.querySelectorAll('[data-delegation-key]').length,
    fold: (() => { const f = e.querySelector('[data-delegation-fold-key]'); return f ? {
      key: f.getAttribute('data-delegation-fold-key'),
      omitted: f.getAttribute('data-delegation-omitted'),
      text: (f.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 60),
    } : null; })(),
  }));
  const items = qa('[data-delegation-key]').map(e => {
    const r = e.getBoundingClientRect();
    return { key: e.getAttribute('data-delegation-key'), role: e.getAttribute('data-delegation-role'),
             depth: e.getAttribute('data-delegation-depth'),
             text: (e.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 40),
             rect: { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) } };
  });
  const bar = qa('[data-delegated-running-item]').map(e => ({
    key: e.getAttribute('data-delegated-running-item'),
    text: (e.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 30),
  }));
  const list = document.querySelector('[data-testid="delegated-section"]');
  const listRect = list ? list.getBoundingClientRect() : null;
  const roles = qa('[data-delegation-role]');
  const last = roles.length ? roles[roles.length - 1].getBoundingClientRect() : null;
  return {
    hash: location.hash,
    vw: window.innerWidth, vh: window.innerHeight,
    sectionCount: sec.length, sections: sec,
    itemCount: items.length, items,
    barCount: bar.length, bar,
    delegatedSectionRect: listRect ? { x: Math.round(listRect.x), y: Math.round(listRect.y),
                                       w: Math.round(listRect.width), h: Math.round(listRect.height) } : null,
    lastItemRect: last ? { x: Math.round(last.x), y: Math.round(last.y), w: Math.round(last.width), h: Math.round(last.height) } : null,
    deadBackInList: qa('[data-delegation-role] [title="返回主会话"]').length,
    runningBarGov: qa('[data-gov-block="delegated-running"]').length,
  };
})()"""


async def scroll_find_session(page, sid, max_rounds=40):
    """滚动会话列表直到目标会话条目出现在 DOM（虚拟列表）。"""
    for i in range(max_rounds):
        hit = await ev(page, f"!!document.querySelector('[data-rfd-drag-handle-draggable-id=\"{sid}\"]')")
        if hit:
            return {"found": True, "rounds": i}
        s = await ev(page, SESSION_SCROLL_JS)
        if not s.get("found"):
            return {"found": False, "reason": "no scroller", "state": s}
        await page.mouse.move(s["x"], s["y"])
        await page.mouse.wheel(0, 400)
        await asyncio.sleep(0.35)
    return {"found": await ev(page, f"!!document.querySelector('[data-rfd-drag-handle-draggable-id=\"{sid}\"]')"),
            "rounds": max_rounds}


async def main():
    result = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "target": TARGET}
    async with cdp_lock("f18_b2_recon", expected_seconds=300):
        async with pw_connect() as w:
            page = w.page
            result["prewarm_ok"] = w.prewarm_result and w.prewarm_result.get("ok")
            ob = await ev(page, "(() => ({ flag: localStorage.getItem('onboarding-completed'), hash: location.hash }))()")
            result["onboarding"] = ob
            if ob.get("flag") != "true":
                result["verdict"] = "onboarding barrier"
                print(json.dumps(result, ensure_ascii=False, indent=1))
                return
            if ob.get("hash") != "#/agents":
                await ev(page, "location.hash = '#/agents'")
                await wait_for(page, "document.querySelectorAll('textarea').length > 0", 60, "agents page")

            tab = await ensure_sessions_tab(page)
            result["sessions_tab"] = tab

            # 环境前置门：dev 窗口最小化 → rAF 遮挡节流（陷阱 ⑰）——先恢复
            result["window_preflight"] = ensure_dev_window_visible()

            # rAF 健康检查（两段式：rAF 停摆时 evaluate 不挂死）
            await ev(page, "(() => { window.__raf_n = 0; window.__raf_on = true; const c = () => { window.__raf_n++; if (window.__raf_on) requestAnimationFrame(c); }; requestAnimationFrame(c); return true; })()")
            await asyncio.sleep(1.6)
            raf = await ev(page, "(() => { const n = window.__raf_n || 0; window.__raf_on = false; return { frames: n, ms: 1600 }; })()")
            result["raf_health"] = raf

            # 找并切换目标会话
            found = await scroll_find_session(page, TARGET)
            result["scroll_find"] = found
            cur = await ev(page, GET_ACTIVE_JS)
            if cur.get("sessionId") != TARGET:
                it = await ev(page, f"""(() => {{
                  const e = document.querySelector('[data-rfd-drag-handle-draggable-id="{TARGET}"]');
                  if (!e) return null;
                  const r = e.getBoundingClientRect();
                  return {{ x: r.x + r.width / 2, y: r.y + r.height / 2 }};
                }})()""")
                if not it:
                    result["verdict"] = "session item not in DOM"
                else:
                    await page.mouse.click(it["x"], it["y"])
                    try:
                        await wait_for(page, f"(() => {{ const st = window.store.getState(); const c = st.runtime.chat; return c.activeSessionIdMap[c.activeAgentId] === '{TARGET}'; }})()", 20, "active switched")
                        result["switched"] = True
                    except TimeoutError:
                        result["switched"] = False
            else:
                result["switched"] = "already"

            await asyncio.sleep(2.5)  # 等委派区渲染 + hook 数据加载
            pano = await ev(page, DELEG_PANORAMA_JS)
            result["panorama"] = pano
            print(json.dumps(result, ensure_ascii=False, indent=1))

    out = os.path.join(HERE, "f18_b2_recon.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    log(f"-> {out}")


asyncio.run(main())
