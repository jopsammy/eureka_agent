# -*- coding: utf-8 -*-
"""f31 D2 核侧可检索注入文本探针（GREEN 阶段，best-effort）。

步骤（全程 deadline 240s；失败如实记录，不臆造）：
  1. 本实例 CDP：persist madokaEnabled=true + reload（沿用 f30 D5b J4 路径）→ 等 #/agents + panel/row
  2. 在页面中寻找 textarea → 注入标记文本 'D2-GUIDE-PROBE-K 1+1=?' → Enter
  3. 等 6s → 读共享核 sqlite（%USERPROFILE%/.local/share/opencode/opencode-dev.db）
     检索包含标记的 part 行（只读；不打印内容全文，仅命中计数与会话 id）。
输出：test_reports/f31/d2/kernel_probe.json
"""
import asyncio
import json
import os
import pathlib
import sqlite3
import sys
import time
import urllib.request

CDP = 'http://127.0.0.1:9366'
VITE_TOKEN = '127.0.0.1:5206'
MARKER = 'D2-GUIDE-PROBE-K'
OUT = pathlib.Path(r'D:/eureka_agent/test_reports/f31/d2')
DEADLINE = 240
DB = os.path.expanduser(r'~/.local/share/opencode/opencode-dev.db')


def list_targets():
    return json.load(urllib.request.urlopen(CDP + '/json/list', timeout=5))


def page_target():
    pages = [t for t in list_targets() if t.get('type') == 'page' and VITE_TOKEN in (t.get('url') or '')]
    return pages[0] if pages else None


def evaluate(ws, expr, timeout=30):
    import websockets

    async def _run():
        async with websockets.connect(ws, max_size=1 << 24, open_timeout=10) as sock:
            await sock.send(json.dumps({'id': 1, 'method': 'Runtime.evaluate',
                                        'params': {'expression': expr, 'returnByValue': True, 'awaitPromise': True}}))
            dl = time.time() + timeout
            while True:
                remain = max(0.5, dl - time.time())
                reply = json.loads(await asyncio.wait_for(sock.recv(), timeout=remain))
                if reply.get('id') == 1:
                    res = reply.get('result', {})
                    if 'exceptionDetails' in res:
                        raise RuntimeError(json.dumps(res['exceptionDetails'])[:300])
                    return res.get('result', {}).get('value')

    return asyncio.run(_run())


def main():
    out = {'cdp': CDP, 'steps': {}, 'verdict': 'pending'}
    t0 = time.time()
    t = None
    while time.time() < t0 + DEADLINE:
        try:
            t = page_target()
            if t:
                break
        except Exception:
            pass
        time.sleep(3)
    if not t:
        out['verdict'] = 'inconclusive-no-target'
        _write(out)
        return 2
    ws = t['webSocketDebuggerUrl']
    # step1: engage（持久 madokaEnabled=true + reload）
    st = evaluate(ws, "(async () => { const raw = localStorage.getItem('persist:cherry-studio');"
                      " if (!raw) return { ok:false, why:'no-persist' };"
                      " const d = JSON.parse(raw); const s = JSON.parse(d.settings || '{}');"
                      " s.madokaEnabled = true; d.settings = JSON.stringify(s);"
                      " localStorage.setItem('persist:cherry-studio', JSON.stringify(d));"
                      " location.reload(); return { ok:true }; })()")
    out['steps']['engage'] = st
    time.sleep(10)
    dl = time.time() + 120
    state = None
    while time.time() < dl:
        try:
            t2 = page_target()
            if not t2:
                time.sleep(2)
                continue
            state = evaluate(t2['webSocketDebuggerUrl'],
                             "({ hash: location.hash,"
                             " panel: !!document.querySelector('[data-agent-side-panel]'),"
                             " row: !!document.querySelector('[data-agent-row]'),"
                             " textareas: document.querySelectorAll('textarea').length,"
                             " bodyLen: (document.body && document.body.innerText || '').length })",
                             timeout=20)
            ws = t2['webSocketDebuggerUrl']
            if state and state.get('bodyLen', 0) > 50:
                break
        except Exception:
            pass
        time.sleep(3)
    out['steps']['after_engage'] = state
    # step2: 注入（找 textarea）
    fill = evaluate(ws, "(() => { const ta = document.querySelector('textarea'); if (!ta) return 'NO_TEXTAREA';"
                        " const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value').set;"
                        " setter.call(ta, 'D2-GUIDE-PROBE-K 1+1=?（自动化验证探针）');"
                        " ta.dispatchEvent(new Event('input',{bubbles:true})); return 'FILLED'; })()")
    time.sleep(0.5)
    fire = evaluate(ws, "(() => { const ta = document.querySelector('textarea'); if (!ta) return 'NO_TEXTAREA';"
                        " const enter = new KeyboardEvent('keydown',{key:'Enter',code:'Enter',keyCode:13,which:13,bubbles:true});"
                        " ta.dispatchEvent(enter); return 'ENTER_SENT'; })()")
    out['steps']['injection'] = {'fill': fill, 'fire': fire}
    time.sleep(6)
    # step3: 核侧 DB 检索（只读）
    hits = -1
    sessions = []
    err = None
    try:
        con = sqlite3.connect('file:%s?mode=ro' % DB.replace('\\', '/'), uri=True, timeout=10)
        cur = con.cursor()
        cur.execute("SELECT session_id, COUNT(*) FROM part WHERE data LIKE ? GROUP BY session_id LIMIT 10",
                    ('%' + MARKER + '%',))
        rows = cur.fetchall()
        hits = sum(r[1] for r in rows)
        sessions = [r[0] for r in rows]
        con.close()
    except Exception as e:
        err = str(e)[:200]
    out['steps']['kernel_db'] = {'db': DB, 'marker': MARKER, 'hits': hits, 'sessions': sessions, 'error': err}
    ok = (hits > 0)
    out['verdict'] = 'kernel-hit' if ok else ('kernel-no-hit' if err is None else 'kernel-check-error')
    _write(out)
    print(json.dumps(out, ensure_ascii=False, indent=1)[:2000])
    return 0 if ok else 1


def _write(out):
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / 'kernel_probe.json'
    p.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
    print('wrote', p)


if __name__ == '__main__':
    sys.exit(main())
