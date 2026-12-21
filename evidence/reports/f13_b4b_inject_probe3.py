# -*- coding: utf-8 -*-
"""注入探针 v3：focus → fill → 三路发送（Enter/按钮 click/Enter+composition），逐路验到达。"""
import asyncio
import json
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")
import websockets  # noqa: E402

from test_reports.f13_b4_lib import cdp_page  # noqa: E402

NEEDLE = "f13-b4b-probe3-" + str(int(time.time()))[-6:]


def needle_sessions():
    import urllib.request
    out = []
    sess = json.loads(urllib.request.urlopen("http://127.0.0.1:4096/session", timeout=15).read())
    for s in sess:
        try:
            msgs = json.loads(urllib.request.urlopen(
                "http://127.0.0.1:4096/session/" + s["id"] + "/message", timeout=10).read())
        except Exception:
            continue
        for m in msgs:
            if (m.get("info") or {}).get("role") == "user":
                for p in m.get("parts", []):
                    if p.get("type") == "text" and NEEDLE in (p.get("text") or ""):
                        out.append({"sid": s["id"][:26], "agent": s.get("agent")})
    return out


async def ev(ws, id_, expr):
    await ws.send(json.dumps({"id": id_, "method": "Runtime.evaluate",
                              "params": {"expression": expr, "awaitPromise": True, "returnByValue": True}}))
    while True:
        msg = json.loads(await ws.recv())
        if msg.get("id") == id_:
            return msg["result"]["result"]["value"]


async def main():
    page = cdp_page()
    prompt = f"连通性探针（{NEEDLE}）：只回复一行「收到探针」，不要做任何其他事。"
    async with websockets.connect(page["webSocketDebuggerUrl"], max_size=20 * 1024 * 1024) as ws:
        nid = 10
        st = await ev(ws, nid, r"""(() => {const ta=document.querySelector('textarea'); return {
          href: location.href, ph: ta?ta.placeholder:'', disabled: ta?ta.disabled:null,
          ro: ta?ta.readOnly:null, value: ta?ta.value.slice(0,20):'',
          sendBtns: [...document.querySelectorAll('button')].filter(b=>/发送|↑|Send/.test((b.textContent||'')+(b.getAttribute('aria-label')||''))).map(b=>({t:(b.textContent||'').slice(0,8), aria:b.getAttribute('aria-label')||'', dis:b.disabled})).slice(0,5)};})()""")
        print("state:", json.dumps(st, ensure_ascii=False))
        nid += 1
        # focus + fill
        await ev(ws, nid, """(() => {const ta=document.querySelector('textarea'); ta.focus();
          const setter=Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value').set;
          setter.call(ta, %s); ta.dispatchEvent(new Event('input',{bubbles:true})); return 'FILLED';})()""" % json.dumps(prompt, ensure_ascii=False))
        nid += 1
        await asyncio.sleep(0.6)
        mid = await ev(ws, nid, """(() => {const ta=document.querySelector('textarea');
          return {v: ta.value.slice(0,30)};})()""")
        nid += 1
        print("after fill:", mid)
        # 路1: keydown Enter
        r1 = await ev(ws, nid, """(() => {const ta=document.querySelector('textarea');
          ta.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',code:'Enter',keyCode:13,which:13,bubbles:true}));
          return 'E1';})()""")
        nid += 1
        await asyncio.sleep(2.5)
        left = await ev(ws, nid, """(() => {const ta=document.querySelector('textarea'); return ta.value.length;})()""")
        nid += 1
        print("enter1 ->", r1, "value_len_after:", left)
        if left and int(left) > 0:
            # 路2: 发送按钮
            r2 = await ev(ws, nid, r"""(() => {const btns=[...document.querySelectorAll('button')].filter(b=>!b.disabled&&/发送|Send/.test((b.textContent||'')+(b.getAttribute('aria-label')||''))||/发送/.test(b.textContent||''));
              if(!btns.length) return 'NO_BTN'; for(const ty of ['mousedown','mouseup','click']) btns[btns.length-1].dispatchEvent(new MouseEvent(ty,{bubbles:true,cancelable:true})); return 'BTN:'+ (btns[btns.length-1].textContent||'').slice(0,10);})()""")
            nid += 1
            await asyncio.sleep(2.5)
            left2 = await ev(ws, nid, """(() => {const ta=document.querySelector('textarea'); return ta.value.length;})()""")
            nid += 1
            print("btn ->", r2, "value_len_after:", left2)
    deadline = time.time() + 120
    hit = []
    while time.time() < deadline and not hit:
        hit = needle_sessions()
        time.sleep(4)
    print("needle_in_sessions:", hit or "NOT_FOUND")


if __name__ == "__main__":
    asyncio.run(main())
