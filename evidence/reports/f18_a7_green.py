# -*- coding: utf-8 -*-
"""F18 A7 · 修复后绿证（通道 B / J1）：motion.div 零不可达溢出 + wheel 至底末条/fold 全可见。
前置：vite HMR 已生效（panel inlineH 应为 '100%'）。红先证对照见 f18_a7_red.py（RED-A/B 双红）。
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

from e1_cdp_lib import connect_page  # noqa: E402
from f18_b2_lib import AssertLog  # noqa: E402
from f18_a7_red import ATTR_JS, RESET_OUTER_JS  # noqa: E402
from f18_b2c_common import DLIST_STATE_JS, TARGET, LockTimeout, acquire_lock, dump_ev, ensure_target, shot  # noqa: E402


async def run():
    A = AssertLog()
    ev = {"case": "a7_green", "target": TARGET, "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    try:
        lock = await acquire_lock("f18_a7_green", 70, wait=55)
    except LockTimeout:
        ev["verdict"] = "当前不可判定（锁争用 >55s）"
        dump_ev("a7_green", ev)
        return
    try:
        async with connect_page() as cdp:
            st0 = await ensure_target(cdp, fold_collapsed=True)
            A.check(bool(st0), "器械自检：目标会话委派区在场", f"items={st0 and st0.get('itemCount')}")
            if not st0:
                ev["verdict"] = "当前不可判定（目标未就位）"
                return
            # ---- fit 复测（HMR 后）----
            ev["outer_reset"] = await cdp.eval_js(RESET_OUTER_JS, timeout=10)
            ev["attr_after"] = await cdp.eval_js(ATTR_JS, timeout=10)
            aa = ev["attr_after"] or {}
            p, m = aa.get("panel") or {}, aa.get("motionDiv") or {}
            ev["overflow_px"] = (m.get("sh", 0) - m.get("ch", 0)) if m else None
            A.check(p.get("inlineH") == "100%", "HMR 生效：面板 inline height=100%",
                    f"inlineH={p.get('inlineH')!r} computedH={p.get('computedH')}")
            A.check(bool(m) and (m.get("sh", 0) - m.get("ch", 0)) <= 1,
                    "GREEN-A：motion.div 零不可达溢出（sh-ch<=1）", f"sh={m.get('sh')} ch={m.get('ch')}")
            # ---- J1：真实 wheel 至底（正向断言全可见；先内列表置顶，防残留 at-bottom 使 wheel 无位移可测）----
            INNER_RESET_JS = r"""(() => {
              const sec = document.querySelector('[data-testid="delegated-section"]');
              if (!sec) return { reset: false };
              let list = null;
              for (const el of sec.querySelectorAll('div')) {
                if (el.scrollHeight > el.clientHeight + 10 && el.clientHeight > 30) { list = el; break; }
              }
              if (!list) return { reset: false };
              const before = list.scrollTop;
              list.scrollTop = 0;
              list.dispatchEvent(new Event('scroll', { bubbles: true }));
              return { reset: true, before, after: list.scrollTop };
            })()"""
            ev["inner_reset"] = await cdp.eval_js(INNER_RESET_JS, timeout=10)
            st_base = await cdp.eval_js(DLIST_STATE_JS, timeout=10)  # wheel 位移基准 = reset 后态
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
                wheel_ok = stm.get("st", 0) > (st_base.get("st", 0) or 0)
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
            fold_vis = bool(fd) and 0 <= fd.get("top", -1) and fd.get("bottom", -999) <= vh
            ev["j1_after"] = {"st": st2.get("st"), "ch": st2.get("ch"), "sh": st2.get("sh"),
                              "lastRect": lr, "fold": fd, "at_bottom": at_bottom,
                              "last_visible": last_vis, "fold_visible": fold_vis, "vh": vh}
            A.check(at_bottom, "J1②：滚动至底", f"st/ch/sh={st2.get('st')}/{st2.get('ch')}/{st2.get('sh')}")
            A.check(last_vis, "J1②-GREEN：末条视口内 + 行高>=25px", f"last={lr} vh={vh}")
            A.check(fold_vis, "J1②-GREEN：fold 行视口内", f"fold={fd} vh={vh}")
            A.check(wheel_ok, "J1③：真实 wheel 位移发生（非 js 降级）", f"wheel_moved={wheel_ok}")
            ev["shot"] = await shot(cdp, "a7_green")
            ev["verdict"] = ("绿（真滚轮）" if (A.all_ok and wheel_ok)
                             else ("绿（js 降级登记）" if A.all_ok else "红"))
    except Exception as e:
        ev["verdict"] = f"当前不可判定（{type(e).__name__}: {str(e)[:150]}）"
    finally:
        await lock.__aexit__(None, None, None)
    ev["asserts"] = A.records
    dump_ev("a7_green", ev)
    print(json.dumps({"verdict": ev.get("verdict"), "overflow_px": ev.get("overflow_px"),
                      "j1_after": ev.get("j1_after"),
                      "panel": (ev.get("attr_after") or {}).get("panel"),
                      "motionDiv": (ev.get("attr_after") or {}).get("motionDiv"),
                      "asserts": A.records}, ensure_ascii=False, indent=1))


sys.exit(asyncio.run(asyncio.wait_for(run(), timeout=80)))
