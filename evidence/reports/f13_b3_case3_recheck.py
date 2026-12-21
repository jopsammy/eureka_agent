"""B3 案3延迟复查（兼案2轮3复核）：30s 后重探 UI——案3提示词/echo/工具卡是否上屏，案2轮3是否在场。"""
import asyncio
import json
import time

import f13_b3_lib as L
import websockets

PROBE = r"""(() => {
  const tc = document.body.textContent || '';
  const cnt = (k) => tc.split(k).length - 1;
  const nodes = [...document.querySelectorAll('[class*="message message-"]')];
  return JSON.stringify({
    case3_prompt_in_dom: cnt('依次执行'),
    echo_in_dom: cnt('f13-b3-tool-echo'),
    case2_r3_asst_in_dom: cnt('F13-B3-MK42'),
    case2_r3_user_in_dom: cnt('把暗语每个字母大写后回复'),
    msgNodes: nodes.length,
    top3: nodes.slice(0, 3).map((n) => String(n.className).match(/message-(\w+)/)[1] + ' :: '
      + (n.innerText || '').replace(/\s+/g, ' ').slice(0, 100)),
    collapseCount: document.querySelectorAll('.ant-collapse').length,
  });
})()"""


async def main() -> None:
    page = L.cdp_page()
    t = time.time()
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=50 * 1024 * 1024) as ws:
        await asyncio.sleep(30)
        out = json.loads(await L.call(ws, 1, PROBE))
    out["delay_s"] = round(time.time() - t, 1)
    p = L.save("case3_tools/ui_delayed_recheck.json", out)
    print(json.dumps(out, ensure_ascii=False, indent=1))
    print("saved:", p)


asyncio.run(main())
