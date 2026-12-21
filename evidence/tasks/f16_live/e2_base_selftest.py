# -*- coding: utf-8 -*-
"""E2 基座自检（SubTask 2.1 收口）：CDP Input 域真实点击 + 真实滚动 + JS 滚动手法。

- cdp_click_selector（Input.dispatchMouseEvent 坐标点击）：委派条目 → 子视图（与脚本1同断言）
- cdp_wheel（Input.dispatchMouseEvent mouseWheel）：消息流滚动容器 scrollTop 变化
- scroll_js（元素 scrollTop + scroll 事件）：委派区列表滚动
判据：三手法各自 I7 diff 非空 ⇒ 基座绿。
"""
import asyncio
import json
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")

from e2_human_input import (CLICK_SESSIONS_TAB_JS, CLICK_SUBVIEW_BACK_JS,
                            SUBVIEW_STATE_JS, cdp_click_selector,
                            cdp_lock, cdp_wheel, connect_page, dump_evidence,
                            ensure_agents_page, log, probe_onboarding_state,
                            scroll_js, wait_until)

MARK_SCROLLER_JS = r"""(() => {
  const els = Array.from(document.querySelectorAll('body *')).filter(e => e.scrollHeight > e.clientHeight + 50 && e.clientHeight > 150);
  els.sort((a, b) => (b.scrollHeight - b.clientHeight) - (a.scrollHeight - a.clientHeight));
  const cands = els.slice(0, 5).map(e => ({ tag: e.tagName, insp: e.getAttribute('data-insp-path'), sh: e.scrollHeight, ch: e.clientHeight }));
  const el = els[0];
  if (!el) return { found: false, cands };
  el.setAttribute('data-e2-scroll-target', '1');
  return { found: true, cands, scrollTop: el.scrollTop, scrollHeight: el.scrollHeight, clientHeight: el.clientHeight };
})()"""


async def main():
    result = {"entry": "基座自检（CDP Input 点击/滚动 + JS 滚动）", "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
              "checks": {}, "verdict": None, "notes": []}
    async with cdp_lock("e2_base_selftest", expected_seconds=180):
        async with connect_page() as cdp:
            ob = await probe_onboarding_state(cdp)
            if ob.get("flag") != "true":
                result["verdict"] = "当前不可判定"
                result["notes"].append(f"onboarding 屏障：{ob}")
                return await finish(result)
            await ensure_agents_page(cdp)
            await cdp.eval_js(CLICK_SESSIONS_TAB_JS)
            await wait_until(cdp, "document.querySelectorAll('[data-delegation-role]').length > 0",
                             timeout=30, desc="delegated items")

            # A：CDP Input 真实点击（委派条目 → 子视图）
            chk = {"name": "A_cdp_input_click"}
            r = await cdp_click_selector(cdp, "[data-delegation-role]")
            chk["click"] = r
            entered = False
            if r.get("found"):
                try:
                    await wait_until(cdp, SUBVIEW_STATE_JS + ".readonlyBadge > 0", timeout=20, desc="subview via CDP Input click")
                    entered = True
                except TimeoutError:
                    pass
            chk["entered_subview"] = entered
            chk["verdict"] = "绿" if entered else ("当前不可判定" if not r.get("found") else "红")
            chk["notes"] = [f"CDP Input.dispatchMouseEvent 坐标点击 → 子视图进入={entered}"]
            result["checks"]["A"] = chk
            # 回主视图
            if entered:
                await cdp.eval_js(CLICK_SUBVIEW_BACK_JS)
                await asyncio.sleep(1.5)

            # B：CDP mouseWheel 真实滚动
            chkB = {"name": "B_cdp_mousewheel"}
            mark = await cdp.eval_js(MARK_SCROLLER_JS)
            chkB["mark"] = mark
            if mark.get("found"):
                w = await cdp_wheel(cdp, '[data-e2-scroll-target="1"]', dy=300)
                chkB["wheel"] = w
                moved = w.get("found") and w.get("after") is not None and abs((w.get("after") or 0) - (w.get("before") or 0)) > 0
                chkB["moved"] = moved
                chkB["verdict"] = "绿" if moved else "红"
                chkB["notes"] = [f"scrollTop {w.get('before')} → {w.get('after')}"]
            else:
                chkB["verdict"] = "当前不可判定"
                chkB["notes"] = ["可滚动容器未发现"]
            result["checks"]["B"] = chkB

            # C：JS 滚动手法（复用 B 发现的真可滚动容器；不可滚动 ⇒ 不可判定，非红）
            chkC = {"name": "C_js_scroll"}
            if mark.get("found"):
                s = await cdp.eval_js(scroll_js('[data-e2-scroll-target="1"]', 120))
                chkC["scroll"] = s
                movedC = s.get("found") and s.get("after") != s.get("before")
                chkC["moved"] = movedC
                chkC["verdict"] = "绿" if movedC else "红"
                chkC["notes"] = [f"scrollTop {s.get('before')} → {s.get('after')}（scrollHeight={s.get('scrollHeight')} clientHeight={s.get('clientHeight')}）"]
            else:
                chkC["verdict"] = "当前不可判定"
                chkC["notes"] = ["无真可滚动容器（scrollHeight<=clientHeight 普遍存在即环境态，不判产品红）"]
            result["checks"]["C"] = chkC

            vs = [c["verdict"] for c in result["checks"].values()]
            result["verdict"] = "绿" if all(v == "绿" for v in vs) else str({k: v["verdict"] for k, v in result["checks"].items()})
            return await finish(result)


async def finish(result):
    path = dump_evidence("e2_base_selftest", result)
    result["_evidence"] = path
    print(json.dumps({"verdict": result["verdict"],
                      "checks": {k: v.get("verdict") for k, v in result["checks"].items()}}, ensure_ascii=False))
    return result


asyncio.run(main())
