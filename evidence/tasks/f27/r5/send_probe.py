# -*- coding: utf-8 -*-
import asyncio, io, json, sys, urllib.request
import websockets

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
CDP = 'http://127.0.0.1:9333'
PROMPT = '请只回复 OK，不要调用工具。'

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
            if 'exceptionDetails' in r:
                print('EXC', json.dumps(r['exceptionDetails'], ensure_ascii=False)[:500])
            return r.get('result', {}).get('value')

        print('close', await js("(() => { const b=document.querySelector('[data-cluster-tree-panel-close]'); if(b){b.click();return 'closed'} return 'none' })()"))
        await asyncio.sleep(0.5)
        print('typed', await js("""(() => {
          const ta = [...document.querySelectorAll('textarea')].find(t => (t.getAttribute('placeholder')||'').includes('输入消息'));
          if (!ta) return {ok:false, reason:'textarea not found', placeholders:[...document.querySelectorAll('textarea')].map(x=>x.placeholder)};
          ta.focus();
          const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
          setter.call(ta, %s);
          ta.dispatchEvent(new Event('input', {bubbles:true}));
          return {ok:true, valueLen:ta.value.length};
        })()""" % json.dumps(PROMPT, ensure_ascii=False)))
        await cmd('Input.dispatchKeyEvent', {'type': 'keyDown', 'key': 'Enter', 'code': 'Enter', 'windowsVirtualKeyCode': 13})
        await cmd('Input.dispatchKeyEvent', {'type': 'char', 'text': '\r', 'key': 'Enter', 'code': 'Enter'})
        await cmd('Input.dispatchKeyEvent', {'type': 'keyUp', 'key': 'Enter', 'code': 'Enter', 'windowsVirtualKeyCode': 13})
        for i in range(12):
            await asyncio.sleep(5)
            state = await js("""(() => ({ txt: document.body.innerText.slice(-1200), last: [...document.querySelectorAll('[data-testid="message"]')].length }))()""")
            print('tick', i * 5 + 5, str(state)[:300])
            if 'OK' in str(state.get('txt', '')) and '发送' not in str(state.get('txt', ''))[-20:]:
                break

asyncio.run(main())
