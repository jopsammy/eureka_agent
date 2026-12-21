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
        i=1
        print("click parent:", await call(ws,i,r"""(()=>{
          const el=[...document.querySelectorAll('div')].find(e=>(e.innerText||'').trim()==='Eureka Agent' && e.getBoundingClientRect().x>600);
          if(!el) return 'NOT_FOUND';
          let p=el; for(let k=0;k<3&&p;k++){ if(p.onclick){ p.click(); return 'CLICKED_PARENT_'+k; } p=p.parentElement; }
          el.click(); return 'CLICKED_SELF';
        })()"""))
        await asyncio.sleep(5)
        for k,e in {
          "href":"location.href",
          "textareas":"document.querySelectorAll('textarea').length",
          "body_head":"(document.body.innerText||'').slice(0,3000)",
          "buttons":"Array.from(document.querySelectorAll('button')).slice(0,60).map(b=>(b.innerText||'').trim()).filter(x=>x).slice(0,60)"
        }.items():
            i+=1
            print("==",k,"==")
            print(json.dumps(await call(ws,i,e), ensure_ascii=False)[:3500])
asyncio.run(main())
