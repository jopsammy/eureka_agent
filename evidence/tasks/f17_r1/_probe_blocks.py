import json, urllib.request, asyncio, websockets

JS = """JSON.stringify((function(){
  const s = window.store.getState();
  const ents = (s.messageBlocks || {}).entities || {};
  const types = {};
  for (const b of Object.values(ents)) {
    types[b.type] = (types[b.type] || 0) + 1;
  }
  const textSample = Object.values(ents).filter(b => b.type === 'text').slice(0, 3)
    .map(b => ({ keys: Object.keys(b).slice(0, 15),
                 contentType: typeof b.content,
                 contentPreview: typeof b.content === 'string' ? b.content.slice(0, 40) : String(b.content).slice(0, 60) }));
  return { blockTypes: types, textSample };
})())"""

async def main():
    targets = json.loads(urllib.request.urlopen(
        "http://127.0.0.1:9333/json/list", timeout=5).read())
    pages = [t for t in targets
             if t.get("type") == "page" and "5173" in (t.get("url") or "")]
    ws = await websockets.connect(pages[0]["webSocketDebuggerUrl"],
                                  max_size=20 * 1024 * 1024)

    async def ev(expr, mid):
        await ws.send(json.dumps({"id": mid, "method": "Runtime.evaluate",
                                  "params": {"expression": expr,
                                             "returnByValue": True}}))
        while True:
            m = json.loads(await asyncio.wait_for(ws.recv(), 25))
            if m.get("id") == mid:
                return m.get("result", {}).get("result", {}).get("value")

    print(await ev(JS, 1))
    await ws.close()

asyncio.run(main())
