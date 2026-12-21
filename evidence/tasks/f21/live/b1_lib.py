# -*- coding: utf-8 -*-
"""F21 B1（通道 B 第一棒）共享库 —— K1~K4 渲染/观感类活体复核。

F16 手法消费（手册 §B-增补5）：
- playwright 主轨：prewarm → connect_over_cdp（F16-E2-7，经 pw_lib.pw_connect）
- 真实输入 + isTrusted 证据（F16-E2-8，经 pw_e2lib.click_selector / INSTALL_TRUST_PROBE_JS）
- 送显帧真值 = playwright page.screenshot（合成像素；B-T9-4 观感类必须最终合成像素验收）
- I7 器械自检（C-2-1 四类模板：reload/DOM/注入/进程）前置闸门
- I8 红先证两跑（C-2-2：RED 反事实期望 AssertionError + GREEN 正向）
- 环境前置门：rAF 健康检查 + 窗口恢复（陷阱⑰，e5_case_lib.ensure_dev_window_visible）
证据落点 = test_reports/f21/live/（本目录）。
"""
from __future__ import annotations

import asyncio
import io
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
F16 = os.path.join(os.path.dirname(os.path.dirname(HERE)), "f16_live")
PWPROBE = os.path.join(F16, "pw_probe")
for p in (PWPROBE, F16, os.path.dirname(os.path.dirname(HERE))):
    if p not in sys.path:
        sys.path.insert(0, p)

from pw_lib import (INSTALL_TRUST_PROBE_JS, GET_TRUST_EVENTS_JS,  # noqa: E402
                    ev, log, pw_connect, trust_summary)
from pw_e2lib import (GET_ACTIVE_JS, cdp_lock, click_selector,  # noqa: E402
                      ensure_sessions_tab, type_into_textarea, press_enter,
                      wait_for)

LIVE_DIR = HERE
_T0 = time.monotonic()


# ---------------------------------------------------------------- 证据落盘

def dump(name: str, data) -> str:
    path = os.path.join(LIVE_DIR, f"{name}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    log(f"[evidence] {path}")
    return path


# ---------------------------------------------------------------- 送显帧（截图 + PIL 像素判据）

async def shot(page, name: str, clip: dict | None = None) -> str:
    """page.screenshot 落盘 png，返回路径。clip = {x,y,width,height}。"""
    path = os.path.join(LIVE_DIR, f"{name}.png")
    await page.screenshot(path=path, clip=clip)
    log(f"[frame] {path}")
    return path


def _img(path: str):
    from PIL import Image
    im = Image.open(path).convert("RGB")
    return im


def img_stats(path: str) -> dict:
    """非空白判据：灰度标准差 + 唯一色数 + 尺寸。"""
    import statistics
    im = _img(path)
    px = list(im.getdata())
    n = len(px)
    gray = [(r * 299 + g * 587 + b * 114) // 1000 for (r, g, b) in px]
    uniq = len(set(px))
    return {"w": im.width, "h": im.height, "pixels": n,
            "gray_std": round(statistics.pstdev(gray), 2),
            "uniq_colors": uniq,
            "nonblank": statistics.pstdev(gray) >= 3.0 or uniq >= 16}


def img_diff(a_path: str, b_path: str) -> dict:
    """两帧逐像素差：mean_abs + 变化像素比（阈值 16/255 灰阶）。"""
    a, b = _img(a_path), _img(b_path)
    if a.size != b.size:
        return {"size_mismatch": True, "a_size": a.size, "b_size": b.size,
                "mean_abs": 255.0, "changed_ratio": 1.0, "differ": True}
    pa, pb = a.getdata(), b.getdata()
    total = 0
    changed = 0
    n = 0
    for (r1, g1, b1), (r2, g2, b2) in zip(pa, pb):
        d = abs(r1 - r2) + abs(g1 - g2) + abs(b1 - b2)
        total += d / 3.0
        if d / 3.0 > 16:
            changed += 1
        n += 1
    mean_abs = round(total / max(1, n), 2)
    ratio = round(changed / max(1, n), 4)
    return {"mean_abs": mean_abs, "changed_ratio": ratio,
            "differ": ratio >= 0.01, "size": a.size}


# ---------------------------------------------------------------- 环境前置门（I7 进程类 + 陷阱⑰）

RAF_HEALTH_JS = r"""(async () => {
  const dur = 1200; const t0 = performance.now(); let n = 0;
  await new Promise((res) => {
    const tick = () => { n++; if (performance.now() - t0 < dur) requestAnimationFrame(tick); else res(); };
    requestAnimationFrame(tick);
  });
  return {rafCount: n, durMs: Math.round(performance.now() - t0),
          fps: Math.round(n / ((performance.now() - t0) / 1000)),
          visibility: document.visibilityState, hasFocus: document.hasFocus()};
})()"""


async def ensure_env_health(page) -> dict:
    """焦点仿真 + rAF 健康检查；不健康 → 恢复 dev 窗口（窗口状态恢复≠重启进程）。"""
    st = {"steps": []}
    try:
        cdp = await page.context.new_cdp_session(page)
        await cdp.send("Emulation.setFocusEmulationEnabled", {"enabled": True})
        st["steps"].append({"focus_emulation": True})
    except Exception as e:
        st["steps"].append({"focus_emulation": {"err": str(e)[:160]}})
    h = await ev(page, RAF_HEALTH_JS, timeout_ms=8000)
    st["raf_before"] = h
    if h.get("fps", 0) < 30:
        from e5_case_lib import ensure_dev_window_visible
        restore = ensure_dev_window_visible()
        st["window_restore"] = restore
        await asyncio.sleep(1.0)
        h2 = await ev(page, RAF_HEALTH_JS, timeout_ms=8000)
        st["raf_after"] = h2
        h = h2
    st["healthy"] = h.get("fps", 0) >= 30
    return st


# ---------------------------------------------------------------- I8 红先证骨架

def expect_assert(fn, label: str) -> dict:
    """RED 跑：反事实断言必须抛 AssertionError（判据非恒真的区分力证明）。"""
    t0 = time.monotonic()
    try:
        fn()
        return {"label": label, "raised": False, "err": None,
                "ok": False, "elapsed_ms": round((time.monotonic() - t0) * 1000)}
    except AssertionError as e:
        return {"label": label, "raised": True, "err": str(e)[:500],
                "ok": True, "elapsed_ms": round((time.monotonic() - t0) * 1000)}
    except Exception as e:  # 非预期异常类型 → 不算合格红
        return {"label": label, "raised": False, "err": f"{type(e).__name__}: {e}",
                "ok": False, "elapsed_ms": round((time.monotonic() - t0) * 1000)}


def green_assert(fn, label: str, evidence: dict) -> dict:
    """GREEN 跑：正向断言必须全部通过。"""
    t0 = time.monotonic()
    try:
        detail = fn()
        return {"label": label, "passed": True, "detail": detail,
                "elapsed_ms": round((time.monotonic() - t0) * 1000)}
    except AssertionError as e:
        evidence.setdefault("green_failures", []).append(str(e)[:500])
        return {"label": label, "passed": False, "err": str(e)[:500],
                "elapsed_ms": round((time.monotonic() - t0) * 1000)}


# ---------------------------------------------------------------- IDE 面板锚点/状态

ZONES_JS = r"""(() => {
  const q = (s) => document.querySelector(s);
  const qa = (s) => Array.from(document.querySelectorAll(s));
  const rect = (el) => el ? (() => { const r = el.getBoundingClientRect();
      return {x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height)}; })() : null;
  const panel = q('[data-testid="ide-panel"]');
  const toggle = q('[data-testid="ide-panel-editor-preview-toggle"]');
  return {
    panel_present: !!panel, panel_rect: rect(panel),
    toggle_btn: q('[data-testid="ide-panel-toggle"]') ? {present: true} : {present: false},
    editor: qa('[data-testid="ide-panel-editor"]').length,
    editor_toolbar_path: q('[data-testid="ide-panel-editor-toolbar"]')?.getAttribute('data-path') ?? null,
    preview_body: qa('[data-testid="ide-panel-editor-preview"]').length,
    preview_toggle_present: !!toggle,
    preview_toggle_state: toggle?.getAttribute('data-preview') ?? null,
    editor_body_monaco: qa('[data-testid="ide-panel-editor-body"] .monaco-editor').length,
    diff_collapse: qa('[data-testid="ide-panel-diff-collapse"]').length,
    diff_collapse_state: q('[data-testid="ide-panel-diff-collapse"]')?.getAttribute('data-collapsed') ?? null,
    diff_collapse_rect: rect(q('[data-testid="ide-panel-diff-collapse"]')),
    timeline_collapse: qa('[data-testid="ide-panel-timeline-collapse"]').length,
    timeline_collapse_state: q('[data-testid="ide-panel-timeline-collapse"]')?.getAttribute('data-collapsed') ?? null,
    timeline_collapse_rect: rect(q('[data-testid="ide-panel-timeline-collapse"]')),
    terminal: qa('[data-testid="ide-panel-terminal"]').length,
    terminal_rect: rect(q('[data-testid="ide-panel-terminal"]')),
    terminal_empty: qa('[data-testid="ide-panel-terminal-empty"]').length,
    terminal_exit: q('[data-testid="ide-panel-terminal-exit"]')?.getAttribute('data-exit') ?? null,
    timeline_items: qa('[data-testid="ide-panel-timeline-item"]').length,
    watcher_health: qa('[data-testid="ide-panel-watcher-health"]').length,
    tree_present: qa('[data-testid="ide-panel-tree"]').length,
    tree_md_visible: qa('[data-testid="ide-panel-tree"] span[data-path$=".md"], [data-testid="ide-panel-tree"] span[data-path$=".markdown"]').length,
  };
})()"""

SESSIONS_JS = r"""(() => Array.from(document.querySelectorAll('[data-rfd-drag-handle-draggable-id]'))
  .map(e => e.getAttribute('data-rfd-drag-handle-draggable-id'))
  .filter(v => /^session_\d+_/.test(v || '')))()"""

NEW_CHAT_BTN_JS = r"""(() => {
  const cands = [];
  for (const b of document.querySelectorAll('button')) {
    const t = (b.getAttribute('title') || '') + '|' + (b.getAttribute('aria-label') || '');
    if (/新建|新会话|新对话|new chat|new session|创建会话/i.test(t)) {
      cands.push({title: b.getAttribute('title'), aria: b.getAttribute('aria-label')});
    }
  }
  return cands;
})()"""


async def zones(page) -> dict:
    return await ev(page, ZONES_JS)


async def click_selector_or_none(page, selector: str, timeout: int = 10) -> dict:
    """容错点击（未命中/异常不抛，返回记录）。"""
    try:
        from pw_e2lib import click_selector as _cs
        return await _cs(page, selector, timeout=timeout)
    except Exception as e:
        return {"found": False, "error": f"{type(e).__name__}: {e}"[:200]}


async def ensure_panel_open(page, timeout=20) -> dict:
    z = await zones(page)
    if z.get("panel_present"):
        return {"already": True, "zones": z}
    r = await click_selector(page, '[data-testid="ide-panel-toggle"]', timeout=timeout)
    await wait_for(page, "!!document.querySelector('[data-testid=\"ide-panel\"]')",
                   timeout=20, desc="ide panel mounted")
    await asyncio.sleep(1.2)  # AnimatePresence 动画稳定
    return {"clicked": r, "zones": await zones(page)}


async def ensure_panel_closed(page, timeout=20) -> dict:
    z = await zones(page)
    if not z.get("panel_present"):
        return {"already": True}
    await click_selector(page, '[data-testid="ide-panel-toggle"]', timeout=timeout)
    await wait_for(page, "!document.querySelector('[data-testid=\"ide-panel\"]')",
                   timeout=20, desc="ide panel unmounted")
    await asyncio.sleep(0.8)
    return {"closed": True, "zones_after": await zones(page)}


# ---------------------------------------------------------------- 文件树导航

async def tree_expand_dir(page, dir_path: str) -> dict:
    """展开目录节点（antd Tree switcher）；已展开则跳过（防反向折叠）。"""
    state_js = ("(() => { const spans = Array.from(document.querySelectorAll("
                "'[data-testid=\"ide-panel-tree\"] span[data-path]')).filter(e => e.getAttribute('data-path') === %s);"
                " const span = spans[0]; if (!span) return {state:'missing'};"
                " const node = span.closest('.ant-tree-treenode');"
                " const open = node ? (node.className||'').includes('switcher-open') : null;"
                " return {state: open === true ? 'open' : (open === false ? 'closed' : 'unknown')}; })()"
                % json.dumps(dir_path.replace("\\", "/")))
    st = await ev(page, state_js)
    if st.get("state") == "open":
        return {"found": True, "already_open": True, "dir": dir_path}
    if st.get("state") == "missing":
        return {"found": False, "dir": dir_path, "state": st}
    dp = dir_path.replace("\\", "/")
    switcher = (f'.ant-tree-treenode:has(span[data-path="{dp}"]) '
                f'.ant-tree-switcher')
    loc = page.locator(switcher).first
    try:
        if await loc.count() == 0:
            return {"found": False, "dir": dp, "state": st}
        await loc.scroll_into_view_if_needed(timeout=5000)
        await loc.click(timeout=8000)
        await asyncio.sleep(0.8)
        after = await ev(page, state_js)
        return {"found": True, "clicked": True, "dir": dir_path,
                "state_before": st.get("state"), "state_after": after.get("state")}
    except Exception as e:
        return {"found": True, "error": f"{type(e).__name__}: {e}"[:300]}


async def tree_open_file(page, file_path: str, timeout=15) -> dict:
    """点击文件节点（NodeTitle data-path）→ 等编辑器工具栏 data-path 变更；已打开则跳过。

    注意：树内 data-path 为正斜杠形态（recon 实证 d:/eureka_agent/...）——统一归一化。
    """
    fp = file_path.replace("\\", "/")
    cur = await ev(page, "document.querySelector('[data-testid=\"ide-panel-editor-toolbar\"]')?.getAttribute('data-path') ?? null")
    if cur == fp:
        return {"found": True, "already_open": True, "file": fp, "toolbar_after": cur}
    sel = f'span[data-path="{fp}"]'
    loc = page.locator(sel).first
    try:
        if await loc.count() == 0:
            return {"found": False, "file": fp}
        await loc.scroll_into_view_if_needed(timeout=6000)
        before = await ev(page, ZONES_JS)
        await loc.click(timeout=timeout * 1000)
        await wait_for(page,
                       f"document.querySelector('[data-testid=\"ide-panel-editor-toolbar\"]')?.getAttribute('data-path') === {json.dumps(fp)}",
                       timeout=timeout, desc=f"editor opened {os.path.basename(fp)}")
        await asyncio.sleep(1.0)
        after = await ev(page, ZONES_JS)
        return {"found": True, "clicked": True, "file": fp,
                "toolbar_before": before.get("editor_toolbar_path"),
                "toolbar_after": after.get("editor_toolbar_path"), "zones": after}
    except Exception as e:
        return {"found": True, "error": f"{type(e).__name__}: {e}"[:400]}


TREE_VISIBLE_PATHS_JS = r"""(() => Array.from(
  document.querySelectorAll('[data-testid="ide-panel-tree"] span[data-path]'))
  .map(e => e.getAttribute('data-path')).slice(0, 200))()"""

TREE_ROOTS_JS = r"""(() => Array.from(
  document.querySelectorAll('[data-testid="ide-panel-tree-root"]'))
  .map(e => (e.getAttribute('data-path') || e.textContent || '').trim()))()"""


# ---------------------------------------------------------------- 注入（真实键入，F16-E2-8 主轨）

INJECT_PROMPT = """请严格按以下两步执行，除此之外不要做任何其他事：
第1步：运行一条 bash 命令：python -c "print('K4PROBE:'+'A'*88)"
第2步：把下面三引号之间的 markdown 内容原样写入文件 d:\\eureka_agent\\test_reports\\f21\\live\\sample_k1.md（UTF-8，内容一字不改）：
\"\"\"
# K1 样张标题

| 列A | 列B |
| --- | --- |
| 甲 | 乙 |
| 丙 | 丁 |

```mermaid
graph TD
  A --> B
  B --> C
```
\"\"\"
两步都完成后，回复一行「已完成」即可。"""

NEEDLE = "K4PROBE"


async def inject_prompt(page, prompt: str = INJECT_PROMPT) -> dict:
    """真实键入 + Enter；返回键入回读与信任事件摘要。"""
    r = await type_into_textarea(page, prompt)
    if not r.get("found"):
        return r
    t_before = await ev(page, "Math.round(performance.now())")
    await press_enter(page)
    await asyncio.sleep(1.0)
    evs = await ev(page, GET_TRUST_EVENTS_JS)
    summ = trust_summary(evs, since_t=t_before - 200)
    return {**r, "trust": summ}


def wait_file_on_disk(path: str, needle: str, timeout: float = 420,
                      poll: float = 3.0) -> dict:
    """文件落盘轮询（deadline 硬上限 + 心跳）。三值：hit/absent(仅超时后判定由调用方)。"""
    t0 = time.monotonic()
    trail = []
    while time.monotonic() - t0 < timeout:
        if os.path.isfile(path):
            try:
                content = open(path, encoding="utf-8", errors="replace").read()
                return {"found": True, "elapsed_s": round(time.monotonic() - t0, 1),
                        "size": len(content.encode("utf-8")),
                        "has_needle": needle in content,
                        "has_mermaid": "```mermaid" in content,
                        "has_table": "| 列A |" in content, "path": path}
            except Exception as e:
                return {"found": True, "read_err": str(e)[:200], "path": path}
        el = time.monotonic() - t0
        trail.append(round(el, 0))
        if int(el) % 15 < poll:
            log(f"[wait_file] {os.path.basename(path)} ... {el:.0f}/{timeout}s")
        time.sleep(poll)
    return {"found": False, "timeout": timeout, "trail": trail[-5:], "path": path}
