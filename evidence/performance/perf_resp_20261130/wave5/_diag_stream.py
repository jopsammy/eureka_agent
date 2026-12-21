"""Wave-5 read-only diagnostic: does reasoning-delta reach the renderer SSE?

Installs a fetch() tee in the page to record every SSE chunk type + timestamp
(no product code change). Then sends one prompt and correlates with DOM
thinking-container appearance. Answers: upstream (main/SSE) vs renderer (block/render).
"""
import sys, os, json, time, urllib.request
sys.path.insert(0, r"D:\eureka_agent\test_reports\perf_resp_20261130\wave3\gui")
from _cdp import CDP

PATCH = r"""(() => {
  if (window.__eureka_sse) return 'already';
  window.__eureka_sse = [];
  const orig = window.fetch;
  window.fetch = async function(...args) {
    const resp = await orig.apply(this, args);
    try {
      const u = (typeof args[0] === 'string') ? args[0] : (args[0] && args[0].url) || '';
      if (u.includes('/messages')) {
        const clone = resp.clone();
        (async () => {
          const rd = clone.body.getReader();
          const dec = new TextDecoder();
          let buf = '';
          while (true) {
            const { value, done } = await rd.read();
            if (done) break;
            buf += dec.decode(value, { stream: true });
            let i;
            while ((i = buf.indexOf('\n\n')) >= 0) {
              const ev = buf.slice(0, i); buf = buf.slice(i + 2);
              const m = ev.match(/data:\s*(.*)/);
              if (!m) continue;
              const payload = m[1].trim();
              if (payload === '[DONE]') { window.__eureka_sse.push({ t: performance.now(), type: '[DONE]' }); continue; }
              try { const j = JSON.parse(payload); window.__eureka_sse.push({ t: performance.now(), type: j.type, len: (j.text||j.textDelta||'').length }); } catch(e) {}
            }
          }
        })().catch(()=>{});
      }
    } catch(e) {}
    return resp;
  };
  return 'patched';
})()"""

SNAP = r"""(() => {
  const asst = Array.from(document.querySelectorAll('.message.message-assistant'));
  const last = asst[asst.length-1] || null;
  const c2 = last ? last.cloneNode(true) : null;
  let mainLen = 0;
  if (c2) { c2.querySelectorAll('.message-thought-container').forEach(e=>e.remove()); mainLen = (c2.innerText||'').trim().length; }
  return JSON.stringify({
    now: performance.now(), asstN: asst.length,
    thinkAll: document.querySelectorAll('.message-thought-container').length,
    lastLen: last ? (last.innerText||'').length : 0,
    mainLen,
    hasThinkWord: /思考|Thinking/.test(last ? (last.innerText||'') : ''),
    lastHTMLHead: last ? (last.innerHTML||'').slice(0,160) : ''
  });
})()"""


def connect():
    d = json.load(urllib.request.urlopen("http://127.0.0.1:9333/json/list", timeout=6))
    pages = [t for t in d if t.get("type") == "page" and "127.0.0.1:5173" in (t.get("url") or "") and "#/agents" in (t.get("url") or "")]
    from websockets.sync.client import connect as wsc
    c = CDP(port=9333); c.ws = wsc(pages[0]["webSocketDebuggerUrl"], open_timeout=10, max_size=None)
    c.send("Runtime.enable"); c.send("Page.enable")
    return c


def set_ta(c, text):
    js = r"""(() => {const el=document.querySelector('textarea');if(!el)return 'no';el.focus();const d=Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value');d.set.call(el,%s);el.dispatchEvent(new Event('input',{bubbles:true}));return el.value.length;})()""" % json.dumps(text)
    return c.evaluate(js)


def enter(c):
    c.send("Input.dispatchKeyEvent", {"type":"keyDown","key":"Enter","code":"Enter","windowsVirtualKeyCode":13,"nativeVirtualKeyCode":13,"text":"\r","unmodifiedText":"\r"})
    c.send("Input.dispatchKeyEvent", {"type":"char","key":"Enter","code":"Enter","windowsVirtualKeyCode":13,"text":"\r","unmodifiedText":"\r"})
    c.send("Input.dispatchKeyEvent", {"type":"keyUp","key":"Enter","code":"Enter","windowsVirtualKeyCode":13,"nativeVirtualKeyCode":13})


def main():
    c = connect()
    out = {}
    try:
        print("patch", c.evaluate(PATCH))
        # new session
        c.evaluate(r"""(()=>{const b=Array.from(document.querySelectorAll('button')).find(x=>(x.innerText||'').trim()==='添加会话');if(b)b.click();})()""")
        time.sleep(1.2)
        for t in ("keyDown","keyUp"):
            c.send("Input.dispatchKeyEvent", {"type":t,"key":"Escape","code":"Escape","windowsVirtualKeyCode":27})
        time.sleep(0.3)
        base = json.loads(c.evaluate(SNAP))
        set_ta(c, "用一个日常生活的比喻说明为什么需要独立的裁判，两句话。")
        time.sleep(0.08)
        t0 = json.loads(c.evaluate(SNAP))["now"]
        c.evaluate("window.__eureka_mark = performance.now()")
        enter(c)
        timeline = []
        tstart = time.time()
        while time.time() - tstart < 13:
            try:
                s = json.loads(c.evaluate(SNAP))
            except Exception as e:
                time.sleep(0.15); continue
            dt = round(s["now"] - t0)
            timeline.append({"dt": dt, "asstN": s["asstN"], "thinkAll": s["thinkAll"], "mainLen": s["mainLen"], "hasThinkWord": s["hasThinkWord"]})
            if dt > 12000: break
            time.sleep(0.15)
        sse = c.evaluate("JSON.stringify(window.__eureka_sse||[])")
        sse = json.loads(sse)
        out["base"] = base
        out["sse"] = sse
        out["timeline"] = timeline
    finally:
        c.close()
    outp = r"D:\eureka_agent\test_reports\perf_resp_20261130\wave5\after_diag\diag_stream.json"
    os.makedirs(os.path.dirname(outp), exist_ok=True)
    json.dump(out, open(outp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # report
    t0mark = None
    # derive t0 from base.now and first sse t later; sse t and snap now share performance clock
    if sse:
        t_base = base["now"]
        hist = {}
        for e in sse:
            hist[e["type"]] = hist.get(e["type"], 0) + 1
        firsts = {}
        for e in sse:
            if e["type"] not in firsts:
                firsts[e["type"]] = round(e["t"] - t_base)
        print(json.dumps({"sse_types": hist, "sse_first_ms_rel_base": firsts}, ensure_ascii=False, indent=1))
    ft = next((x["dt"] for x in timeline if x["thinkAll"] > 0), None)
    fa = next((x["dt"] for x in timeline if x["mainLen"] > 0), None)
    print(json.dumps({"first_think_dom": ft, "first_answer_dom": fa, "timeline_tail": timeline[-5:]}, ensure_ascii=False, indent=1))
    print("saved", outp)


if __name__ == "__main__":
    main()
