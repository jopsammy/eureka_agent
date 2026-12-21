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
            if "exceptionDetails" in r: return {"exception": str(r["exceptionDetails"])[:800]}
            return r.get("result",{}).get("value")

async def main():
    t=pick()
    async with websockets.connect(t["webSocketDebuggerUrl"], max_size=20*1024*1024) as ws:
        e = r"""(()=>{
          const out=[];
          const all=[...document.querySelectorAll('*')];
          for (const el of all) {
            const own=(el.innerText||'').trim();
            if (own === 'Eureka Agent') {
              out.push({tag:el.tagName, cls:String(el.className).slice(0,120), role:el.getAttribute('role'), href:el.getAttribute('href'), id:el.id, rect:(()=>{const r=el.getBoundingClientRect();return {x:r.x,y:r.y,w:r.width,h:r.height}})()});
              let p=el.parentElement;
              for(let k=0;k<4 && p;k++){ out.push({level:'parent'+k, tag:p.tagName, cls:String(p.className).slice(0,120), role:p.getAttribute('role'), onclick:!!p.onclick}); p=p.parentElement; }
            }
          }
          return JSON.stringify(out.slice(0,40));
        })()"""
        print(await call(ws,1,e))
asyncio.run(main())
