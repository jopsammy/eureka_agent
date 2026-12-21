import asyncio, json, urllib.request, websockets

CDP = 'http://127.0.0.1:9378'
FIND = r"""(() => {
  const cands=[...document.querySelectorAll('[aria-label],[title],[class*="settings"],[class*="Setting"],[data-testid]')]
    .filter(e=>e.offsetParent!==null)
    .map(e=>({tag:e.tagName,lbl:e.getAttribute('aria-label'),title:e.getAttribute('title'),tid:e.getAttribute('data-testid'),cls:(e.className&&e.className.toString?e.className.toString():'').slice(0,50)}))
    .filter(o=>/设置|setting|gear|config/i.test((o.lbl||'')+(o.title||'')+(o.tid||'')+(o.cls||'')));
  return {hash:location.hash, count:cands.length, cands:cands.slice(0,15)};
})()"""


async def main():
    pages = json.load(urllib.request.urlopen(CDP + '/json', timeout=5))
    pg = [x for x in pages if x.get('type') == 'page' and '5218' in x.get('url', '')][0]
    ws = await websockets.connect(pg['webSocketDebuggerUrl'], max_size=1 << 26)
    pend = {}
    state = {'i': 0}

    async def rd():
        async for raw in ws:
            m = json.loads(raw)
            if 'id' in m:
                f = pend.pop(m['id'], None)
                if f and not f.done():
                    f.set_result(m)
    r = asyncio.ensure_future(rd())

    async def js(expr):
        state['i'] += 1
        f = asyncio.get_event_loop().create_future()
        pend[state['i']] = f
        await ws.send(json.dumps({'id': state['i'], 'method': 'Runtime.evaluate',
                                  'params': {'expression': expr, 'returnByValue': True, 'awaitPromise': True}}))
        m = await asyncio.wait_for(f, 12)
        return m.get('result', {}).get('result', {}).get('value')

    await js("(()=>{location.hash='#/agents';return location.hash;})()")
    await asyncio.sleep(2)
    print(json.dumps(await js(FIND), ensure_ascii=False, indent=1))
    r.cancel()
    await ws.close()

asyncio.run(main())
