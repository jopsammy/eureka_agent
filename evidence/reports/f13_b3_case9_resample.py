# -*- coding: utf-8 -*-
"""案9 补采样：reload 后数分钟，R3 工具轮是否最终到场（延迟 vs 永久缺席）。"""
import asyncio
import json
import re
import urllib.request

import websockets

READ = r"""
(() => JSON.stringify({body: document.body.innerText || '',
  nodes: [...document.querySelectorAll('[class*="message" i]')].length}))()"""
KEEP = re.compile(r"[\u4e00-\u9fa5A-Za-z0-9]")


async def main():
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json", timeout=5).read())
    page = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")][0]
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=16 * 1024 * 1024) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                                  "params": {"expression": READ, "awaitPromise": True, "returnByValue": True}}))
        while True:
            m = json.loads(await ws.recv())
            if m.get("id") == 1:
                d = json.loads(m["result"]["result"]["value"])
                break
    body = d["body"]
    nb = "".join(KEEP.findall(body))
    r3 = {
        "user_prompt_in_dom": norm_in(body, "依次执行"),
        "read_report_in_dom": norm_in(body, "STARTUP") or norm_in(body, "前10行") or norm_in(body, "前 10 行"),
        "echo_in_dom": norm_in(body, "f13-b3-c9-echo"),
        "nodes": d["nodes"], "body_len": len(body),
    }
    print(json.dumps(r3, ensure_ascii=False))
    with open(r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\B3\case9_golden\resample.json", "w",
              encoding="utf-8") as f:
        json.dump({"at": "reload+minutes", **r3}, f, ensure_ascii=False, indent=1)


def norm_in(body, needle):
    k = "".join(KEEP.findall(needle))
    return k in "".join(KEEP.findall(body))


if __name__ == "__main__":
    asyncio.run(main())
