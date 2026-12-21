# -*- coding: utf-8 -*-
"""e9 · R4b live 面板树复证 closure（用 e9_nest2_live_closure_20261006_224336 A2 登记行，
零 LLM 成本；reload 后全量刷新数据源——与首验 e9_nest2_panel.py 同手法）。

数据（closure run 1 A2）：main=session_1791298543056_f6x9tf1xm
  → L1 row=session_1791298564612_iceaqi15p（E8NEST-A2 nest subagent）
  → L2 row=session_1791298565628_uaztxbpo2（Nested eureka probe）

判据（R4b live）：
- 默认态：L1 条目在场；L2 条目缺席；L1 有 data-delegation-expand 且 expanded=false（防臃肿基准）；
- 展开态：点击 expand(L1) ⇒ L2 条目在场且 data-delegation-depth=2（树形缩进激活）；
- 器械自检：reload（timeOrigin 变 + nav=reload）；DOM 条目锚点命中 >0；独立真值 = agents.db 三行父链。
"""
import asyncio
import json
import os
import sqlite3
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

STAMP = time.strftime("%Y%m%d_%H%M%S")
OUT = os.path.join(HERE, f"e9_nest2_panel_closure_{STAMP}.json")
SID_MAIN = "session_1791298543056_f6x9tf1xm"
L1_ROW = "session_1791298564612_iceaqi15p"
L2_ROW = "session_1791298565628_uaztxbpo2"
AGENTS_DB = os.path.expandvars(r"%APPDATA%\CherryStudioDev\Data\agents.db")

DELEGATED_ENTRIES_JS = r"""(() => {
  const items = Array.from(document.querySelectorAll('[data-delegation-role]')).map(e => ({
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
  sc.scrollTop = 0;  // 新会话在顶部
  return { found: !!document.querySelector(sel), st: Math.round(sc.scrollTop), sh: sc.scrollHeight };
})()"""


def db_chain():
    try:
        c = sqlite3.connect(f"file:{AGENTS_DB}?mode=ro", uri=True)
        rows = list(c.execute(
            "SELECT id, name, parent_session_id, created_at FROM sessions WHERE id IN (?,?,?)",
            (SID_MAIN, L1_ROW, L2_ROW)))
        c.close()
        return [dict(zip(("id", "name", "parent", "created_at"), r)) for r in rows]
    except Exception as e:  # noqa: BLE001
        return [{"err": str(e)[:120]}]


async def activate(page, sid):
    cur = await ev(page, GET_ACTIVE_JS)
    if cur.get("sessionId") == sid:
        return {"ok": True, "via": "already"}
    for _ in range(3):
        r = await ev(page, FIND_SESSION_JS_TMPL.replace("__SID__", json.dumps(sid)))
        if r.get("found"):
            break
        await asyncio.sleep(1.0)
    try:
        loc = page.locator(f'[data-rfd-drag-handle-draggable-id="{sid}"]').first
        await loc.click(timeout=10000)
        await wait_for(page,
                       f"(() => {{ const c = window.store.getState().runtime.chat;"
                       f" return c.activeSessionIdMap[c.activeAgentId] === {json.dumps(sid)}; }})()",
                       timeout=15, desc=f"active={sid}")
        return {"ok": True, "via": "click"}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "err": f"{type(e).__name__}: {e}"[:200]}


async def main():
    doc = {"case": "e9_nest2_panel", "ts_start": time.strftime("%Y-%m-%d %H:%M:%S"),
           "ids": {"sid_main": SID_MAIN, "L1_row": L1_ROW, "L2_row": L2_ROW},
           "db_truth": db_chain(), "instrument_selfcheck": {}, "verdicts": {}}
    sc = doc["instrument_selfcheck"]
    async with cdp_lock("f19-e9-nest2-panel-closure", expected_seconds=600):
        async with pw_connect() as w:
            page = w.page
            sc["S1_connect"] = True
            doc["env_window"] = ensure_dev_window_visible()
            st = await prepare(page, require_target_session=False)
            if not st.get("ok"):
                doc["verdicts"]["preflight"] = f"不可判定：{st.get('reason')}"
                json.dump(doc, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
                return doc
            await install_trust_probe(page)
            before = await ev(page, RELOAD_STATE_JS)
            await page.reload()
            await asyncio.sleep(6)
            after = await ev(page, RELOAD_STATE_JS)
            sc["S_reload_timeOrigin_changed"] = bool(before.get("t") and after.get("t") and after["t"] != before["t"])
            sc["S_reload_nav_type"] = after.get("nav") == "reload"
            doc["reload"] = {"before": before, "after": after}
            await prepare(page, require_target_session=False)
            await asyncio.sleep(2)

            act = await activate(page, SID_MAIN)
            doc["activate"] = act
            sc["S_active_main"] = bool(act.get("ok"))
            await asyncio.sleep(3)

            d0 = await ev(page, DELEGATED_ENTRIES_JS)
            keys0 = [i["key"] for i in d0.get("items", [])]
            doc["panel_default"] = d0
            doc["panel_default_assert"] = {
                "L1_visible": L1_ROW in keys0,
                "L2_absent": L2_ROW not in keys0,
                "depths": sorted({i.get("depth") for i in d0.get("items", [])}),
                "expand_L1": next((e for e in d0.get("expands", []) if e.get("key") == L1_ROW), None),
            }
            sc["S_panel_anchor_n_gt0"] = len(keys0) > 0
            try:
                await page.screenshot(path=os.path.join(HERE, f"e9_nest2_panel_closure_{STAMP}_default.png"), full_page=False)
            except Exception:  # noqa: BLE001
                pass

            try:
                loc = page.locator(f'[data-delegation-expand="{L1_ROW}"]').first
                await loc.scroll_into_view_if_needed(timeout=5000)
                await loc.click(timeout=10000)
                await asyncio.sleep(1.5)
                doc["expand_click"] = {"ok": True}
            except Exception as e:  # noqa: BLE001
                doc["expand_click"] = {"ok": False, "err": f"{type(e).__name__}: {e}"[:200]}
            d1 = await ev(page, DELEGATED_ENTRIES_JS)
            keys1 = [i["key"] for i in d1.get("items", [])]
            l2_item = next((i for i in d1.get("items", []) if i.get("key") == L2_ROW), None)
            doc["panel_expanded"] = d1
            doc["panel_expanded_assert"] = {
                "L2_visible": L2_ROW in keys1,
                "L2_depth": (l2_item or {}).get("depth"),
                "expand_L1_state": next((e.get("expanded") for e in d1.get("expands", []) if e.get("key") == L1_ROW), None),
            }
            try:
                await page.screenshot(path=os.path.join(HERE, f"e9_nest2_panel_closure_{STAMP}_expanded.png"), full_page=False)
            except Exception:  # noqa: BLE001
                pass

            pd = doc["panel_default_assert"]
            pe = doc["panel_expanded_assert"]
            doc["verdicts"]["R4b_live"] = (
                "PASS" if (pd.get("L1_visible") and pd.get("L2_absent")
                           and (pd.get("expand_L1") or {}).get("expanded") == "false"
                           and pe.get("L2_visible") and pe.get("L2_depth") == "2"
                           and pe.get("expand_L1_state") == "true"
                           and sc.get("S_reload_timeOrigin_changed") and sc.get("S_reload_nav_type")
                           and sc.get("S_panel_anchor_n_gt0"))
                else "FAIL")
    doc["ts_end"] = time.strftime("%Y-%m-%d %H:%M:%S")
    json.dump(doc, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    log(f"written {OUT}")
    return doc


if __name__ == "__main__":
    d = asyncio.run(main())
    print(json.dumps({"selfcheck": d.get("instrument_selfcheck"),
                      "default": d.get("panel_default_assert"),
                      "expanded": d.get("panel_expanded_assert"),
                      "verdicts": d.get("verdicts")}, ensure_ascii=False, indent=1))
