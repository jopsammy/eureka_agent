"""B3 案1复核：宽域 DOM 搜索——todo 文本是否出现在页面任何位置（消息流之外），class 含 todo/pinned 元素，Inputbar 兄弟结构。"""
import asyncio
import json

import f13_b3_lib as L
import websockets

PROBE = r"""(() => {
  const out = {};
  const bodyText = document.body.innerText || '';
  const KEYS = ['阅读README', '检查配置', '总结发现'];
  out.bodyKeyHits = KEYS.map((k) => ({ key: k, count: (bodyText.split(k).length - 1) }));
  // 含关键词的元素及其最近可识别祖先类名
  const hitEls = [];
  for (const el of document.querySelectorAll('div,section,aside')) {
    const t = (el.childNodes.length && el.innerText) || '';
    if (KEYS.some((k) => t.includes(k)) && t.length < 800) {
      let anc = el, trail = [];
      for (let i = 0; i < 6 && anc; i++) { trail.push(String(anc.className || '').slice(0, 50)); anc = anc.parentElement; }
      hitEls.push({ text: t.replace(/\n+/g, '|').slice(0, 150), trail });
      if (hitEls.length >= 6) break;
    }
  }
  out.hitEls = hitEls;
  // class 含 todo/pinned/task 的元素
  const clsEls = [...document.querySelectorAll('[class*="todo" i], [class*="pinned" i], [class*="Pinned" i]')];
  out.classTodoEls = clsEls.slice(0, 8).map((e) => ({ tag: e.tagName, cls: String(e.className).slice(0, 90), text: (e.innerText || '').replace(/\n+/g, '|').slice(0, 120) }));
  // Inputbar 兄弟结构（面板应在 Inputbar 下）
  const ta = document.querySelector('textarea');
  if (ta) {
    let root = ta;
    for (let i = 0; i < 8 && root; i++) {
      root = root.parentElement;
      if (root && /inputbar/i.test(String(root.className || ''))) break;
    }
    if (root && root.parentElement) {
      out.inputbarParentChildren = [...root.parentElement.children].map((c) => ({
        tag: c.tagName, cls: String(c.className || '').slice(0, 80),
        text: (c.innerText || '').replace(/\n+/g, '|').slice(0, 120),
      }));
    }
  }
  // antd 折叠面板里的 todo（工具卡 collapse）
  out.collapseCount = document.querySelectorAll('.ant-collapse').length;
  return JSON.stringify(out);
})()"""


async def main() -> None:
    page = L.cdp_page()
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=50 * 1024 * 1024) as ws:
        raw = await L.call(ws, 1, PROBE)
    out = json.loads(raw)
    path = L.save("case1_todo/ui_recheck.json", out)
    print(json.dumps(out, ensure_ascii=False, indent=1))
    print("saved:", path)


asyncio.run(main())
