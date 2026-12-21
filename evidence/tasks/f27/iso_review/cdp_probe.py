import json
import urllib.request

import websocket

pages = json.load(urllib.request.urlopen('http://127.0.0.1:9333/json/list'))
page = [x for x in pages if x.get('type') == 'page' and x.get('url', '').startswith('http://127.0.0.1:5173')][0]
ws = websocket.create_connection(page['webSocketDebuggerUrl'], timeout=10)
seq = 0


def cmd(method, params=None):
    global seq
    seq += 1
    ws.send(json.dumps({'id': seq, 'method': method, 'params': params or {}}))
    while True:
        message = json.loads(ws.recv())
        if message.get('id') == seq:
            return message


print(cmd('Runtime.enable').get('result'))
expr = "JSON.stringify({title:document.title,url:location.href,body:document.body.innerText.slice(0,400),cluster:document.querySelectorAll('[data-cluster-node]').length,trigger:document.querySelectorAll('[data-cluster-tree-trigger]').length})"
result = cmd('Runtime.evaluate', {'expression': expr, 'returnByValue': True})
print(json.dumps(result, ensure_ascii=False)[:2000])
ws.close()
