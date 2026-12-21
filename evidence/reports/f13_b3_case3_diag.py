"""B3 案3诊断：60s 后复探；若仍冻结 → reload 页面后复探（区分事件推送卡死 vs 数据拉取通道正常）。只读诊断，不改任何受保护资产。"""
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
    msgNodes: nodes.length,
    top1: nodes.length ? (nodes[0].innerText || '').replace(/\s+/g, ' ').slice(0, 110) : null,
    hasTextarea: !!document.querySelector('textarea'),
  });
})()"""

RELOAD = "(() => { location.reload(); return 'RELOADING'; })()"


async def main() -> None:
    page = L.cdp_page()
    out = {"phase": {}, "timeline": []}
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=50 * 1024 * 1024) as ws:
        await asyncio.sleep(60)
        out["phase"]["after_60s"] = json.loads(await L.call(ws, 1, PROBE))
        out["timeline"].append(("t+60s", out["phase"]["after_60s"]))
        if out["phase"]["after_60s"]["case3_prompt_in_dom"] == 0:
            out["reload_triggered"] = await L.call(ws, 2, RELOAD)
    if out.get("reload_triggered"):
        await asyncio.sleep(5)
        async with websockets.connect(page["webSocketDebuggerUrl"], max_size=50 * 1024 * 1024) as ws:
            await L.call(ws, 3, "location.hash = '#/agents'")
            await asyncio.sleep(4)
            out["phase"]["after_reload"] = json.loads(await L.call(ws, 4, PROBE))
            out["timeline"].append(("after_reload", out["phase"]["after_reload"]))
    if out["phase"]["after_60s"]["case3_prompt_in_dom"] > 0:
        out["diagnosis"] = "延迟渲染（60s 窗口内到达）"
    elif out.get("phase", {}).get("after_reload", {}).get("case3_prompt_in_dom", 0) > 0:
        out["diagnosis"] = "增量事件流卡死：reload 后数据拉取通道恢复，案3 消息上屏（推送通道故障，非数据丢失）"
    else:
        out["diagnosis"] = "reload 后仍未上屏：UI 数据源/路由异常"
    p = L.save("case3_tools/ui_stall_diagnosis.json", out)
    print(json.dumps(out, ensure_ascii=False, indent=1))
    print("saved:", p)


asyncio.run(main())
