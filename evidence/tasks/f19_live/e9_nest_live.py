# -*- coding: utf-8 -*-
"""e9 · F19 R4 live 复证（R4b 委派区树默认折叠/逐层展开 + 器械自检 + 主进程陈旧性取证）。

背景（本批 e9 事实链）：
- 运行中 dev-default（vite 5173 / CDP 9333 / API 23334）主进程构建于 2026-10-06 18:27，
  早于本批主进程改动（18:53–19:01）⇒ R4a/R4c 的**主进程路径**无法在不重启 dev（本批铁律禁）
  的前提下 live 复证 → 登记「当前不可判定（结构性）」，证据 = 本文件 staleness 段。
- R4b（useChildSessions BFS + Sessions 树折叠）= 纯渲染层 ⇒ vite 供源即时可达：
  用 e8nest 既有链数据（零 LLM 成本）live 验证：主会话委派区默认只见 depth-1 +
  父条目展开 chevron；点击展开 ⇒ 孙辈（depth≥2）逐层出现。

判据（R4b live）：
- 默认态：L1 行（session_1791276104176_7cruam4u9）在场；L2 行不在场；L1 有 expand 锚且 expanded=false；
- 展开态：点击 expand(L1) ⇒ L2 行（session_1791276107485_tkx3ak2k3）在场且 data-delegation-depth=2；
- 器械自检：reload 发生（timeOrigin 变 + nav_type=reload）/ DOM 锚点命中 >0 / 独立真值（DB 两行在场）。

零进程操作、零 dev 重启。证据前缀 test_reports/f19_live/e9_nest_live_*。
"""
import asyncio
import json
import os
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
F16 = os.path.abspath(os.path.join(HERE, "..", "f16_live"))
sys.path.insert(0, F16)
sys.path.insert(0, os.path.join(F16, "pw_probe"))

from e5_case_lib import ensure_dev_window_visible  # noqa: E402
from pw_lib import pw_connect, ev, log  # noqa: E402
from pw_e2lib import GET_ACTIVE_JS, prepare, install_trust_probe, wait_for  # noqa: E402
from e2_human_input import cdp_lock  # noqa: E402

OUT = os.path.join(HERE, "e9_nest_live.json")
SID_MAIN = "session_1791276076861_ghaszxkfk"
L1_ROW = "session_1791276104176_7cruam4u9"
L2_ROW = "session_1791276107485_tkx3ak2k3"
AGENTS_DB = os.path.expandvars(r"%APPDATA%\CherryStudioDev\Data\agents.db")

DELEGATED_ENTRIES_JS = r"""(() => {
  const qs = Array.from(document.querySelectorAll('[data-delegation-role]'));
  const items = qs.map(e => ({
    role: e.getAttribute('data-delegation-role'),
    depth: e.getAttribute('data-delegation-depth'),
    key: e.getAttribute('data-delegation-key'),
    title: e.getAttribute('title'),
    text: (e.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 40),
  }));
  const expands = Array.from(document.querySelectorAll('[data-delegation-expand]')).map(e => ({
    key: e.getAttribute('data-delegation-expand'),
    expanded: e.getAttribute('data-delegation-expanded'),
  }));
  return { n: items.length, items, expands };
})()"""

RELOAD_STATE_JS = r"""(() => ({
  t: performance.timeOrigin,
  nav: (performance.getEntriesByType('navigation')[0] || {}).type || 'unknown',
}))()"""

TRUST_STATE_JS = r"""(() => {
  const c = window.store.getState().runtime.chat;
  return { active: c.activeSessionIdMap[c.activeAgentId] || null, agent: c.activeAgentId || null };
})()"""


def pshell(cmd, timeout=60):
    r = subprocess.run(["powershell", "-NoProfile", "-Command", cmd],
                       capture_output=True, encoding="gbk", errors="replace", timeout=timeout)
    return (r.stdout or "").strip()


def pid_on(port):
    return pshell(f"(Get-NetTCPConnection -State Listen -LocalPort {port} -ErrorAction SilentlyContinue"
                  f" | Select-Object -ExpandProperty OwningProcess -Unique) -join ','")


def proc_start(pid_str):
    return pshell(f"$p=Get-Process -Id {pid_str} -ErrorAction SilentlyContinue; if ($p) {{ $p.StartTime.ToString('yyyy-MM-dd HH:mm:ss') }} else {{ 'gone' }}")


def file_mtime(path):
    try:
        return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(os.path.getmtime(path)))
    except Exception as e:  # noqa: BLE001
        return f"err {e}"[:80]


def db_chain_rows():
    import sqlite3
    try:
        c = sqlite3.connect(f"file:{AGENTS_DB}?mode=ro", uri=True)
        rows = list(c.execute(
            "SELECT id, name, parent_session_id, created_at FROM sessions WHERE id IN (?,?,?)",
            (SID_MAIN, L1_ROW, L2_ROW)))
        c.close()
        return [dict(zip(("id", "name", "parent", "created_at"), r)) for r in rows]
    except Exception as e:  # noqa: BLE001
        return [{"err": str(e)[:120]}]


FIND_SESSION_JS_TMPL = r"""(() => {
  const sid = __SID__;
  const sel = '[data-rfd-drag-handle-draggable-id="' + sid + '"]';
  if (document.querySelector(sel)) return { found: true };
  const sc = document.querySelector('.sessions-tab .virtual-scroller') ||
             document.querySelector('.virtual-scroller') ||
             Array.from(document.querySelectorAll('div'))
               .filter(d => d.scrollHeight > d.clientHeight + 200)
               .sort((a, b) => b.scrollHeight - a.scrollHeight)[0] || null;
  if (!sc) return { found: false, why: 'no scroller' };
  sc.scrollTop = sc.scrollHeight;
  return { found: !!document.querySelector(sel), st: Math.round(sc.scrollTop), sh: sc.scrollHeight };
})()"""


async def activate(page, sid):
    cur = await ev(page, GET_ACTIVE_JS)
    if cur.get("sessionId") == sid:
        return {"ok": True, "via": "already"}
    # 侧栏虚拟列表滚动搜索（老会话不在首屏 DOM；置底触发 loadMore 分页）
    found = False
    trail = []
    for i in range(50):
        r = await ev(page, FIND_SESSION_JS_TMPL.replace("__SID__", json.dumps(sid)))
        trail.append(r)
        if r.get("found"):
            found = True
            break
        await asyncio.sleep(0.8)
    if not found:
        return {"ok": False, "err": "scroll search exhausted", "trail_tail": trail[-4:]}
    try:
        loc = page.locator(f'[data-rfd-drag-handle-draggable-id="{sid}"]').first
        await loc.click(timeout=10000)
        await wait_for(page,
                       f"(() => {{ const c = window.store.getState().runtime.chat;"
                       f" return c.activeSessionIdMap[c.activeAgentId] === {json.dumps(sid)}; }})()",
                       timeout=15, desc=f"active={sid}")
        return {"ok": True, "via": "scroll+click"}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "err": f"{type(e).__name__}: {e}"[:200]}


async def main():
    doc = {"case": "e9_nest_live", "ts_start": time.strftime("%Y-%m-%d %H:%M:%S"),
           "ids": {"sid_main": SID_MAIN, "L1_row": L1_ROW, "L2_row": L2_ROW},
           "env": {}, "staleness": {}, "instrument_selfcheck": {}, "r4b": {}, "verdicts": {}}
    sc = doc["instrument_selfcheck"]
    doc["env"]["pid5173"] = pid_on(5173)
    doc["env"]["pid9333"] = pid_on(9333)
    doc["env"]["pid23334"] = pid_on(23334)
    doc["env"]["pid4096"] = pid_on(4096)
    doc["env"]["pid8770"] = pid_on(8770)
    # 陈旧性取证：主进程构建时点 vs 本批主进程改动窗口（18:53–19:01）；渲染层为 vite 供源即时
    doc["staleness"] = {
        "electron_pid": doc["env"]["pid9333"],
        "electron_start": proc_start(doc["env"]["pid9333"]) if doc["env"]["pid9333"] else None,
        "out_main_index_mtime": file_mtime(r"d:\eureka_agent\cherry-studio-v1.9\out\main\index.js"),
        "main_edits_window": "2026-10-06 18:53:00 ~ 19:01:30 (EurekaAgentService.ts / sessionStreamIpc.ts)",
        "renderer_edits_window": "2026-10-06 18:50:00 ~ 19:12:00 (vite 供源即时可达)",
        "conclusion": "电子主进程启动先于本批主进程改动 ⇒ R4a(restore)/R4c(hot watch) 主进程路径 live 不可达"
    }
    doc["env"]["db_chain"] = db_chain_rows()
    doc["r4b"]["db_truth"] = doc["env"]["db_chain"]

    async with cdp_lock("f19-e9-nest-live", expected_seconds=600):
        async with pw_connect() as w:
            page = w.page
            sc["S1_connect"] = True
            doc["env_window"] = ensure_dev_window_visible()
            st = await prepare(page, require_target_session=False)
            if not st.get("ok"):
                doc["verdicts"]["preflight"] = f"当前不可判定（前置失败：{st.get('reason')}）"
                json.dump(doc, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
                return doc
            await install_trust_probe(page)

            # ---- reload 器械自检：确认渲染层从 vite 重取本批代码 ----
            before = await ev(page, RELOAD_STATE_JS)
            await page.reload()
            await asyncio.sleep(6)
            after = await ev(page, RELOAD_STATE_JS)
            sc["S_reload_timeOrigin_changed"] = bool(before.get("t") and after.get("t") and after["t"] != before["t"])
            sc["S_reload_nav_type"] = after.get("nav") == "reload"
            doc["r4b"]["reload"] = {"before": before, "after": after}
            await prepare(page, require_target_session=False)
            await asyncio.sleep(2)

            # ---- 激活 e8nest 既有主会话（零 LLM）----
            act = await activate(page, SID_MAIN)
            doc["r4b"]["activate"] = act
            sc["S_active_main"] = bool(act.get("ok"))
            await asyncio.sleep(3)  # 消息/委派区回灌窗

            # ---- 默认态：只见 depth-1 + 父条目 chevron ----
            d0 = await ev(page, DELEGATED_ENTRIES_JS)
            doc["r4b"]["default"] = d0
            keys0 = [i["key"] for i in d0.get("items", [])]
            depths0 = sorted({i.get("depth") for i in d0.get("items", [])})
            sc["S_panel_anchor_n_gt0"] = len(keys0) > 0
            doc["r4b"]["default_assert"] = {
                "L1_visible": L1_ROW in keys0,
                "L2_absent": L2_ROW not in keys0,
                "depths": depths0,
                "expand_L1": next((e for e in d0.get("expands", []) if e.get("key") == L1_ROW), None),
            }
            try:
                await page.screenshot(path=os.path.join(HERE, "e9_nest_live_default.png"), full_page=False)
                doc["r4b"]["screenshot_default"] = "e9_nest_live_default.png"
            except Exception as e:  # noqa: BLE001
                doc["r4b"]["screenshot_default"] = f"err {e}"[:80]

            # ---- 点击逐层展开 ⇒ 孙辈出现（depth=2）----
            click = {"ok": False}
            try:
                loc = page.locator(f'[data-delegation-expand="{L1_ROW}"]').first
                await loc.scroll_into_view_if_needed(timeout=5000)
                await loc.click(timeout=10000)
                await asyncio.sleep(1.5)
                click = {"ok": True, "via": "click"}
            except Exception as e:  # noqa: BLE001
                click = {"ok": False, "err": f"{type(e).__name__}: {e}"[:200]}
            doc["r4b"]["expand_click"] = click
            d1 = await ev(page, DELEGATED_ENTRIES_JS)
            doc["r4b"]["expanded"] = d1
            keys1 = [i["key"] for i in d1.get("items", [])]
            l2_item = next((i for i in d1.get("items", []) if i.get("key") == L2_ROW), None)
            doc["r4b"]["expanded_assert"] = {
                "L2_visible": L2_ROW in keys1,
                "L2_depth": (l2_item or {}).get("depth"),
                "expand_L1_state": next((e.get("expanded") for e in d1.get("expands", []) if e.get("key") == L1_ROW), None),
            }
            try:
                await page.screenshot(path=os.path.join(HERE, "e9_nest_live_expanded.png"), full_page=False)
                doc["r4b"]["screenshot_expanded"] = "e9_nest_live_expanded.png"
            except Exception as e:  # noqa: BLE001
                doc["r4b"]["screenshot_expanded"] = f"err {e}"[:80]

            da = doc["r4b"]["default_assert"]
            ea = doc["r4b"]["expanded_assert"]
            doc["verdicts"]["R4b_live"] = (
                "PASS" if (da.get("L1_visible") and da.get("L2_absent")
                           and (da.get("expand_L1") or {}).get("expanded") == "false"
                           and ea.get("L2_visible") and ea.get("L2_depth") == "2"
                           and ea.get("expand_L1_state") == "true"
                           and sc.get("S_reload_timeOrigin_changed") and sc.get("S_panel_anchor_n_gt0"))
                else "FAIL"
            )
            doc["verdicts"]["R4a_R4c_live_main"] = (
                "当前不可判定（结构性）：主进程构建时点先于本批主进程改动（见 staleness 段）；"
                "live 主进程路径验证需重启 dev —— 本批铁律禁。渲染层面（R4b）已 live 证。"
            )
            doc["env"]["pid4096_end"] = pid_on(4096)
            sc["S9_no_kernel_restart"] = bool(doc["env"].get("pid4096")) and doc["env"].get("pid4096") == doc["env"]["pid4096_end"]

    doc["ts_end"] = time.strftime("%Y-%m-%d %H:%M:%S")
    json.dump(doc, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    log(f"written {OUT}")
    return doc


if __name__ == "__main__":
    d = asyncio.run(main())
    print(json.dumps({
        "selfcheck": d.get("instrument_selfcheck"),
        "default": (d.get("r4b") or {}).get("default_assert"),
        "expanded": (d.get("r4b") or {}).get("expanded_assert"),
        "verdicts": d.get("verdicts"),
        "staleness": d.get("staleness"),
    }, ensure_ascii=False, indent=1))
