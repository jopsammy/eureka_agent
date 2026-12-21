# -*- coding: utf-8 -*-
"""批6 活测：四项 UI 级机械化实验（IDE 开关 / 会话渲染顺序 / 委派区 / 子会话进出返回）。
每阶段独立 try 包裹，失败不阻断后续阶段。输出 = 各阶段结论原始证据。"""
import asyncio
import json
import sqlite3
import urllib.request

import websockets

CDP = "http://127.0.0.1:9333"
DB = r"C:\Users\jopsa\AppData\Roaming\CherryStudioDev\Data\agents.db"

CLICK_BTN_BY_TITLE = r"""
((title) => {
  const btn = [...document.querySelectorAll('button')].find(b => (b.title || '').includes(title));
  if (!btn) return 'NOT_FOUND:' + title;
  btn.dispatchEvent(new MouseEvent('click', { bubbles: true }));
  return 'CLICKED:' + title + ' -> ' + btn.title;
})"""

IDE_STATE = r"""
(() => {
  const btn = [...document.querySelectorAll('button')].find(b => (b.title || '').includes('IDE 面板'));
  // IDE 面板容器探测：class/data 含 ide-panel / IdePanel 特征的大容器
  const cands = [...document.querySelectorAll('div')].filter(d => {
    const cls = String(d.className);
    return /ide[-_]panel/i.test(cls) || (d.hasAttribute('data-ide-panel'));
  });
  const big = cands.filter(d => { const r = d.getBoundingClientRect(); return r.width > 200 && r.height > 200; });
  return JSON.stringify({
    btnTitle: btn ? btn.title : null,
    panelContainers: cands.length, bigPanels: big.length,
    bigRect: big.length ? { w: Math.round(big[0].getBoundingClientRect().width), h: Math.round(big[0].getBoundingClientRect().height) } : null,
    bigCls: big.length ? String(big[0].className).slice(0, 60) : null
  });
})()"""

SESSION_LIST = r"""
(() => {
  const rows = [...document.querySelectorAll('span.truncate')]
    .filter(s => s.getBoundingClientRect().width > 0 && s.closest('.ant-dropdown-trigger, [draggable]'));
  const seen = [];
  for (const s of rows) {
    let host = s;
    for (let i = 0; i < 6 && host.parentElement; i++) { host = host.parentElement; if (host.hasAttribute('draggable')) break; }
    if (!host.hasAttribute('draggable')) continue;
    const title = host.getAttribute('title') || '';
    const sub = host.querySelector('.text-xs, [class*="time"], [class*="secondary"]');
    seen.push({
      name: (s.textContent || '').trim().slice(0, 18),
      hostTitle: title.slice(0, 40),
      sub: sub ? (sub.textContent || '').trim().slice(0, 24) : '',
      y: Math.round(host.getBoundingClientRect().top),
      html: host.outerHTML.length
    });
  }
  const first = rows[0] ? rows[0].closest('[draggable]') : null;
  return JSON.stringify({ count: seen.length, items: seen.slice(0, 12), firstHtml: first ? first.outerHTML.slice(0, 500) : '' });
})()"""

DELEGATION_AREA = r"""
(() => {
  const zone = [...document.querySelectorAll('div')].filter(d => {
    const t = d.textContent || '';
    return t.includes('Delegated') && t.length < 600 && d.getBoundingClientRect().width > 0 && d.getBoundingClientRect().height > 40;
  });
  const z = zone.sort((a, b) => a.textContent.length - b.textContent.length)[0];
  if (!z) return JSON.stringify({ found: false });
  const items = [...z.querySelectorAll('[draggable], [role="button"], button')].map(el => {
    const r = el.getBoundingClientRect();
    return { text: (el.textContent || '').trim().slice(0, 30).replace(/\s+/g, ' '), y: Math.round(r.top), h: Math.round(r.height) };
  }).filter(x => x.h > 5);
  return JSON.stringify({ found: true, rect: { top: Math.round(z.getBoundingClientRect().top), left: Math.round(z.getBoundingClientRect().left) }, text: (z.textContent || '').trim().slice(0, 120).replace(/\s+/g, ' '), items });
})()"""

ENTER_CHILD = r"""
(() => {
  const zone = [...document.querySelectorAll('div')].filter(d => {
    const t = d.textContent || '';
    return t.includes('Delegated') && t.length < 600 && d.getBoundingClientRect().width > 0;
  });
  const z = zone.sort((a, b) => a.textContent.length - b.textContent.length)[0];
  if (!z) return 'NO_ZONE';
  const clickable = [...z.querySelectorAll('[draggable], [role="button"], div[class*="item"], div[class*="card"]')]
    .filter(el => el.getBoundingClientRect().height > 20)[0];
  if (!clickable) return 'NO_CLICKABLE';
  const label = (clickable.textContent || '').trim().slice(0, 30).replace(/\s+/g, ' ');
  clickable.dispatchEvent(new MouseEvent('click', { bubbles: true }));
  return 'ENTERED:' + label;
})()"""

CHILD_VIEW_STATE = r"""
(() => {
  const ta = document.querySelector('textarea');
  const dlgBtn = [...document.querySelectorAll('button')].find(b => (b.textContent || '').includes('在委派区查看'));
  // 返回控件候选
  const backs = [...document.querySelectorAll('button, [role="button"]')].filter(b => {
    const t = (b.textContent || '').trim() + (b.title || '');
    return /返回| back |←/i.test(t) && b.getBoundingClientRect().width > 0;
  }).map(b => ({ text: (b.textContent || b.title || '').trim().slice(0, 14) }));
  // 消息容器（子会话渲染证据）
  const msgs = [...document.querySelectorAll('[class*="message"], [class*="msg"]')].filter(m => m.getBoundingClientRect().height > 30).length;
  const bodyText = (document.body.innerText || '');
  return JSON.stringify({ hash: location.hash, textareaAlive: !!ta, dlgBtnAlive: !!dlgBtn, backControls: backs.slice(0, 4), msgBlocks: msgs, hasChildViewMark: /子会话|Geass|Homura/i.test(bodyText.slice(0, 3000)) });
})()"""

CLICK_BACK = r"""
(() => {
  const cands = [...document.querySelectorAll('button, [role="button"]')].filter(b => {
    const t = (b.textContent || '').trim() + (b.title || '');
    return /返回/i.test(t) && b.getBoundingClientRect().width > 0;
  });
  if (cands.length) { cands[0].dispatchEvent(new MouseEvent('click', { bubbles: true })); return 'BACK_CLICKED:' + ((cands[0].textContent || cands[0].title || '').trim().slice(0, 14)); }
  return 'NO_BACK';
})"""


async def call(ws, expr, arg=None):
    if arg is not None:
        expr = f"({expr})({json.dumps(arg)})"
    await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                              "params": {"expression": expr, "awaitPromise": True, "returnByValue": True}}))
    while True:
        msg = json.loads(await ws.recv())
        if msg.get("id") == 1:
            r = msg.get("result", {}).get("result", {})
            return r.get("value", json.dumps(r, ensure_ascii=False))


def db_truth():
    con = sqlite3.connect(DB)
    cur = con.cursor()
    rows = cur.execute(
        "select name, agent_session_id, parent_session_id, updated_at from sessions "
        "where parent_session_id is null and agent_session_id != '' order by updated_at desc limit 12"
    ).fetchall()
    children = cur.execute(
        "select name, agent_session_id, parent_session_id, updated_at from sessions "
        "where parent_session_id is not null and agent_session_id != '' order by updated_at desc limit 8"
    ).fetchall()
    con.close()
    return rows, children


async def main() -> int:
    db_rows, db_children = db_truth()
    print("== [DB 真值] 主会话期望序（updated_at 倒序，前 12）==")
    for r in db_rows:
        print(f"   {str(r[3])[:19]} | {str(r[0])[:16]}")
    print("== [DB 真值] 子会话（治理登记，前 8）==")
    for r in db_children:
        print(f"   {str(r[3])[:19]} | {str(r[0])[:14]} | parent={str(r[2])[-10:]}")

    targets = json.loads(urllib.request.urlopen(CDP + "/json", timeout=3).read().decode("utf-8"))
    page = next(t for t in targets if t.get("type") == "page")
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=16 * 1024 * 1024) as ws:
        # ---- 实验1：IDE 面板开→验→关→验 ----
        print("\n== [实验1] IDE 面板开关 ==")
        print("  open :", await call(ws, CLICK_BTN_BY_TITLE, "展开 IDE 面板"))
        await asyncio.sleep(4)
        st1 = json.loads(await call(ws, IDE_STATE))
        print("  state:", json.dumps(st1, ensure_ascii=False))
        print("  close:", await call(ws, CLICK_BTN_BY_TITLE, "IDE 面板"))
        await asyncio.sleep(3)
        st2 = json.loads(await call(ws, IDE_STATE))
        print("  state:", json.dumps(st2, ensure_ascii=False))
        r1 = "PASS" if (st1.get("bigPanels", 0) > 0 and st2.get("bigPanels", 0) == 0) else "CHECK"
        print(f"  => 实验1 判定: {r1}（打开时大面板 {st1.get('bigPanels')}，关闭后 {st2.get('bigPanels')}；按钮 title 流转 {st2.get('btnTitle')}）")

        # ---- 实验2：会话列表渲染与顺序 ----
        print("\n== [实验2] 会话列表渲染/顺序 ==")
        sl = json.loads(await call(ws, SESSION_LIST))
        print(f"  渲染条数: {sl['count']}")
        for it in sl["items"]:
            print(f"   y={it['y']:5} | {it['name']:14} | hostTitle={it['hostTitle'][:26]} | sub={it['sub'][:18]}")
        print(f"  首条 outerHTML（识别字段勘察）: {sl['firstHtml'][:260]}")

        # ---- 实验3：委派区显示 ----
        print("\n== [实验3] 委派区显示 ==")
        dl = json.loads(await call(ws, DELEGATION_AREA))
        print("  ", json.dumps(dl, ensure_ascii=False)[:500])

        # ---- 实验4：点进子会话 + 渲染确认 + 返回 ----
        print("\n== [实验4] 子会话进出 ==")
        print("  enter:", await call(ws, ENTER_CHILD))
        await asyncio.sleep(3)
        cv = json.loads(await call(ws, CHILD_VIEW_STATE))
        print("  view :", json.dumps(cv, ensure_ascii=False))
        print("  back :", await call(ws, CLICK_BACK))
        await asyncio.sleep(2)
        cv2 = json.loads(await call(ws, CHILD_VIEW_STATE))
        print("  after:", json.dumps(cv2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    asyncio.run(main())
