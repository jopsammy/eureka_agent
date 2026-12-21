import asyncio, json, urllib.request, websockets

CDP = 'http://127.0.0.1:9378'

ASC = "(()=>{const e=document.querySelector('[data-eureka-mode-tool]');return e?e.getAttribute('data-eureka-tier'):null})()"
CLICK = "(()=>{const e=document.querySelector('[data-eureka-mode-tool]'); if(!e)return 'noel'; const sw=e.querySelector('[role=switch]')||e; sw.click(); return {clicked:true};})()"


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
        m = await asyncio.wait_for(f, 10)
        return m.get('result', {}).get('result', {}).get('value')

    print('start', await js(ASC))
    for k in range(5):
        res = await js(CLICK)
        await asyncio.sleep(2)
        print('after click', k, res, 'tier=', await js(ASC))
    r.cancel()
    await ws.close()

asyncio.run(main())
