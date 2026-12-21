# -*- coding: utf-8 -*-
"""K1 重采（reload 后）：C-2-1 reload 自检 → 面板/样张导航 → mermaid 有区分力判据 → 帧证据 + I8。

背景：16:51 首次 import('mermaid') 落入 vite 重优化窗口悬挂，useMermaid 单例 Promise
永不结算 ⇒ 永久 Spin。主 URL 现已可服务（diag_mermaid_deps_chain 实证 200/真 JS）。
本脚本 reload 页面（观测性动作，非重启实例）后全新 import，判别瞬时悬挂 vs 持久断供。
"""
import asyncio
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from b1_lib import (INSTALL_TRUST_PROBE_JS, dump, ensure_panel_open,  # noqa: E402
                    expect_assert, green_assert,
                    img_diff, img_stats, shot, zones)
from b1_run import SAMPLE_MD, _assert, _click_trust_summary, open_md_in_tree, rect_of  # noqa: E402
from pw_e2lib import click_selector, wait_for  # noqa: E402
from pw_lib import ev, pw_connect  # noqa: E402

GET_EVENTS_T = "(() => (window.__pw_events || []).slice())()"

PREVIEW_DOM_V2_JS = r"""(() => {
  const p = document.querySelector('[data-testid="ide-panel-editor-preview"]');
  if (!p) return {present: false};
  const svgs = Array.from(p.querySelectorAll('svg')).map(s => ({
    cls: s.getAttribute('class') || '', id: s.getAttribute('id') || '',
    w: Math.round(s.getBoundingClientRect().width), h: Math.round(s.getBoundingClientRect().height),
    children: s.children.length,
    spinner: /spin/i.test(s.getAttribute('class') || ''),
    mermaidish: /mermaid/i.test((s.getAttribute('class') || '') + (s.getAttribute('id') || ''))
      || (!!s.getAttribute('viewBox') && s.children.length > 2 && !/spin/i.test(s.getAttribute('class') || '')),
  }));
  const host = p.querySelector('.mermaid, [class*="mermaid" i]');
  const shadowSvgs = [];
  if (host && host.shadowRoot) {
    host.shadowRoot.querySelectorAll('svg').forEach(s => shadowSvgs.push({
      w: Math.round(s.getBoundingClientRect().width), h: Math.round(s.getBoundingClientRect().height),
      children: s.children.length, id: s.getAttribute('id') || ''}));
  }
  return {present: true,
    h1: p.querySelectorAll('h1').length,
    h1_text: (p.querySelector('h1')?.textContent || '').trim(),
    table: p.querySelectorAll('table').length, table_rows: p.querySelectorAll('table tr').length,
    svg_total: svgs.length, svgs,
    spinner_count: svgs.filter(s => s.spinner).length,
    mermaidish_count: svgs.filter(s => s.mermaidish).length + shadowSvgs.length,
    shadow_svgs: shadowSvgs,
    host_html_len: host ? host.innerHTML.length : null,
    host_has_svg: host ? !!host.querySelector('svg') : null,
    errs: Array.from(p.querySelectorAll('[class*="error" i]')).map(e =>
      (e.textContent || '').replace(/\s+/g, ' ').slice(0, 120)),
    text_head: (p.textContent || '').replace(/\s+/g, ' ').slice(0, 80)};
})()"""


async def main():
    result = {"case": "K1_默认预览上屏（reload 后重采 v2）", "i7": {}, "i8": {}, "verdict": None}
    async with pw_connect() as w:
        page = w.page
        # ---- C-2-1 reload 类自检：reload 前 timeOrigin / 后已变 + navType=reload
        before = await ev(page, "({timeOrigin: Math.round(performance.timeOrigin)})")
        await page.reload(timeout=60000, wait_until="domcontentloaded")
        await wait_for(page, "document.querySelectorAll('textarea').length > 0", 90, "agents page after reload")
        # reload 清空 window 状态——重装信任探针（I7: get __pw_events 存在）
        await ev(page, INSTALL_TRUST_PROBE_JS)
        probe_chk = await ev(page, "!!window.__pw_trust_installed")
        result["i7"]["trust_probe_reinstalled"] = probe_chk
        after = await ev(page, "({timeOrigin: Math.round(performance.timeOrigin), navType: performance.getEntriesByType('navigation')[0]?.type})")
        result["i7"]["reload"] = {
            "timeOrigin_before": before["timeOrigin"], "timeOrigin_after": after["timeOrigin"],
            "changed": after["timeOrigin"] != before["timeOrigin"],
            "nav_type": after.get("navType")}
        await asyncio.sleep(2.0)

        # ---- 面板 + 样张导航（reload 后 store 复位，真实树导航）
        op = await ensure_panel_open(page)
        result["open_panel"] = {"present": op.get("zones", {}).get("panel_present") or op.get("already")}
        od = await open_md_in_tree(page, SAMPLE_MD)
        result["open_md"] = {"skipped": od.get("skipped"),
                             "toolbar": (od.get("open") or {}).get("toolbar_after") or od.get("toolbar")}
        # ---- mermaid 加载观察窗（大模块首载给足 90s；每 10s 采样）
        samples = {}
        for i in range(9):
            await asyncio.sleep(10)
            pdom = await ev(page, PREVIEW_DOM_V2_JS)
            samples[f"t+{(i+1)*10}s"] = {k: pdom.get(k) for k in
                                         ("spinner_count", "mermaidish_count", "host_html_len",
                                          "host_has_svg", "svg_total")}
            if pdom.get("mermaidish_count", 0) > 0 or pdom.get("errs"):
                break
        pdom = await ev(page, PREVIEW_DOM_V2_JS)
        result["preview_dom"] = pdom
        result["load_samples"] = samples
        z = await zones(page)
        result["zones"] = {k: z.get(k) for k in ("preview_body", "preview_toggle_state",
                                                 "editor_body_monaco", "editor_toolbar_path")}
        # ---- 帧证据（预览态 vs 源码态同 clip）
        editor_rect = await rect_of(page, '[data-testid="ide-panel-editor"]')
        clip = {"x": max(0, editor_rect["x"] - 2), "y": max(0, editor_rect["y"] - 2),
                "width": editor_rect["width"] + 4, "height": editor_rect["height"] + 4}
        f_preview = await shot(page, "k1_v2_preview_frame", clip)
        t0 = await ev(page, "Math.round(performance.now())")
        await click_selector(page, '[data-testid="ide-panel-editor-preview-toggle"]')
        await wait_for(page, "document.querySelectorAll('[data-testid=\"ide-panel-editor-body\"] .monaco-editor').length > 0",
                       timeout=25, desc="monaco mounted")
        await asyncio.sleep(1.2)
        trust_ev = await ev(page, GET_EVENTS_T)
        result["toggle_to_source_trust"] = _click_trust_summary(trust_ev, t0)
        f_source = await shot(page, "k1_v2_source_frame", clip)
        z_src = await zones(page)
        result["source_zones"] = {k: z_src.get(k) for k in ("preview_body", "editor_body_monaco", "preview_toggle_state")}
        t1 = await ev(page, "Math.round(performance.now())")
        await click_selector(page, '[data-testid="ide-panel-editor-preview-toggle"]')
        await wait_for(page, "document.querySelectorAll('[data-testid=\"ide-panel-editor-preview\"]').length > 0",
                       timeout=25, desc="preview remounted")
        trust_ev2 = await ev(page, GET_EVENTS_T)
        result["toggle_back_trust"] = _click_trust_summary(trust_ev2, t1)
        # 切回预览后 mermaid 需重挂载（组件 remount，mermaid 模块已缓存，秒级）
        await asyncio.sleep(6.0)
        pdom2 = await ev(page, PREVIEW_DOM_V2_JS)
        result["preview_dom_after_roundtrip"] = {k: pdom2.get(k) for k in
                                                 ("mermaidish_count", "spinner_count", "host_html_len")}
        result["frames"] = {
            "preview_png": f_preview, "preview_stats": img_stats(f_preview),
            "source_png": f_source, "source_stats": img_stats(f_source),
            "diff": img_diff(f_preview, f_source),
        }
        # ---- I7（v2：mermaid 判据有区分力；needle 不入 K1 链）
        fd = result["frames"]["diff"]
        result["i7"]["checks"] = {
            "reload_happened": result["i7"]["reload"]["changed"] and result["i7"]["reload"]["nav_type"] == "reload",
            "preview_anchor_hits": pdom.get("present") is True and pdom.get("h1", 0) > 0,
            "mermaid_real_render": pdom.get("mermaidish_count", 0) > 0 and not pdom.get("spinner_count", 1),
            "frames_nonblank": result["frames"]["preview_stats"]["nonblank"] and result["frames"]["source_stats"]["nonblank"],
            "frames_differ": fd["differ"],
            "file_on_disk": os.path.isfile(SAMPLE_MD),
        }
        result["i7"]["pass"] = all(result["i7"]["checks"].values())
        # ---- I8 RED ×3（svg=0 / spinner 判据区分力 / 帧零差异）
        result["i8"]["red"] = [
            expect_assert(lambda: _assert(pdom.get("mermaidish_count", 1) == 0,
                                          f"counterfactual: mermaidish==0 (got {pdom.get('mermaidish_count')})"),
                          "K1v2-RED1: 断言无 mermaid svg"),
            expect_assert(lambda: _assert(pdom.get("spinner_count", 0) > 0,
                                          f"counterfactual: spinner>0 (got {pdom.get('spinner_count')})——判据须区分转圈与真渲染"),
                          "K1v2-RED2: 断言仍处加载态"),
            expect_assert(lambda: _assert(fd["changed_ratio"] == 0.0,
                                          f"counterfactual: 帧零差异 (got {fd['changed_ratio']})"),
                          "K1v2-RED3: 断言两态帧相同"),
        ]
        evd = {}
        green = lambda: (
            _assert(pdom.get("present"), "预览体在场"),
            _assert(pdom.get("h1", 0) > 0, f"h1（got {pdom.get('h1')}）"),
            _assert(pdom.get("table", 0) > 0, f"table（got {pdom.get('table')}）"),
            _assert(pdom.get("mermaidish_count", 0) > 0,
                    f"mermaid 真渲染（mermaidish={pdom.get('mermaidish_count')}，spinner={pdom.get('spinner_count')}）"),
            _assert(fd["differ"], f"帧差异（{fd['changed_ratio']}）"),
            _assert(result["source_zones"].get("editor_body_monaco", 0) > 0, "源码态 Monaco"),
        )
        result["i8"]["green"] = green_assert(green, "K1v2-GREEN", evd)
        result["_evidence_extra"] = evd
        if not result["i7"]["pass"]:
            result["verdict"] = "当前不可判定" if not result["i7"]["checks"]["reload_happened"] else "未达成"
            result["notes"] = [f"I7：{result['i7']['checks']}"]
        elif result["i8"]["green"]["passed"] and all(r["ok"] for r in result["i8"]["red"]):
            result["verdict"] = "达成"
        else:
            result["verdict"] = "未达成"
            result["notes"] = [f"green={result['i8']['green'].get('err')} red={[r['ok'] for r in result['i8']['red']]}"]
        dump("k1_preview_v2", result)
        print(json.dumps({"verdict": result["verdict"],
                          "mermaid": {k: pdom.get(k) for k in ("mermaidish_count", "spinner_count", "host_html_len", "errs")},
                          "frames_diff": fd, "i7": result["i7"]["checks"]},
                         ensure_ascii=False, indent=1))


GET_EVENTS_T = "(() => (window.__pw_events || []).slice())()"

asyncio.run(main())
