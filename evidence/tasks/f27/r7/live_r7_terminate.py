# -*- coding: utf-8 -*-
"""R7 live: spawn one subagent, terminate via cluster card, observe idempotent UI."""
import asyncio, json, sys, time, urllib.request
import websockets

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
CDP = 'http://127.0.0.1:9333'
OUT = r'D:\eureka_agent\test_reports\f27\r7\live_r7_terminate.json'
PROMPT = (
    'Use the task tool to launch exactly one general subagent. Tell it to run '
    'python -c "import time; time.sleep(120)" with bash timeout 150000, wait for completion, '
    'then reply with one line. Do not do anything else.'
)

async def main():
    pages = json.load(urllib.request.urlopen(CDP + '/json/list'))
    page = [x for x in pages if x.get('type') == 'page' and x.get('url', '').startswith('http://127.0.0.1:5173')][0]
    ev = []
    async with websockets.connect(page['webSocketDebuggerUrl'], max_size=2**27) as ws:
        seq = 0
        async def cmd(method, params=None):
            nonlocal seq
            seq += 1
            await ws.send(json.dumps({'id': seq, 'method': method, 'params': params or {}}))
            while True:
                msg = json.loads(await ws.recv())
                if msg.get('id') == seq:
                    if 'error' in msg:
                        raise RuntimeError(method + ': ' + json.dumps(msg['error']))
                    return msg.get('result', {})
        async def js(expr):
            r = await cmd('Runtime.evaluate', {'expression': expr, 'returnByValue': True, 'awaitPromise': True})
            if 'exceptionDetails' in r:
                raise RuntimeError('JS: ' + json.dumps(r['exceptionDetails'])[:800])
            return r.get('result', {}).get('value')
        async def center(sel):
            return await js("(() => { const e=document.querySelector(%s); if(!e) return null; const r=e.getBoundingClientRect(); return {x:r.left+r.width/2,y:r.top+r.height/2,w:r.width,h:r.height}; })()" % json.dumps(sel))
        async def click(sel):
            c = await center(sel)
            if not c:
                return False
            await cmd('Input.dispatchMouseEvent', {'type': 'mouseMoved', 'x': c['x'], 'y': c['y'], 'button': 'none'})
            await asyncio.sleep(0.08)
            await cmd('Input.dispatchMouseEvent', {'type': 'mousePressed', 'x': c['x'], 'y': c['y'], 'button': 'left', 'clickCount': 1})
            await asyncio.sleep(0.08)
            await cmd('Input.dispatchMouseEvent', {'type': 'mouseReleased', 'x': c['x'], 'y': c['y'], 'button': 'left', 'clickCount': 1})
            return True
        async def key_enter():
            for params in (
                {'type': 'keyDown', 'key': 'Enter', 'code': 'Enter', 'windowsVirtualKeyCode': 13},
                {'type': 'char', 'text': '\r', 'key': 'Enter', 'code': 'Enter'},
                {'type': 'keyUp', 'key': 'Enter', 'code': 'Enter', 'windowsVirtualKeyCode': 13}
            ):
                await cmd('Input.dispatchKeyEvent', params)
        async def snap(tag):
            v = await js("""(() => ({
              at: Date.now(),
              triggerTitle: document.querySelector('[data-cluster-tree-trigger]')?.getAttribute('title'),
              tip: document.querySelector('[data-cluster-tree-tip]')?.textContent,
              panel: !!document.querySelector('[data-cluster-panel-root]'),
              nodes: [...document.querySelectorAll('[data-cluster-node]')].map(n => ({
                id: n.getAttribute('data-cluster-node'),
                state: n.getAttribute('data-cluster-state'),
                bucket: n.getAttribute('data-cluster-bucket'),
                terminated: n.getAttribute('data-cluster-terminated')
              })),
              card: (() => { const c=document.querySelector('[data-cluster-card]'); if(!c) return null; return {id:c.getAttribute('data-cluster-card'), state:c.getAttribute('data-card-state'), mode:c.getAttribute('data-detail-mode'), text:c.innerText.slice(0,600)} })(),
              receipt: (() => { const r=document.querySelector('[data-receipt]'); if(!r) return null; return {text:r.innerText.slice(0,800), kind:r.getAttribute('data-receipt-kind'), auto:r.getAttribute('data-receipt-auto-dismiss')} })(),
              receiptEntry: !!document.querySelector('[data-receipt-open]'),
              amber: (() => { const a=document.querySelector('[data-gov-block="delegated-running"]'); return a ? {count:a.getAttribute('data-delegated-running-count'), text:a.innerText.slice(0,400)} : null })(),
              subagentBlocks: [...document.querySelectorAll('[data-gov-block="delegated-block"]')].map(b=>({status:b.getAttribute('data-delegation-status'), text:b.innerText.slice(0,200)})),
              runningIndicators: document.querySelectorAll('[data-subagent-running="true"]').length
            }))()""")
            ev.append({'tag': tag, 'value': v})
            return v

        # close panel if open
        if await js("!!document.querySelector('[data-cluster-panel-root]')"):
            await click('[data-cluster-tree-panel-close]')
            await asyncio.sleep(0.3)
        # send prompt
        typed = await js("""(() => {
          const ta = [...document.querySelectorAll('textarea')].find(t => (t.getAttribute('placeholder')||'').includes('输入消息'));
          if (!ta) return {ok:false, placeholders:[...document.querySelectorAll('textarea')].map(x=>x.placeholder)};
          ta.focus();
          const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
          setter.call(ta, %s);
          ta.dispatchEvent(new Event('input', {bubbles:true}));
          return {ok:true, len:ta.value.length};
        })()""" % json.dumps(PROMPT, ensure_ascii=False))
        ev.append({'tag': 'typed', 'value': typed})
        if not typed or not typed.get('ok'):
            raise RuntimeError('textarea not found')
        await key_enter()
        await snap('after-send')

        # wait for a running node
        running = None
        for i in range(50):
            await asyncio.sleep(1)
            v = await snap('poll-%d' % i)
            running = next((n for n in (v.get('nodes') or []) if n.get('state') == 'running'), None)
            if running:
                break
        if not running:
            # open panel to inspect
            await click('[data-cluster-tree-trigger]')
            await asyncio.sleep(0.8)
            v = await snap('opened-no-running')
            running = next((n for n in (v.get('nodes') or []) if n.get('state') == 'running'), None)
        if not running:
            raise RuntimeError('no running node observed')
        if not await js("!!document.querySelector('[data-cluster-panel-root]')"):
            await click('[data-cluster-tree-trigger]')
            await asyncio.sleep(0.8)
        await snap('panel-open-running')

        # select node and open card
        clicked = await click('[data-cluster-node="%s"]' % running['id'])
        await asyncio.sleep(0.5)
        v = await snap('node-clicked')
        if not v.get('card'):
            # fallback click row by text? click again at node center
            await click('[data-cluster-node="%s"]' % running['id'])
            await asyncio.sleep(0.5)
            v = await snap('node-clicked-2')
        if not v.get('card'):
            raise RuntimeError('node card not opened')
        # terminate button in card
        if not await click('[data-cluster-action="terminate"]'):
            raise RuntimeError('terminate action not found')
        await asyncio.sleep(0.4)
        if not await js("!!document.querySelector('[data-terminate-modal]')"):
            raise RuntimeError('termination modal not open')
        await click('[data-terminate-preset="direction_drift"]')
        await asyncio.sleep(0.1)
        note = await js("""(() => { const e=document.querySelector('[data-terminate-note]'); if(!e) return null; const s=Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value').set; s.call(e,'R7 live: 方向调整，先停一下'); e.dispatchEvent(new Event('input',{bubbles:true})); return e.value; })()""")
        ev.append({'tag': 'note', 'value': note})
        await click('[data-terminate-confirm="true"]')
        await asyncio.sleep(1.0)
        after = await snap('terminated-1s')
        await asyncio.sleep(3.0)
        after3 = await snap('terminated-4s')
        await asyncio.sleep(6.0)
        after9 = await snap('terminated-10s')
        await snap('final')

    result = {'target': running, 'events': ev, 'conclusion': {}}
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print('WROTE', OUT)
    print('TARGET', running)
    print('FINAL', json.dumps(ev[-1]['value'], ensure_ascii=False)[:2000])

asyncio.run(main())
