import asyncio, json, urllib.request, websockets

CDP = 'http://127.0.0.1:9378'
SET = "(()=>{location.hash='#/settings/provider'; return location.hash;})()"
DUMP = r"""(() => {
  const inputs=[...document.querySelectorAll('input')].filter(e=>e.offsetParent!==null).map(e=>({type:e.type,ph:e.getAttribute('placeholder'),val:(e.value||'').slice(0,6),cls:(e.className||'').slice(0,40)}));
  const btns=[...document.querySelectorAll('button')].filter(e=>e.offsetParent!==null).map(e=>(e.textContent||'').trim().slice(0,20)).filter(Boolean).slice(0,40);
  const items=[...document.querySelectorAll('[class*="provider"],[class*="Provider"],[class*="menu"] [class*="item"]')].filter(e=>e.offsetParent!==null).map(e=>(e.textContent||'').trim().slice(0,30)).filter(Boolean).slice(0,40);
  return {hash:location.hash, bodyTail:(document.body.innerText||'').slice(-1200), inputs, btns, items};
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

    print('nav', await js(SET))
    await asyncio.sleep(3)
    print(json.dumps(await js(DUMP), ensure_ascii=False, indent=1))
    r.cancel()
    await ws.close()

asyncio.run(main())
