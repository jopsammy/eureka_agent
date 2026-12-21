# -*- coding: utf-8 -*-
"""e8nest 诊断：新建会话按钮点击行为 + 活动会话状态。只读+单次点击试验，不驱动消息。"""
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
from pw_e2lib import GET_ACTIVE_JS, prepare, SESSION_ITEMS_JS  # noqa: E402
from e2_human_input import cdp_lock  # noqa: E402

CAND_JS = r"""(() => {
  const bs = Array.from(document.querySelectorAll('button'));
  const cand = [];
  bs.forEach((b, i) => {
    const t = (b.textContent || '').trim();
    const ti = (b.getAttribute('title') || '').trim();
    const aria = (b.getAttribute('aria-label') || '').trim();
    if (/^(新建会话|新建|添加会话|New (Chat|Session))$/i.test(t) || /^(新建会话|添加会话|New Session)$/i.test(ti)
        || /new.*(session|chat)/i.test(aria) || /^(新建会话|添加会话|New Session)$/.test(aria)) {
      const r = b.getBoundingClientRect();
      cand.push({ idx: i, text: t.slice(0, 20), title: ti, aria, rect: {x:r.x,y:r.y,w:r.width,h:r.height},
                  disabled: b.disabled, visible: r.width>0 && r.height>0 });
    }
  });
  return { total_btns: bs.length, n: cand.length, cand: cand.slice(0,5),
           hash: location.hash };
})()"""


async def main():
    out = {}
    async with cdp_lock("f19-e8nest-diag", expected_seconds=180):
        async with pw_connect() as w:
            page = w.page
            st = await prepare(page, require_target_session=False)
            out["prepare"] = st.get("ok")
            out["active0"] = await ev(page, GET_ACTIVE_JS)
            out["cand"] = await ev(page, CAND_JS)
            c = (out["cand"].get("cand") or [None])[0]
            if c:
                t_click = time.time()
                try:
                    await page.locator("button").nth(c["idx"]).click(timeout=8000)
                    out["click"] = "ok"
                except Exception as e:  # noqa: BLE001
                    out["click"] = f"{type(e).__name__}: {e}"[:200]
                seq = []
                for k in range(10):
                    await asyncio.sleep(1.5)
                    a = await ev(page, GET_ACTIVE_JS)
                    items = await ev(page, SESSION_ITEMS_JS)
                    fresh = [i["id"] for i in items
                             if i["id"].startswith("session_")
                             and int(i["id"].split("_")[1]) > (t_click - 3) * 1000]
                    seq.append({"t": round(k * 1.5 + 1.5, 1), "sid": a.get("sessionId"),
                                "n_items": len(items), "fresh": fresh})
                out["seq"] = seq
    print(json.dumps(out, ensure_ascii=False, indent=1, default=str))


if __name__ == "__main__":
    asyncio.run(main())
