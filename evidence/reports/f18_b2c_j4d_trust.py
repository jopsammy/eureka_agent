# -*- coding: utf-8 -*-
"""F18 B2c · J4d trust 见证补采（修正时间域：performance.now 域过滤）。
三证：① Input.dispatchMouseEvent 返回（CDP ack）② DOM 状态迁移 9→12 ③ isTrusted=true 当场读取。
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

from e1_cdp_lib import connect_page, get_page_target, log  # noqa: E402
from f18_b2_lib import AssertLog, TRUST_EVENTS_SINCE_JS, cdp_click_xy, port_owners_check  # noqa: E402
from f18_b2c_common import (DLIST_STATE_JS, ITEM_COUNT, TARGET, LockTimeout, acquire_lock,  # noqa: E402
                             dump_ev, ensure_target, shot)


async def run():
    A = AssertLog()
    ev = {"case": "j4d_trust", "target": TARGET, "ts_run": time.strftime("%Y-%m-%d %H:%M:%S")}
    ev["i7_port"] = port_owners_check()
    ev["i7_port"]["note"] = "4096 未拉起（渲染层案不依赖核）；I7 判定域=5173/9333"
    A.check(bool(ev["i7_port"]["owners"].get(5173)) and bool(ev["i7_port"]["owners"].get(9333)),
            "I7-进程类：5173/9333 owner 在场（4096 不依赖）")
    try:
        lock = await acquire_lock("f18_b2c_j4d_trust", 120, wait=60)
    except LockTimeout:
        ev["verdict"] = "当前不可判定（锁争用 >120s）"
        ev["asserts"] = A.records
        dump_ev("j4d_trust", ev)
        return
    try:
        get_page_target()
        async with connect_page() as cdp:
            st0 = await ensure_target(cdp, fold_collapsed=True)
            A.check(bool(st0), "I7-DOM类：委派区在场 + active==TARGET", f"items={st0 and st0.get('itemCount')}")
            if not st0:
                ev["verdict"] = "当前不可判定（目标会话委派区未就位）"
                return
            fxy = st0.get("fold")
            ev["fold"] = fxy
            A.check(bool(fxy), "J4d①：omitted 徽标在场", json.dumps(fxy, ensure_ascii=False))
            if not fxy:
                ev["verdict"] = "当前不可判定（无收纳态：fold 行不在场）"
                return
            A.check("已收纳" in (fxy.get("text") or ""), "J4d①：徽标文本含「已收纳」", fxy.get("text"))
            count_before = await cdp.eval_js(ITEM_COUNT)
            since = await cdp.eval_js("Math.round(performance.now()) - 100")
            dispatch_ok = True
            try:
                await cdp_click_xy(cdp, fxy["x"], fxy["y"])  # 证①：CDP ack（异常即 dispatch_ok=False）
            except Exception as e:
                dispatch_ok = False
                ev["dispatch_err"] = f"{type(e).__name__}: {str(e)[:120]}"
            await asyncio.sleep(1.2)
            count_after = await cdp.eval_js(ITEM_COUNT)
            tev = await cdp.eval_js(TRUST_EVENTS_SINCE_JS + f"({since})")
            clicks = [e for e in tev if e["type"] == "click"]
            trusted = any(e["isTrusted"] for e in clicks)
            ev["click"] = {"before": count_before, "after": count_after, "dispatch_ok": dispatch_ok,
                           "clicks": clicks[-4:], "trusted": trusted}
            A.check(dispatch_ok, "证①：Input.dispatchMouseEvent 返回（CDP ack）")
            A.check(trusted, "证③：isTrusted=true 当场读取", json.dumps(clicks[-2:], ensure_ascii=False))
            A.expect_fail(count_after < count_before, "RED-J4d：展开后条目减少（反事实）")
            A.check(count_after > count_before, "证②：DOM 状态迁移 展开后条目增加", f"{count_before}->{count_after}")
            items = await cdp.eval_js(r"""(() => Array.from(document.querySelectorAll('[data-delegation-key]')).map(e => { const r = e.getBoundingClientRect(); return { top: Math.round(r.top), bottom: Math.round(r.bottom), h: Math.round(r.height) }; }))()""")
            vh = (await cdp.eval_js("innerHeight")) or 602
            in_vp = [i for i in items if 0 <= i["top"] and i["bottom"] <= vh and i["h"] >= 25]
            ev["items_after"] = {"total": len(items), "in_vp": len(in_vp)}
            A.check(len(items) >= 12, "J4d③：展开后 ≥12 条", f"={len(items)}")
            A.check(len(in_vp) >= 6, "J4d③：视口内可见 ≥6", f"in_vp={len(in_vp)} vh={vh}")
            fold_gone = await cdp.eval_js("(() => !document.querySelector('[data-delegation-fold-key]'))()")
            A.check(fold_gone, "J4d④：展开后提示行退场")
            ev["shot"] = await shot(cdp, "j4d_trust")
            ev["frame_evidence"] = "已得（帧管线活：展开后截图在案）"
            ev["verdict"] = "绿（trusted 当场证在案）" if A.all_ok else (
                "部分达成（DOM 迁移证有，trust 当场证缺失）" if (dispatch_ok and count_after > count_before and not trusted) else "红")
    except Exception as e:
        ev["verdict"] = f"当前不可判定（{type(e).__name__}: {str(e)[:150]}）"
    finally:
        await lock.__aexit__(None, None, None)
    ev["asserts"] = A.records
    dump_ev("j4d_trust", ev)
    print(json.dumps({"verdict": ev.get("verdict"), "click": ev.get("click"),
                      "fail": [r for r in A.records if not r["ok"]]}, ensure_ascii=False, indent=1))


sys.exit(asyncio.run(asyncio.wait_for(run(), timeout=85)))
