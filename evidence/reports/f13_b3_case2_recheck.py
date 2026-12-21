"""B3 案2复核：UI 消息渲染在场判据——textContent（含隐藏）搜 3 条 user 提示词与 assistant 回复文本，
绕开 infinite-scroll 窗口卸载导致的节点总数恒定问题。"""
import asyncio
import json

import f13_b3_lib as L
import websockets

PROBE = r"""(() => {
  const root = document.querySelector('.messages-container') || document.body;
  const tc = root.textContent || '';
  const ip = root.innerText || '';
  const needles = [
    '记住暗语 f13-b3-mk42',
    '暗语是什么？只回复暗语',
    '把暗语每个字母大写后回复',
    'f13-b3-mk42',
    'F13-B3-MK42',
    '已记住',
  ];
  const cnt = (s, k) => s.split(k).length - 1;
  return JSON.stringify({
    url: location.href,
    textContentHits: needles.map((k) => ({ key: k, n: cnt(tc, k) })),
    innerTextHits: needles.map((k) => ({ key: k, n: cnt(ip, k) })),
    msgNodes: document.querySelectorAll('[class*="message message-"]').length,
    containerCls: root.className ? String(root.className).slice(0, 60) : null,
  });
})()"""


async def main() -> None:
    page = L.cdp_page()
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=50 * 1024 * 1024) as ws:
        out = json.loads(await L.call(ws, 1, PROBE))
    path = L.save("case2_multiturn/ui_recheck.json", out)
    print(json.dumps(out, ensure_ascii=False, indent=1))
    print("saved:", path)


asyncio.run(main())
