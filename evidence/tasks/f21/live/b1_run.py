# -*- coding: utf-8 -*-
"""F21 B1 主执行器：K1~K4 渲染/观感类活体复核（真实 dev 实例，playwright 主轨）。

用法：
  python b1_run.py                     # 全流程
  python b1_run.py --only recon,k3a    # 阶段重入
证据前缀：k1_ / k2_ / k3_ / k4_（帧 png + 断言 json + I7 + I8 红先证）。
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from b1_lib import (GET_TRUST_EVENTS_JS, INSTALL_TRUST_PROBE_JS, LIVE_DIR,  # noqa: E402
                    NEEDLE, ZONES_JS, dump, ensure_env_health, ensure_panel_closed,
                    ensure_panel_open, expect_assert, green_assert, img_diff,
                    img_stats, inject_prompt, log, shot, tree_expand_dir,
                    tree_open_file, wait_file_on_disk, zones)
from pw_e2lib import (GET_ACTIVE_JS, cdp_lock, ensure_active_session,  # noqa: E402
                      ensure_sessions_tab, click_selector, wait_for)
from pw_lib import core_find_needle, db_core_id, ev, pw_connect  # noqa: E402

SAMPLE_MD = r"d:\eureka_agent\test_reports\f21\live\sample_k1.md"
STATE_PATH = os.path.join(LIVE_DIR, "k0_state.json")


def load_state() -> dict:
    if os.path.isfile(STATE_PATH):
        return json.load(open(STATE_PATH, encoding="utf-8"))
    return {}


def save_state(st: dict):
    with open(STATE_PATH, "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False, indent=1)


async def rect_of(page, sel: str):
    return await ev(page, "(() => { const el = document.querySelector(%s);"
                          " if (!el) return null; const r = el.getBoundingClientRect();"
                          " return {x: r.x, y: r.y, width: r.width, height: r.height}; })()"
                    % json.dumps(sel))


async def prepare_page(page) -> dict:
    ob = await ev(page, "(() => ({flag: localStorage.getItem('onboarding-completed'), hash: location.hash}))()")
    if ob.get("flag") != "true":
        return {"ok": False, "reason": "onboarding 屏障", "raw": ob}
    if ob.get("hash") != "#/agents":
        await ev(page, "location.hash = '#/agents'")
        await wait_for(page, "document.querySelectorAll('textarea').length > 0", 60, "agents page")
    r = await ensure_sessions_tab(page)
    return {"ok": True, "onboarding": ob, "sessions_tab": r}


# ================================================================ Phase: recon

async def phase_recon(page, st: dict) -> dict:
    out = {"ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    out["env_health"] = await ensure_env_health(page)
    out["prepare"] = await prepare_page(page)
    out["active"] = await ev(page, GET_ACTIVE_JS)
    out["sessions"] = await ev(page, "(() => Array.from(document.querySelectorAll('[data-rfd-drag-handle-draggable-id]')).map(e => e.getAttribute('data-rfd-drag-handle-draggable-id')).filter(v => /^session_\\d+_/.test(v || '')))()")
    out["new_chat_btns"] = await ev(page, "(() => { const c=[]; for (const b of document.querySelectorAll('button')) { const t=(b.getAttribute('title')||'')+'|'+(b.getAttribute('aria-label')||''); if (/新建|新会话|新对话|new chat|new session|创建/i.test(t)) c.push({title:b.getAttribute('title'),aria:b.getAttribute('aria-label')}); } return c; })()")
    panel_before = await zones(page)
    out["panel_before_open"] = panel_before.get("panel_present")
    if not panel_before.get("panel_present"):
        out["open_panel"] = await ensure_panel_open(page)
    await asyncio.sleep(1.5)  # 树首载
    z = await zones(page)
    out["zones"] = z
    out["tree_roots"] = await ev(page, "(() => Array.from(document.querySelectorAll('[data-testid=\"ide-panel-tree-root\"]')).map(e => (e.getAttribute('data-path') || e.textContent || '').trim()))()")
    out["tree_paths"] = await ev(page, "(() => Array.from(document.querySelectorAll('[data-testid=\"ide-panel-tree\"] span[data-path]')).map(e => e.getAttribute('data-path')).slice(0,200))()")
    dump("k0_recon", out)
    st["recon"] = {"active_session": out["active"].get("sessionId"),
                   "panel_open": True,
                   "tree_roots": out["tree_roots"],
                   "has_data": {"diff": z.get("diff_collapse", 0), "timeline": z.get("timeline_collapse", 0)}}
    save_state(st)
    log(f"recon: sessions={len(out['sessions'])} active={st['recon']['active_session']} "
        f"roots={out['tree_roots'][:3]} diff={z.get('diff_collapse')} timeline={z.get('timeline_collapse')}")
    return out


# ================================================================ Phase: k3a 无数据

async def pick_clean_session(page, st: dict, recon: dict) -> dict:
    """选一个无 diff/无 timeline 的会话（优先当前 → 近端既有 → 新建按钮）。"""
    trail = []
    cur = await ev(page, GET_ACTIVE_JS)
    cur_sid = cur.get("sessionId")
    z = await zones(page)
    trail.append({"sid": cur_sid, "diff": z.get("diff_collapse"), "timeline": z.get("timeline_collapse")})
    if z.get("diff_collapse", 1) == 0 and z.get("timeline_collapse", 1) == 0:
        return {"sid": cur_sid, "how": "current", "trail": trail}
    for sid in (recon.get("sessions") or [])[:5]:
        if sid == cur_sid:
            continue
        try:
            await ensure_active_session(page, sid=sid, timeout=15)
        except Exception as e:
            trail.append({"sid": sid, "switch_err": str(e)[:120]})
            continue
        await asyncio.sleep(1.2)
        z = await zones(page)
        trail.append({"sid": sid, "diff": z.get("diff_collapse"), "timeline": z.get("timeline_collapse")})
        if z.get("diff_collapse", 1) == 0 and z.get("timeline_collapse", 1) == 0:
            return {"sid": sid, "how": "switched", "trail": trail}
    # 兜底：新建会话按钮
    btns = recon.get("new_chat_btns") or []
    if btns:
        try:
            r = await click_button_title(page, btns[0].get("title") or btns[0].get("aria"))
            await asyncio.sleep(1.5)
            after = await ev(page, GET_ACTIVE_JS)
            z = await zones(page)
            trail.append({"new_chat": r, "sid": after.get("sessionId"),
                          "diff": z.get("diff_collapse"), "timeline": z.get("timeline_collapse")})
            if z.get("diff_collapse", 1) == 0 and z.get("timeline_collapse", 1) == 0:
                return {"sid": after.get("sessionId"), "how": "new_chat", "trail": trail}
        except Exception as e:
            trail.append({"new_chat_err": str(e)[:160]})
    return {"sid": cur_sid, "how": "fallback_current_with_data", "trail": trail}


async def click_button_title(page, title_text: str):
    idx = await ev(page, "(() => { const bs = Array.from(document.querySelectorAll('button'));"
                          " return bs.findIndex(b => (b.getAttribute('title')||'') === %s"
                          " || (b.getAttribute('aria-label')||'') === %s); })()"
                    % (json.dumps(title_text), json.dumps(title_text)))
    if idx is None or idx < 0:
        return {"found": False}
    loc = page.locator("button").nth(idx)
    await loc.click(timeout=8000)
    return {"found": True, "index": idx}


async def phase_k3a(page, st: dict, recon: dict) -> dict:
    """K3a 无数据缺席（当前会话实况）。

    前驱 attempt1 已实证（attempt1_interrupted/k3_result.json check B）：面板 follow =
    filesystem（d:/eureka_agent 根 watcher 流）⇒ traces 恒非空（25s reload 竞速 0 缺席样本，
    首现 0.05s）——时间线缺席在 live dev 环境**结构性不可观测**（环境性，非产品缺陷）。
    故本 phase 断言面 = diff 区缺席（含旧空态占位件缺席）；时间线现状如实登记。
    """
    result = {"case": "K3a_无数据缺席", "i7": {}, "i8": {}, "verdict": None}
    cur = await ev(page, GET_ACTIVE_JS)
    st["session"] = cur.get("sessionId")
    save_state(st)
    await ensure_panel_open(page)
    await asyncio.sleep(1.0)
    z = await zones(page)
    # 补充读数：旧空态占位件 + follow 标签
    extra = await ev(page, r"""(() => ({
      diff_empty: document.querySelectorAll('[data-testid="ide-panel-diff-empty"]').length,
      timeline_empty: document.querySelectorAll('[data-testid="ide-panel-timeline-empty"]').length,
      follow: (document.querySelector('[data-testid="ide-panel-follow-select"]')?.textContent || '').trim().slice(0, 60),
      timeline_items: document.querySelectorAll('[data-testid="ide-panel-timeline-item"]').length,
    }))()""")
    result["zones_nodata"] = {**z, **extra}
    result["active_session"] = cur.get("sessionId")
    result["editor_rect"] = await rect_of(page, '[data-testid="ide-panel-editor"]')
    result["terminal_rect"] = await rect_of(page, '[data-testid="ide-panel-terminal"]')
    frame = await shot(page, "k3_nodata_panel")
    result["frame"] = {"png": frame, "stats": img_stats(frame)}
    # I7：DOM 类（锚点命中>0）+ 帧（非空白）
    result["i7"] = {
        "panel_anchor_hits": z.get("panel_present") is True,
        "terminal_anchor_hits": z.get("terminal", 0) > 0,
        "frame_nonblank": result["frame"]["stats"]["nonblank"],
        "active_session_present": bool(cur.get("sessionId")),
    }
    i7_ok = all(result["i7"].values())
    result["i7"]["pass"] = i7_ok
    # I8 RED：反事实——断言无数据态 diff 折叠头在场（必须 AssertionError）
    result["i8"]["red"] = expect_assert(
        lambda: _assert(z.get("diff_collapse", 0) > 0,
                        f"counterfactual: diff_collapse>0 in no-data state (got {z.get('diff_collapse')})"),
        "K3-RED: 无数据态断言 diff 折叠头在场")
    # I8 GREEN：diff 区缺席（新分区不渲染 + 旧空态占位件也不渲染）
    evd = {}
    green = lambda: (
        _assert(z.get("diff_collapse", 1) == 0, f"无数据态 diff 区缺席（got {z.get('diff_collapse')}）"),
        _assert(extra.get("diff_empty", 1) == 0, f"旧空态占位件 diff-empty 缺席（got {extra.get('diff_empty')}）——不占有效屏位"),
    )
    result["i8"]["green"] = green_assert(green, "K3-GREEN: 无数据态 diff 区 DOM 缺席+零占位", evd)
    result["_evidence_extra"] = evd
    result["timeline_state"] = {
        "present": z.get("timeline_collapse", 0) > 0,
        "items": extra.get("timeline_items"),
        "follow": extra.get("follow"),
        "note": "时间线缺席断言 = 当前不可判定（环境性：follow=filesystem 根 watcher 流恒非空；"
                "attempt1 25s reload 竞速无缺席样本）——按实现语义 traces>0 即有数据，非产品缺陷",
    }
    if not i7_ok:
        result["verdict"] = "当前不可判定"
        result["notes"] = ["I7 器械自检未过——不得报产品红/绿"]
    elif result["i8"]["red"]["ok"] and result["i8"]["green"]["passed"]:
        result["verdict"] = "达成（diff 缺席半场；时间线缺席=环境性当前不可判定）"
    else:
        result["verdict"] = "未达成"
        result["notes"] = [f"red_ok={result['i8']['red']['ok']} green={result['i8']['green']}"]
    dump("k3_nodata", result)
    st["k3a"] = {"zones": {k: result["zones_nodata"].get(k) for k in
                           ("diff_collapse", "diff_empty", "timeline_collapse", "timeline_items", "follow")},
                 "editor_rect": result["editor_rect"], "terminal_rect": result["terminal_rect"],
                 "verdict": result["verdict"]}
    save_state(st)
    return result


def _assert(cond, msg):
    if not cond:
        raise AssertionError(msg)
    return True


# ================================================================ Phase: 注入

async def phase_inject(page, st: dict) -> dict:
    """注入（真实键入）——仅驱动 K4 终端内容（K4PROBE 标记行）。

    样张 sample_k1.md 已在盘（attempt1 注入产物，16:51:33，含标题/GFM 表/mermaid），
    不重写；diff 浮现已登记结构性不可达（publishEc7Context 生产调用点=0，
    grep 独立复核 2026-10-05），故不等待 diff 折叠头。
    """
    result = {"case": "注入（K4PROBE 终端标记）", "ts": time.strftime("%H:%M:%S")}
    prompt = ("请只做一件事：运行 bash 命令 python -c \"print('K4PROBE:'+'A'*88)\" ，"
              "等它输出完成后回复一行「已完成」。不要做任何其他事。")
    sid = st.get("session")
    core_id = db_core_id(sid) if sid else None
    result["sid"] = sid
    result["core_id"] = core_id
    result["fixture_precheck"] = os.path.isfile(SAMPLE_MD)
    result["inject"] = await inject_prompt(page, prompt)
    # 核侧持久化前置（F16-E2-4）
    needle_hit = None
    if core_id and not isinstance(core_id, dict):
        for i in range(15):
            needle_hit = core_find_needle(core_id, NEEDLE)
            if needle_hit.get("hits", 0) > 0:
                break
            await asyncio.sleep(2.0)
    result["core_needle"] = needle_hit
    # 终端非空等待（deadline 180s；非闸门——超时则 K4 内容半场转不可判定）
    try:
        await wait_for(page,
                       "document.querySelectorAll('[data-testid=\"ide-panel-terminal-empty\"]').length === 0"
                       " && document.querySelectorAll('[data-testid=\"ide-panel-terminal\"]').length > 0",
                       timeout=180, desc="terminal non-empty")
        result["terminal_wait"] = "hit"
    except TimeoutError as e:
        result["terminal_wait"] = f"timeout: {str(e)[:150]}"
    await asyncio.sleep(2.0)
    result["zones_after"] = await zones(page)
    dump("k1_inject", result)
    st["inject"] = {"core_id": core_id,
                    "core_needle_hits": (needle_hit or {}).get("hits", 0),
                    "terminal_empty": result["zones_after"].get("terminal_empty"),
                    "diff": result["zones_after"].get("diff_collapse"),
                    "timeline": result["zones_after"].get("timeline_collapse")}
    save_state(st)
    return result


# ================================================================ Phase: k3b 有数据

async def phase_k3b(page, st: dict) -> dict:
    """K3b 有数据浮现 + 折叠往返。

    diff 浮现半场 = 结构性当前不可判定（publishEc7Context 生产调用点=0 ⇒
    ctx.affectedFiles 永不被发布；attempt1 findstr + 本轮 grep 独立双证）——
    非本批实施回归（条件渲染判据本身已由 K3a 缺席半场 + 单测 R3 有数据对照格钉住）。
    本 phase 断言面 = 时间线（traces>0 实况）浮现 + 折叠往返。
    """
    result = {"case": "K3b_有数据浮现+折叠往返", "i7": {}, "i8": {}, "verdict": None}
    z = await zones(page)
    tl_ok = z.get("timeline_collapse", 0) > 0
    diff_present = z.get("diff_collapse", 0) > 0
    result["zones_data"] = {**z, "diff_present_note":
                            "diff 浮现结构性不可达（publishEc7Context 生产零调用点）" if not diff_present else None}
    if tl_ok:
        r1 = await click_selector(page, '[data-testid="ide-panel-timeline-collapse"]')
        await asyncio.sleep(0.8)
        zc = await zones(page)
        f_collapsed = await shot(page, "k3_timeline_collapsed")
        tl_items_hidden = await ev(page, "document.querySelectorAll('[data-testid=\"ide-panel-timeline-item\"]').length")
        r2 = await click_selector(page, '[data-testid="ide-panel-timeline-collapse"]')
        await asyncio.sleep(0.8)
        zc2 = await zones(page)
        tl_items_back = await ev(page, "document.querySelectorAll('[data-testid=\"ide-panel-timeline-item\"]').length")
        result["tl_roundtrip"] = {"click1": r1, "collapsed": zc.get("timeline_collapse_state"),
                                  "items_hidden": tl_items_hidden, "frame_collapsed": f_collapsed,
                                  "click2": r2, "expanded": zc2.get("timeline_collapse_state"),
                                  "items_back": tl_items_back}
    frame = await shot(page, "k3_data_panel")
    result["frame"] = {"png": frame, "stats": img_stats(frame)}
    result["i7"] = {
        "timeline_header_hits": tl_ok,
        "frame_nonblank": result["frame"]["stats"]["nonblank"],
        "terminal_anchor_hits": z.get("terminal", 0) > 0,
    }
    result["i7"]["pass"] = all(result["i7"].values())
    rt = result.get("tl_roundtrip", {})
    evd = {}
    green = lambda: (
        _assert(tl_ok, f"有数据态时间线折叠头在场（got {z.get('timeline_collapse')}）"),
        _assert(rt.get("collapsed") == "true",
                f"时间线折叠点击后 data-collapsed=true（got {rt.get('collapsed')}）"),
        _assert(rt.get("expanded") == "false",
                f"时间线再点展开 data-collapsed=false（got {rt.get('expanded')}）"),
        _assert((rt.get("items_hidden") or 0) < (rt.get("items_back") or 0),
                f"折叠隐藏条目、展开复挂载（hidden={rt.get('items_hidden')} back={rt.get('items_back')}）"),
    )
    result["i8"]["green"] = green_assert(green, "K3b-GREEN: 时间线浮现+折叠往返", evd)
    result["_evidence_extra"] = evd
    if not result["i7"]["pass"]:
        result["verdict"] = "当前不可判定"
    elif result["i8"]["green"]["passed"]:
        result["verdict"] = "达成（时间线半场；diff 浮现=结构性当前不可判定，双源已登记）"
    else:
        result["verdict"] = "未达成"
        result["notes"] = [result["i8"]["green"].get("err", "")]
    dump("k3_data", result)
    return result


# ================================================================ Phase: k1

PREVIEW_DOM_JS = r"""(() => {
  const p = document.querySelector('[data-testid="ide-panel-editor-preview"]');
  if (!p) return {present: false};
  const svg = p.querySelector('svg');
  return {present: true,
    h1: p.querySelectorAll('h1').length,
    table: p.querySelectorAll('table').length,
    svg: p.querySelectorAll('svg').length,
    svg_size: svg ? (r => ({w: Math.round(r.width), h: Math.round(r.height)}))(svg.getBoundingClientRect()) : null,
    text_head: (p.textContent || '').replace(/\s+/g, ' ').slice(0, 100)};
})()"""


async def phase_k1(page, st: dict) -> dict:
    result = {"case": "K1_默认预览上屏（markdown+mermaid）", "i7": {}, "i8": {}, "verdict": None}
    inj = st.get("inject", {})
    # 打开样张 .md（树内定位；必要时逐级展开目录）
    opened = await open_md_in_tree(page, SAMPLE_MD)
    result["open"] = opened
    await asyncio.sleep(1.5)  # mermaid 惰性渲染
    pdom = await ev(page, PREVIEW_DOM_JS)
    result["preview_dom"] = pdom
    z = await zones(page)
    result["zones"] = {k: z.get(k) for k in ("preview_body", "preview_toggle_state",
                                             "editor_body_monaco", "editor_toolbar_path")}
    # 帧证据：预览态 vs 源码态（同一 clip）
    editor_rect = await rect_of(page, '[data-testid="ide-panel-editor"]')
    clip = {"x": max(0, editor_rect["x"] - 2), "y": max(0, editor_rect["y"] - 2),
            "width": editor_rect["width"] + 4, "height": editor_rect["height"] + 4}
    f_preview = await shot(page, "k1_preview_frame", clip)
    # 切源码态拍对照帧，再切回
    t0 = await ev(page, "Math.round(performance.now())")
    await click_selector(page, '[data-testid="ide-panel-editor-preview-toggle"]')
    await wait_for(page, "document.querySelectorAll('[data-testid=\"ide-panel-editor-body\"] .monaco-editor').length > 0",
                   timeout=25, desc="monaco mounted in source mode")
    await asyncio.sleep(1.2)
    evs = await ev(page, GET_TRUST_EVENTS_JS)
    result["toggle_to_source_trust"] = _click_trust_summary(evs, t0)
    f_source = await shot(page, "k1_source_frame", clip)
    z_source = await zones(page)
    result["source_zones"] = {k: z_source.get(k) for k in ("preview_body", "editor_body_monaco", "preview_toggle_state")}
    t1 = await ev(page, "Math.round(performance.now())")
    await click_selector(page, '[data-testid="ide-panel-editor-preview-toggle"]')
    await wait_for(page, "document.querySelectorAll('[data-testid=\"ide-panel-editor-preview\"]').length > 0",
                   timeout=25, desc="preview remounted")
    await asyncio.sleep(1.0)
    evs = await ev(page, GET_TRUST_EVENTS_JS)
    result["toggle_back_trust"] = _click_trust_summary(evs, t1)
    result["frames"] = {
        "preview_png": f_preview, "preview_stats": img_stats(f_preview),
        "source_png": f_source, "source_stats": img_stats(f_source),
        "diff": img_diff(f_preview, f_source),
    }
    # I7：DOM 锚点 + 帧非空白 + 帧差异 + 磁盘样张（core needle 不入 K1 链——
    # 本轮核映射经核重启已过期〔404〕，注入类真实性由终端帧+exit 0 与键入回读承载）
    result["i7"] = {
        "preview_anchor_hits": pdom.get("present") is True and pdom.get("h1", 0) > 0,
        "mermaid_svg_hits": (pdom.get("svg", 0) or 0) > 0 and (pdom.get("svg_size") or {}).get("w", 0) > 10,
        "frames_nonblank": result["frames"]["preview_stats"]["nonblank"] and result["frames"]["source_stats"]["nonblank"],
        "frames_differ": result["frames"]["diff"]["differ"],
        "file_on_disk": os.path.isfile(SAMPLE_MD),
    }
    result["i7"]["pass"] = all(v for k, v in result["i7"].items() if k != "pass" and v is not None)
    # I8 RED ×2：反事实（必须 AssertionError）
    fd = result["frames"]["diff"]
    result["i8"]["red"] = [
        expect_assert(lambda: _assert(pdom.get("svg", 1) == 0,
                                      f"counterfactual: mermaid svg==0 (got {pdom.get('svg')})"),
                      "K1-RED1: 断言预览体无 svg"),
        expect_assert(lambda: _assert(fd["changed_ratio"] == 0.0,
                                      f"counterfactual: 预览帧与源码帧逐像素相同 (got ratio={fd['changed_ratio']})"),
                      "K1-RED2: 断言两态帧零差异"),
    ]
    evd = {}
    green = lambda: (
        _assert(pdom.get("present"), "预览体在场"),
        _assert(pdom.get("h1", 0) > 0, f"h1 渲染（got {pdom.get('h1')}）"),
        _assert(pdom.get("table", 0) > 0, f"table 渲染（got {pdom.get('table')}）"),
        _assert(pdom.get("svg", 0) > 0, f"mermaid svg 渲染（got {pdom.get('svg')}）"),
        _assert(fd["differ"], f"送显帧像素级差异（{fd['mean_abs']}/{fd['changed_ratio']}）"),
        _assert(result["source_zones"].get("editor_body_monaco", 0) > 0, "源码态 Monaco 在场"),
    )
    result["i8"]["green"] = green_assert(green, "K1-GREEN: 预览 DOM+上屏帧+源码态对照", evd)
    result["_evidence_extra"] = evd
    if not result["i7"]["pass"]:
        result["verdict"] = "当前不可判定"
        result["notes"] = [f"I7 未全过：{result['i7']}"]
    elif result["i8"]["green"]["passed"] and all(r["ok"] for r in result["i8"]["red"]):
        result["verdict"] = "达成"
    else:
        result["verdict"] = "未达成"
        result["notes"] = [f"green={result['i8']['green'].get('err')} red={[r['ok'] for r in result['i8']['red']]}"]
    dump("k1_preview", result)
    return result


def _click_trust_summary(events, since_t):
    clicks = [e for e in (events or [])
              if e.get("type") in ("click", "mousedown") and e.get("t", 0) >= since_t - 100]
    return {"clicks": len(clicks), "trusted": sum(1 for e in clicks if e.get("isTrusted")),
            "types": sorted({e.get("type") for e in clicks})}


async def open_md_in_tree(page, md_path: str) -> dict:
    """在面板树中定位并打开 md_path（逐级展开目录；watcher 应已推送新文件）。

    若编辑器已打开该文件（toolbar data-path 相符）则跳过树导航——树根节点
    不带 span[data-path]（root 用 tree-root testid），盲点 switcher 有反折叠/
    误击风险（2026-10-05 实测传输瞬断后弃用无谓导航）。
    """
    fp = md_path.replace("\\", "/")
    cur = await ev(page, "document.querySelector('[data-testid=\"ide-panel-editor-toolbar\"]')?.getAttribute('data-path') ?? null")
    if cur == fp:
        return {"skipped": "already_open", "toolbar": cur}
    fname = os.path.basename(md_path)
    target_js = ("(() => Array.from(document.querySelectorAll('[data-testid=\"ide-panel-tree\"] span[data-path]'))"
                 f".filter(e => (e.getAttribute('data-path')||'').endsWith({json.dumps(fname)})).length)()")
    try:
        await wait_for(page, target_js + " > 0", timeout=8, desc=f"tree shows {fname}")
    except TimeoutError:
        pass  # 继续尝试逐级展开
    dirs = ["d:/eureka_agent/test_reports",
            "d:/eureka_agent/test_reports/f21",
            "d:/eureka_agent/test_reports/f21/live"]
    trail = []
    for d in dirs:
        r = await tree_expand_dir(page, d)
        trail.append(r)
        await asyncio.sleep(0.6)
    opened = await tree_open_file(page, md_path)
    return {"expand_trail": trail, "open": opened}


# ================================================================ Phase: k2

async def phase_k2(page, st: dict) -> dict:
    result = {"case": "K2_切换往返+持久（store 单例）", "i7": {}, "i8": {}, "verdict": None}
    k1 = {"open": None}

    async def reopen_and_state(expect_label: str) -> dict:
        """关→开面板→重开样张→读 data-preview。"""
        closed = await ensure_panel_closed(page)
        opened = await ensure_panel_open(page)
        await asyncio.sleep(1.0)
        od = await open_md_in_tree(page, SAMPLE_MD)
        await asyncio.sleep(1.2)
        z = await zones(page)
        toolbar = (od.get("open") or {}).get("toolbar_after") or od.get("toolbar")
        return {"closed": closed.get("closed") or closed.get("already"),
                "reopened": opened.get("zones", {}).get("panel_present") or opened.get("already"),
                "open": toolbar,
                "data_preview": z.get("preview_toggle_state"),
                "zones": {k: z.get(k) for k in ("preview_body", "editor_body_monaco")}}

    # 前置：当前应为预览态（K1 已切回）
    z0 = await zones(page)
    result["start_state"] = z0.get("preview_toggle_state")
    if z0.get("preview_toggle_state") != "true":
        t = await ev(page, "Math.round(performance.now())")
        await click_selector(page, '[data-testid="ide-panel-editor-preview-toggle"]')
        await wait_for(page, "document.querySelectorAll('[data-testid=\"ide-panel-editor-preview\"]').length > 0", 25, "preview back")
        evs = await ev(page, GET_TRUST_EVENTS_JS)
        result["pre_toggle_trust"] = _click_trust_summary(evs, t)
    await shot(page, "k2_preview_before")

    # 往返 + trusted
    t1 = await ev(page, "Math.round(performance.now())")
    await click_selector(page, '[data-testid="ide-panel-editor-preview-toggle"]')
    await wait_for(page, "document.querySelectorAll('[data-testid=\"ide-panel-editor-body\"] .monaco-editor').length > 0", 25, "source mode")
    await asyncio.sleep(1.0)
    evs = await ev(page, GET_TRUST_EVENTS_JS)
    tr1 = _click_trust_summary(evs, t1)
    z_src = await zones(page)
    await shot(page, "k2_source")
    t2 = await ev(page, "Math.round(performance.now())")
    await click_selector(page, '[data-testid="ide-panel-editor-preview-toggle"]')
    await wait_for(page, "document.querySelectorAll('[data-testid=\"ide-panel-editor-preview\"]').length > 0", 25, "preview again")
    await asyncio.sleep(1.0)
    evs = await ev(page, GET_TRUST_EVENTS_JS)
    tr2 = _click_trust_summary(evs, t2)
    z_prev = await zones(page)
    result["roundtrip"] = {
        "to_source": {"trust": tr1, "monaco": z_src.get("editor_body_monaco"),
                      "preview_unmounted": z_src.get("preview_body") == 0,
                      "state": z_src.get("preview_toggle_state")},
        "to_preview": {"trust": tr2, "preview": z_prev.get("preview_body"),
                       "state": z_prev.get("preview_toggle_state")},
    }
    frames = {"src": img_stats(os.path.join(LIVE_DIR, "k2_source.png"))}

    # 持久（方向 A：true 保持）
    pa = await reopen_and_state("A")
    await shot(page, "k2_reopen_true")
    # 持久（方向 B：false 保持——区分默认值与真持久）
    t3 = await ev(page, "Math.round(performance.now())")
    await click_selector(page, '[data-testid="ide-panel-editor-preview-toggle"]')
    await wait_for(page, "document.querySelectorAll('[data-testid=\"ide-panel-editor-body\"] .monaco-editor').length > 0", 25, "source mode B")
    evs = await ev(page, GET_TRUST_EVENTS_JS)
    tr3 = _click_trust_summary(evs, t3)
    pb = await reopen_and_state("B")
    await shot(page, "k2_reopen_false")
    # 复原为预览态
    t4 = await ev(page, "Math.round(performance.now())")
    await click_selector(page, '[data-testid="ide-panel-editor-preview-toggle"]')
    await wait_for(page, "document.querySelectorAll('[data-testid=\"ide-panel-editor-preview\"]').length > 0", 25, "restore preview")
    evs = await ev(page, GET_TRUST_EVENTS_JS)
    tr4 = _click_trust_summary(evs, t4)
    result["persistence"] = {"A_true": pa, "B_false": pb, "restore_trust": tr4}
    result["frames_stats"] = frames

    all_trust = [tr1, tr2, tr3, tr4]
    fp_norm = SAMPLE_MD.replace("\\", "/")
    result["i7"] = {
        "trusted_clicks": all(t.get("trusted", 0) > 0 and t.get("trusted") == t.get("clicks") for t in all_trust),
        "state_transitions_observed": z_src.get("preview_toggle_state") == "false" and z_prev.get("preview_toggle_state") == "true",
        "reopen_reached_file": pa.get("open") == fp_norm and pb.get("open") == fp_norm,
    }
    result["i7"]["pass"] = all(result["i7"].values())
    result["i8"]["red"] = expect_assert(
        lambda: _assert(all(t.get("isTrusted") is False for t in []),
                        "counterfactual placeholder"),
        "K2-RED: （占位，实际反证见 RED-B）")
    # 真反事实：断言四次点击均 untrusted（事实为 trusted → 必须 AssertionError）
    flat_clicks = []
    for t in all_trust:
        flat_clicks.append({"clicks": t.get("clicks"), "trusted": t.get("trusted")})
    result["i8"]["red"] = expect_assert(
        lambda: _assert(all(t["trusted"] == 0 for t in flat_clicks),
                        f"counterfactual: trusted==0 (got {flat_clicks})"),
        "K2-RED: 断言切换点击全部 untrusted")
    evd = {}
    green = lambda: (
        _assert(result["roundtrip"]["to_source"]["monaco"], "切回后 Monaco 源码态在场"),
        _assert(result["roundtrip"]["to_source"]["preview_unmounted"], "源码态预览体卸载"),
        _assert(result["roundtrip"]["to_preview"]["preview"] == 1, "再切回预览体复挂载"),
        _assert(pa.get("data_preview") == "true", f"重开后保持预览态（got {pa.get('data_preview')}）"),
        _assert(pb.get("data_preview") == "false", f"源码态重开后保持源码态（got {pb.get('data_preview')}）——区分默认值与真持久"),
    )
    result["i8"]["green"] = green_assert(green, "K2-GREEN: 往返+双向持久", evd)
    result["_evidence_extra"] = evd
    if not result["i7"]["pass"]:
        result["verdict"] = "当前不可判定"
        result["notes"] = [f"I7：{result['i7']}"]
    elif result["i8"]["green"]["passed"] and result["i8"]["red"]["ok"]:
        result["verdict"] = "达成"
    else:
        result["verdict"] = "未达成"
        result["notes"] = [result["i8"]["green"].get("err", "")]
    dump("k2_toggle_persist", result)
    return result


# ================================================================ Phase: k4

TERMINAL_METRICS_JS = r"""(() => {
  const host = document.querySelector('[data-testid="ide-panel-terminal"]');
  if (!host) return {found: false, reason: 'no terminal zone'};
  const body = host.querySelector(':scope > div');
  if (!body) return {found: false, reason: 'no terminal body'};
  const fkey = Object.keys(body).find(k => k.startsWith('__reactFiber$'));
  if (!fkey) return {found: false, reason: 'no react fiber key'};
  let fiber = body[fkey];
  let term = null;
  for (let i = 0; i < 40 && fiber && !term; i++, fiber = fiber.return) {
    let hook = fiber.memoizedState; let guard = 0;
    while (hook && !term && guard++ < 120) {
      const ms = hook.memoizedState;
      if (ms && typeof ms === 'object' && 'current' in ms) {
        const c = ms.current;
        if (c && c._core && c._core._renderService && c._core._renderService.dimensions) term = c;
      }
      hook = hook.next;
    }
  }
  if (!term) return {found: false, reason: 'term handle not found via fiber walk'};
  const core = term._core;
  const dims = core._renderService.dimensions;
  const cell = dims && dims.css && dims.css.cell ? {w: +dims.css.cell.width.toFixed(3), h: +dims.css.cell.height.toFixed(3)} : null;
  const el = term.element;
  const elRect = el.getBoundingClientRect();
  const style = getComputedStyle(el);
  const screen = el.querySelector('.xterm-screen');
  const buf = term.buffer.active;
  let marker = null;
  const n = buf.length;
  for (let i = Math.max(0, n - 300); i < n; i++) {
    const line = buf.getLine(i);
    if (!line) continue;
    const s = line.translateToString(true);
    if (s.includes('K4PROBE')) { marker = {i, len: s.replace(/\s+$/, '').length, head: s.slice(0, 110)}; break; }
  }
  const bodyRect = body.getBoundingClientRect();
  return {found: true, via: 'fiber',
    fontSize: term.options.fontSize, cols: term.cols, rows: term.rows, cell,
    dpr: window.devicePixelRatio,
    container: {w: Math.round(bodyRect.width), h: Math.round(bodyRect.height)},
    termEl: {w: Math.round(elRect.width), h: Math.round(elRect.height)},
    screenEl: screen ? {w: Math.round(screen.getBoundingClientRect().width), h: Math.round(screen.getBoundingClientRect().height)} : null,
    padding: {l: style.paddingLeft, r: style.paddingRight, t: style.paddingTop, b: style.paddingBottom},
    bufferLength: n, marker,
    textSample: (() => { const out = []; for (let i = Math.max(0, n - 8); i < n; i++) { const l = buf.getLine(i); out.push(l ? l.translateToString(true).slice(0, 90) : ''); } return out; })()};
})()"""


async def phase_k4(page, st: dict) -> dict:
    result = {"case": "K4_终端可读（12px+精确fit+内容帧）", "i7": {}, "i8": {}, "verdict": None}
    result["follow"] = await ev(page, "(document.querySelector('[data-testid=\"ide-panel-follow-select\"]')?.textContent || '').trim().slice(0, 60)")
    m = await ev(page, TERMINAL_METRICS_JS)
    result["metrics"] = m
    term_rect = await rect_of(page, '[data-testid="ide-panel-terminal"]')
    clip = {"x": max(0, term_rect["x"] - 2), "y": max(0, term_rect["y"] - 2),
            "width": term_rect["width"] + 4, "height": term_rect["height"] + 4}
    f = await shot(page, "k4_terminal_frame", clip)
    result["frame"] = {"png": f, "stats": img_stats(f)}
    z = await zones(page)
    has_content = z.get("terminal_empty", 1) == 0
    result["has_content"] = has_content
    if m.get("found") and m.get("cell"):
        import math
        cellw = m["cell"]["w"]
        cellh = m["cell"]["h"]
        screen_w = (m.get("screenEl") or {}).get("w")
        avail = m["termEl"]["w"]
        cols_expected = math.floor(screen_w / cellw) if screen_w else None
        old_formula = math.floor(avail / 7.2)
        result["fit_math"] = {"avail_w": avail, "cell_w": cellw, "cell_h": cellh,
                              "screen_w": screen_w, "cols_floor_of_screen": cols_expected,
                              "cols_actual": m["cols"],
                              "old_formula_cols_on_container": old_formula,
                              "old_formula_render_w": round(old_formula * cellw, 1),
                              "rows_actual": m["rows"],
                              "rows_floor_of_screen": (math.floor((m.get("screenEl") or {}).get("h", 0) / cellh)
                                                       if (m.get("screenEl") or {}).get("h") else None)}
    evd = {}
    # I7
    result["i7"] = {
        "terminal_anchor_hits": z.get("terminal", 0) > 0,
        "xterm_handle_found": m.get("found") is True,
        "frame_nonblank": result["frame"]["stats"]["nonblank"],
    }
    result["i7"]["pass"] = all(result["i7"].values())
    fm = result.get("fit_math") or {}
    mk = m.get("marker")
    green = lambda: (
        _assert(m.get("fontSize") == 12, f"fontSize=12（got {m.get('fontSize')}）"),
        _assert(m.get("cell") is not None, "cell 度量可得"),
        _assert(fm and fm.get("screen_w") and abs(fm["screen_w"] - m["cols"] * fm["cell_w"]) <= max(2, fm["cell_w"]),
                f"精确 fit：渲染屏宽≈cols×单元宽（screen={fm.get('screen_w')} vs {m.get('cols')}×{fm.get('cell_w')}）"),
        _assert(fm and fm.get("cols_floor_of_screen") == m["cols"],
                f"cols==floor(屏宽/单元宽)（floor={fm.get('cols_floor_of_screen')} actual={m.get('cols')}）——格线无浪费列"),
        _assert(fm and fm.get("old_formula_render_w") is not None and fm["old_formula_render_w"] > (fm.get("screen_w") or 0),
                f"旧近似公式（容器宽/7.2={fm.get('old_formula_cols_on_container')} 列）渲染宽 {fm.get('old_formula_render_w')}px 将溢出实际屏宽 {fm.get('screen_w')}px——精确 fit 语义差异实证"),
    )
    result["i8"]["green"] = green_assert(green, "K4-GREEN: 12px+精确fit+旧公式差异", evd)
    # 内容可读半场（有内容才判）
    if has_content:
        content_green = lambda: (
            _assert(result["frame"]["stats"]["nonblank"], "终端帧非空白"),
            _assert(m.get("bufferLength", 0) > 0, f"buffer 有内容（len={m.get('bufferLength')}）"),
        )
        result["i8"]["green_content"] = green_assert(content_green, "K4-GREEN: 内容帧可读", evd)
        if mk:
            def marker_green():
                _assert(mk.get("len", 0) <= m.get("cols", 0),
                        f"K4PROBE 标记行 {mk.get('len')} 字符 ≤ cols={m.get('cols')}（单行不换行）")
                _assert(mk.get("len", 0) == 96, f"标记行长=96（got {mk.get('len')}）")
            result["i8"]["green_marker"] = green_assert(marker_green, "K4-GREEN: 已知长行单行占用", evd)
        else:
            result["i8"]["green_marker"] = {"label": "K4 标记行", "passed": None,
                                            "note": "buffer 未见 K4PROBE 标记（模型未按指令执行第1步）"}
    else:
        result["i8"]["green_content"] = {"label": "K4 内容帧", "passed": None,
                                         "note": "无终端内容——可读帧半场当前不可判定"}
    result["i8"]["red"] = expect_assert(
        lambda: _assert(m.get("fontSize") == 11,
                        f"counterfactual: fontSize==11 (got {m.get('fontSize')})"),
        "K4-RED: 断言字号仍为旧值 11")
    result["_evidence_extra"] = evd
    core_green = result["i8"]["green"]["passed"]
    content_ok = result["i8"].get("green_content", {}).get("passed") is True
    content_undet = result["i8"].get("green_content", {}).get("passed") is None
    if not result["i7"]["pass"]:
        result["verdict"] = "当前不可判定"
    elif core_green and result["i8"]["red"]["ok"] and (content_ok or content_undet):
        result["verdict"] = "达成" if content_ok else "达成（fit 半场；内容可读帧=当前不可判定）"
    else:
        result["verdict"] = "未达成"
        result["notes"] = [result["i8"]["green"].get("err", "")]
    dump("k4_terminal", result)
    return result


# ================================================================ main

async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="recon,k3a,inject,k3b,k1,k2,k4")
    ap.add_argument("--skip-inject", action="store_true")
    args = ap.parse_args()
    only = [s.strip() for s in args.only.split(",") if s.strip()]
    st = load_state()
    summary = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "cases": {}}
    async with cdp_lock("f21_b1_run", expected_seconds=1500):
        async with pw_connect() as w:
            page = w.page
            await ev(page, INSTALL_TRUST_PROBE_JS)
            recon = {}
            if "recon" in only:
                recon = await phase_recon(page, st)
            if "k3a" in only:
                r = await phase_k3a(page, st, recon or {"sessions": []})
                summary["cases"]["K3a"] = r["verdict"]
            if "inject" in only and not args.skip_inject:
                r = await phase_inject(page, st)
                summary["cases"]["inject"] = {
                    "typed": r["inject"].get("value_len"),
                    "core_needle": r.get("core_needle"),
                    "terminal_wait": r.get("terminal_wait"),
                    "terminal_empty_after": r["zones_after"].get("terminal_empty"),
                    "terminal_exit": r["zones_after"].get("terminal_exit")}
            if "k3b" in only:
                r = await phase_k3b(page, st)
                summary["cases"]["K3b"] = r["verdict"]
            if "k1" in only:
                r = await phase_k1(page, st)
                summary["cases"]["K1"] = r["verdict"]
            if "k2" in only:
                r = await phase_k2(page, st)
                summary["cases"]["K2"] = r["verdict"]
            if "k4" in only:
                r = await phase_k4(page, st)
                summary["cases"]["K4"] = r["verdict"]
            summary["session"] = st.get("session")
            summary["core_id"] = st.get("inject", {}).get("core_id")
            dump("b1_results", summary)
            log(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
