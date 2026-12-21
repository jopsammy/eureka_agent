# -*- coding: utf-8 -*-
"""K2 终版：完整重跑（往返 + 双向持久 + trusted 证据；修正 reopen 检查）。"""
import asyncio
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from b1_lib import (click_selector_or_none, dump, ensure_panel_open,  # noqa: E402
                    expect_assert, green_assert, img_stats, shot)
from b1_run import SAMPLE_MD, _assert, _click_trust_summary, open_md_in_tree  # noqa: E402
from pw_e2lib import wait_for  # noqa: E402
from pw_lib import ev, pw_connect  # noqa: E402

GET_EVENTS = "(() => (window.__pw_events || []).slice())()"
FP = SAMPLE_MD.replace("\\", "/")
TOGGLE = '[data-testid="ide-panel-editor-preview-toggle"]'


async def robust_panel_toggle(page, want_open: bool) -> dict:
    from b1_lib import zones as _z
    z = await _z(page)
    if z.get("panel_present") is want_open:
        return {"already": True}
    r = await click_selector_or_none(page, '[data-testid="ide-panel-toggle"]')
    try:
        await wait_for(page, ("!!" if want_open else "!") + "document.querySelector('[data-testid=\"ide-panel\"]')",
                       timeout=20, desc=f"panel {'open' if want_open else 'closed'}")
        return {"clicked": r, "ok": True}
    except TimeoutError:
        pass
    # 坐标真实点击兜底
    info = await ev(page, "(() => { const b = document.querySelector('[data-testid=\"ide-panel-toggle\"]');"
                          " if (!b) return null; const r = b.getBoundingClientRect();"
                          " return {x: r.x + r.width/2, y: r.y + r.height/2}; })()")
    if not info:
        return {"error": "no toggle button"}
    await page.mouse.click(info["x"], info["y"])
    await wait_for(page, ("!!" if want_open else "!") + "document.querySelector('[data-testid=\"ide-panel\"]')",
                   timeout=25, desc=f"panel {'open' if want_open else 'closed'} (mouse)")
    return {"locator_click": r, "mouse_click": info, "ok": True}


async def read_state(page):
    return await ev(page, "(() => { const t = document.querySelector('[data-testid=\"ide-panel-editor-preview-toggle\"]');"
                          " return {panel: !!document.querySelector('[data-testid=\"ide-panel\"]'),"
                          " toolbar: document.querySelector('[data-testid=\"ide-panel-editor-toolbar\"]')?.getAttribute('data-path') ?? '',"
                          " data_preview: t?.getAttribute('data-preview') ?? null,"
                          " preview_body: document.querySelectorAll('[data-testid=\"ide-panel-editor-preview\"]').length,"
                          " monaco: document.querySelectorAll('[data-testid=\"ide-panel-editor-body\"] .monaco-editor').length}; })()")


async def main():
    result = {"case": "K2_切换往返+持久（终版 v2）", "i7": {}, "i8": {}, "verdict": None}
    async with pw_connect() as w:
        page = w.page
        await robust_panel_toggle(page, True)
        await ev(page, "window.__pw_events = []")  # 探针监听器仍在，仅清数组
        # 打开样张（应直接预览态——store 持久 true）
        od = await open_md_in_tree(page, SAMPLE_MD)
        toolbar = (od.get("open") or {}).get("toolbar_after") or od.get("toolbar")
        result["open"] = {"toolbar": toolbar}
        await wait_for(page, "document.querySelectorAll('[data-testid=\"ide-panel-editor-preview\"]').length > 0",
                       25, "preview mounted on open")
        s0 = await read_state(page)
        result["start"] = s0
        await shot(page, "k2_v2_preview_before")

        # ---- 往返（trusted）
        t1 = await ev(page, "Math.round(performance.now())")
        await click_selector_or_none(page, TOGGLE)
        await wait_for(page, "document.querySelectorAll('[data-testid=\"ide-panel-editor-body\"] .monaco-editor').length > 0", 25, "source mode")
        await asyncio.sleep(1.0)
        tr1 = _click_trust_summary(await ev(page, GET_EVENTS), t1)
        s1 = await read_state(page)
        await shot(page, "k2_v2_source")
        t2 = await ev(page, "Math.round(performance.now())")
        await click_selector_or_none(page, TOGGLE)
        await wait_for(page, "document.querySelectorAll('[data-testid=\"ide-panel-editor-preview\"]').length > 0", 25, "preview back")
        await asyncio.sleep(1.0)
        tr2 = _click_trust_summary(await ev(page, GET_EVENTS), t2)
        s2 = await read_state(page)
        result["roundtrip"] = {"to_source": {"trust": tr1, "state": s1},
                               "to_preview": {"trust": tr2, "state": s2}}

        # ---- 持久 A（true 保持）：关 → 开 → 文件保持打开 → data_preview=true
        await robust_panel_toggle(page, False)
        await asyncio.sleep(0.8)
        await robust_panel_toggle(page, True)
        await asyncio.sleep(1.2)
        od_a = await open_md_in_tree(page, SAMPLE_MD)
        await asyncio.sleep(1.2)
        sa = await read_state(page)
        await shot(page, "k2_v2_reopen_true")
        result["persist_A"] = {"reopen_toolbar": (od_a.get("open") or {}).get("toolbar_after") or od_a.get("toolbar"), "state": sa}

        # ---- 持久 B（false 保持——区分默认值与真持久）
        t3 = await ev(page, "Math.round(performance.now())")
        await click_selector_or_none(page, TOGGLE)
        await wait_for(page, "document.querySelectorAll('[data-testid=\"ide-panel-editor-body\"] .monaco-editor').length > 0", 25, "source mode B")
        tr3 = _click_trust_summary(await ev(page, GET_EVENTS), t3)
        await robust_panel_toggle(page, False)
        await asyncio.sleep(0.8)
        await robust_panel_toggle(page, True)
        await asyncio.sleep(1.2)
        od_b = await open_md_in_tree(page, SAMPLE_MD)
        await asyncio.sleep(1.2)
        sb = await read_state(page)
        await shot(page, "k2_v2_reopen_false")
        result["persist_B"] = {"toggle_trust": tr3,
                               "reopen_toolbar": (od_b.get("open") or {}).get("toolbar_after") or od_b.get("toolbar"),
                               "state": sb}
        # ---- 复原预览态
        t4 = await ev(page, "Math.round(performance.now())")
        await click_selector_or_none(page, TOGGLE)
        try:
            await wait_for(page, "document.querySelectorAll('[data-testid=\"ide-panel-editor-preview\"]').length > 0", 25, "restore preview")
        except TimeoutError:
            pass
        tr4 = _click_trust_summary(await ev(page, GET_EVENTS), t4)
        result["restore"] = {"trust": tr4, "state": await read_state(page)}

        all_trust = [tr1, tr2, tr3, tr4]
        result["i7"] = {
            "trusted_clicks": all(t.get("trusted", 0) > 0 and t.get("trusted") == t.get("clicks") for t in all_trust),
            "state_transitions": s1.get("data_preview") == "false" and s1.get("monaco", 0) > 0
            and s2.get("data_preview") == "true" and s2.get("preview_body", 0) > 0,
            "reopen_kept_file_A": (result["persist_A"]["reopen_toolbar"] == FP) and sa.get("toolbar") == FP,
            "reopen_kept_file_B": (result["persist_B"]["reopen_toolbar"] == FP) and sb.get("toolbar") == FP,
        }
        result["i7"]["pass"] = all(result["i7"].values())
        flat = [{"clicks": t.get("clicks"), "trusted": t.get("trusted")} for t in all_trust]
        result["i8"]["red"] = expect_assert(
            lambda: _assert(all(t["trusted"] == 0 for t in flat),
                            f"counterfactual: trusted==0 (got {flat})"),
            "K2-RED: 断言切换点击全部 untrusted")
        evd = {}
        green = lambda: (
            _assert(s1.get("monaco", 0) > 0 and s1.get("preview_body", 0) == 0, f"切源码态（{s1}）"),
            _assert(s2.get("preview_body", 0) > 0 and s2.get("data_preview") == "true", f"切回预览（{s2}）"),
            _assert(sa.get("data_preview") == "true" and sa.get("preview_body", 0) > 0,
                    f"重开保持预览态（got {sa.get('data_preview')}）"),
            _assert(sb.get("data_preview") == "false" and sb.get("monaco", 0) > 0,
                    f"源码态重开保持源码态（got {sb.get('data_preview')}）——区分默认值与真持久"),
        )
        result["i8"]["green"] = green_assert(green, "K2-GREEN: 往返+双向持久", evd)
        result["_evd"] = evd
        result["frames_stats"] = {"source": img_stats(os.path.join(HERE, "k2_v2_source.png"))}
        if not result["i7"]["pass"]:
            result["verdict"] = "当前不可判定"
            result["notes"] = [f"I7：{result['i7']}"]
        elif result["i8"]["green"]["passed"] and result["i8"]["red"]["ok"]:
            result["verdict"] = "达成"
        else:
            result["verdict"] = "未达成"
            result["notes"] = [result["i8"]["green"].get("err", "")]
        dump("k2_toggle_persist_v2", result)
        print(json.dumps({"verdict": result["verdict"], "i7": result["i7"],
                          "green_err": result["i8"]["green"].get("err"),
                          "red_ok": result["i8"]["red"]["ok"]}, ensure_ascii=False))


asyncio.run(main())
