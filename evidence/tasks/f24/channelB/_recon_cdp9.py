import asyncio, json, urllib.request
import websockets

def pick():
    ts=[t for t in json.load(urllib.request.urlopen("http://127.0.0.1:9344/json/list", timeout=5)) if t.get("type")=="page" and "5184" in t.get("url","")]
    return ts[0]

async def send(ws, i, method, params):
    await ws.send(json.dumps({"id":i,"method":method,"params":params}))
    while True:
        m=json.loads(await ws.recv())
        if m.get("id")==i: return m

async def evaljs(ws, i, expr):
    m=await send(ws,i,"Runtime.evaluate",{"expression":expr,"awaitPromise":True,"returnByValue":True})
    r=m.get("result",{})
    if "exceptionDetails" in r: return {"exception": str(r["exceptionDetails"])[:800]}
    return r.get("result",{}).get("value")

async def click_at(ws, i, x, y):
    await send(ws,i,"Input.dispatchMouseEvent",{"type":"mousePressed","x":x,"y":y,"button":"left","clickCount":1})
    await send(ws,i+1,"Input.dispatchMouseEvent",{"type":"mouseReleased","x":x,"y":y,"button":"left","clickCount":1})

async def main():
    t=pick()
    async with websockets.connect(t["webSocketDebuggerUrl"], max_size=20*1024*1024) as ws:
        print(await evaljs(ws,1,"location.hash='#/agents'; 'ok'"))
        await asyncio.sleep(5)
        print("body:", (await evaljs(ws,2,"(location.href)+' || '+(document.body.innerText||'').slice(0,2500)"))[:3000])
        print("textareas:", await evaljs(ws,3,"document.querySelectorAll('textarea').length"))
        print("ta:", await evaljs(ws,4,"(()=>{const t=document.querySelector('textarea'); if(!t) return null; const r=t.getBoundingClientRect(); return {ph:t.placeholder,w:r.width,h:r.height};})()"))
asyncio.run(main())
