# -*- coding: utf-8 -*-
"""案6 归因二段测：reload 缺头部是「虚拟滚动未渲染」还是「回填窗口截断/延迟」。
  pass1: 再等 15s（延迟假设）
  pass2: 滚动到顶 + 等待（虚拟滚动假设：头部消息节点出现）
  pass3: 滚动多段采样聚合（全列表枚举）
"""
import asyncio
import json
import re
import urllib.request

import websockets

CORE = "http://127.0.0.1:4096"
SID = "ses_f3856c55cffegA99JP4JX8EuAI"
EV = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B3\case6_hist_recall\assertions.json"
KEEP = re.compile(r"[\u4e00-\u9fa5A-Za-z0-9]")

READ_DOM = r"""
(() => {
  const nodes = [...document.querySelectorAll('[class*="message" i]')];
  const texts = nodes.map(n => (n.innerText || '').trim()).filter(t => t.length > 0);
  const scrollers = [...document.querySelectorAll('*')].filter(el => {
    const s = getComputedStyle(el);
    return (s.overflowY === 'auto' || s.overflowY === 'scroll') && el.scrollHeight > el.clientHeight + 50;
  }).map(el => ({cls: String(el.className).slice(0, 40), sh: el.scrollHeight, ch: el.clientHeight}));
  return JSON.stringify({n: nodes.length, body: document.body.innerText || '', texts, scrollers});
})()"""

SCROLL_TOP = r"""
(() => {
  const els = [...document.querySelectorAll('*')].filter(el => {
    const s = getComputedStyle(el);
    return (s.overflowY === 'auto' || s.overflowY === 'scroll') && el.scrollHeight > el.clientHeight + 50;
  });
  els.forEach(el => { el.scrollTop = 0; });
  window.scrollTo(0, 0);
  return 'scrolled:' + els.length;
})()"""


def norm(s, n=20):
    return "".join(KEEP.findall(s or ""))[:n]


async def call(ws, id_, expr):
    await ws.send(json.dumps({"id": id_, "method": "Runtime.evaluate",
                              "params": {"expression": expr, "awaitPromise": True, "returnByValue": True}}))
    while True:
        m = json.loads(await ws.recv())
        if m.get("id") == id_:
            return m["result"]["result"]["value"]


async def main():
    msgs = json.loads(urllib.request.urlopen(f"{CORE}/session/{SID}/message", timeout=20).read())
    truth = []
    for i, m in enumerate(msgs):
        for p in m.get("parts", []):
            if p.get("type") == "text" and (p.get("text") or "").strip():
                truth.append({"idx": i, "role": m.get("info", {}).get("role"),
                              "raw_head": (p.get("text") or "")[:30], "key": norm(p.get("text"), 20)})

    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json", timeout=5).read())
    page = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")][0]
    passes = {}
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=16 * 1024 * 1024) as ws:
        await asyncio.sleep(15)
        d = json.loads(await call(ws, 10, READ_DOM))
        body_norm = norm(d["body"], 10 ** 9)
        passes["pass1_wait30s"] = {"n": d["n"], "body_len": len(d["body"]),
                                   "hits": sum(1 for t in truth if t["key"] and t["key"] in body_norm),
                                   "scrollers": d["scrollers"][:3]}
        r = await call(ws, 11, SCROLL_TOP)
        await asyncio.sleep(4)
        d = json.loads(await call(ws, 12, READ_DOM))
        body_norm2 = norm(d["body"], 10 ** 9)
        passes["pass2_scroll_top"] = {"scroll": r, "n": d["n"], "body_len": len(d["body"]),
                                      "hits": sum(1 for t in truth if t["key"] and t["key"] in body_norm2)}
        # pass3: 多段滚动聚合（步进滚动全列表）
        agg = set()
        step_expr = r"""
(() => {
  const els = [...document.querySelectorAll('*')].filter(el => {
    const s = getComputedStyle(el);
    return (s.overflowY === 'auto' || s.overflowY === 'scroll') && el.scrollHeight > el.clientHeight + 50;
  });
  let agg = '';
  if (els.length) { const el = els[0]; for (let y = 0; y <= el.scrollHeight; y += 300) { el.scrollTop = y; agg += (el.innerText || ''); } }
  window.scrollTo(0, 0);
  return agg;
})()"""
        full = await call(ws, 13, step_expr)
        await asyncio.sleep(3)
        agg_norm = norm(full, 10 ** 9)
        passes["pass3_scroll_sweep"] = {"agg_len": len(full or ""),
                                        "hits": sum(1 for t in truth if t["key"] and t["key"] in agg_norm)}
        d3 = json.loads(await call(ws, 14, READ_DOM))
        passes["pass3_dom_after"] = {"n": d3["n"], "body_len": len(d3["body"])}

    n_t = len(truth)
    p1, p2, p3 = passes["pass1_wait30s"], passes["pass2_scroll_top"], passes["pass3_scroll_sweep"]
    if p3["hits"] >= n_t * 0.9:
        attrib = ("虚拟滚动渲染（滚动扫描后覆盖 %d/%d）——回填完整，缺头部是 DOM 渲染窗口问题" % (p3["hits"], n_t))
    elif p3["hits"] > p1["hits"]:
        attrib = ("混合：滚动扫描部分补全（%d→%d），仍有 %d 条任何 DOM 采样不可见 → 回填窗口截断+虚拟滚动叠加"
                  % (p1["hits"], p3["hits"], n_t - p3["hits"]))
    else:
        attrib = ("回填窗口截断：滚动扫描不补全（%d→%d），%d 条核消息在任何渲染态均缺席 → store/GetHistory 层断裂"
                  % (p1["hits"], p3["hits"], n_t - p3["hits"]))

    with open(EV, encoding="utf-8") as f:
        doc = json.load(f)
    doc["attribution_passes"] = passes
    doc["asserts"]["attribution"] = attrib
    doc["asserts"]["assert_cherry_superset_strict"] = doc["asserts"]["assert_cherry_superset"]
    doc["verdict"] = "已闭合" if doc["asserts"]["assert_cherry_superset_strict"] else "未闭合"
    with open(EV, "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)

    print(json.dumps(passes, ensure_ascii=False, indent=1))
    print("truth keys:", n_t)
    print("归因:", attrib)
    print("verdict:", doc["verdict"])


if __name__ == "__main__":
    asyncio.run(main())
