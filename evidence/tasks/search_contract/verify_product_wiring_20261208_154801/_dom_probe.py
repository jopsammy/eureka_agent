import asyncio, json, urllib.request, os
OUT = r"D:\eureka_agent\test_reports\search_contract\verify_product_wiring_20261208_154801"
import websockets

def page_ws():
    raw = urllib.request.urlopen("http://127.0.0.1:9333/json", timeout=8).read().decode()
    for t in json.loads(raw):
        if t.get("type")=="page" and t.get("url","").startswith("http://127.0.0.1:5173"):
            return t["webSocketDebuggerUrl"]
    return None

EXPR = ("JSON.stringify({title:document.title,"
        "root:!!document.querySelector('#root'),"
        "bodyLen:(document.body&&document.body.innerText?document.body.innerText.length:0),"
        "receiptBadges:document.querySelectorAll('[data-search-receipt]').length,"
        "receiptBanners:document.querySelectorAll('[data-search-receipt-detail]').length,"
        "collapseHeaders:document.querySelectorAll('.ant-collapse-header').length,"
        "url:location.href})")

async def main():
    ws_url = page_ws()
    res = {"ws": ws_url}
    if not ws_url:
        print(json.dumps({"error":"no page"})); return
    async with websockets.connect(ws_url, max_size=4_000_000) as ws:
        await ws.send(json.dumps({"id":1,"method":"Runtime.evaluate",
            "params":{"expression":EXPR,"returnByValue":True,"awaitPromise":False}}))
        while True:
            msg = json.loads(await asyncio.wait_for(ws.recv(), timeout=10))
            if msg.get("id")==1:
                res["result"]=msg.get("result",{})
                break
    with open(os.path.join(OUT,"realmachine_dom.json"),"w",encoding="utf-8") as f:
        json.dump(res,f,ensure_ascii=False,indent=2)
    print(json.dumps(res,ensure_ascii=False,indent=2))

asyncio.run(main())
