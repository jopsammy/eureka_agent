# -*- coding: utf-8 -*-
"""R7 reload evidence with timeOrigin/navigation self-check."""
import asyncio, json, sys, urllib.request
import websockets

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
CDP = 'http://127.0.0.1:9333'
OUT = r'D:\eureka_agent\test_reports\f27\r7\live_r7_reload_evidence.json'
NID = 'session_1792938512296_lyuv4pwqh'


async def main():
    pages = json.load(urllib.request.urlopen(CDP + '/json/list'))
    page = [x for x in pages if x.get('type') == 'page' and x.get('url', '').startswith('http://127.0.0.1:5173')][0]
    async with websockets.connect(page['webSocketDebuggerUrl'], max_size=2**27) as ws:
        seq = 0

        async def cmd(method, params=None):
            nonlocal seq
            seq += 1
            await ws.send(json.dumps({'id': seq, 'method': method, 'params': params or {}}))
            while True:
                msg = json.loads(await ws.recv())
                if msg.get('id') == seq:
                    return msg.get('result', {})

        async def js(expr):
            r = await cmd('Runtime.evaluate', {'expression': expr, 'returnByValue': True, 'awaitPromise': True})
            return r.get('result', {}).get('value')

        before = await js("({timeOrigin: performance.timeOrigin, nav: performance.getEntriesByType('navigation')[0]?.type ?? null, tip: document.querySelector('[data-cluster-tree-tip]')?.textContent ?? null})")
        await cmd('Page.reload', {'ignoreCache': False})
        await asyncio.sleep(12)
        after = await js("({timeOrigin: performance.timeOrigin, nav: performance.getEntriesByType('navigation')[0]?.type ?? null, tip: document.querySelector('[data-cluster-tree-tip]')?.textContent ?? null, amber: document.querySelector('[data-gov-block=\"delegated-running\"]')?.innerText ?? null})")
        await js("document.querySelector('[data-cluster-tree-trigger]')?.click()")
        await asyncio.sleep(1)
        await js("document.querySelector('[data-cluster-node=\"%s\"]')?.click()" % NID)
        await asyncio.sleep(0.6)
        await js("document.querySelector('[data-review-open=\"detail\"]')?.click()")
        await asyncio.sleep(2.5)
        detail_js = """(() => ({
          tip: document.querySelector('[data-cluster-tree-tip]')?.textContent ?? null,
          amber: document.querySelector('[data-gov-block="delegated-running"]')?.innerText ?? null,
          node: [...document.querySelectorAll('[data-cluster-node]')].map(n=>({id:n.getAttribute('data-cluster-node'),state:n.getAttribute('data-cluster-state'),bucket:n.getAttribute('data-cluster-bucket'),terminated:n.getAttribute('data-cluster-terminated')})),
          card: document.querySelector('[data-cluster-card]')?.innerText.slice(0,900) ?? null,
          drawer: document.querySelector('[data-review-drawer="true"]')?.innerText.slice(0,1500) ?? null,
          receipt: document.querySelector('[data-receipt]')?.innerText ?? null,
          block: (()=>{const s=window.store?.getState(); const b=Object.values(s?.messageBlocks?.entities??{}).find(x=>x&&x.type==='subagent'&&x.childSessionId===NID); return b?{status:b.status,decision:b.decision}:null})()
        }))()""".replace('NID', repr(NID))
        detail = await js(detail_js)
        await asyncio.sleep(3)
        late = await js("""(() => { const s=window.store?.getState(); const b=Object.values(s?.messageBlocks?.entities??{}).find(x=>x&&x.type==='subagent'&&x.childSessionId==='session_1792938512296_lyuv4pwqh'); return {amber:document.querySelector('[data-gov-block="delegated-running"]')?.innerText??null, entry:!!document.querySelector('[data-receipt-open]'), block:b?{status:b.status,decision:b.decision}:null}; })()""")
    out = {'before': before, 'after': after, 'detail': detail, 'late': late, 'selfcheck': {
        'timeOriginChanged': bool(before and after and before.get('timeOrigin') != after.get('timeOrigin')),
        'navTypeAfter': after.get('nav') if after else None,
        'nodeAnchorHit': bool(detail and detail.get('node')),
        'drawerAnchorHit': bool(detail and detail.get('drawer'))
    }}
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(json.dumps(out, ensure_ascii=False, indent=2)[:5000])


asyncio.run(main())
