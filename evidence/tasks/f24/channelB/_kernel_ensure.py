import asyncio, json, urllib.request, time
import websockets

def pick():
    ts=[t for t in json.load(urllib.request.urlopen("http://127.0.0.1:9344/json/list", timeout=5)) if t.get("type")=="page" and "5184" in t.get("url","")]
    return ts[0]

async def send(ws, i, method, params):
    await ws.send(json.dumps({"id":i,"method":method,"params":params}))
    while True:
        m=json.loads(await ws.recv())
        if m.get("id")==i: return m

async def evaljs(ws, i, expr, awaitp=True):
    m=await send(ws,i,"Runtime.evaluate",{"expression":expr,"awaitPromise":awaitp,"returnByValue":True})
    r=m.get("result",{})
    if "exceptionDetails" in r: return {"exception": str(r["exceptionDetails"])[:500]}
    return r.get("result",{}).get("value")

async def main():
    t=pick()
    async with websockets.connect(t["webSocketDebuggerUrl"], max_size=20*1024*1024) as ws:
        print("api?", await evaljs(ws,1,"typeof window.api"))
        print("kernel?", await evaljs(ws,2,"window.api && window.api.kernel ? Object.keys(window.api.kernel) : null", awaitp=False))
        await evaljs(ws,3,"location.hash='#/agents'; 'ok'", awaitp=False)
        await asyncio.sleep(2)
        print("ensure:", await evaljs(ws,4,"(async()=>{try{const r=await window.api.kernel.ensureReady(); return JSON.stringify(r).slice(0,300);}catch(e){return 'ERR '+String(e).slice(0,300);}})()"))
asyncio.run(main())
