# -*- coding: utf-8 -*-
"""f25 P lane H3 channel B — CDP helpers + preflight (dev offset 22)."""
import asyncio
import datetime
import io
import json
import os
import urllib.request

import websockets

BASE = os.path.dirname(os.path.abspath(__file__))
CDP = "http://127.0.0.1:9355"
VITE_PORT = 5195


async def cdp_eval(expr, timeout=30):
    tabs = json.loads(urllib.request.urlopen(CDP + "/json", timeout=5).read())
    page = [t for t in tabs if t.get("type") == "page" and str(VITE_PORT) in t.get("url", "")]
    if not page:
        raise RuntimeError("target page not found at CDP %s" % CDP)
    async with websockets.connect(page[0]["webSocketDebuggerUrl"], max_size=40 * 1024 * 1024) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.evaluate",
                                  "params": {"expression": expr, "awaitPromise": True,
                                             "returnByValue": True}}))
        while True:
            msg = json.loads(await ws.recv())
            if msg.get("id") == 1:
                res = msg["result"]
                if "exceptionDetails" in res:
                    raise RuntimeError(json.dumps(res["exceptionDetails"], ensure_ascii=False)[:800])
                return res["result"].get("value")


PREFLIGHT = r"""(() => {
  const st = (() => { try { return window.store.getState(); } catch (e) { return null; } })();
  const llm = st && st.llm ? st.llm : {};
  const provs = (llm.providers || []).map(p => ({
    id: p.id, name: p.name, enabled: !!p.enabled,
    hasKey: !!(p.apiKey && String(p.apiKey).length > 0),
    models: (p.models || []).length
  }));
  const agents = (st && st.agents && st.agents.agents) || [];
  const activeAgentId = st && st.agents ? st.agents.activeAgentId : undefined;
  return JSON.stringify({
    href: location.href,
    timeOrigin: performance.timeOrigin,
    readyState: document.readyState,
    alignCount: document.querySelectorAll('[data-f25-align-entry]').length,
    planCount: document.querySelectorAll('[data-f25-plan-entry]').length,
    textareaCount: document.querySelectorAll('.inputbar textarea').length,
    providers: provs,
    defaultModel: llm.defaultModel || null,
    agentIds: agents.map(a => a.id),
    agentNames: agents.map(a => a.name),
    activeAgentId: activeAgentId === undefined ? null : activeAgentId,
    sessionId: window.location.hash
  });
})()"""


def main():
    stamp = datetime.datetime.now().isoformat(timespec="seconds")
    raw = asyncio.run(cdp_eval(PREFLIGHT))
    data = json.loads(raw) if isinstance(raw, str) else raw
    data["generated_at"] = stamp
    out = os.path.join(BASE, "h3_preflight.json")
    with io.open(out, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(json.dumps({k: data.get(k) for k in ("href", "timeOrigin", "alignCount",
                                               "textareaCount", "defaultModel",
                                               "activeAgentId")}, ensure_ascii=False))
    print("providers:", json.dumps(data.get("providers"), ensure_ascii=False))
    print("agents:", json.dumps(data.get("agentIds"), ensure_ascii=False))
    usable = [p for p in data.get("providers") or [] if p.get("enabled") and p.get("hasKey") and p.get("models")]
    print("usable_providers:", len(usable))


if __name__ == "__main__":
    main()
