"""激活验证 · 侦察：truth DB schema + CDP 页面/textarea 侦察。只读。"""
import asyncio, json, sqlite3, urllib.request
import websockets

DB = r"d:\eureka_agent\modules\模块i_EurekaProkaryon\data\truth_eureka.db"

def db_schema():
    c = sqlite3.connect(DB)
    out = {}
    out["tables"] = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")]
    for t in out["tables"]:
        try:
            out.setdefault("cols", {})[t] = [r[1] for r in c.execute(f"PRAGMA table_info({t})")]
        except Exception as e:
            out.setdefault("cols", {})[t] = f"ERR {e}"
    # recent sessions
    try:
        out["recent_sessions"] = list(c.execute("SELECT id, title, time_created FROM session ORDER BY time_created DESC LIMIT 5")) if "session" in out["tables"] else []
    except Exception as e:
        out["recent_sessions"] = f"ERR {e}"
    c.close()
    return out

PROBE = """(() => {
  const ta = document.querySelector('textarea');
  const bodyText = (document.body ? document.body.innerText : '').slice(0, 400);
  const inputs = [...document.querySelectorAll('textarea,input[type=text]')].map(e=>({tag:e.tagName, ph:e.getAttribute('placeholder')||'', vis:!!(e.offsetWidth||e.offsetHeight)}));
  return JSON.stringify({url: location.href, hasTextarea: !!ta, taVisible: ta?!!(ta.offsetWidth||ta.offsetHeight):false, inputs, bodyHead: bodyText});
})()"""

async def call(ws, id_, expr):
    await ws.send(json.dumps({"id": id_, "method": "Runtime.evaluate",
                              "params": {"expression": expr, "awaitPromise": True, "returnByValue": True}}))
    while True:
        msg = json.loads(await ws.recv())
        if msg.get("id") == id_:
            res = msg["result"]
            if "exceptionDetails" in res:
                raise RuntimeError(json.dumps(res["exceptionDetails"])[:400])
            return res["result"].get("value")

async def main():
    print("=== DB SCHEMA ===")
    print(json.dumps(db_schema(), ensure_ascii=False, indent=1))
    tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9333/json/list").read())
    page = [t for t in tabs if t.get("type") == "page" and "5173" in t.get("url", "")][0]
    print("=== PAGE ===", page["id"], page["url"])
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=50*1024*1024) as ws:
        print("=== DOM PROBE ===")
        print(await call(ws, 1, PROBE))

asyncio.run(main())
