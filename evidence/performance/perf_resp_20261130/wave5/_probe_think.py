"""Wave-5 CDP real-machine probe: thinking-first / answer-first latency.

Measures, per turn (t_send = right before Enter):
  - thinking_first_ms: first poll where the (new) assistant message exposes a
    `.message-thought-container` (ThinkingBlock rendered)
  - answer_first_ms: first poll where the new assistant message has visible
    main-text markdown content (>=1 non-space char outside thinking)
  - incremental: number of distinct visible-length growth steps for thinking
  - raw timeline saved for evidence

Also records the SAME-口径 DOM anchors so before/after are comparable.
Read-only against the running dev (does not touch product code).
"""
import sys, os, json, time, argparse, urllib.request

sys.path.insert(0, r"D:\eureka_agent\test_reports\perf_resp_20261130\wave3\gui")
from _cdp import CDP

PROMPTS = [
    "用一个日常生活的比喻说明为什么需要独立的裁判，两句话。",
    "举例说明提示词规则和物理闸门的区别，两三句。",
    "为什么长任务需要检查点？一句话回答。",
    "简述独立审查比自我检查可靠的核心原因。两三句。",
    "解释提交-验证-接受为什么优于单轮自评。两三句。",
    "长任务里检查点为什么必须可独立确认？一句话。",
    "用球场裁判类比说明独立治理层。两句。",
    "说明 token 记账为何要以核为真相源。一句。",
]


SETUP = r"""(() => {
  if (window.__w5_ready) return 'already';
  window.__w5_ready = true;
  window.__w5_sse = []; window.__w5_bus = [];
  try {
    window.api.agentSessionStream.onChunk((ev) => {
      try { if (ev && ev.type === 'chunk' && ev.chunk) window.__w5_bus.push({ t: performance.now(), ct: ev.chunk.type }); } catch(e) {}
    });
  } catch(e) {}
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


def connect_agents():
    d = json.load(urllib.request.urlopen("http://127.0.0.1:9333/json/list", timeout=6))
    pages = [t for t in d if t.get("type") == "page" and "127.0.0.1:5173" in (t.get("url") or "") and "#/agents" in (t.get("url") or "")]
    if not pages:
        raise RuntimeError("no 5173 #/agents target: " + str([(t.get("type"), t.get("url")) for t in d]))
    from websockets.sync.client import connect as wsconnect
    c = CDP(port=9333)
    c.ws = wsconnect(pages[0]["webSocketDebuggerUrl"], open_timeout=10, max_size=None)
    c.cur_url = pages[0].get("url")
    c.send("Runtime.enable"); c.send("Page.enable")
    return c


SNAP_JS = r"""(() => {
  const asst = Array.from(document.querySelectorAll('.message.message-assistant'));
  const last = asst[asst.length-1] || null;
  const q = (root, s) => root ? root.querySelectorAll(s).length : 0;
  // thinking containers in the whole doc (catches the active/new one); also last msg scope
  const thinkAll = document.querySelectorAll('.message-thought-container').length;
  const thinkLast = last ? last.querySelectorAll('.message-thought-container').length : 0;
  let mainLen = 0;
  if (last) {
    // main text markdown: Nodes NOT inside a thought container
    const clones = [];
    last.querySelectorAll('.markdown, .markdown-body, [class*="markdown"]').forEach(e => {
      if (!e.closest('.message-thought-container')) clones.push((e.innerText||'').trim().length);
    });
    mainLen = clones.length ? Math.max(...clones) : 0;
    if (!mainLen) {
      // fallback: remove thought subtree then count
      const c2 = last.cloneNode(true);
      c2.querySelectorAll('.message-thought-container').forEach(e=>e.remove());
      mainLen = (c2.innerText||'').trim().length;
    }
  }
  return JSON.stringify({
    now: performance.now(), to: performance.timeOrigin,
    asstN: asst.length,
    thinkAll, thinkLast,
    lastLen: last ? (last.innerText||'').length : 0,
    mainLen
  });
})()"""


def snap(c):
    return json.loads(c.evaluate(SNAP_JS))


def active_user_count(c):
    return int(c.evaluate("document.querySelectorAll('.message.message-user').length"))


def set_textarea(c, text):
    js = r"""(() => {
      const el=document.querySelector('textarea');
      if(!el) return JSON.stringify({ok:false,err:'no textarea'});
      el.focus();
      const d=Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value');
      d.set.call(el, %s);
      el.dispatchEvent(new Event('input',{bubbles:true}));
      el.dispatchEvent(new Event('change',{bubbles:true}));
      return JSON.stringify({ok:true, vlen: el.value.length});
    })()""" % json.dumps(text)
    return json.loads(c.evaluate(js))


def press_enter(c):
    c.send("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13, "text": "\r", "unmodifiedText": "\r"})
    c.send("Input.dispatchKeyEvent", {"type": "char", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13, "text": "\r", "unmodifiedText": "\r"})
    c.send("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13})


def click_send(c):
    js = r"""(() => { const i=document.querySelector('[aria-label="发送"]'); if(!i) return 'none'; const b=i.closest('button')||i; b.click(); return 'clicked'; })()"""
    try:
        return c.evaluate(js)
    except Exception as e:
        return "ERR:" + str(e)[:80]


NEW_SESSION_JS = r"""(() => {
  const btns=Array.from(document.querySelectorAll('button'));
  let b=btns.find(x=>(x.innerText||'').trim()==='添加会话') || btns.find(x=>(x.innerText||'').includes('添加会话'));
  if(!b) return 'nobtn';
  b.click(); return 'clicked';
})()"""


def esc(c):
    for t in ("keyDown", "keyUp"):
        c.send("Input.dispatchKeyEvent", {"type": t, "key": "Escape", "code": "Escape", "windowsVirtualKeyCode": 27})


def new_session(c):
    pre = snap(c)
    r = c.evaluate(NEW_SESSION_JS)
    time.sleep(1.2)
    esc(c)
    time.sleep(0.3)
    return {"click": r, "asstN_before": pre["asstN"]}


def install_tee(c):
    try:
        return c.evaluate(SETUP)
    except Exception as e:
        return "ERR:" + str(e)[:80]


def send_and_measure(c, prompt, max_s=20.0, poll_s=0.12):
    base = snap(c)
    users0 = active_user_count(c)
    # clear per-turn tee buffers (best-effort)
    try:
        c.evaluate("window.__w5_sse=[]; window.__w5_bus=[]")
    except Exception:
        pass
    st = set_textarea(c, prompt)
    time.sleep(0.05)
    # t0 = immediately before the submit action (click send is the reliable submit)
    t0 = snap(c)["now"]
    click_send(c)
    submitted = False
    tstart = time.time()
    while time.time() - tstart < 2.5:
        try:
            if active_user_count(c) > users0:
                submitted = True
                break
        except Exception:
            pass
        time.sleep(0.1)
    if not submitted:
        press_enter(c)
        time.sleep(0.3)
        try:
            if active_user_count(c) > users0:
                submitted = True
        except Exception:
            pass

    timeline = []
    first_think = None
    first_answer = None
    think_steps = 0
    last_think_sig = None
    tstart = time.time()
    stable = 0
    last_mainlen = -1
    first_answer_wall = None
    while time.time() - tstart < max_s:
        try:
            s = snap(c)
        except Exception as e:
            timeline.append({"dt_ms": round((time.time() - tstart) * 1000), "err": str(e)[:50]})
            time.sleep(poll_s)
            continue
        dt = round(s["now"] - t0)
        new_think = s["thinkAll"] > base["thinkAll"] or s["thinkLast"] > base["thinkLast"]
        new_asst = s["asstN"] > base["asstN"]
        if first_think is None and (new_think or (new_asst and s["thinkLast"] > 0)):
            first_think = dt
        if first_answer is None and s["mainLen"] > 0 and (new_asst or s["mainLen"] != last_mainlen):
            first_answer = dt
        sig = (s["thinkAll"], s["thinkLast"], s["lastLen"], s["mainLen"])
        if sig != last_think_sig:
            think_steps += 1
            last_think_sig = sig
        timeline.append({"dt": dt, "asstN": s["asstN"], "thinkAll": s["thinkAll"], "thinkLast": s["thinkLast"], "lastLen": s["lastLen"], "mainLen": s["mainLen"]})
        # completion heuristic: once answer appeared, give 1.5s to settle then stop
        if first_answer is not None and first_answer_wall is None:
            first_answer_wall = time.time()
        if first_answer_wall is not None and (time.time() - first_answer_wall) > 1.5:
            break
        last_mainlen = s["mainLen"]
        time.sleep(poll_s)
    try:
        sse = json.loads(c.evaluate("JSON.stringify(window.__w5_sse||[])"))
    except Exception:
        sse = []
    sse_first = {}
    sse_hist = {}
    for e in sse:
        et = e.get("type")
        sse_hist[et] = sse_hist.get(et, 0) + 1
        if et not in sse_first:
            sse_first[et] = round(e["t"] - t0)
    return {
        "prompt": prompt,
        "submitted": submitted,
        "set": st,
        "first_think_ms": first_think,
        "first_answer_ms": first_answer,
        "sig_steps": think_steps,
        "base": base,
        "tail": timeline[-6:],
        "n_samples": len(timeline),
        "sse_first_ms_rel_send": sse_first,
        "sse_hist": sse_hist,
    }


SEND_READY_JS = r"""(() => {
  const send = document.querySelector('[aria-label="发送"]');
  const stop = document.querySelector('[aria-label="停止"]') || document.querySelector('[aria-label="暂停"]');
  const ta = document.querySelector('textarea');
  return JSON.stringify({ send: !!send, stop: !!stop, taEmpty: ta ? ta.value === '' : false, ta: !!ta });
})()"""


def wait_idle(c, max_s=30.0):
    """Wait until the turn truly finished: send icon present (not stop) + textarea empty.
    This is the reliable composer-ready signal (the fragile mainLen-stable heuristic let
    warm turns be sent while the previous answer was still streaming => stop-button click)."""
    tstart = time.time()
    while time.time() - tstart < max_s:
        try:
            st = json.loads(c.evaluate(SEND_READY_JS))
        except Exception:
            time.sleep(0.3)
            continue
        if st.get("send") and not st.get("stop") and st.get("ta") and st.get("taEmpty"):
            # require it stays ready for ~0.6s (avoid mid-transition)
            time.sleep(0.6)
            try:
                st2 = json.loads(c.evaluate(SEND_READY_JS))
            except Exception:
                st2 = {}
            if st2.get("send") and not st2.get("stop") and st2.get("taEmpty"):
                return True
        time.sleep(0.25)
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["cold", "warm", "coldsingle"], default="cold")
    ap.add_argument("--n", type=int, default=3)
    ap.add_argument("--out", required=True)
    ap.add_argument("--max-s", type=float, default=20.0)
    args = ap.parse_args()

    c = connect_agents()
    print("tee:", install_tee(c), file=sys.stderr)
    results = {"mode": args.mode, "n": args.n, "turns": []}
    try:
        if args.mode == "cold":
            for i in range(args.n):
                ns = new_session(c)
                res = send_and_measure(c, PROMPTS[i % len(PROMPTS)], max_s=args.max_s)
                res["new_session"] = ns
                res["idx"] = i
                results["turns"].append(res)
                wait_idle(c, 6)
        elif args.mode == "warm":
            ns = new_session(c)
            first = send_and_measure(c, PROMPTS[0], max_s=args.max_s)
            first["idx"] = "warm-0(cold-first)"
            results["turns"].append(first)
            wait_idle(c, 25)
            for i in range(1, args.n):
                res = send_and_measure(c, PROMPTS[i % len(PROMPTS)], max_s=args.max_s)
                res["idx"] = i
                results["turns"].append(res)
                wait_idle(c, 25)
        else:
            ns = new_session(c)
            res = send_and_measure(c, PROMPTS[0], max_s=args.max_s)
            res["new_session"] = ns
            results["turns"].append(res)
    finally:
        c.close()

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=1)

    th = [t["first_think_ms"] for t in results["turns"] if t.get("first_think_ms") is not None]
    an = [t["first_answer_ms"] for t in results["turns"] if t.get("first_answer_ms") is not None]
    def pct(a, p):
        if not a:
            return None
        a2 = sorted(a)
        k = min(len(a2) - 1, max(0, int(round((p/100.0)*(len(a2)-1)))))
        return a2[k]
    def col(key):
        return [t.get("sse_first_ms_rel_send", {}).get(key) for t in results["turns"] if t.get("sse_first_ms_rel_send", {}).get(key) is not None]
    rs = col("reasoning-start"); rd = col("reasoning-delta"); ts = col("text-start")
    print(json.dumps({
        "mode": args.mode, "turns": len(results["turns"]),
        "first_think_n": len(th), "first_think_p50": pct(th, 50), "first_think_p95": pct(th, 95),
        "first_answer_n": len(an), "first_answer_p50": pct(an, 50), "first_answer_p95": pct(an, 95),
        "sse_reasoning_start_p50": pct(rs, 50), "sse_reasoning_start_p95": pct(rs, 95), "sse_reasoning_start_n": len(rs),
        "sse_reasoning_delta_p50": pct(rd, 50),
        "sse_text_start_p50": pct(ts, 50), "sse_text_start_p95": pct(ts, 95),
        "submitted": [t.get("submitted") for t in results["turns"]],
        "first_think": th, "first_answer": an,
    }, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
