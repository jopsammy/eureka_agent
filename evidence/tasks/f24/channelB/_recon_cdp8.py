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
        i=1
        print("body0:", (await evaljs(ws,i,"(location.href)+' || '+(document.body.innerText||'').slice(0,1200)"))[:1400])
        # click 智能体 if present
        info=await evaljs(ws,i+1,r"""(()=>{const els=[...document.querySelectorAll('*')].filter(e=>e.children.length<=2&&(e.innerText||'').trim()==='智能体'); return JSON.stringify(els.map(e=>{const r=e.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2,w:r.width,h:r.height}}).filter(d=>d.w>0));})()""")
        print("agentnav:", info)
        if info and info != '[]':
            d=json.loads(info)[0]; await click_at(ws,10,d['x'],d['y']); await asyncio.sleep(3)
        print("body1:", (await evaljs(ws,20,"(location.href)+' || '+(document.body.innerText||'').slice(0,2000)"))[:2400])
        print("textareas:", await evaljs(ws,21,"document.querySelectorAll('textarea').length"))
asyncio.run(main())
