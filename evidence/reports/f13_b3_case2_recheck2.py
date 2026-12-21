"""B3 案2复核2：抓 messages-container 内全部 message 节点的角色与文本摘要，定性轮3 缺席原因。"""
import asyncio
import json

import f13_b3_lib as L
import websockets

PROBE = r"""(() => {
  const nodes = [...document.querySelectorAll('[class*="message message-"]')];
  return JSON.stringify({
    n: nodes.length,
    msgs: nodes.map((n) => {
      const m = String(n.className).match(/message-(\w+)/);
      return { role: m ? m[1] : '?', text: (n.innerText || '').replace(/\s+/g, ' ').slice(0, 90) };
    }),
    scroll: (() => { const sc = document.querySelector('.infinite-scroll-component'); if (!sc) return null;
      const p = sc.parentElement; return { sh: p ? p.scrollHeight : null, ch: p ? p.clientHeight : null }; })(),
  });
})()"""


async def main() -> None:
    page = L.cdp_page()
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=50 * 1024 * 1024) as ws:
        out = json.loads(await L.call(ws, 1, PROBE))
    path = L.save("case2_multiturn/ui_recheck2.json", out)
    print(json.dumps(out, ensure_ascii=False, indent=1))
    print("saved:", path)


asyncio.run(main())
