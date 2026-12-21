import sys, os, json, time, base64, datetime, re, argparse

sys.stdout.reconfigure(encoding="utf-8")

OUT = os.path.dirname(os.path.abspath(__file__))
EVID = os.path.join(OUT, "evidence.json")
STATE = os.path.join(OUT, "_state.json")
CDP_PORT = 9333
PROMPT = "请用一句话解释：为什么长程实践的 agent 需要独立治理层？"
LOGDIR = os.path.join(os.environ.get("APPDATA", ""), "EurekaAgentDev", "logs")

import urllib.request


class CDP:
    def __init__(self, port=CDP_PORT):
        self.port = port
        self._id = 0
        self.ws = None

    def find_page(self):
        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/json/list", timeout=6) as r:
            targets = json.load(r)
        pages = [t for t in targets if t.get("type") == "page" and "#/agents" in (t.get("url") or "")]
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
            raw = self.ws.recv(timeout=20)
            msg = json.loads(raw)
            if msg.get("id") == mid:
                if "error" in msg:
                    raise RuntimeError(f"{method} error: {msg['error']}")
                return msg.get("result", {})

    def evaluate(self, expr, await_promise=False):
        res = self.send("Runtime.evaluate", {
            "expression": expr, "awaitPromise": await_promise,
            "returnByValue": True, "userGesture": True,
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


STATE_JS = r"""(() => {
  const root=document.querySelector('#messages')||document.querySelector('#agent-messages-scroll');
  const asst=document.querySelectorAll('.message.message-assistant');
  const user=document.querySelectorAll('.message.message-user');
  let last=asst[asst.length-1]; let txt=last?last.innerText:'';
  let stop=null;
  document.querySelectorAll('button').forEach(b=>{
    const a=((b.getAttribute('aria-label')||'')+' '+(b.getAttribute('title')||'')).trim();
    if(/停止|终止|stop/i.test(a) && (b.offsetWidth||b.offsetHeight)) stop=a;
  });
  const ta=document.querySelector('textarea');
  return JSON.stringify({
    now: performance.now(), to: performance.timeOrigin,
    asst: asst.length, user: user.length,
    lastAsstLen: txt.length, tail: txt.slice(-40),
    rootLen: root?(root.innerText||'').length:-1, stop: stop,
    ta_val: ta? ta.value.length : null
  });
})()"""


def state(c):
    return json.loads(c.evaluate(STATE_JS))


def shot(c, name):
    try:
        r = c.send("Page.captureScreenshot", {"format": "png"})
        data = r.get("data")
        if data:
            p = os.path.join(OUT, name)
            with open(p, "wb") as f:
                f.write(base64.b64decode(data))
            return p
    except Exception as e:
        return "ERR:" + str(e)
    return None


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


def press_esc(c):
    c.send("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Escape", "code": "Escape", "windowsVirtualKeyCode": 27, "nativeVirtualKeyCode": 27})
    c.send("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Escape", "code": "Escape", "windowsVirtualKeyCode": 27, "nativeVirtualKeyCode": 27})


def click_send_fallback(c):
    js = r"""(() => {
      const ta=document.querySelector('textarea');
      let box=ta; for(let i=0;i<6&&box&&box.parentElement;i++) box=box.parentElement;
      let best=null,bestx=-1;
      if(box) box.querySelectorAll('button').forEach(b=>{
        if(!(b.offsetWidth||b.offsetHeight)) return;
        const a=(b.getAttribute('aria-label')||'')+(b.getAttribute('title')||'');
        if(/斜杠|上传|快捷|资源|IDE|面板/.test(a)) return;
        const r=b.getBoundingClientRect();
        if(r.left>bestx){bestx=r.left;best=b;}
      });
      if(best){best.click(); return JSON.stringify({ok:true,x:Math.round(bestx)});}
      return JSON.stringify({ok:false});
    })()"""
    return json.loads(c.evaluate(js))


ACTIVE_JS = r"""(() => {
  const items=Array.from(document.querySelectorAll('[data-testid^="session-item-"]'));
  const act=items.find(e=>/active|selected|current/i.test(e.className||''));
  const body=document.body.innerText||'';
  return JSON.stringify({
    activeSid: act?act.getAttribute('data-testid'):null,
    asst: document.querySelectorAll('.message.message-assistant').length,
    user: document.querySelectorAll('.message.message-user').length,
    ta: !!document.querySelector('textarea'),
    overlay: /deepseek-flash/.test(body) && /ESC 关闭/.test(body),
    to: performance.timeOrigin
  });
})()"""


def new_session(c, timeout=32.0):
    """click 添加会话; wait until active session changes AND message list is empty AND textarea present.
    New-session commit can be delayed >10s; poll up to timeout. ESC only as late fallback."""
    info = {"clicked": False, "esc_sent": False, "textarea": False, "to": None,
            "asst": None, "user": None, "overlay_seen": False, "sid_before": None,
            "sid_after": None, "switched": False, "notes": [], "wait_s": None}
    pre = json.loads(c.evaluate(ACTIVE_JS))
    info["sid_before"] = pre.get("activeSid")
    r = c.evaluate(r"""(() => {
      const btns=Array.from(document.querySelectorAll('button'));
      let b=btns.find(x=>(x.innerText||'').trim()==='添加会话');
      if(!b) b=btns.find(x=>(x.innerText||'').includes('添加会话'));
      if(!b) return JSON.stringify({ok:false,n:btns.length});
      b.click(); return JSON.stringify({ok:true,txt:(b.innerText||'').trim()});
    })()""")
    info["click"] = json.loads(r)
    info["clicked"] = bool(info["click"].get("ok"))
    t0 = time.time()
    last = None
    while time.time() - t0 < timeout:
        try:
            s = json.loads(c.evaluate(ACTIVE_JS))
        except Exception:
            time.sleep(0.3)
            continue
        last = s
        info["to"] = s["to"]
        switched = (s["activeSid"] is not None and s["activeSid"] != info["sid_before"])
        empty = (s["asst"] == 0 and s["user"] == 0)
        if switched and empty and s["ta"]:
            info.update({"switched": True, "textarea": True, "wait_s": round(time.time() - t0, 1),
                         "sid_after": s["activeSid"], "asst": s["asst"], "user": s["user"]})
            break
        # late ESC fallback if a blocking popover stalls creation and nothing switched
        if (time.time() - t0) > 8.0 and not info["esc_sent"] and not switched:
            info["esc_sent"] = True
            info["overlay_seen"] = bool(s.get("overlay"))
            press_esc(c)
        time.sleep(0.25)
    if last is not None and not info["switched"]:
        info["sid_after"] = last.get("activeSid")
        info["asst"], info["user"] = last.get("asst"), last.get("user")
        info["textarea"] = last.get("ta")
        info["wait_s"] = round(time.time() - t0, 1)
        info["notes"].append("not switched/empty within timeout")
    return info


def newest_log():
    try:
        files = [os.path.join(LOGDIR, n) for n in os.listdir(LOGDIR)
                 if n.startswith("app.2026-12-01") and n.endswith(".log")]
        if not files:
            return None
        files.sort(key=lambda p: os.path.getmtime(p))
        return files[-1]
    except Exception:
        return None


def log_mark():
    p = newest_log()
    if not p:
        return None
    try:
        return {"path": p, "size": os.path.getsize(p)}
    except Exception:
        return None


def parse_nums(txt, key):
    vals = []
    for m in re.finditer(key + r'\s*[=:]\s*"?([0-9]+(?:\.[0-9]+)?)', txt):
        try:
            vals.append(float(m.group(1)))
        except Exception:
            pass
    return vals


def read_segments(mark):
    seg = {"source": mark["path"] if mark else None,
           "beforeHookMs": [], "sendPromptMs": [], "invoke_perf": [],
           "F02R9B": [], "kernel_session_created": [], "available": False}
    if not mark:
        seg["note"] = "log not found"
        return seg
    try:
        size = os.path.getsize(mark["path"])
        with open(mark["path"], "rb") as f:
            f.seek(mark["size"])
            raw = f.read(max(0, size - mark["size"]))
        txt = raw.decode("utf-8", "replace")
        seg["bytes_new"] = len(raw)
        for line in txt.splitlines():
            if "Eureka invoke perf trace" in line:
                seg["invoke_perf"].append(line[:300])
                seg["beforeHookMs"] += parse_nums(line, "beforeHookMs")
                seg["sendPromptMs"] += parse_nums(line, "sendPromptMs")
            if "F02R9B" in line and len(seg["F02R9B"]) < 3:
                seg["F02R9B"].append(line[:300])
            if "Eureka kernel session created" in line and len(seg["kernel_session_created"]) < 3:
                seg["kernel_session_created"].append(line[:300])
        seg["available"] = bool(seg["beforeHookMs"] or seg["sendPromptMs"] or seg["F02R9B"])
        if not seg["available"]:
            seg["note"] = "no perf/F02R9B lines in new bytes"
    except Exception as e:
        seg["note"] = "read error: " + str(e)[:160]
    return seg


INSTALL_JS = r"""(() => {
  if (window.__w4) return 'already';
  const W = {seq:0, list:[]}; const M = new WeakMap(); window.__w4 = W;
  const now = () => performance.now();
  const kindOf = (el) => {
    if (!el || !el.classList || el.nodeType !== 1) return null;
    if (el.classList.contains('message-user')) return 'user';
    if (el.classList.contains('message-assistant')) return 'assistant';
    return null;
  };
  function ensure(el){
    let r = M.get(el); if (r) return r;
    const k = kindOf(el); if (!k) return null;
    const len = (el.innerText || '').length;
    r = {id:W.seq++, kind:k, firstT:now(), firstLen:len,
         firstTextT: len>0 ? now() : null, firstTextLen: len>0 ? len : null,
         maxLen:len, lastLen:len, grew:false, growEvents:0, alive:true};
    M.set(el, r); W.list.push(r); return r;
  }
  function update(el){
    const r = ensure(el); if (!r) return;
    const len = (el.innerText || '').length;
    if (len > 0 && r.firstTextT == null) { r.firstTextT = now(); r.firstTextLen = len; }
    if (len > r.maxLen) { r.grew = true; r.growEvents++; r.maxLen = len; }
    r.lastLen = len;
  }
  function scanAdded(n){
    if (!n || n.nodeType !== 1) return;
    if (kindOf(n)) update(n);
    if (n.querySelectorAll) n.querySelectorAll('.message').forEach(update);
    let anc = n.closest ? n.closest('.message') : null; if (anc) update(anc);
  }
  function markRemoved(n){
    if (!n || n.nodeType !== 1) return;
    const els=[]; if (kindOf(n)) els.push(n);
    if (n.querySelectorAll) n.querySelectorAll('.message').forEach(e=>els.push(e));
    els.forEach(e=>{ const r=M.get(e); if(r) r.alive=false; });
  }
  const obs = new MutationObserver(muts=>{
    for (const m of muts){
      if (m.type === 'childList'){
        let anc = m.target.closest ? m.target.closest('.message') : null; if (anc) update(anc);
        m.addedNodes.forEach(scanAdded);
        m.removedNodes.forEach(markRemoved);
      } else if (m.type === 'characterData'){
        let el = m.target.parentElement; while (el && !kindOf(el)) el = el.parentElement;
        if (el) update(el);
      }
    }
  });
  obs.observe(document.body, {childList:true, subtree:true, characterData:true});
  return 'installed';
})()"""

SNAP_JS = r"""(() => {
  const W = window.__w4;
  if (!W) return JSON.stringify([]);
  return JSON.stringify(W.list.map(r=>({id:r.id,kind:r.kind,firstT:r.firstT,firstLen:r.firstLen,
    firstTextT:r.firstTextT,firstTextLen:r.firstTextLen,maxLen:r.maxLen,lastLen:r.lastLen,
    grew:r.grew,growEvents:r.growEvents,alive:r.alive})));
})()"""


def install_recorder(c):
    return c.evaluate(INSTALL_JS)


def snap_list(c):
    try:
        return json.loads(c.evaluate(SNAP_JS))
    except Exception:
        return []


class TraceCounter:
    """Incrementally counts 'Eureka invoke perf trace' lines (prompt submitted)."""
    def __init__(self):
        self.path = newest_log()
        try:
            self.pos = os.path.getsize(self.path) if self.path else 0
        except Exception:
            self.pos = 0
        self.count = 0

    def poll(self):
        p = newest_log()
        if not p:
            return 0
        if p != self.path:
            self.path = p
            self.pos = 0
        try:
            sz = os.path.getsize(p)
        except Exception:
            return 0
        if sz <= self.pos:
            return 0
        try:
            with open(p, "rb") as f:
                f.seek(self.pos)
                raw = f.read(sz - self.pos)
                self.pos = sz
        except Exception:
            return 0
        n = raw.count(b"Eureka invoke perf trace")
        self.count += n
        return n


def run_turn(c, prompt, max_wait_s, tag, do_shot=False, shot_name=None,
             stall_s=20.0, confirm_s=14.0):
    t0 = time.time()
    base = state(c)
    base_to = base["to"]
    tc = TraceCounter()
    setres = set_textarea(c, prompt)
    time.sleep(0.05)
    t_send = float(c.evaluate("performance.now()"))
    press_enter(c)
    samples = []
    first_visible_shot = None
    shot_done = False
    reload_detected = False
    stall = False
    last_change = time.time()
    last_sig = None
    send_registered = False
    send_fallback_done = False
    resend_count = 0
    stream_id = None
    stream_stable = 0
    stream_last = None
    first_assistant_ms = None
    local_echo_ms = None
    first_visible_len = None
    grow_events = 0
    ta_clear_ms = None
    trace_n = 0
    trace_confirmed = False
    trace_at_s = None
    empty_response = False
    fail_reason = None
    n_users_seen = 0
    while True:
        el = time.time() - t0
        if el > max_wait_s:
            fail_reason = fail_reason or "turnwall"
            break
        try:
            s = state(c)
            recs = snap_list(c)
        except Exception as e:
            samples.append({"t": round((time.time() - t0) * 1000), "err": str(e)[:120]})
            time.sleep(0.2)
            continue
        trace_n += tc.poll()
        if not trace_confirmed and trace_n >= 1:
            trace_confirmed = True
            trace_at_s = round(el, 2)
        if abs(s["to"] - base_to) > 1:
            reload_detected = True
            break
        dt = round(s["now"] - t_send, 1)
        if ta_clear_ms is None and s.get("ta_val") == 0:
            ta_clear_ms = dt
            send_registered = True
        cand = [r for r in recs if r["firstT"] > t_send - 2]
        users = [r for r in cand if r["kind"] == "user"]
        asst_txt = [r for r in cand if r["kind"] == "assistant" and r["firstTextT"] is not None]
        n_users_seen = max(n_users_seen, len(users))
        growing = [r for r in asst_txt if r["grew"]]
        pick = min(growing, key=lambda r: r["firstTextT"]) if growing else None
        if pick is not None and pick["firstTextT"] >= t_send - 2:
            if first_assistant_ms is None:
                first_assistant_ms = round(pick["firstTextT"] - t_send, 1)
                first_visible_len = pick["firstTextLen"]
                if do_shot and not shot_done:
                    first_visible_shot = shot(c, shot_name or f"{tag}_first.png")
                    shot_done = True
            stream_id = pick["id"]
            if stream_last is not None and pick["maxLen"] == stream_last:
                stream_stable += 1
            else:
                stream_stable = 0
            stream_last = pick["maxLen"]
            grow_events = pick["growEvents"]
            u_before = [u for u in users if u["firstT"] <= pick["firstTextT"]]
        else:
            u_before = users
        if u_before and local_echo_ms is None:
            echo = max(u_before, key=lambda r: r["firstT"]) if pick is not None else min(u_before, key=lambda r: r["firstT"])
            local_echo_ms = round(echo["firstT"] - t_send, 1)
        rec = {"dt": dt, "asst": s["asst"], "user": s["user"], "lastLen": s["lastAsstLen"],
               "stop": s["stop"], "ta_val": s.get("ta_val"),
               "n_cand": len(cand), "n_user_cand": len(users), "n_asst_cand": len(asst_txt),
               "stream_maxLen": stream_last, "grow_events": grow_events,
               "trace_n": trace_n, "trace_confirmed": trace_confirmed}
        samples.append(rec)
        sig = (s["stop"], len(cand), len(users), len(asst_txt), stream_last, trace_confirmed)
        if sig != last_sig:
            last_sig = sig
            last_change = time.time()
        # resend only if the composer still holds text (Enter didn't submit)
        if (not trace_confirmed and resend_count < 2 and (time.time() - t0) > 4.0
                and (s.get("ta_val") or 0) > 0):
            set_textarea(c, prompt)
            press_enter(c)
            resend_count += 1
            rec["resend"] = resend_count
        # one fallback button click for the very first send
        if not send_registered and (time.time() - t0) > 2.5 and not send_fallback_done:
            send_fallback_done = True
            rec["fallback_click"] = click_send_fallback(c)
        # empty response: submitted (trace) but no assistant text within stall_s
        if trace_confirmed and first_assistant_ms is None and (time.time() - last_change) > stall_s:
            empty_response = True
            fail_reason = "submitted_no_assistant_events"
            samples.append({"t": round((time.time() - t0) * 1000), "empty_response": True})
            break
        # not submitted at all
        if (not trace_confirmed) and el > confirm_s and (n_users_seen > 0 or send_registered):
            fail_reason = "no_prompt_submitted_trace"
            samples.append({"t": round((time.time() - t0) * 1000), "no_trace": True})
            break
        if first_assistant_ms is not None and stream_stable >= 8 and (s["stop"] is None):
            break
        if first_assistant_ms is not None and stream_stable >= 20:
            break
        time.sleep(0.2)
    end = state(c)
    success = (first_assistant_ms is not None and not empty_response and not reload_detected)
    return {
        "tag": tag, "prompt": prompt,
        "set_textarea": setres,
        "base": {"asst": base["asst"], "user": base["user"], "to": base_to},
        "t_send_page_ms": t_send,
        "local_echo_render_ms": local_echo_ms,
        "first_assistant_visible_ms": first_assistant_ms,
        "first_visible_len": first_visible_len,
        "final_lastAsstLen": end["lastAsstLen"],
        "saw_growth": first_assistant_ms is not None,
        "grow_events": grow_events,
        "incremental": (grow_events >= 2),
        "send_registered": send_registered,
        "textarea_clear_ms": ta_clear_ms,
        "trace_confirmed": trace_confirmed,
        "trace_at_s": trace_at_s,
        "resend_count": resend_count,
        "empty_response": empty_response,
        "fail_reason": fail_reason,
        "success": success,
        "reload_detected": reload_detected,
        "stall": bool(empty_response or fail_reason in ("no_prompt_submitted_trace", "turnwall")),
        "terminal": bool(success and end["stop"] is None),
        "sample_count": len(samples),
        "samples": samples,
        "end_state": end,
        "shot": first_visible_shot,
        "elapsed_s": round(time.time() - t0, 1),
    }


def load_json(p, default):
    try:
        with open(p, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def save_json(p, obj):
    with open(p, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)


def avail_mb():
    try:
        cmd = "Get-CimInstance Win32_OperatingSystem | Select-Object -ExpandProperty FreePhysicalMemory"
        out = os.popen('powershell -NoProfile -Command "' + cmd + '"').read().strip()
        return round(int(float(out)) / 1024)
    except Exception:
        return None


def preflight(c):
    pre = json.loads(c.evaluate(r"""(() => {
      const sw=document.querySelector('[role=switch]');
      return JSON.stringify({
        ready: document.readyState, timeOrigin: performance.timeOrigin,
        href: location.href,
        eurekaSwitch: sw?sw.getAttribute('aria-checked'):null,
        textarea: !!document.querySelector('textarea'),
        messagesRoot: !!(document.querySelector('#messages')||document.querySelector('#agent-messages-scroll')),
        sessionItems: document.querySelectorAll('[data-testid^="session-item-"]').length,
        assistantMsgs: document.querySelectorAll('.message.message-assistant').length,
        userMsgs: document.querySelectorAll('.message.message-user').length
      });
    })()"""))
    try:
        h = json.load(urllib.request.urlopen('http://127.0.0.1:8770/healthz', timeout=5))['data']
        pre["bridge_kernelChannel"] = h.get("kernelChannel")
        pre["bridge_pid"] = h.get("pid")
        pre["kernelBaseUrl"] = h.get("kernelBaseUrl")
    except Exception as e:
        pre["bridge_error"] = str(e)[:160]
    return pre


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["preflight", "cold", "warm"], required=True)
    ap.add_argument("--maxwall", type=float, default=290.0)
    ap.add_argument("--turnwall", type=float, default=110.0)
    args = ap.parse_args()
    start = time.time()

    def remain():
        return args.maxwall - (time.time() - start)

    ev = load_json(EVID, {"meta": {}, "preflight": {}, "cold": [], "warm": [],
                          "segments": [], "shots": [], "phase_log": []})
    st = load_json(STATE, {"warmup_done": False, "cold_target": 5,
                           "warm_session": {"created": False, "cold_first_done": False,
                                            "turns_done": 0, "user_cold_first": None}})
    ev["meta"].update({
        "cdp_port": CDP_PORT, "prompt": PROMPT,
        "collected_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "avail_mb": avail_mb(),
    })

    c = CDP().connect()
    c.send("Runtime.enable")
    c.send("Page.enable")
    try:
        ev["meta"]["recorder"] = install_recorder(c)
    except Exception as e:
        ev["meta"]["recorder"] = "ERR:" + str(e)[:120]
    ev["meta"]["page_url"] = c.cur_url
    ev["meta"]["page_title"] = c.cur_title

    if args.mode == "preflight":
        pre = preflight(c)
        ev["preflight"] = pre
        ok = (pre.get("ready") == "complete" and pre.get("eurekaSwitch") == "true"
              and pre.get("sessionItems", 0) > 0)
        ev["preflight_ok"] = ok
        ev["meta"]["timeOrigin_preflight"] = pre.get("timeOrigin")
        save_json(EVID, ev)
        print(json.dumps({"preflight": pre, "preflight_ok": ok}, ensure_ascii=False, indent=1))
        c.close()
        return

    if args.mode == "cold":
        # optional 1 warmup (not counted)
        if not st.get("warmup_done") and remain() > 40:
            ns = new_session(c)
            if ns.get("switched"):
                time.sleep(0.6)
                seg_mark = log_mark()
                w = run_turn(c, PROMPT, min(args.turnwall, max(10, remain() - 5)), "cold_warmup", False)
                w["segments"] = read_segments(seg_mark)
                w["_warmup"] = True
                ev.setdefault("warmup", []).append(w)
                ev["phase_log"].append({"phase": "warmup", "ok": w["saw_growth"], "t": w["elapsed_s"]})
                st["warmup_done"] = True
                save_json(STATE, st)
                save_json(EVID, ev)
            else:
                ev["phase_log"].append({"phase": "warmup", "error": "no textarea", "ns": ns})
                save_json(EVID, ev)
        while len(ev["cold"]) < st.get("cold_target", 5):
            if remain() < 20:
                ev["phase_log"].append({"phase": "cold", "stop": "deadline", "collected": len(ev["cold"])})
                break
            idx = len(ev["cold"])
            ns = new_session(c)
            if not ns.get("switched"):
                ev["phase_log"].append({"phase": "cold", "index": idx, "error": "new session not switched/empty", "ns": ns})
                save_json(EVID, ev)
                break
            time.sleep(0.6)
            seg_mark = log_mark()
            t = run_turn(c, PROMPT, min(args.turnwall, max(10, remain() - 5)), f"cold_{idx}", idx == 0, "cold_first.png")
            t["segments"] = read_segments(seg_mark)
            t["new_session"] = ns
            ev["cold"].append(t)
            if t.get("shot"):
                ev["shots"].append(t["shot"])
            ev["phase_log"].append({"phase": "cold", "index": idx,
                                    "first_ms": t["first_assistant_visible_ms"],
                                    "incremental": t["incremental"], "elapsed_s": t["elapsed_s"]})
            ev["segments"].append({"phase": "cold", "index": idx, "segments": t["segments"]})
            save_json(EVID, ev)
        ev["meta"]["timeOrigin_end"] = float(c.evaluate("performance.timeOrigin"))
        save_json(EVID, ev)
        print(json.dumps({"mode": "cold", "n": len(ev["cold"]),
                          "warmup": len(ev.get("warmup", [])),
                          "phase_log": ev["phase_log"][-6:]}, ensure_ascii=False, indent=1))
        c.close()
        return

    if args.mode == "warm":
        ws = st["warm_session"]
        # create warm session + cold first turn if not yet
        if not ws.get("cold_first_done"):
            if remain() < 25:
                ev["phase_log"].append({"phase": "warm", "stop": "deadline-before-create"})
                save_json(EVID, ev)
                print(json.dumps({"mode": "warm", "error": "no budget to create"}, ensure_ascii=False))
                c.close()
                return
            ns = new_session(c)
            if not ns.get("switched"):
                ev["phase_log"].append({"phase": "warm", "error": "new session not switched/empty", "ns": ns})
                save_json(EVID, ev)
                print(json.dumps({"mode": "warm", "error": "new session not switched/empty"}, ensure_ascii=False))
                c.close()
                return
            time.sleep(0.6)
            seg_mark = log_mark()
            t = run_turn(c, PROMPT, min(args.turnwall, max(10, remain() - 5)), "warm_cold_first", False)
            t["segments"] = read_segments(seg_mark)
            t["new_session"] = ns
            t["_is_cold_first"] = True
            ev["warm"].append(t)
            ev["segments"].append({"phase": "warm", "index": 0, "segments": t["segments"]})
            ws["cold_first_done"] = True
            ws["created"] = True
            ws["sid"] = ns.get("sid_after")
            ws["turns_done"] = 0          # successful warm turns
            ws["attempts"] = 0
            save_json(STATE, st)
            save_json(EVID, ev)
        # continuity check via active session id (virtualized message counts are unreliable)
        cur0 = json.loads(c.evaluate(ACTIVE_JS))
        if ws.get("sid") and cur0.get("activeSid") != ws["sid"]:
            ev["phase_log"].append({"phase": "warm", "stop": "continuity-mismatch",
                                    "sid_now": cur0.get("activeSid"), "expected": ws.get("sid")})
            save_json(EVID, ev)
            print(json.dumps({"mode": "warm", "stop": "continuity-mismatch",
                              "sid_now": cur0.get("activeSid"), "expected": ws.get("sid")}, ensure_ascii=False))
            c.close()
            return
        TARGET = 10
        MAX_ATTEMPTS = 26
        ws.setdefault("attempts", 0)
        while ws.get("turns_done", 0) < TARGET and ws.get("attempts", 0) < MAX_ATTEMPTS:
            if remain() < 24:
                ev["phase_log"].append({"phase": "warm", "stop": "deadline",
                                        "successes": ws.get("turns_done"),
                                        "attempts": ws.get("attempts")})
                break
            ws["attempts"] += 1
            aidx = ws["attempts"]
            succ = ws.get("turns_done", 0)
            do_shot = (succ == 0)
            time.sleep(1.5)
            seg_mark = log_mark()
            t = run_turn(c, PROMPT, min(args.turnwall, max(14, remain() - 6)),
                         f"warm_t{aidx}", do_shot, "warm_first.png", stall_s=22.0)
            t["segments"] = read_segments(seg_mark)
            t["attempt_index"] = aidx
            t["warm_success_index"] = (succ + 1) if t.get("success") else None
            ev["warm"].append(t)
            if t.get("shot"):
                ev["shots"].append(t["shot"])
            if t.get("success"):
                ws["turns_done"] = succ + 1
            ev["phase_log"].append({"phase": "warm", "attempt": aidx,
                                    "success": bool(t.get("success")),
                                    "succ_n": ws.get("turns_done"),
                                    "first_ms": t["first_assistant_visible_ms"],
                                    "trace": t.get("trace_confirmed"),
                                    "empty": t.get("empty_response"),
                                    "fail": t.get("fail_reason"),
                                    "elapsed_s": t["elapsed_s"]})
            ev["segments"].append({"phase": "warm", "attempt": aidx, "segments": t["segments"]})
            save_json(STATE, st)
            save_json(EVID, ev)
        ev["meta"]["timeOrigin_end"] = float(c.evaluate("performance.timeOrigin"))
        save_json(EVID, ev)
        print(json.dumps({"mode": "warm", "successes": ws.get("turns_done"),
                          "attempts": ws.get("attempts"),
                          "total_warm_entries": len(ev["warm"]),
                          "phase_log": ev["phase_log"][-6:]}, ensure_ascii=False, indent=1))
        c.close()
        return


if __name__ == "__main__":
    main()
