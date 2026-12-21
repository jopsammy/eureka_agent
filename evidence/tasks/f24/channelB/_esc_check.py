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

async def main():
    t=pick()
    async with websockets.connect(t["webSocketDebuggerUrl"], max_size=20*1024*1024) as ws:
        await send(ws,1,"Input.dispatchKeyEvent",{"type":"keyDown","key":"Escape","code":"Escape","windowsVirtualKeyCode":27,"nativeVirtualKeyCode":27})
        await send(ws,2,"Input.dispatchKeyEvent",{"type":"keyUp","key":"Escape","code":"Escape","windowsVirtualKeyCode":27,"nativeVirtualKeyCode":27})
        await asyncio.sleep(2)
        print((await evaljs(ws,3,"(document.body.innerText||'').slice(0,1800)"))[:2000])
        print("ta count", await evaljs(ws,4,"document.querySelectorAll('textarea').length"))
        print("ta info", await evaljs(ws,5,"(()=>{const ts=[...document.querySelectorAll('textarea')]; return ts.map(t=>{const r=t.getBoundingClientRect();return {ph:t.placeholder,w:r.width,h:r.height,vis:!!(r.width&&r.height)}})})()"))
asyncio.run(main())
