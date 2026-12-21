import asyncio, json, urllib.request, sys
try:
    import websockets
except Exception as e:
    print("NO_WEBSOCKETS", e); sys.exit(0)

def targets():
    return json.load(urllib.request.urlopen("http://127.0.0.1:9344/json/list", timeout=5))

def pick():
    ts=[t for t in targets() if t.get("type")=="page" and "5184" in t.get("url","")]
    return ts[0] if ts else None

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
    if not t:
        print("NO_TARGET"); return
    print("TARGET", t.get("url"), t.get("title"))
    async with websockets.connect(t["webSocketDebuggerUrl"], max_size=20*1024*1024) as ws:
        exprs = {
          "href": "location.href",
          "textareas": "document.querySelectorAll('textarea').length",
          "textarea_info": "(()=>{const t=document.querySelector('textarea'); if(!t) return null; const r=t.getBoundingClientRect(); return {ph:t.placeholder, cls:t.className, w:r.width,h:r.height, vis:!!(r.width&&r.height)};})()",
          "buttons": "Array.from(document.querySelectorAll('button')).slice(0,30).map(b=>(b.innerText||'').trim()).filter(x=>x).slice(0,30)",
          "body_head": "(document.body.innerText||'').slice(0,1200)",
          "agent_links": "Array.from(document.querySelectorAll('a')).map(a=>({t:(a.innerText||'').trim(),h:a.getAttribute('href')})).filter(x=>x.t).slice(0,30)"
        }
        i=1
        for k,e in exprs.items():
            print("==",k,"==")
            print(json.dumps(await call(ws,i,e), ensure_ascii=False)[:2000])
            i+=1
asyncio.run(main())
