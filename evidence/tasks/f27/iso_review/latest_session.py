import datetime
import json
import urllib.request

K = 'http://127.0.0.1:4096'
sessions = json.load(urllib.request.urlopen(K + '/session', timeout=10))
latest = sorted(sessions, key=lambda x: x.get('time', {}).get('created', 0), reverse=True)[0]
print(latest.get('id'), latest.get('title'), datetime.datetime.fromtimestamp(latest.get('time', {}).get('created', 0) / 1000).isoformat())
for message in json.load(urllib.request.urlopen(K + f"/session/{latest.get('id')}/message", timeout=10)):
    info = message.get('info', {})
    err = json.dumps(info.get('error'), ensure_ascii=False)[:250] if info.get('error') else ''
    print(info.get('role'), 'ERR', err)
    for part in message.get('parts', []):
        if part.get('type') == 'text':
            print(' TEXT', part.get('text', '')[:120])
        if part.get('type') == 'tool':
            print(' TOOL', part.get('tool'), part.get('state', {}).get('status'))
