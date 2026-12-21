# -*- coding: utf-8 -*-
"""B3 补案（案10-14，D-B3-1/2/3 剩余）共享 v3 器械。

范式来源：f13_b3_case2_multiturn_v3.py / f13_b3_case9_golden_v3.py（D-3a' 归因改判后基线）。
  - reload 生效自校验：reload 前后 performance.timeOrigin 对比，未生效=场景失效禁止进绿；
  - reload 后重连 CDP（reload 断 ws，须重取 /json 页签）；
  - 断言面收窄：AGENT_PAGE_SIZE=5 首屏分页（AgentSessionMessages.tsx:46 有意设计）——
    truth 分首屏层（最新5条）与滚扫层；核会话复用（createKernelSession(lastAgentSessionId)
    有意设计）旧消息混入不计 truth（new_msgs(t0) 差分）；
  - 等值双口径：连续串（norm 后子串）+ 词元集（markdown 重排降级）。
"""
import asyncio
import json
import re

import f13_b3_lib as L  # noqa: E402  (调用方保证 sys.path 含 test_reports)

import websockets  # noqa: E402

READ_DOM = r"""
(() => {
  const nodes = [...document.querySelectorAll('[class*="message" i]')];
  const texts = nodes.map(n => (n.innerText || '').trim()).filter(t => t.length > 0);
  return JSON.stringify({n: nodes.length, body: document.body.innerText || '', texts});
})()"""

SCROLL_GEOM = r"""(() => {
  const els = [...document.querySelectorAll('*')].filter(el => {
    const s = getComputedStyle(el);
    return (s.overflowY === 'auto' || s.overflowY === 'scroll') && el.scrollHeight > el.clientHeight + 50;
  });
  if (!els.length) return JSON.stringify({found: 0});
  return JSON.stringify({found: els.length, sh: els[0].scrollHeight, ch: els[0].clientHeight});
})()"""

SET_SCROLL = """(() => {
  const els = [...document.querySelectorAll('*')].filter(el => {
    const s = getComputedStyle(el);
    return (s.overflowY === 'auto' || s.overflowY === 'scroll') && el.scrollHeight > el.clientHeight + 50;
  });
  if (els.length) els[0].scrollTop = %d;
  return els.length;
})()"""

KEEP = re.compile(r"[\u4e00-\u9fa5A-Za-z0-9-]")
MARKER_RE = re.compile(r"f13-b3-[A-Za-z0-9_\-]{3,}")


def norm(s, n=10 ** 9):
    return "".join(KEEP.findall(s or ""))[:n]


def markers_in(text):
    return set(MARKER_RE.findall(text or ""))


def tokenize(raw):
    """词元化：CJK 连续段（≥3字）+ ASCII 词（≥4字符）。"""
    toks = re.findall(r"[\u4e00-\u9fa5]{3,}|[A-Za-z0-9][A-Za-z0-9_-]{3,}", raw or "")
    return [t for t in toks if len(t) >= 3][:12]


def tok_hit(entry, blob_norm):
    toks = tokenize(entry.get("raw_full") or entry.get("raw") or "")
    return bool(toks) and all(norm(t) in blob_norm for t in toks)


def truth_entries(m0, msgs, keep=400):
    """本轮差分 m0 内 text part truth；gidx = 在全量 msgs 中的下标。"""
    off = len(msgs) - len(m0)
    out = []
    for i, m in enumerate(m0):
        for p in m.get("parts", []):
            if p.get("type") == "text" and (p.get("text") or "").strip():
                full = p.get("text") or ""
                out.append({"gidx": off + i, "role": m["info"].get("role"),
                            "key": norm(full, 24)[:24], "raw": full[:26], "raw_full": full[:keep]})
    return out


def first_page_gidx(msgs, page_size=5):
    return set(range(max(0, len(msgs) - page_size), len(msgs)))


def miss_in(entries, blob_norm):
    """连续串 miss 且词元集也 miss 才算缺席（markdown 重排降级）。"""
    return [e for e in entries if e["key"] not in blob_norm and not tok_hit(e, blob_norm)]


async def _sweep_once(ws, nid, agg_body, agg_texts):
    """步进滚扫一轮：每步读 body 聚合（视口外文本 innerText 缺席——逐步采样消盲区）。"""
    geom = json.loads(await L.call(ws, nid[0], SCROLL_GEOM)); nid[0] += 1
    sh = geom.get("sh") or 0
    if not sh:
        return agg_body, agg_texts, geom, None
    y = 0
    while y <= sh:
        await L.call(ws, nid[0], SET_SCROLL % y); nid[0] += 1
        await asyncio.sleep(0.4)
        dstep = json.loads(await L.call(ws, nid[0], READ_DOM)); nid[0] += 1
        agg_body += "\n" + dstep["body"]; agg_texts += dstep["texts"]
        y += 300
    await asyncio.sleep(1.5)
    d = json.loads(await L.call(ws, nid[0], READ_DOM)); nid[0] += 1
    agg_body += "\n" + d["body"]; agg_texts += d["texts"]
    geom2 = json.loads(await L.call(ws, nid[0], SCROLL_GEOM)); nid[0] += 1
    await L.call(ws, nid[0], SET_SCROLL % 0); nid[0] += 1
    return agg_body, agg_texts, geom2, d["n"]


async def reload_and_sample(dom_wait=8, sweep_rounds=2, sleep_after=15):
    """v3 reload（自校验）+ reload 后首屏直读与滚扫聚合采样。

    返回 (info, samples)：info.reload_effective=false 时 samples=None（场景失效）。
    """
    page = L.cdp_page()
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=32 * 1024 * 1024) as ws:
        href_b = await L.call(ws, 1, "location.href")
        to_b = await L.call(ws, 2, "performance.timeOrigin")
        await ws.send(json.dumps({"id": 3, "method": "Runtime.evaluate",
                                  "params": {"expression": "location.reload()"}}))
    await asyncio.sleep(sleep_after)
    page = L.cdp_page()
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=32 * 1024 * 1024) as ws:
        nid = [100]
        href_a = await L.call(ws, nid[0], "location.href"); nid[0] += 1
        to_a = await L.call(ws, nid[0], "performance.timeOrigin"); nid[0] += 1
        info = {"href_before": href_b, "href_after": href_a,
                "timeorigin_before": to_b, "timeorigin_after": to_a,
                "reload_effective": to_a != to_b}
        if not info["reload_effective"]:
            return info, None
        await asyncio.sleep(dom_wait)
        d1 = json.loads(await L.call(ws, nid[0], READ_DOM)); nid[0] += 1
        agg_body, agg_texts = d1["body"], list(d1["texts"])
        node_track = [d1["n"]]
        for _ in range(sweep_rounds):
            agg_body, agg_texts, _g, n = await _sweep_once(ws, nid, agg_body, agg_texts)
            if n:
                node_track.append(n)
        samples = {"first": {"n": d1["n"], "body": d1["body"], "texts": d1["texts"]},
                   "agg_body": agg_body, "agg_texts": list(agg_texts), "node_track": node_track}
    return info, samples


def fp_sw_norm(samples):
    fp = norm(samples["first"]["body"]) + norm("\n".join(samples["first"]["texts"]))
    sw = norm(samples["agg_body"]) + norm("\n".join(samples["agg_texts"]))
    return fp, sw
