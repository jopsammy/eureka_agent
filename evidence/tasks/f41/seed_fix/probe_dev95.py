# -*- coding: utf-8 -*-
"""F41 dev-instance seed fix — dev-95 live probe (no credential printing).

Read-only observation: CDP store counts + DOM texts + agents.db counts.
Never evaluates expressions that could print apiKey values.
"""
import asyncio
import json
import pathlib
import sqlite3
import time
import urllib.request

ROOT = pathlib.Path(r'D:\eureka_agent')
TAG = 'dev-95'
CDP = 9428
VITE = 5268
INST = ROOT / 'test_reports' / 'instances' / TAG
UD = INST / 'userData'
DB = UD / 'Data' / 'agents.db'

STORE_JS = r"""
(() => {
  try {
    const llm = (window.store.getState().llm) || {};
    const ps = llm.providers || [];
    const enabled = ps.filter(p => p.enabled);
    const withKey = enabled.filter(p => p.apiKey && String(p.apiKey).length > 0);
    const p = ps.find(x => x.id === 'deepseek');
    return {
      providersTotal: ps.length,
      enabled: enabled.length,
      enabledWithKey: withKey.length,
      enabledIds: enabled.map(x => x.id).slice(0, 10),
      deepseekModels: p ? (p.models || []).map(m => m.id) : null,
      defaultModel: llm.defaultModel ? (llm.defaultModel.provider + ':' + llm.defaultModel.id) : null
    };
  } catch (e) { return { err: String(e) }; }
})()
"""

DOM_JS = r"""
(() => {
  const t = document.body ? document.body.innerText : '';
  const alerts = Array.from(document.querySelectorAll('.ant-alert')).map(a => (a.innerText || '').slice(0, 120));
  return {
    textLen: t.length,
    has_unbound_model: t.includes('\u672a\u7ed1\u5b9a\u6a21\u578b'),
    has_history_failed: t.includes('\u5386\u53f2\u52a0\u8f7d\u5931\u8d25'),
    has_history_unavail: t.includes('\u5386\u53f2\u6682\u4e0d\u53ef\u7528') || t.includes('\u4f1a\u8bdd\u6620\u5c04\u7f3a\u5931'),
    alerts: alerts,
    url: location.href
  };
})()
"""


def _eval(ws_url, expr, timeout=20.0):
    async def _run():
        import websockets
        async with websockets.connect(ws_url, max_size=1 << 25, open_timeout=8) as sock:
            await sock.send(json.dumps({
                'id': 1, 'method': 'Runtime.evaluate',
                'params': {'expression': expr, 'returnByValue': True, 'awaitPromise': True},
            }))
            dl = time.time() + timeout
            while time.time() < dl:
                reply = json.loads(await asyncio.wait_for(sock.recv(), timeout=max(1.0, dl - time.time())))
                if reply.get('id') == 1:
                    res = reply.get('result', {})
                    if 'exceptionDetails' in res:
                        raise RuntimeError('js exception')
                    return res.get('result', {}).get('value')
            raise RuntimeError('eval timeout')
    return asyncio.run(_run())


def page_target():
    url = 'http://127.0.0.1:%d/json/list' % CDP
    items = json.load(urllib.request.urlopen(url, timeout=5))
    pages = [t for t in items if t.get('type') == 'page' and str(VITE) in (t.get('url') or '')
             and t.get('webSocketDebuggerUrl')]
    return pages[0] if pages else None


def ev(expr, timeout=20.0):
    tgt = page_target()
    if not tgt:
        raise RuntimeError('no page target')
    return _eval(tgt['webSocketDebuggerUrl'], expr, timeout)


def db_counts():
    out = {}
    if not DB.exists():
        return {'db_exists': False}
    con = sqlite3.connect('file:%s?mode=ro' % DB.as_posix(), uri=True, timeout=8)
    try:
        out['db_exists'] = True
        out['sessions'] = con.execute('select count(*) from sessions').fetchone()[0]
        out['session_messages'] = con.execute('select count(*) from session_messages').fetchone()[0]
        out['agents'] = con.execute('select id, type, model from agents').fetchall()
        out['session_rows'] = con.execute(
            'select id, name, agent_session_id from sessions').fetchall()
    finally:
        con.close()
    return out


def main():
    t0 = time.time()
    res = {}
    # renderer settle window
    last = None
    for _ in range(30):
        try:
            last = ev(DOM_JS)
            if last and last.get('textLen', 0) > 100:
                break
        except Exception as exc:  # noqa: BLE001
            last = {'err': type(exc).__name__}
        time.sleep(1.0)
    res['dom'] = last
    res['store'] = ev(STORE_JS)
    res['db'] = db_counts()
    res['elapsed_s'] = round(time.time() - t0, 1)
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
