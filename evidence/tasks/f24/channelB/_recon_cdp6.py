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

async def click_at(ws, i, x, y):
    await send(ws,i,"Input.dispatchMouseEvent",{"type":"mousePressed","x":x,"y":y,"button":"left","clickCount":1})
    await send(ws,i+1,"Input.dispatchMouseEvent",{"type":"mouseReleased","x":x,"y":y,"button":"left","clickCount":1})

async def main():
    t=pick()
    async with websockets.connect(t["webSocketDebuggerUrl"], max_size=20*1024*1024) as ws:
        i=1
        info=await evaljs(ws,i,r"""(()=>{
          const targets=['智能体','Eureka Agent','首页'];
          const out=[];
          for(const txt of targets){
            const els=[...document.querySelectorAll('*')].filter(e=>e.children.length<=2 && (e.innerText||'').trim()===txt);
            for(const el of els){ const r=el.getBoundingClientRect(); if(r.width>0&&r.height>0) out.push({txt, tag:el.tagName, cls:String(el.className).slice(0,80), x:r.x+r.width/2, y:r.y+r.height/2, w:r.width, h:r.height}); }
          }
          return JSON.stringify(out);
        })()""")
        print("INFO", info)
        data=json.loads(info)
        for j,d in enumerate(data):
            print("click", d['txt'], d['x'], d['y'])
            await click_at(ws, 10+j*2, d['x'], d['y'])
            await asyncio.sleep(2.5)
            print("  href/body:", (await evaljs(ws, 30+j, "(location.href)+' || '+(document.body.innerText||'').slice(0,400)")).__str__()[:600])
asyncio.run(main())
