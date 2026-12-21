# -*- coding: utf-8 -*-
"""f13 T0-⑥：经 CDP 9333 在渲染层执行 window.api.kernel.ensureReady() 拉起核（4096）。
复用既有资产 _kernel_ensure.js（test_reports）。"""
import json
import subprocess
import sys
import time
import urllib.request

CDP = 'http://127.0.0.1:9333'


def http_json(url, timeout=5):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return json.loads(r.read().decode('utf-8'))


def cdp_eval(ws_url, expr, timeout=120):
    """经 CDP HTTP 端点的 Runtime.evaluate（用 websocket 太重，这里用简单 ws 客户端）。"""
    # 最小 websocket 客户端（无三方依赖）
    import base64
    import os
    import socket
    import struct
    from urllib.parse import urlparse

    u = urlparse(ws_url)
    host, port, path = u.hostname, u.port, u.path + ('?' + u.query if u.query else '')
    sock = socket.create_connection((host, port), timeout=timeout)
    key = base64.b64encode(os.urandom(16)).decode()
    req = ('GET %s HTTP/1.1\r\nHost: %s\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n'
           'Sec-WebSocket-Key: %s\r\nSec-WebSocket-Version: 13\r\n\r\n') % (path, host, key)
    sock.sendall(req.encode())
    buf = b''
    while b'\r\n\r\n' not in buf:
        buf += sock.recv(4096)

    def send_frame(payload):
        data = payload.encode('utf-8')
        mask = os.urandom(4)
        header = b'\x81'
        ln = len(data)
        if ln < 126:
            header += bytes([0x80 | ln])
        elif ln < 65536:
            header += bytes([0x80 | 126]) + struct.pack('>H', ln)
        else:
            header += bytes([0x80 | 127]) + struct.pack('>Q', ln)
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
        sock.sendall(header + mask + masked)

    def recv_frame():
        def rd(n):
            b = b''
            while len(b) < n:
                b += sock.recv(n - len(b))
            return b
        h = rd(2)
        ln = h[1] & 0x7F
        if ln == 126:
            ln = struct.unpack('>H', rd(2))[0]
        elif ln == 127:
            ln = struct.unpack('>Q', rd(8))[0]
        opcode = h[0] & 0x0F
        if ln:
            payload = rd(ln)
        else:
            payload = b''
        return opcode, payload

    msg = json.dumps({'id': 1, 'method': 'Runtime.evaluate',
                      'params': {'expression': expr, 'awaitPromise': True, 'returnByValue': True}})
    send_frame(msg)
    deadline = time.time() + timeout
    while time.time() < deadline:
        op, payload = recv_frame()
        if op == 1:
            d = json.loads(payload.decode('utf-8', errors='replace'))
            if d.get('id') == 1:
                sock.close()
                return d
    sock.close()
    raise TimeoutError('CDP eval timeout')


def main():
    targets = http_json(CDP + '/json/list')
    page = next((t for t in targets if t.get('type') == 'page'), None)
    if not page:
        print('无 page target；targets =', [t.get('type') for t in targets])
        sys.exit(1)
    print('target =', page['url'][:80])
    expr = open(r'd:\eureka_agent\test_reports\_kernel_ensure.js', encoding='utf-8').read()
    r = cdp_eval(page['webSocketDebuggerUrl'], expr, timeout=180)
    val = r.get('result', {}).get('result', {}).get('value')
    print('ensureReady 返回 =', val)
    # 等端口
    for _ in range(60):
        try:
            http_json('http://127.0.0.1:4096/api/health', timeout=2)
            print('核 4096 就绪 ✅')
            return
        except Exception:
            time.sleep(2)
    print('核 4096 120s 内未就绪 ❌')
    sys.exit(2)


if __name__ == '__main__':
    main()
