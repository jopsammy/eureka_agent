import asyncio, json, urllib.request
import websockets

def pick():
    ts=[t for t in json.load(urllib.request.urlopen("http://127.0.0.1:9344/json/list", timeout=5)) if t.get("type")=="page" and "5184" in t.get("url","")]
    return ts[0]

async def call(ws, i, expr):
    await ws.send(json.dumps({"id":i,"method":"Runtime.evaluate","params":{"expression":expr,"awaitPromise":True,"returnByValue":True}}))
    while True:
        m=json.loads(await ws.recv())
        if m.get("id")==i:
            r=m.get("result",{})
            if "exceptionDetails" in r: return {"exception": str(r["exceptionDetails"])[:500]}
            return r.get("result",{}).get("value")

async def main():
    t=pick()
    async with websockets.connect(t["webSocketDebuggerUrl"], max_size=20*1024*1024) as ws:
        i=1
        print("click agent:", await call(ws,i,"(()=>{const els=[...document.querySelectorAll('*')].filter(e=>e.children.length===0 && (e.innerText||'').trim()==='Eureka Agent'); if(!els.length) return 'NOT_FOUND'; els[0].click(); return 'CLICKED '+els.length;})()"))
        await asyncio.sleep(4)
        for k,e in {
          "href":"location.href",
          "textareas":"document.querySelectorAll('textarea').length",
          "textarea_info":"(()=>{const t=document.querySelector('textarea'); if(!t) return null; const r=t.getBoundingClientRect(); return {ph:t.placeholder, cls:String(t.className).slice(0,200), w:r.width,h:r.height, vis:!!(r.width&&r.height)};})()",
          "buttons":"Array.from(document.querySelectorAll('button')).slice(0,50).map(b=>(b.innerText||'').trim()).filter(x=>x).slice(0,50)",
          "body_head":"(document.body.innerText||'').slice(0,2500)"
        }.items():
            i+=1
            print("==",k,"==")
            print(json.dumps(await call(ws,i,e), ensure_ascii=False)[:3000])
asyncio.run(main())
