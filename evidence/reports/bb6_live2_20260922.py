# -*- coding: utf-8 -*-
"""批6 活测修正轮：IDE 面板 diff 探测 / 会话序全量对账 / 委派区结构 dump / 子会话进出。"""
import asyncio
import json
import sqlite3
import urllib.request

import websockets

CDP = "http://127.0.0.1:9333"
DB = r"C:\Users\jopsa\AppData\Roaming\CherryStudioDev\Data\agents.db"

CLICK_IDE = r"""
(() => {
  const btn = [...document.querySelectorAll('button')].find(b => (b.title || '').includes('IDE 面板'));
  if (!btn) return 'NOT_FOUND';
  const before = btn.title;
  btn.dispatchEvent(new MouseEvent('click', { bubbles: true }));
  return before + ' -> ' + btn.title;
})()"""

BIG_DIVS = r"""
(() => {
  const divs = [...document.querySelectorAll('div')].filter(d => {
    const r = d.getBoundingClientRect();
    return r.width > 300 && r.height > 300;
  });
  return JSON.stringify(divs.map(d => {
    const r = d.getBoundingClientRect();
    return { w: Math.round(r.width), h: Math.round(r.height), x: Math.round(r.left), cls: String(d.className).slice(0, 46) };
  }).slice(0, 24));
})()"""

SESSION_IDS = r"""
(() => {
  const items = [...document.querySelectorAll('[data-rfd-drag-handle-draggable-id]')];
  return JSON.stringify(items.map(el => ({
    id: el.getAttribute('data-rfd-drag-handle-draggable-id'),
    name: (el.textContent || '').trim().slice(0, 14),
    y: Math.round(el.getBoundingClientRect().top)
  })).sort((a, b) => a.y - b.y));
})()"""

DELEG_HTML = r"""
(() => {
  const zone = [...document.querySelectorAll('div')].filter(d => {
    const t = d.textContent || '';
    return t.includes('Delegated') && t.length < 600 && d.getBoundingClientRect().width > 0;
  });
  const z = zone.sort((a, b) => a.textContent.length - b.textContent.length)[0];
  if (!z) return 'NO_ZONE';
  // 委派条目 = zone 内 y 最靠下的叶块；dump 直接子层结构
  const kids = [...z.children].map(c => ({
    tag: c.tagName, cls: String(c.className).slice(0, 36),
    text: (c.textContent || '').trim().slice(0, 24).replace(/\s+/g, ' '),
    h: Math.round(c.getBoundingClientRect().height),
    kids: c.children.length
  }));
  return JSON.stringify({ zoneHtmlHead: z.outerHTML.slice(0, 700), kids });
})()"""

TRY_ENTER = r"""
((sel) => {
  const zone = [...document.querySelectorAll('div')].filter(d => {
    const t = d.textContent || '';
    return t.includes('Delegated') && t.length < 600 && d.getBoundingClientRect().width > 0;
  });
  const z = zone.sort((a, b) => a.textContent.length - b.textContent.length)[0];
  if (!z) return 'NO_ZONE';
  // 点击含「Geass」文本的最深元素
  let target = null;
  const walk = [...z.querySelectorAll('*')].filter(el => {
    const r = el.getBoundingClientRect();
    return r.height > 10 && r.width > 10 && /Geass/i.test(el.textContent || '') && el.children.length <= 2;
  });
  target = walk.sort((a, b) => (a.textContent || '').length - (b.textContent || '').length)[0];
  if (!target) return 'NO_TARGET';
  const label = (target.textContent || '').trim().slice(0, 24);
  target.dispatchEvent(new MouseEvent('click', { bubbles: true }));
  return 'ENTERED:' + label + '|' + target.tagName + '|' + String(target.className).slice(0, 30);
})"""

VIEW_STATE = r"""
(() => {
  const dlgBtn = [...document.querySelectorAll('button')].find(b => (b.textContent || '').includes('在委派区查看'));
  const ta = document.querySelector('textarea');
  const h1 = document.querySelector('h1,h2,h3');
  const heads = [...document.querySelectorAll('h1,h2,h3,[class*="title"]')].slice(0, 6).map(x => (x.textContent || '').trim().slice(0, 24)).filter(Boolean);
  const back = [...document.querySelectorAll('button,[role="button"],span,div')].filter(el => {
    const t = ((el.textContent || '') + (el.title || '')).trim();
    return /^返回|^←|返回主/.test(t) && el.getBoundingClientRect().width > 0 && el.children.length === 0;
  }).slice(0, 3).map(el => (el.textContent || el.title || '').trim().slice(0, 12) + '|' + el.tagName);
  return JSON.stringify({ hash: location.hash, dlgBtn: !!dlgBtn, ta: !!ta, heads, back });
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
            return r.get("value")


async def main() -> int:
    targets = json.loads(urllib.request.urlopen(CDP + "/json", timeout=3).read().decode("utf-8"))
    page = next(t for t in targets if t.get("type") == "page")
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=16 * 1024 * 1024) as ws:
        # ---- 实验1 修正：打开前后大容器 diff ----
        print("== [实验1r] IDE 面板（diff 探测）==")
        before = json.loads(await call(ws, BIG_DIVS))
        print("  click:", await call(ws, CLICK_IDE))
        await asyncio.sleep(4)
        opened = json.loads(await call(ws, BIG_DIVS))
        bset = {tuple(sorted(d.items())) for d in before}
        added = [d for d in opened if tuple(sorted(d.items())) not in bset]
        print(f"  打开后新增大容器 {len(added)} 个：")
        for d in added[:6]:
            print(f"    {d['w']}x{d['h']} @x={d['x']} | {d['cls'][:40]}")
        print("  click:", await call(ws, CLICK_IDE))
        await asyncio.sleep(3)
        closed = json.loads(await call(ws, BIG_DIVS))
        oset = {tuple(sorted(d.items())) for d in opened}
        removed = [d for d in opened if tuple(sorted(d.items())) not in {tuple(sorted(x.items())) for x in closed}]
        print(f"  关闭后消失大容器 {len(removed)} 个")
        ok1 = len(added) > 0 and len(removed) >= len(added) - 0 and len(removed) > 0
        print(f"  => 判定: {'PASS' if ok1 else 'CHECK'}（开={len(added)} 增 / 关={len(removed)} 消）")

        # ---- 实验2 修正：全量 id 序对账 ----
        print("\n== [实验2r] 会话顺序全量对账 ==")
        items = json.loads(await call(ws, SESSION_IDS))
        con = sqlite3.connect(DB)
        cur = con.cursor()
        order = []
        for it in items:
            sid = it["id"]
            row = cur.execute("select name, updated_at from sessions where id=?", (sid,)).fetchone()
            order.append((it["y"], sid[-14:], it["name"], row[1] if row else "NOT_IN_DB", row[0] if row else ""))
        con.close()
        print(f"  DOM {len(items)} 条（y 序 | id 尾 | 名 | DB updated_at）:")
        for y, sid, name, upd, _ in order:
            print(f"   y={y:4} | {sid} | {name:10} | {str(upd)[:19]}")
        upds = [str(u) for _, _, _, u, _ in order if u != "NOT_IN_DB"]
        mono = all(upds[i] >= upds[i + 1] for i in range(len(upds) - 1))
        notdb = [1 for _, _, _, u, _ in order if u == "NOT_IN_DB"]
        print(f"  => 判定: DOM 序 vs DB updated_at 单调倒序 = {'PASS' if mono else 'FAIL'}；NOT_IN_DB 条数 = {len(notdb)}")

        # ---- 实验3/4 修正：委派区结构 + 进出 ----
        print("\n== [实验3r] 委派区结构 ==")
        dh = await call(ws, DELEG_HTML)
        d = json.loads(dh)
        print("  zone kids:", json.dumps(d.get("kids"), ensure_ascii=False))
        print("  html head:", d.get("zoneHtmlHead", "")[:400])

        print("\n== [实验4r] 子会话进出 ==")
        v0 = json.loads(await call(ws, VIEW_STATE))
        print("  before:", json.dumps(v0, ensure_ascii=False))
        print("  enter :", await call(ws, TRY_ENTER, None))
        await asyncio.sleep(3)
        v1 = json.loads(await call(ws, VIEW_STATE))
        print("  inView:", json.dumps(v1, ensure_ascii=False))
        # 返回：优先专用返回控件，否则浏览器 back
        if v1.get("back"):
            print("  back  :", await call(ws, r"(() => { const b = [...document.querySelectorAll('button,[role=\"button\"],span,div')].filter(el => { const t = ((el.textContent||'')+(el.title||'')).trim(); return /^返回/.test(t) && el.getBoundingClientRect().width>0 && el.children.length===0; })[0]; if (b) { b.dispatchEvent(new MouseEvent('click',{bubbles:true})); return 'BACK:' + (b.textContent||'').trim(); } return 'NO_BACK_BTN'; })()"))
        else:
            await ws.send(json.dumps({"id": 2, "method": "Page.navigate", "params": {"url": "javascript:history.back()"}}))
            print("  back  : history.back()")
        await asyncio.sleep(2)
        v2 = json.loads(await call(ws, VIEW_STATE))
        print("  after :", json.dumps(v2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    asyncio.run(main())
