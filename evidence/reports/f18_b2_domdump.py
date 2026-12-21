# -*- coding: utf-8 -*-
"""F18 B2 · 页面实况 dump：DOM 结构 + console 错误 + document.readyState。"""
import asyncio
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "f16_live"))
sys.path.insert(0, os.path.join(HERE, "f16_live", "pw_probe"))

from e1_cdp_lib import connect_page, get_page_target, log  # noqa: E402
from e2_human_input import cdp_lock  # noqa: E402


async def main():
    result = {"ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    async with cdp_lock("f18_b2_domdump", expected_seconds=120):
        get_page_target()
        async with connect_page() as cdp:
            # console 采集中
            cq = cdp.listen("Runtime.consoleAPICalled")
            eq = cdp.listen("Log.entryAdded")
            try:
                await cdp.send("Runtime.enable", timeout=8)
            except Exception as e:
                result["runtime_enable"] = f"err {str(e)[:100]}"
            try:
                await cdp.send("Log.enable", timeout=8)
            except Exception as e:
                result["log_enable"] = f"err {str(e)[:100]}"

            result["page"] = await cdp.eval_js(r"""(() => ({
              readyState: document.readyState,
              url: location.href,
              hash: location.hash,
              bodyChildren: document.body ? document.body.childElementCount : -1,
              bodyTextHead: document.body ? (document.body.textContent || '').replace(/\s+/g, ' ').trim().slice(0, 200) : null,
              rootExists: !!document.getElementById('root'),
              rootChildren: document.getElementById('root') ? document.getElementById('root').childElementCount : -1,
              textareas: document.querySelectorAll('textarea').length,
              buttons: document.querySelectorAll('button').length,
              divs: document.querySelectorAll('div').length,
              vw: innerWidth, vh: innerHeight,
            }))()""")
            # root 第一层子树
            result["root_tree"] = await cdp.eval_js(r"""(() => {
              const r = document.getElementById('root');
              if (!r) return null;
              return Array.from(r.querySelectorAll('*')).slice(0, 40).map(e => e.tagName + (e.className && typeof e.className === 'string' ? '.' + e.className.split(' ').slice(0,2).join('.') : '')).slice(0, 40);
            })()""")

            await asyncio.sleep(2.0)
            # 收集 console/log
            cons, ents = [], []
            try:
                while True:
                    ev = cq.get_nowait()
                    if ev["params"].get("type") in ("error", "warning"):
                        cons.append(ev["params"].get("args", [{}])[0].get("value", str(ev["params"].get("args", [{}]))[:150]))
            except Exception:
                pass
            try:
                while True:
                    ev = eq.get_nowait()
                    e = ev["params"].get("entry", {})
                    ents.append({"level": e.get("level"), "text": (e.get("text") or "")[:150], "src": (e.get("url") or "")[:80]})
            except Exception:
                pass
            result["console_errors"] = cons[:20]
            result["log_entries"] = ents[:20]
            print(json.dumps(result, ensure_ascii=False, indent=1))

    with open(os.path.join(HERE, "f18_b2_domdump.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)


sys.exit(asyncio.run(main()))
