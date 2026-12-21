"""请示卡 DOM 结构勘察：按钮锚点 + 卡文本。"""
import asyncio
import json
import sys

sys.path.insert(0, r"d:\eureka_agent")
from test_reports.f13_b4_lib import cdp_page  # noqa: E402
import websockets  # noqa: E402

EXPR = r"""(() => {
  const list = document.querySelector('[data-testid="u6-question-card-list"]');
  if (!list) return {card_list: false};
  const cards = Array.from(list.children);
  const out = {card_list: true, n_cards: cards.length, cards: []};
  for (const c of cards.slice(0, 3)) {
    const btns = Array.from(c.querySelectorAll('button')).map(b => ({
      text: (b.textContent || '').trim().slice(0, 40),
      testid: b.getAttribute('data-testid'),
      cls: (b.className || '').toString().slice(0, 60),
    }));
    out.cards.push({text_head: (c.textContent || '').slice(0, 160), buttons: btns});
  }
  return out;
})()"""


async def main():
    page = cdp_page()
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=20 * 1024 * 1024) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                                  "params": {"expression": EXPR, "awaitPromise": True, "returnByValue": True}}))
        while True:
            msg = json.loads(await ws.recv())
            if msg.get("id") == 1:
                print(json.dumps(msg["result"]["result"]["value"], ensure_ascii=False, indent=1))
                return


asyncio.run(main())
