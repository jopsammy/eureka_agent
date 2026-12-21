# -*- coding: utf-8 -*-
"""R7 live #2: launch a 300s subagent, terminate through the real cluster card."""
import asyncio, json, sys, urllib.request
import websockets

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
CDP = 'http://127.0.0.1:9333'
OUT = r'D:\eureka_agent\test_reports\f27\r7\live_r7_terminate2.json'
PROMPT = (
    'Use the task tool to launch exactly one general subagent. Tell it to run '
    'python -c "import time; time.sleep(300)" with bash timeout 360000, wait for completion, '
    'then reply with one line. Do not do anything else.'
)


async def main():
    pages = json.load(urllib.request.urlopen(CDP + '/json/list'))
    page = [x for x in pages if x.get('type') == 'page' and x.get('url', '').startswith('http://127.0.0.1:5173')][0]
    ev = []
    running = None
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
            if not c or not c.get('w'):
                return False
            await cmd('Input.dispatchMouseEvent', {'type': 'mouseMoved', 'x': c['x'], 'y': c['y'], 'button': 'none'})
            await asyncio.sleep(0.08)
            await cmd('Input.dispatchMouseEvent', {'type': 'mousePressed', 'x': c['x'], 'y': c['y'], 'button': 'left', 'clickCount': 1})
            await asyncio.sleep(0.08)
            await cmd('Input.dispatchMouseEvent', {'type': 'mouseReleased', 'x': c['x'], 'y': c['y'], 'button': 'left', 'clickCount': 1})
            return True

        async def snap(tag):
            v = await js("""(() => ({
              at: Date.now(),
              tip: document.querySelector('[data-cluster-tree-tip]')?.textContent,
              panel: !!document.querySelector('[data-cluster-panel-root]'),
              nodes: [...document.querySelectorAll('[data-cluster-node]')].map(n => ({
                id: n.getAttribute('data-cluster-node'),
                state: n.getAttribute('data-cluster-state'),
                bucket: n.getAttribute('data-cluster-bucket'),
                terminated: n.getAttribute('data-cluster-terminated')
              })),
              card: (() => { const c=document.querySelector('[data-cluster-card]'); if(!c) return null; return {id:c.getAttribute('data-cluster-card'), state:c.getAttribute('data-card-state'), mode:c.getAttribute('data-detail-mode'), text:c.innerText.slice(0,900)} })(),
              receipt: (() => { const r=document.querySelector('[data-receipt]'); if(!r) return null; return {text:r.innerText.slice(0,900), kind:r.getAttribute('data-receipt-kind'), auto:r.getAttribute('data-receipt-auto-dismiss')} })(),
              receiptEntry: !!document.querySelector('[data-receipt-open]'),
              amber: (() => { const a=document.querySelector('[data-gov-block="delegated-running"]'); return a ? {count:a.getAttribute('data-delegated-running-count'), text:a.innerText.slice(0,500)} : null })(),
              subagentBlocks: [...document.querySelectorAll('[data-gov-block="delegated-block"]')].map(b=>({status:b.getAttribute('data-delegation-status'), cancelled:b.getAttribute('data-subagent-cancelled'), text:b.innerText.slice(0,300)})),
              runningIndicators: document.querySelectorAll('[data-subagent-running="true"]').length
            }))()""")
            ev.append({'tag': tag, 'value': v})
            return v

        if await js("!!document.querySelector('[data-cluster-panel-root]')"):
            await js("document.querySelector('[data-cluster-tree-panel-close]').click()")
            await asyncio.sleep(0.4)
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
        await js("document.querySelector('.icon-ic_send').click()")
        await snap('after-send')

        for i in range(30):
            await asyncio.sleep(2)
            v = await snap('poll-%d' % i)
            if (v.get('tip') or '').find(' 1 运行') >= 0 or any(n.get('state') == 'running' for n in (v.get('nodes') or [])):
                break
        if not await js("!!document.querySelector('[data-cluster-panel-root]')"):
            await js("document.querySelector('[data-cluster-tree-trigger]').click()")
            await asyncio.sleep(0.8)
        v = await snap('panel-open')
        runs = [n for n in (v.get('nodes') or []) if n.get('state') == 'running']
        running = runs[-1] if runs else None
        if not running:
            raise RuntimeError('no running node observed')

        opened = await js("(() => { const e=document.querySelector('[data-cluster-node=\"%s\"]'); if(!e) return false; e.click(); return true; })()" % running['id'])
        await asyncio.sleep(0.5)
        v = await snap('node-clicked')
        if not v.get('card'):
            await js("document.querySelector('[data-cluster-node=\"%s\"]').click()" % running['id'])
            await asyncio.sleep(0.5)
            v = await snap('node-clicked-2')
        if not v.get('card'):
            raise RuntimeError('node card not opened')
        if not await js("(() => { const e=document.querySelector('[data-cluster-action=\"terminate\"]'); if(!e) return false; e.click(); return true; })()"):
            raise RuntimeError('terminate action not found')
        await asyncio.sleep(0.4)
        if not await js("!!document.querySelector('[data-terminate-modal]')"):
            raise RuntimeError('termination modal not open')
        await js("document.querySelector('[data-terminate-preset=\"custom\"]').click()")
        await asyncio.sleep(0.1)
        note = await js("""(() => { const e=document.querySelector('[data-terminate-note]'); if(!e) return null; const s=Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value').set; s.call(e,'R7 custom note: direction drift'); e.dispatchEvent(new Event('input',{bubbles:true})); return {value:e.value, confirmDisabled:document.querySelector('[data-terminate-confirm=\"true\"]')?.disabled}; })()""")
        ev.append({'tag': 'note', 'value': note})
        await js("document.querySelector('[data-terminate-confirm=\"true\"]').click()")
        await asyncio.sleep(1.0)
        await snap('terminated-1s')
        await asyncio.sleep(3.0)
        await snap('terminated-4s')
        await asyncio.sleep(6.0)
        await snap('terminated-10s')
        await snap('final')

    result = {'target': running, 'opened': opened, 'events': ev}
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print('WROTE', OUT)
    print('TARGET', running)
    print('FINAL', json.dumps(ev[-1]['value'], ensure_ascii=False)[:3000])


asyncio.run(main())
