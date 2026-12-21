# -*- coding: utf-8 -*-
"""dev-22 offset probe: read store/DOM, optionally activate the eureka agent via UI."""
import asyncio
import json
import sys
import urllib.request

import websockets

CDP = 9355
VITE = 5195


def page():
    pages = json.load(urllib.request.urlopen("http://127.0.0.1:%d/json" % CDP, timeout=6))
    for t in pages:
        if t.get("type") == "page" and ("127.0.0.1:%d" % VITE) in (t.get("url") or ""):
            return t
    raise SystemExit("no target page")


async def main():
    pg = page()
    async with websockets.connect(pg["webSocketDebuggerUrl"], max_size=32 * 1024 * 1024) as ws:
        mid = [0]

        async def ev(expr):
            mid[0] += 1
            await ws.send(json.dumps({"id": mid[0], "method": "Runtime.evaluate",
                                      "params": {"expression": expr, "awaitPromise": True,
                                                 "returnByValue": True}}))
            while True:
                m = json.loads(await ws.recv())
                if m.get("id") == mid[0]:
                    res = m.get("result", {})
                    if "exceptionDetails" in res:
                        return {"__exception__": str(res["exceptionDetails"])[:500]}
                    return res.get("result", {}).get("value")

        if len(sys.argv) > 1 and sys.argv[1] == "activate":
            await ev("location.hash='#/agents'")
            await asyncio.sleep(2)
            have = await ev("document.querySelectorAll('[data-agent-row]').length")
            print("AGENT_ROW", have)
            if not have:
                await ev("window.store.dispatch({type:'settings/setShowAssistants',payload:true})")
                await asyncio.sleep(1.5)
            print("AGENT_ROW_AFTER", await ev("document.querySelectorAll('[data-agent-row]').length"))
            opened = await ev(
                "(function(){var b=document.querySelector('[data-agent-row] button');"
                "if(!b) return 'NO_ROW_BUTTON';b.click();return 'DROPDOWN_OPEN';})()")
            print("OPEN", opened)
            await asyncio.sleep(1.2)
            items = await ev(
                "JSON.stringify(Array.prototype.map.call("
                "document.querySelectorAll('.ant-dropdown-menu-item'),"
                "function(x){return (x.innerText||'').trim();}))")
            print("MENU", items)
            clicked = await ev(
                "(function(){var els=Array.prototype.slice.call("
                "document.querySelectorAll('.ant-dropdown-menu-item'));"
                "var t=els.filter(function(x){return (x.innerText||'').trim().toLowerCase()==='eureka';});"
                "if(!t.length) return 'NOT_FOUND';t[0].click();return 'CLICKED';})()")
            print("CLICK", clicked)
            await asyncio.sleep(3)

        if len(sys.argv) > 1 and sys.argv[1] == "newsession":
            before = await ev("JSON.stringify((window.store.getState().runtime||{}).chat)")
            print("BEFORE", before)
            await ev("document.body.focus(); true")
            await ws.send(json.dumps({"id": 9001, "method": "Input.dispatchKeyEvent",
                                      "params": {"type": "keyDown", "key": "n", "code": "KeyN",
                                                 "windowsVirtualKeyCode": 78, "nativeVirtualKeyCode": 78,
                                                 "modifiers": 2}}))
            await ws.send(json.dumps({"id": 9002, "method": "Input.dispatchKeyEvent",
                                      "params": {"type": "keyUp", "key": "n", "code": "KeyN",
                                                 "windowsVirtualKeyCode": 78, "nativeVirtualKeyCode": 78,
                                                 "modifiers": 2}}))
            await asyncio.sleep(4)
            after = await ev("JSON.stringify((window.store.getState().runtime||{}).chat)")
            print("AFTER", after)

        if len(sys.argv) > 1 and sys.argv[1] == "find":
            print("FIND", await ev(
                "JSON.stringify(Array.prototype.map.call(document.querySelectorAll('*'),"
                "function(x){var t=(x.innerText||'').trim().toLowerCase();"
                "return (x.children.length===0 && t.indexOf('eureka')>=0)?"
                "{tag:x.tagName,cls:String(x.className).slice(0,80),txt:(x.innerText||'').trim().slice(0,60)}:null;})"
                ".filter(Boolean).slice(0,40))"))
            print("TABS", await ev(
                "JSON.stringify(Array.prototype.map.call(document.querySelectorAll('[class*=agent]'),"
                "function(x){return {tag:x.tagName,cls:String(x.className).slice(0,90)}}).slice(0,40))"))

        if len(sys.argv) > 1 and sys.argv[1] == "diag":
            print("DIAG1", await ev(
                "JSON.stringify({showAssistants:window.store.getState().settings.showAssistants,"
                "agentPage:document.querySelectorAll('#agent-page').length,"
                "body:(document.body.innerText||'').slice(0,400)})"))
            await ev("window.store.dispatch({type:'settings/setShowAssistants',payload:true})")
            await asyncio.sleep(1.2)
            print("DIAG2", await ev(
                "JSON.stringify({sa:window.store.getState().settings.showAssistants,"
                "tab:document.querySelectorAll('.agents-tab').length,"
                "agentPage:document.querySelectorAll('#agent-page').length})"))

        state = await ev("JSON.stringify({href:location.href,hash:location.hash,"
                         "chat:(window.store.getState().runtime||{}).chat,"
                         "textarea:document.querySelectorAll('.inputbar textarea').length,"
                         "dom:document.querySelectorAll('.agents-tab').length})")
        print("STATE", state)


if __name__ == "__main__":
    asyncio.run(main())
