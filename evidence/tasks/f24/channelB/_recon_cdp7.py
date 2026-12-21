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
    if "exceptionDetails" in r: return {"exception": str(r["exceptionDetails"])[:500]}
    return r.get("result",{}).get("value")

async def main():
    t=pick()
    async with websockets.connect(t["webSocketDebuggerUrl"], max_size=20*1024*1024) as ws:
        i=1
        print(await evaljs(ws,i,r"""(()=>{const els=[...document.querySelectorAll('*')].filter(e=>e.children.length===0&&(e.innerText||'').trim()==='选择模型'); return JSON.stringify(els.map(e=>{const r=e.getBoundingClientRect();return {tag:e.tagName,cls:String(e.className).slice(0,80),x:r.x+r.width/2,y:r.y+r.height/2,w:r.width,h:r.height}}));})()"""))
asyncio.run(main())
