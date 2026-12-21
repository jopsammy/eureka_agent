import asyncio, json, time, urllib.request
import websockets

MARK="f24-smoke-"+str(int(time.time()))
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
    t=pick(); t0=int(time.time()*1000)
    async with websockets.connect(t["webSocketDebuggerUrl"], max_size=20*1024*1024) as ws:
        fill=await evaljs(ws,1,r"""(()=>{const ta=document.querySelector('textarea'); if(!ta) return 'NO_TA'; const setter=Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value').set; setter.call(ta, __MARK__); ta.dispatchEvent(new Event('input',{bubbles:true})); return 'FILLED';})()""".replace("__MARK__", json.dumps("请只回复：收到 "+MARK)))
        print("fill", fill)
        await asyncio.sleep(1)
        fire=await evaljs(ws,2,r"""(()=>{const ta=document.querySelector('textarea'); if(!ta) return 'NO_TA'; ta.focus(); const ev=new KeyboardEvent('keydown',{key:'Enter',code:'Enter',keyCode:13,which:13,bubbles:true,cancelable:true}); ta.dispatchEvent(ev); return 'ENTER';})()""")
        print("fire", fire)
        await asyncio.sleep(8)
        # kernel recent sessions
        try:
            sessions=json.load(urllib.request.urlopen("http://127.0.0.1:4096/session", timeout=10))
            recent=[s for s in sessions if s.get("time",{}).get("updated",0)>=t0-5000]
            recent.sort(key=lambda s:s.get("time",{}).get("updated",0), reverse=True)
            print("recent sessions", len(recent))
            for s in recent[:5]:
                print("S", s.get("id"), s.get("title"), s.get("time"))
                try:
                    msgs=json.load(urllib.request.urlopen(f"http://127.0.0.1:4096/session/{s['id']}/message", timeout=10))
                except Exception as e:
                    print(" msg err",e); continue
                for m in msgs:
                    info=m.get("info",{}); parts=m.get("parts",[])
                    txt=" ".join(str(p.get("text","")) for p in parts if p.get("type")=="text")
                    if info.get("role")=="user" and MARK in txt:
                        print("  HIT user marker; msgs", len(msgs), "last role", msgs[-1].get("info",{}).get("role") if msgs else None, "last txt", txt[:80])
                        print("  assistant texts:", [str(p.get("text",""))[:120] for m in msgs if m.get("info",{}).get("role")=="assistant" for p in m.get("parts",[]) if p.get("type")=="text"][-3:])
        except Exception as e:
            print("kernel err", e)
        body=await evaljs(ws,3,"(document.body.innerText||'').slice(-1200)")
        print("BODY_TAIL", body[-900:])
asyncio.run(main())
