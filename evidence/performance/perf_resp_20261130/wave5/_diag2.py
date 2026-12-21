"""Wave-5 read-only diagnostic v2: tee BOTH transport paths (SSE fetch + bus IPC),
send on the current active session, verify submit, correlate DOM thinking.

No product code change. Answers upstream(main/SSE/bus) vs renderer(block/render).
"""
import sys, os, json, time, urllib.request
sys.path.insert(0, r"D:\eureka_agent\test_reports\perf_resp_20261130\wave3\gui")
from _cdp import CDP

SETUP = r"""(() => {
  if (window.__w5_ready) return 'already';
  window.__w5_ready = true;
  window.__w5_sse = [];
  window.__w5_bus = [];
  window.__w5_t0 = performance.now();
  // bus path tee (adds an additional ipc listener; product listener unaffected)
  try {
    window.api.agentSessionStream.onChunk((ev) => {
      try {
        if (ev && ev.type === 'chunk' && ev.chunk) {
          window.__w5_bus.push({ t: performance.now(), ct: ev.chunk.type, raw: ev.chunk.rawValue ? ev.chunk.rawValue.type : undefined, sid: ev.sessionId });
        } else if (ev) {
          window.__w5_bus.push({ t: performance.now(), ct: 'EVT:' + ev.type, sid: ev.sessionId });
        }
      } catch(e) {}
    });
  } catch(e) {}
  // SSE fetch tee
  const orig = window.fetch;
  window.fetch = async function(...args) {
    const resp = await orig.apply(this, args);
    try {
      const u = (typeof args[0] === 'string') ? args[0] : (args[0] && args[0].url) || '';
      if (u.includes('/messages')) {
        const clone = resp.clone();
        (async () => {
          const rd = clone.body.getReader(); const dec = new TextDecoder(); let buf = '';
          while (true) {
            const { value, done } = await rd.read(); if (done) break;
            buf += dec.decode(value, { stream: true }); let i;
            while ((i = buf.indexOf('\n\n')) >= 0) {
              const ev = buf.slice(0, i); buf = buf.slice(i + 2);
              const m = ev.match(/data:\s*(.*)/); if (!m) continue;
              const payload = m[1].trim();
              if (payload === '[DONE]') { window.__w5_sse.push({ t: performance.now(), type: '[DONE]' }); continue; }
              try { const j = JSON.parse(payload); window.__w5_sse.push({ t: performance.now(), type: j.type, len: (j.text||j.textDelta||'').length }); } catch(e) {}
            }
          }
        })().catch(()=>{});
      }
    } catch(e) {}
    return resp;
  };
  return 'ok';
})()"""

SNAP = r"""(() => {
  const asst = Array.from(document.querySelectorAll('.message.message-assistant'));
  const last = asst[asst.length-1] || null;
  const c2 = last ? last.cloneNode(true) : null;
  let mainLen = 0;
  if (c2) { c2.querySelectorAll('.message-thought-container').forEach(e=>e.remove()); mainLen = (c2.innerText||'').trim().length; }
  return JSON.stringify({ now: performance.now(), userN: document.querySelectorAll('.message.message-user').length,
    asstN: asst.length, thinkAll: document.querySelectorAll('.message-thought-container').length,
    lastLen: last ? (last.innerText||'').length : 0, mainLen,
    err: /无法连接|fetch failed|检查网络|已按中断结算/.test(document.body.innerText||'') });
})()"""


def connect():
    d = json.load(urllib.request.urlopen("http://127.0.0.1:9333/json/list", timeout=6))
    p = [t for t in d if t.get("type") == "page" and "127.0.0.1:5173" in (t.get("url") or "") and "#/agents" in (t.get("url") or "")][0]
    from websockets.sync.client import connect as wsc
    c = CDP(port=9333); c.ws = wsc(p["webSocketDebuggerUrl"], open_timeout=10, max_size=None)
    c.send("Runtime.enable"); c.send("Page.enable")
    return c


def set_ta(c, text):
    js = r"""(() => {const el=document.querySelector('textarea');if(!el)return 'no';el.focus();const d=Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value');d.set.call(el,%s);el.dispatchEvent(new Event('input',{bubbles:true}));el.dispatchEvent(new Event('change',{bubbles:true}));return el.value.length;})()""" % json.dumps(text)
    return c.evaluate(js)


def enter(c):
    c.send("Input.dispatchKeyEvent", {"type":"keyDown","key":"Enter","code":"Enter","windowsVirtualKeyCode":13,"nativeVirtualKeyCode":13,"text":"\r","unmodifiedText":"\r"})
    c.send("Input.dispatchKeyEvent", {"type":"char","key":"Enter","code":"Enter","windowsVirtualKeyCode":13,"text":"\r","unmodifiedText":"\r"})
    c.send("Input.dispatchKeyEvent", {"type":"keyUp","key":"Enter","code":"Enter","windowsVirtualKeyCode":13,"nativeVirtualKeyCode":13})


def main():
    c = connect()
    try:
        print("setup", c.evaluate(SETUP))
        base = json.loads(c.evaluate(SNAP))
        print("base", base)
        print("set", set_ta(c, "用一个日常生活的比喻说明为什么需要独立的裁判，两句话。"))
        time.sleep(0.1)
        enter(c)
        submitted = False
        tstart = time.time()
        while time.time() - tstart < 3:
            s = json.loads(c.evaluate(SNAP))
            if s["userN"] > base["userN"]:
                submitted = True; break
            time.sleep(0.1)
        if not submitted:
            print("enter failed; clicking send")
            c.evaluate(r"""(()=>{const i=document.querySelector('[aria-label="发送"]'); if(i){(i.closest('button')||i).click();return 'clicked'}return 'none'})()""")
            time.sleep(0.5)
            s = json.loads(c.evaluate(SNAP))
            submitted = s["userN"] > base["userN"]
        print("submitted", submitted)
        timeline = []
        tstart = time.time()
        while time.time() - tstart < 14:
            try: s = json.loads(c.evaluate(SNAP))
            except Exception: time.sleep(0.2); continue
            timeline.append({"dt": round(s["now"] - base["now"]), **{k: s[k] for k in ("userN","asstN","thinkAll","lastLen","mainLen","err")}})
            if s["mainLen"] > 0 and len(timeline) > 5:
                # keep a bit
                pass
            time.sleep(0.15)
        sse = json.loads(c.evaluate("JSON.stringify(window.__w5_sse||[])"))
        bus = json.loads(c.evaluate("JSON.stringify(window.__w5_bus||[])"))
        out = {"base": base, "submitted": submitted, "timeline": timeline, "sse": sse, "bus": bus}
        outp = r"D:\eureka_agent\test_reports\perf_resp_20261130\wave5\after_diag\diag2.json"
        os.makedirs(os.path.dirname(outp), exist_ok=True)
        json.dump(out, open(outp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        # report
        base_now = base["now"]
        def hist(rows, key, relbase):
            h = {}; first = {}
            for r in rows:
                k = r.get(key); h[k] = h.get(k, 0) + 1
                if k not in first: first[k] = round(r["t"] - relbase)
            return h, first
        print("SSE hist/first:", json.dumps(hist(sse, "type", base_now), ensure_ascii=False))
        print("BUS hist/first:", json.dumps(hist(bus, "ct", base_now), ensure_ascii=False))
        ft = next((x["dt"] for x in timeline if x["thinkAll"] > 0), None)
        fa = next((x["dt"] for x in timeline if x["mainLen"] > 0), None)
        print("first_think_dom", ft, "first_answer_dom", fa)
        print("tail", timeline[-4:])
        print("saved", outp)
    finally:
        c.close()


if __name__ == "__main__":
    main()
