import asyncio
import json
import sys
import urllib.request

import websockets

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

PROMPT = (
    '请调用 task 工具，把两个子任务分别委派给两个 general 子代理：'
    '(1) 运行 bash 命令 python -c "import time; time.sleep(120)" 并等待完成；'
    '(2) 运行 bash 命令 python -c "print(\'ok\')" 并报告。'
    '不要自己运行这两条命令。等待两个子代理后汇总。'
)


async def main():
    pages = json.load(urllib.request.urlopen('http://127.0.0.1:9333/json/list'))
    page = [x for x in pages if x.get('type') == 'page' and x.get('url', '').startswith('http://127.0.0.1:5173')][0]
    async with websockets.connect(page['webSocketDebuggerUrl'], max_size=2**24) as ws:
        seq = 0

        async def cmd(method, params=None):
            nonlocal seq
            seq += 1
            await ws.send(json.dumps({'id': seq, 'method': method, 'params': params or {}}))
            while True:
                message = json.loads(await ws.recv())
                if message.get('id') == seq:
                    return message

        await cmd('Runtime.evaluate', {'expression': "(() => { const el=[...document.querySelectorAll('span,div')].find(x=>(x.textContent||'').trim()==='添加会话'); if(el){const b=el.parentElement.querySelector('button'); if(b){b.click(); return 'add'}} return 'no' })()", 'returnByValue': True})
        await asyncio.sleep(1)
        expression = """
(() => {
  const ta = document.querySelector('textarea[placeholder*="输入消息"]');
  if (!ta) return 'no-textarea';
  const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
  setter.call(ta, %s);
  ta.dispatchEvent(new Event('input', {bubbles:true}));
  ta.dispatchEvent(new Event('change', {bubbles:true}));
  ta.focus();
  ta.dispatchEvent(new KeyboardEvent('keydown', {key:'Enter', code:'Enter', keyCode:13, which:13, bubbles:true}));
  return 'sent';
})()
""" % json.dumps(PROMPT, ensure_ascii=False)
        print(await cmd('Runtime.evaluate', {'expression': expression, 'returnByValue': True}))
        await asyncio.sleep(12)
        expr = "JSON.stringify({body:document.body.innerText.slice(0,500),nodes:[...document.querySelectorAll('[data-cluster-node]')].map(x=>({id:x.getAttribute('data-cluster-node'),bucket:x.getAttribute('data-cluster-bucket')})),labels:document.querySelectorAll('[data-cluster-label]').length,trigger:document.querySelector('[data-cluster-tree-trigger]')?.getAttribute('data-cluster-tree-trigger')})"
        result = await cmd('Runtime.evaluate', {'expression': expr, 'returnByValue': True})
        print(result['result']['result']['value'])


asyncio.run(main())
