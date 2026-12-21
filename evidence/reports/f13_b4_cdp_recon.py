"""f13 B4：CDP 页面现状勘察（路由/textarea/请示卡/裁决中心角标/pending 面板）。"""
import asyncio
import json

import websockets

EXPR = r"""(() => {
  const q = (s) => document.querySelector(s);
  const qa = (s) => Array.from(document.querySelectorAll(s));
  const out = {
    href: location.href,
    hash: location.hash,
    has_textarea: !!q('textarea'),
    u6_card_list: !!q('[data-testid="u6-question-card-list"]'),
    u6_card_texts: qa('[data-testid="u6-question-card-list"]').map(el => el.textContent.slice(0, 300)),
  };
  // 裁决中心/待裁决角标：按文本含「待裁决」的元素
  const badgeEls = qa('*').filter(el => el.children.length === 0 && /待裁决/.test(el.textContent || ''));
  out.badge_texts = badgeEls.slice(0, 8).map(el => (el.textContent || '').slice(0, 120));
  // 会话标题区（当前 agent）
  const t = q('textarea');
  out.textarea_ph = t ? (t.placeholder || '').slice(0, 60) : null;
  // draggable 会话条目数
  out.session_items = qa('[data-rfd-drag-handle-draggable-id]').map(el => el.getAttribute('data-rfd-drag-handle-draggable-id')).filter(v => /^session_\d+_/.test(v)).length;
  return out;
})()"""


async def main():
    tabs = json.loads(__import__("urllib.request", fromlist=["urlopen"]).urlopen("http://127.0.0.1:9333/json").read())
    page = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")][0]
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=20 * 1024 * 1024) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                                  "params": {"expression": EXPR, "awaitPromise": True, "returnByValue": True}}))
        while True:
            msg = json.loads(await ws.recv())
            if msg.get("id") == 1:
                print(json.dumps(msg["result"]["result"]["value"], ensure_ascii=False, indent=1))
                return


asyncio.run(main())
