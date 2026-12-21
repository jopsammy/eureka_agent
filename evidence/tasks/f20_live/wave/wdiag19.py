# -*- coding: utf-8 -*-
"""diag19: HTTP 建会话 + redux 激活 + 输入面验证"""
import asyncio, json, sys, urllib.request
sys.stdout.reconfigure(encoding="utf-8")
from wlib import pw_connect, ev, GET_ACTIVE_JS

KEY = "cs-sk-REDACTED"
AGENT = "agent_1786455138768_4d2dad0c"


def create_session(name):
    body = {"name": name, "accessible_paths": ["d:\\eureka_agent"], "model": "deepseek-flash | 深度求索"}
    req = urllib.request.Request(f"http://127.0.0.1:23334/v1/agents/{AGENT}/sessions",
                                 data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "Authorization": "Bearer " + KEY})
    r = urllib.request.urlopen(req, timeout=10)
    return r.status, json.loads(r.read().decode("utf-8", "replace"))


async def main():
    code, body = create_session("f20w6-mdlt-direct")
    print("create:", code, json.dumps(body, ensure_ascii=False)[:200])
    sid = body.get("id") if isinstance(body, dict) else None
    if not sid:
        return
    async with pw_connect(do_prewarm=False) as w:
        page = w.page
        await asyncio.sleep(2)
        r = await ev(page, f"""(() => {{
          window.store.dispatch({{ type: 'runtime/setActiveSessionIdAction',
            payload: {{ agentId: {json.dumps(AGENT)}, sessionId: {json.dumps(sid)} }} }});
          return {{dispatched: true}};
        }})()""")
        print("dispatch:", r)
        await asyncio.sleep(2)
        print("active:", json.dumps(await ev(page, GET_ACTIVE_JS)))
        print("textarea:", await ev(page, "document.querySelectorAll('textarea').length"))
        inlist = await ev(page, f"!!document.querySelector('[data-rfd-drag-handle-draggable-id=\"{sid}\"]')")
        print("in sidebar list:", inlist)

asyncio.run(main())
