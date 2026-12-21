# -*- coding: utf-8 -*-
"""F18 A7 · J1 红——侧栏 50px 恒裁：受控复现 + 逐层归因（改前红证据）。

红先证（反事实断言，期望 AssertionError/FAIL）：
  RED-A：motion.div（AgentPage.tsx:109 动画宽容器）不可达溢出 = sh - ch 应为 0；
         实测 >0 即「内容高 > 容器高」恒裁成立。
  RED-B：真实 wheel 滚至底后，末条 [data-delegation-key] 视口内可见 + fold 行可见
         （J1 判据；改前应 FAIL ⇒ 红）。

归因测量（50px 确切来源分解）：
  --navbar-height 变量值 / 主 Navbar 实高 / AgentNavbar 实高 / content-container 底隙 /
  motion.div 盒(ch) vs AgentSidePanel 根盒（computed height + inline height 原文）。
"""
import asyncio
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "f16_live"))
sys.path.insert(0, os.path.join(HERE, "f16_live", "pw_probe"))

from e1_cdp_lib import connect_page, log  # noqa: E402
from f18_b2_lib import AssertLog  # noqa: E402
from f18_b2c_common import (DLIST_STATE_JS, TARGET, LockTimeout,  # noqa: E402
                            acquire_lock, dump_ev, ensure_target, shot)

ATTR_JS = r"""(() => {
  const sec = document.querySelector('[data-testid="delegated-section"]');
  if (!sec) return { found: false };
  const cs = (el) => getComputedStyle(el);
  const box = (el) => { const r = el.getBoundingClientRect();
    return { top: Math.round(r.top), bottom: Math.round(r.bottom), h: Math.round(r.height) }; };
  // 自委派区向上的祖先链（9 层）：记录盒高/滚动/inline height 原文
  const chain = [];
  let node = sec.parentElement;
  for (let i = 0; i < 9 && node; i++) {
    chain.push({ tag: node.tagName, cls: (node.className || '').toString().slice(0, 55),
                 box: box(node), sh: node.scrollHeight, ch: node.clientHeight,
                 inlineH: (node.style && node.style.height) || '',
                 computedH: cs(node).height,
                 overflowY: cs(node).overflowY,
                 scrollable: node.scrollHeight > node.clientHeight + 1 });
    node = node.parentElement;
  }
  // 页面框架：主 Navbar（#agent-page 前一兄弟）/ AgentNavbar（#agent-page 首子）/ content-container
  const ap = document.getElementById('agent-page');
  let mainNavbar = ap ? ap.previousElementSibling : null;
  while (mainNavbar && mainNavbar.getBoundingClientRect().height < 5) mainNavbar = mainNavbar.previousElementSibling;
  const agentNavbar = ap ? ap.firstElementChild : null;
  const content = document.getElementById('content-container') ||
    (ap ? Array.from(ap.children).find(c => (c.className || '').includes('flex-row')) : null);
  const panel = chain.find(c => (c.inlineH || '').includes('calc(100vh')) ||
    chain.find(c => c.cls === 'flex flex-col overflow-hidden');
  const motionDiv = chain.find(c => c.cls === '' && c.tag === 'DIV' && c.computedH);
  return { found: true, vh: innerHeight,
    cssVars: { navbarH: cs(document.documentElement).getPropertyValue('--navbar-height').trim(),
               assistantsW: cs(document.documentElement).getPropertyValue('--assistants-width').trim() },
    mainNavbar: mainNavbar ? box(mainNavbar) : null,
    agentNavbar: agentNavbar ? { cls: (agentNavbar.className || '').toString().slice(0, 55), box: box(agentNavbar) } : null,
    agentPage: ap ? box(ap) : null,
    content: content ? box(content) : null,
    panel: panel || null,
    motionDiv: motionDiv || null,
    chain };
})()"""

# 复位外层遗留滚动（B2 17:10 外滚 +50 遗留会造 RED-B 假绿——fresh 态 = scrollTop 0）
RESET_OUTER_JS = r"""(() => {
  const sec = document.querySelector('[data-testid="delegated-section"]');
  if (!sec) return { reset: false };
  let node = sec.parentElement, target = null;
  for (let i = 0; i < 9 && node; i++) {
    if (node.scrollHeight > node.clientHeight + 1) { target = node; break; }
    node = node.parentElement;
  }
  if (!target) return { reset: false, reason: 'no outer scroller' };
  const before = target.scrollTop;
  target.scrollTop = 0;
  target.dispatchEvent(new Event('scroll', { bubbles: true }));
  return { reset: true, before, after: target.scrollTop };
})()"""


async def run():
    A = AssertLog()
    ev = {"case": "a7_red", "target": TARGET, "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    try:
        lock = await acquire_lock("f18_a7_red", 70, wait=55)
    except LockTimeout:
        ev["verdict"] = "当前不可判定（锁争用 >55s：并行支线持锁）"
        dump_ev("a7_red", ev)
        return
    try:
        async with connect_page() as cdp:
            st0 = await ensure_target(cdp, fold_collapsed=True)
            A.check(bool(st0), "器械自检：目标会话委派区在场", f"items={st0 and st0.get('itemCount')}")
            if not st0:
                ev["verdict"] = "当前不可判定（目标未就位）"
                return
            # ---- 归因测量（改前）----
            ev["attr_before"] = await cdp.eval_js(ATTR_JS, timeout=10)
            ab = ev["attr_before"] or {}
            p, m = ab.get("panel") or {}, ab.get("motionDiv") or {}
            ev["overflow_px"] = (p.get("sh", 0) - m.get("ch", 0)) if (p and m) else None
            # RED-A（反事实：不可达溢出应为 0；实测 >1 = 红）
            A.expect_fail(bool(m) and (m.get("sh", 0) - m.get("ch", 0)) > 1,
                          "RED-A：motion.div 不可达溢出 >1px（反事实：应 fit）",
                          f"sh={m.get('sh')} ch={m.get('ch')}")
            # ---- J1：真实 wheel 至底（改前红；先复位外层遗留滚动）----
            ev["outer_reset"] = await cdp.eval_js(RESET_OUTER_JS, timeout=10)
            since = await cdp.eval_js("Math.round(performance.now()) - 3000", timeout=10)
            wheel_ok = False
            try:
                await cdp.send("Input.dispatchMouseEvent",
                               {"type": "mouseMoved", "x": st0["listX"], "y": st0["listY"]}, timeout=8)
                for _ in range(6):
                    stn = await cdp.eval_js(DLIST_STATE_JS, timeout=10)
                    if abs((stn.get("st", 0) + stn.get("ch", 0)) - stn.get("sh", 0)) <= 3:
                        break
                    await cdp.send("Input.dispatchMouseEvent",
                                   {"type": "mouseWheel", "x": st0["listX"], "y": st0["listY"],
                                    "deltaX": 0, "deltaY": 400}, timeout=8)
                    await asyncio.sleep(0.4)
                stm = await cdp.eval_js(DLIST_STATE_JS, timeout=10)
                wheel_ok = stm.get("st", 0) > (st0.get("st", 0) or 0)
            except Exception as e:
                ev["wheel_err"] = f"{type(e).__name__}: {str(e)[:100]}"
            ev["wheel_moved"] = wheel_ok
            await asyncio.sleep(0.5)
            st2 = await cdp.eval_js(DLIST_STATE_JS, timeout=10)
            vh = st2.get("vh", 602)
            lr = st2.get("lastRect") or {}
            fd = (st2.get("fold") or {})
            at_bottom = abs((st2.get("st", 0) + st2.get("ch", 0)) - st2.get("sh", 0)) <= 3
            last_vis = 0 <= lr.get("top", -1) and lr.get("bottom", 999) <= vh and lr.get("h", 0) >= 25
            fold_vis = 0 <= fd.get("top", -1) and fd.get("bottom", -999) <= vh if fd else False
            ev["j1_after"] = {"st": st2.get("st"), "ch": st2.get("ch"), "sh": st2.get("sh"),
                              "lastRect": lr, "fold": fd, "at_bottom": at_bottom,
                              "last_visible": last_vis, "fold_visible": fold_vis, "vh": vh}
            # RED-B（反事实：J1 应绿；改前 FAIL = 红）
            A.expect_fail(at_bottom and not (last_vis and fold_vis),
                          "RED-B：wheel 至底末条/fold 不可见（反事实：应全可见）",
                          f"last={lr} fold.top={fd.get('top')} vh={vh}")
            ev["shot"] = await shot(cdp, "a7_red")
            red_recs = [r for r in A.records if r["name"].startswith("RED|")]
            red_ok = bool(red_recs) and all(not r["ok"] for r in red_recs)
            ev["verdict"] = "红已复现（RED-A/B 均红）" if red_ok else "见 asserts（红不完整→不可判定）"
    except Exception as e:
        ev["verdict"] = f"当前不可判定（{type(e).__name__}: {str(e)[:150]}）"
    finally:
        await lock.__aexit__(None, None, None)
    ev["asserts"] = A.records
    dump_ev("a7_red", ev)
    print(json.dumps({"verdict": ev.get("verdict"), "overflow_px": ev.get("overflow_px"),
                      "j1_after": ev.get("j1_after"),
                      "panel": (ev.get("attr_before") or {}).get("panel"),
                      "motionDiv": (ev.get("attr_before") or {}).get("motionDiv"),
                      "cssVars": (ev.get("attr_before") or {}).get("cssVars"),
                      "bars": {k: (ev.get("attr_before") or {}).get(k)
                               for k in ("mainNavbar", "agentNavbar", "content", "agentPage")},
                      "asserts": A.records}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    sys.exit(asyncio.run(asyncio.wait_for(run(), timeout=80)))
