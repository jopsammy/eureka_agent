import json, urllib.request, sys

class CDP:
    def __init__(self, port=9455):
        self.port = port
        self._id = 0
        self.ws = None
    def find_page(self):
        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/json/list", timeout=6) as r:
            targets = json.load(r)
        pages = [t for t in targets if t.get("type") == "page" and ("#/agents" in (t.get("url") or "") or t.get("title") == "Eureka Agent")]
        if not pages:
            pages = [t for t in targets if t.get("type") == "page" and "5295" in (t.get("url") or "")]
        if not pages:
            pages = [t for t in targets if t.get("type") == "page"]
        if not pages:
            raise RuntimeError("no page target")
        t = pages[0]
        return t["webSocketDebuggerUrl"], t.get("url"), t.get("title")
    def connect(self):
        from websockets.sync.client import connect
        url, cur, title = self.find_page()
        self.ws = connect(url, open_timeout=10, max_size=None)
        self.cur_url, self.cur_title = cur, title
        return self
    def send(self, method, params=None):
        self._id += 1
        mid = self._id
        self.ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
        while True:
            raw = self.ws.recv(timeout=15)
            msg = json.loads(raw)
            if msg.get("id") == mid:
                if "error" in msg:
                    raise RuntimeError(f"{method} error: {msg['error']}")
                return msg.get("result", {})
    def evaluate(self, expr, await_promise=False, return_by_value=True):
        res = self.send("Runtime.evaluate", {
            "expression": expr,
            "awaitPromise": await_promise,
            "returnByValue": return_by_value,
            "userGesture": True,
        })
        if "exceptionDetails" in res:
            raise RuntimeError(json.dumps(res["exceptionDetails"], ensure_ascii=False)[:800])
        return res.get("result", {}).get("value")
    def close(self):
        try:
            if self.ws is not None:
                self.ws.close()
        except Exception:
            pass

if __name__ == "__main__":
    c = CDP().connect()
    c.send("Runtime.enable")
    c.send("Page.enable")
    print("url", c.cur_url, "title", c.cur_title)
    info = c.evaluate(r"""() => {
      const q=s=>Array.from(document.querySelectorAll(s));
      return {
        readyState: document.readyState,
        timeOrigin: performance.timeOrigin,
        testids: q('[data-testid]').slice(0,80).map(e=>({id:e.getAttribute('data-testid'),tag:e.tagName,txt:(e.innerText||'').slice(0,30)})),
        textareas: q('textarea').map(e=>({ph:e.getAttribute('placeholder'),id:e.id,cls:(e.className||'').slice(0,50)})),
        contenteditables: q('[contenteditable="true"]').map(e=>({tag:e.tagName,cls:(e.className||'').slice(0,50),ph:e.getAttribute('data-placeholder')||e.getAttribute('aria-label')})),
        buttons: q('button').slice(0,80).map(e=>({aria:e.getAttribute('aria-label'),txt:(e.innerText||'').slice(0,20),tid:e.getAttribute('data-testid')})),
        bodyText: (document.body.innerText||'').slice(0,1200)
      };
    }""")
    print(json.dumps(info, ensure_ascii=False, indent=1)[:9000])
    c.close()
