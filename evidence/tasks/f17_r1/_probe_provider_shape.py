# 修⑧勘察：共享实例(9333) settings.providers 形状（只读 eval）
import json, urllib.request, asyncio, websockets

JS = """JSON.stringify((function(){
  const s = window.store.getState();
  const out = { topKeys: Object.keys(s).slice(0, 60) };
  const llm = s.llm;
  if (llm && typeof llm === 'object') {
    out.llmKeys = Object.keys(llm).slice(0, 40);
    const pvs = llm.providers;
    if (Array.isArray(pvs)) {
      out.providersIsArray = true;
      out.ids = pvs.map(p => (p.id || p.providerId) + ':' + (p.enabled));
      const d = pvs.filter(p => (p.id || '') === 'deepseek');
      if (d.length) {
        out.deepseek = { keys: Object.keys(d[0]),
                         enabled: d[0].enabled,
                         apiKeyLen: (d[0].apiKey || '').length,
                         apiHost: d[0].apiHost };
      }
    } else if (pvs && typeof pvs === 'object') {
      out.providerIds = Object.keys(pvs).slice(0, 40);
      const d = pvs.deepseek;
      if (d) out.deepseek = { keys: Object.keys(d).slice(0, 30),
                              enabled: d.enabled, apiKeyLen: (d.apiKey || '').length };
    }
  }
  return out;
})())"""

async def main():
    targets = json.loads(urllib.request.urlopen(
        "http://127.0.0.1:9333/json/list", timeout=5).read())
    pages = [t for t in targets
             if t.get("type") == "page" and "5173" in (t.get("url") or "")]
    print("target:", pages[0]["url"])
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

    v = await ev(JS, 1)
    print(v)
    await ws.close()

asyncio.run(main())
