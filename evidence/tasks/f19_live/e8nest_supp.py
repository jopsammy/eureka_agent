# -*- coding: utf-8 -*-
"""e8nest 补采：L1 块完整文案 / 会话列表 L1·L2 行可见性（L2 是否有任何 UI 入口）/ 截图。"""
import asyncio
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
F16 = os.path.abspath(os.path.join(HERE, "..", "f16_live"))
sys.path.insert(0, F16)
sys.path.insert(0, os.path.join(F16, "pw_probe"))

from pw_lib import pw_connect, ev, log  # noqa: E402
from pw_e2lib import GET_ACTIVE_JS, prepare, wait_for, SESSION_ITEMS_JS  # noqa: E402
from e2_human_input import cdp_lock  # noqa: E402

OUT = os.path.join(HERE, "e8nest_supp.json")
SID_MAIN = "session_1791276076861_ghaszxkfk"
L1_ROW = "session_1791276104176_7cruam4u9"
L2_ROW = "session_1791276107485_tkx3ak2k3"

BLOCK_FULL_JS = r"""(() => {
  const bs = Array.from(document.querySelectorAll('[data-gov-block="delegated-block"]'));
  return bs.map(b => {
    const insp = b.getAttribute('data-insp-path') || (b.querySelector('[data-insp-path]') || {}).getAttribute?.('data-insp-path') || null;
    const leaves = [];
    for (const e of b.querySelectorAll('*')) {
      if (e.children.length === 0) {
        const t = (e.textContent || '').replace(/\s+/g, ' ').trim();
        if (t) leaves.push(t.slice(0, 60));
      }
    }
    const btns = Array.from(b.querySelectorAll('button')).map(x => (x.textContent || '').trim()).filter(Boolean);
    return { insp, leaves, btns,
             collapsed: b.querySelectorAll('.ant-collapse-item').length,
             active: b.querySelectorAll('.ant-collapse-item-active').length };
  });
})()"""


async def main():
    doc = {"case": "e8nest_supp", "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    async with cdp_lock("f19-e8nest-supp", expected_seconds=300):
        async with pw_connect() as w:
            page = w.page
            st = await prepare(page, require_target_session=False)
            doc["prepare"] = st.get("ok")
            cur = await ev(page, GET_ACTIVE_JS)
            if cur.get("sessionId") != SID_MAIN:
                items0 = await ev(page, SESSION_ITEMS_JS)
                it = next((i for i in items0 if i["id"] == SID_MAIN), None)
                ok_click = False
                if it:
                    try:
                        loc = page.locator(f'[data-rfd-drag-handle-draggable-id="{SID_MAIN}"]').first
                        await loc.scroll_into_view_if_needed(timeout=5000)
                        await loc.click(timeout=8000)
                        ok_click = True
                    except Exception:  # noqa: BLE001
                        ok_click = False
                doc["activate_via"] = "click" if ok_click else "redux"
                if not ok_click:
                    agent = cur.get("agentId") or "agent_1786455138768_4d2dad0c"
                    await ev(page, "(() => { window.store.dispatch({type:'runtime/setActiveSessionIdAction',"
                                   f"payload:{{agentId:'{agent}',sessionId:'{SID_MAIN}'}}}}); return true; }})()")
                await asyncio.sleep(3)
                cur2 = await ev(page, GET_ACTIVE_JS)
                doc["active_after"] = cur2.get("sessionId")
            else:
                doc["activate_via"] = "already"
            # 侧栏列表滚动态复位（F18-B-2）再取条目
            await ev(page, """(() => {
              const items = Array.from(document.querySelectorAll('[data-rfd-drag-handle-draggable-id]'));
              let p = items[0] ? items[0].parentElement : document.querySelector('nav, aside');
              let n = 0;
              while (p) {
                if (p.scrollHeight > p.clientHeight + 50 && p.clientHeight > 50) { p.scrollTop = 0; n++; }
                p = p.parentElement;
              }
              return { reset: n };
            })()""")
            await asyncio.sleep(1.0)
            await asyncio.sleep(3)
            doc["block_full"] = await ev(page, BLOCK_FULL_JS)
            doc["runbar"] = await ev(page, "document.querySelectorAll('[data-gov-block=\"delegated-running\"]').length")
            items = await ev(page, SESSION_ITEMS_JS)
            doc["session_items_n"] = len(items)
            doc["L1_in_session_list"] = [i for i in items if i["id"] == L1_ROW]
            doc["L2_in_session_list"] = [i for i in items if i["id"] == L2_ROW]
            doc["session_items_head"] = [
                {"id": i["id"], "title": i.get("title"), "text": (i.get("text") or "")[:30]}
                for i in items[:25]]
            try:
                await page.screenshot(path=os.path.join(HERE, "e8nest_supp_main_full.png"), full_page=True)
                doc["screenshot"] = "e8nest_supp_main_full.png"
            except Exception as e:  # noqa: BLE001
                doc["screenshot"] = str(e)[:100]
    json.dump(doc, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    log(f"written {OUT}")
    print(json.dumps({"block_full": doc.get("block_full"), "session_items_n": doc.get("session_items_n"),
                      "L1_in_list": doc.get("L1_in_session_list"), "L2_in_list": doc.get("L2_in_session_list")},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    asyncio.run(main())
