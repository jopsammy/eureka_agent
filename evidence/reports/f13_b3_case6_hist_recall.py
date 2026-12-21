# -*- coding: utf-8 -*-
"""B3 案组2 案6（CS-19-a）：历史召回对账。

流程：目标历史会话（案组1/案5 父会话）→ location.reload() → 进入该会话视图 → 对账。
机判：
  ①核真值集 = /session/{id}/message 全量 assistant text parts（规范化首 20 字符）
  ②Cherry 集 = reload 后 DOM 全量文本（规范化）+ 消息节点文本
  断言：Cherry 集 ⊇ 核真值集（每条 assistant 首 20 规范化字符子串匹配）+ 差集逐条归因。
红侧预期：差集非空且无法归因 → 红（D-3 量化画像）。
规范化：仅保留 CJK/字母/数字（去空白/标点/markdown 符号），规避渲染差异误报。
"""
import asyncio
import json
import re
import urllib.request

import websockets

CORE = "http://127.0.0.1:4096"
SID = "ses_f3856c55cffegA99JP4JX8EuAI"
EV = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B3\case6_hist_recall"

KEEP = re.compile(r"[\u4e00-\u9fa5A-Za-z0-9]")


def norm(s, n=20):
    kept = "".join(KEEP.findall(s or ""))
    return kept[:n]


READ_DOM = r"""
(() => {
  const nodes = [...document.querySelectorAll('[class*="message" i]')];
  const texts = nodes.map(n => (n.innerText || '').trim()).filter(t => t.length > 0);
  return JSON.stringify({n: nodes.length, body: document.body.innerText || '', texts});
})()"""


async def call(ws, id_, expr):
    await ws.send(json.dumps({"id": id_, "method": "Runtime.evaluate",
                              "params": {"expression": expr, "awaitPromise": True, "returnByValue": True}}))
    while True:
        m = json.loads(await ws.recv())
        if m.get("id") == id_:
            return m["result"]["result"]["value"]


async def main():
    ev = {"case": "case6_hist_recall", "design": "CS-19-a 历史召回对账", "target_session": SID,
          "trigger": "location.reload() → 回填等待 → DOM 全量对账",
          "red_expectation": "差集非空且无法归因 → 红（D-3 量化画像）"}

    # ① 核真值集
    msgs = json.loads(urllib.request.urlopen(f"{CORE}/session/{SID}/message", timeout=20).read())
    truth = []
    for i, m in enumerate(msgs):
        role = m.get("info", {}).get("role")
        for p in m.get("parts", []):
            if p.get("type") == "text" and (p.get("text") or "").strip():
                truth.append({"idx": i, "role": role, "raw_head": (p.get("text") or "")[:40],
                              "key": norm(p.get("text"), 20), "len": len(p.get("text") or "")})
    ev["kernel_truth"] = {"n_msgs": len(msgs), "n_text_parts": len(truth),
                          "parts": truth}

    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json", timeout=5).read())
    page = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")][0]
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=16 * 1024 * 1024) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                                  "params": {"expression": "location.reload()"}}))
        await asyncio.sleep(15)
        dom = json.loads(await call(ws, 2, READ_DOM))
    ev["dom"] = {"n_msg_nodes": dom["n"], "body_len": len(dom["body"]),
                 "node_texts": [t[:60] for t in dom["texts"]]}

    # ② 对账：核 assistant keys ⊆ DOM 规范化全集
    body_norm = norm(dom["body"], 10 ** 9)
    node_norms = [norm(t, 10 ** 9) for t in dom["texts"]]
    hits, misses = [], []
    for t in truth:
        k = t["key"]
        in_body = k and k in body_norm
        in_nodes = any(k and k in nn for nn in node_norms)
        (hits if (in_body or in_nodes) else misses).append(
            {**t, "in_body": in_body, "in_nodes": in_nodes})
    ev["asserts"] = {
        "n_truth_keys": len(truth),
        "n_hit": len(hits),
        "n_miss": len(misses),
        "misses": misses,
        "miss_attribution": [
            {"idx": m["idx"], "role": m["role"], "raw_head": m["raw_head"],
             "attrib": "渲染缺席（DOM body 与消息节点均无此 key）"} for m in misses],
        "assert_cherry_superset": not misses,
    }
    # 反向粗查（供案 7）：DOM 有而核无的信号条目数（消息节点非 user echo 的）
    user_keys = {norm(p.get("text"), 20) for m in msgs for p in m.get("parts", [])
                 if p.get("type") == "text" and m.get("info", {}).get("role") == "user"}
    dom_only_nodes = []
    for t, nn in zip(dom["texts"], node_norms):
        k = norm(t, 20)
        if k and k not in body_norm[:0] and k not in user_keys and not any(k in (x["key"] and norm(x["key"], 10**9) or "") for x in truth):
            pass  # 宽松：反向差集由案 7 做严格三方对账，此处不判
    ev["dom_user_echo_note"] = "DOM 中 user 消息回显条数见 node_texts；反向差集由案7 三方对账承接"

    ev["verdict"] = "已闭合" if not misses else "未闭合"
    import os
    os.makedirs(EV, exist_ok=True)
    with open(os.path.join(EV, "assertions.json"), "w", encoding="utf-8") as f:
        json.dump(ev, f, ensure_ascii=False, indent=1)
    with open(os.path.join(EV, "dom_body.txt"), "w", encoding="utf-8") as f:
        f.write(dom["body"])

    print("核真值: msgs=%d text_parts=%d" % (len(msgs), len(truth)))
    print("DOM: msg_nodes=%d body_len=%d" % (dom["n"], len(dom["body"])))
    print("命中: %d / %d" % (len(hits), len(truth)))
    for m in misses:
        print("  MISS idx=%s role=%s raw=%r key=%r in_body=%s in_nodes=%s"
              % (m["idx"], m["role"], m["raw_head"][:30], m["key"], m["in_body"], m["in_nodes"]))
    print("assert_cherry_superset:", not misses)
    print("verdict:", ev["verdict"])


if __name__ == "__main__":
    asyncio.run(main())
