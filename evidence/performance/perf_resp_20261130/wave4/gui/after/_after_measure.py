import sys, os, json, time, base64, datetime, re, argparse
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"D:\eureka_agent\test_reports\perf_resp_20261130\wave3\gui")
from _cdp import CDP

OUT = os.path.dirname(os.path.abspath(__file__))
EVID = os.path.join(OUT, "evidence.json")
STATE = os.path.join(OUT, "_state.json")
CDP_PORT = 9333
LOGDIR = os.path.join(os.environ.get("APPDATA", ""), "EurekaAgentDev", "logs")

PROMPTS = [
    "用一个生活类比说明独立裁判为何比自我检查可靠。两三句。",
    "为什么长程 agent 需要独立治理层？一句话。",
    "举一个具体例子：提示词里的规则和物理闸门的区别。三句话内。",
    "简述 token 记账为什么要以核为真相源。一句话。",
    "解释「提交-验证-接受」为什么优于单轮自评。两三句。",
    "在长任务里，检查点为什么必须可独立确认？一句话。",
]

ERRKEY = ["无法连接", "fetch failed", "前往设置", "已按中断结算", "收到终态", "检查网络或代理设置"]


def connect_agents():
    """Connect strictly to the offset-0 agents page (vite 5173), avoiding any stray target."""
    import urllib.request
    from websockets.sync.client import connect as wsconnect
    d = json.load(urllib.request.urlopen(f"http://127.0.0.1:{CDP_PORT}/json/list", timeout=6))
    pages = [t for t in d if t.get("type") == "page" and "127.0.0.1:5173" in (t.get("url") or "")
             and "#/agents" in (t.get("url") or "")]
    if not pages:
        raise RuntimeError("no 5173 #/agents page target; targets=" +
                           str([(t.get("type"), t.get("url")) for t in d]))
    t = pages[0]
    c = CDP(port=CDP_PORT)
    c.ws = wsconnect(t["webSocketDebuggerUrl"], open_timeout=10, max_size=None)
    c.cur_url = t.get("url"); c.cur_title = t.get("title")
    c.send("Runtime.enable"); c.send("Page.enable")
    href = c.evaluate("location.href")
    if "127.0.0.1:5173" not in href:
        raise RuntimeError("connected target href mismatch: " + str(href))
    return c


def shot(c, name):
    try:
        r = c.send("Page.captureScreenshot", {"format": "png", "fromSurface": True})
        data = r.get("data")
        if data:
            p = os.path.join(OUT, name)
            open(p, "wb").write(base64.b64decode(data))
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
    try:
        return json.loads(c.evaluate(js))
    except Exception as e:
        return {"ok": False, "err": str(e)[:120]}


def press_enter(c):
    c.send("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13, "text": "\r", "unmodifiedText": "\r"})
    c.send("Input.dispatchKeyEvent", {"type": "char", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13, "text": "\r", "unmodifiedText": "\r"})
    c.send("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13})


def press_esc(c):
    c.send("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Escape", "code": "Escape", "windowsVirtualKeyCode": 27, "nativeVirtualKeyCode": 27})
    c.send("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Escape", "code": "Escape", "windowsVirtualKeyCode": 27})


def click_send(c):
    js = r"""(() => {
      const i=document.querySelector('[aria-label="发送"]');
      if(!i) return JSON.stringify({ok:false,err:'no send icon'});
      const btn=i.closest('button') || i;
      btn.click();
      return JSON.stringify({ok:true, tag:btn.tagName});
    })()"""
    try:
        return json.loads(c.evaluate(js))
    except Exception as e:
        return {"ok": False, "err": str(e)[:120]}


ACTIVE_JS = r"""(() => {
  const items=Array.from(document.querySelectorAll('[data-testid^="session-item-"]'));
  const act=items.find(e=>/active|selected|current/i.test(e.className||''));
  return JSON.stringify({
    activeSid: act?act.getAttribute('data-testid'):null,
    asst: document.querySelectorAll('.message.message-assistant').length,
    user: document.querySelectorAll('.message.message-user').length,
    ta: !!document.querySelector('textarea'),
    to: performance.timeOrigin
  });
})()"""


def new_session(c, timeout=30.0):
    info = {"clicked": False, "esc_sent": False, "switched": False, "wait_s": None}
    pre = json.loads(c.evaluate(ACTIVE_JS))
    info["sid_before"] = pre.get("activeSid")
    r = c.evaluate(r"""(() => {
      const btns=Array.from(document.querySelectorAll('button'));
      let b=btns.find(x=>(x.innerText||'').trim()==='添加会话');
      if(!b) b=btns.find(x=>(x.innerText||'').includes('添加会话'));
      if(!b) return JSON.stringify({ok:false,n:btns.length});
      b.click(); return JSON.stringify({ok:true});
    })()""")
    info["clicked"] = bool(json.loads(r).get("ok"))
    time.sleep(1.0)
    press_esc(c); info["esc_sent"] = True
    t0 = time.time(); last = None
    while time.time() - t0 < timeout:
        try:
            s = json.loads(c.evaluate(ACTIVE_JS))
        except Exception:
            time.sleep(0.25); continue
        last = s
        switched = s["activeSid"] is not None and s["activeSid"] != info["sid_before"]
        if switched and s["asst"] == 0 and s["user"] == 0 and s["ta"]:
            info.update({"switched": True, "sid_after": s["activeSid"], "wait_s": round(time.time() - t0, 1), "to": s["to"]})
            break
        time.sleep(0.25)
    if last is not None and not info["switched"]:
        info["sid_after"] = last.get("activeSid")
        info["wait_s"] = round(time.time() - t0, 1)
    return info


# ---------------- recorder ----------------
INSTALL_JS = r"""(() => {
  if (window.__a4) return 'already';
  const W={seq:0,list:[]}; const M=new WeakMap(); window.__a4=W;
  const now=()=>performance.now();
  function kindOf(el){
    if(!el||el.nodeType!==1||!el.classList) return null;
    if(el.classList.contains('message-user')) return 'user';
    if(el.classList.contains('message-assistant')) return 'assistant';
    return null;
  }
  function isThink(el){
    if(!el||el.nodeType!==1) return false;
    if(el.tagName==='DETAILS') return true;
    const cn=(el.className||'').toString();
    return /thinking|reasoning|thought/i.test(cn);
  }
  function vis(el){ return !!(el.offsetWidth||el.offsetHeight||(el.getClientRects&&el.getClientRects().length)); }
  function thinkTextLen(el){
    let n=0; el.querySelectorAll('*').forEach(c=>{ if(isThink(c)) n+=(c.innerText||'').length; });
    if(isThink(el)) return (el.innerText||'').length;
    return n;
  }
  function ensure(el){
    let r=M.get(el); if(r) return r;
    const k=kindOf(el)||(isThink(el)?'think':null); if(!k) return null;
    const len=(el.innerText||'').length;
    r={id:W.seq++, kind:k, firstT:now(), firstLen:len, tailText:(el.innerText||'').slice(-300),
       firstTextT: len>0?now():null, firstTextLen: len>0?len:null,
       maxLen:len, growEvents:0, answerLen: len,
       firstAnswerT: (k==='assistant'&&len>0)?now():null, firstAnswerLen: (k==='assistant'&&len>0)?len:null,
       thinkVisLen:0, firstThinkVisT:null, vis:vis(el)};
    M.set(el,r); W.list.push(r); return r;
  }
  function update(el){
    const r=ensure(el); if(!r) return;
    const len=(el.innerText||'').length;
    if(r.kind==='think'){
      const v=vis(el)?len:0;
      r.thinkVisLen = Math.max(r.thinkVisLen, v);
      if(v>0 && r.firstThinkVisT==null){ r.firstThinkVisT=now(); r.firstTextT=now(); r.firstTextLen=len; }
      if(len>r.maxLen){ r.maxLen=len; r.growEvents++; }
      return;
    }
    r.tailText=(el.innerText||'').slice(-300);
    if(r.kind==='assistant'){
      const tt=thinkTextLen(el);
      const ans=Math.max(0, len-tt);
      if(ans>0 && r.firstAnswerT==null){ r.firstAnswerT=now(); r.firstAnswerLen=ans; }
      r.answerLen=Math.max(r.answerLen,ans);
    }
    if(len>0 && r.firstTextT==null){ r.firstTextT=now(); r.firstTextLen=len; }
    if(len>r.maxLen){ r.maxLen=len; r.growEvents++; }
  }
  function scanAdded(n){
    if(!n||n.nodeType!==1) return;
    if(kindOf(n)||isThink(n)) update(n);
    if(n.querySelectorAll){
      n.querySelectorAll('.message').forEach(update);
      n.querySelectorAll('[class*="thinking"],[class*="reasoning"],[class*="thought"],details').forEach(update);
    }
    let anc=n.closest?n.closest('.message'):null; if(anc) update(anc);
  }
  const obs=new MutationObserver(muts=>{
    for(const m of muts){
      if(m.type==='childList'){
        let anc=m.target.closest?m.target.closest('.message'):null; if(anc) update(anc);
        m.addedNodes.forEach(scanAdded);
      } else if(m.type==='characterData'){
        let el=m.target.parentElement;
        while(el && !kindOf(el) && !isThink(el)) el=el.parentElement;
        if(el) update(el);
      }
    }
  });
  obs.observe(document.body,{childList:true,subtree:true,characterData:true});
  return 'installed';
})()"""

SNAP_JS = r"""((ts) => {
  const W=window.__a4; if(!W) return JSON.stringify([]);
  return JSON.stringify(W.list.filter(r=>r.firstT>ts-3000).map(r=>({
    id:r.id,kind:r.kind,firstT:r.firstT,firstLen:r.firstLen,firstTextT:r.firstTextT,firstTextLen:r.firstTextLen,
    maxLen:r.maxLen,growEvents:r.growEvents,answerLen:r.answerLen,firstAnswerT:r.firstAnswerT,firstAnswerLen:r.firstAnswerLen,
    thinkVisLen:r.thinkVisLen,firstThinkVisT:r.firstThinkVisT,tailText:r.tailText})));
})"""


def install(c):
    try:
        c.evaluate("try{window.__a4=undefined;delete window.__a4;}catch(e){}")
        return c.evaluate(INSTALL_JS)
    except Exception as e:
        return "ERR:" + str(e)[:120]


def snap(c, t_send):
    try:
        return json.loads(c.evaluate(SNAP_JS + "(%r)" % t_send))
    except Exception:
        return []


STATE_JS = r"""(() => {
  const root=document.querySelector('#messages')||document.querySelector('#agent-messages-scroll');
  const asst=document.querySelectorAll('.message.message-assistant');
  let last=asst[asst.length-1]; let txt=last?last.innerText:'';
  let stop=null;
  document.querySelectorAll('button').forEach(b=>{
    const a=((b.getAttribute('aria-label')||'')+' '+(b.getAttribute('title')||'')).trim();
    if(/停止|终止|stop/i.test(a) && (b.offsetWidth||b.offsetHeight)) stop=a;
  });
  const ta=document.querySelector('textarea');
  return JSON.stringify({
    now: performance.now(), to: performance.timeOrigin,
    asst: asst.length, user: document.querySelectorAll('.message.message-user').length,
    lastAsstLen: txt.length, tail: txt.slice(-30), stop: stop,
    ta_val: ta? ta.value.length : null, rootLen: root?(root.innerText||'').length:-1
  });
})()"""


def state(c):
    return json.loads(c.evaluate(STATE_JS))


# ---------------- log segments ----------------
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


SEG_KEYS = ["ensureReadyMs", "ensureModelMs", "providerFetchMs", "configReadMs",
            "sessionCreateMs", "waitConnectMs", "beforeHookMs", "sendPromptMs"]


def read_segments(mark, cherry):
    out = {"cherry": cherry, "trace": None, "first_visible": None, "n_trace": 0}
    if not mark:
        out["note"] = "no log"
        return out
    try:
        size = os.path.getsize(mark["path"])
        with open(mark["path"], "rb") as f:
            f.seek(mark["size"]); raw = f.read(max(0, size - mark["size"]))
        txt = raw.decode("utf-8", "replace")
        for line in txt.splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                o = json.loads(line)
            except Exception:
                continue
            m = o.get("message")
            if m == "Eureka invoke perf trace" and (cherry is None or o.get("cherrySessionId") == cherry):
                out["n_trace"] += 1
                if out["trace"] is None:
                    out["trace"] = {k: o.get(k) for k in SEG_KEYS + ["timestamp", "cherrySessionId", "kernelSessionId"]}
            elif m == "Eureka invoke first visible trace" and (cherry is None or o.get("cherrySessionId") == cherry):
                if out["first_visible"] is None:
                    out["first_visible"] = {k: o.get(k) for k in ["firstVisibleMainMs", "timestamp", "cherrySessionId", "kernelSessionId"]}
    except Exception as e:
        out["note"] = "read error: " + str(e)[:140]
    return out


# ---------------- run turn ----------------
def run_turn(c, prompt, prompt_idx, maxwait, tag, cherry, do_shot=False, shot_name=None, max_no_output=60.0, seen_tails=None):
    t0 = time.time()
    seen = set((seen_tails or []) if not isinstance(seen_tails, set) else seen_tails)
    base = state(c)
    base_to = base["to"]
    setres = set_textarea(c, prompt)
    time.sleep(0.05)
    t_send = float(c.evaluate("performance.now()"))
    mark = log_mark()
    press_enter(c)
    samples = []
    first_answer = None
    first_answer_raw = None
    first_think = None
    first_answer_len = None
    ans_tail = ''
    first_answer_tail = ''
    local_echo = None
    grow_events = 0
    answer_rec_id = None
    stable = 0
    last_max = None
    reload_detected = False
    send_fallback = None
    send_registered = False
    fail_fast = None
    shot_done = False
    shot_path = None
    while True:
        el = time.time() - t0
        if el > maxwait:
            break
        try:
            s = state(c)
            recs = snap(c, t_send)
        except Exception as e:
            samples.append({"t": round((time.time() - t0) * 1000), "err": str(e)[:100]})
            time.sleep(0.1); continue
        if abs(s["to"] - base_to) > 1:
            reload_detected = True
            break
        dt = round(s["now"] - t_send, 1)
        users = [r for r in recs if r["kind"] == "user" and r["firstT"] >= t_send - 2]
        if users and local_echo is None:
            local_echo = round(min(u["firstT"] for u in users) - t_send, 1)
            send_registered = True
        if s.get("ta_val") == 0:
            send_registered = True
        # think
        thinks = [r for r in recs if r["kind"] == "think" and r.get("firstThinkVisT") is not None and r["firstThinkVisT"] >= t_send - 2]
        if thinks and first_think is None:
            first_think = round(min(r["firstThinkVisT"] for r in thinks) - t_send, 1)
        # assistant raw text
        asst_txt = [r for r in recs if r["kind"] == "assistant" and r.get("firstTextT") is not None and r["firstTextT"] >= t_send - 2]
        if asst_txt and first_answer_raw is None:
            first_answer_raw = round(min(r["firstTextT"] for r in asst_txt) - t_send, 1)
        # assistant answer body (excluding think text)
        ans = [r for r in recs if r["kind"] == "assistant" and r.get("firstAnswerT") is not None
               and r["firstAnswerT"] >= t_send - 2 and (r.get("tailText") or "").strip()
               and (r.get("tailText") or "").strip() not in seen]
        if ans:
            pick = min(ans, key=lambda r: r["firstAnswerT"])
            ans_tail = pick.get("tailText") or ans_tail
            first_answer_tail = (pick.get("tailText") or "").strip()
            if first_answer is None:
                first_answer = round(pick["firstAnswerT"] - t_send, 1)
                first_answer_len = pick.get("firstAnswerLen")
                if do_shot and not shot_done:
                    shot_path = shot(c, shot_name or f"{tag}_first.png"); shot_done = True
            answer_rec_id = pick["id"]
            if last_max is not None and pick["maxLen"] == last_max:
                stable += 1
            else:
                stable = 0
            last_max = pick["maxLen"]
            grow_events = pick["growEvents"]
        rec = {"dt": dt, "asst": s["asst"], "user": s["user"], "lastLen": s["lastAsstLen"],
               "ta_val": s.get("ta_val"), "stop": s["stop"],
               "n_user": len(users), "n_think": len(thinks), "n_ans": len(ans),
               "first_answer_raw": first_answer_raw, "first_think": first_think,
               "grow": grow_events}
        samples.append(rec)
        # send fallback via explicit send icon only
        if not send_registered and local_echo is None and (time.time() - t0) > 3.0 and send_fallback is None:
            send_fallback = click_send(c)
            rec["send_fallback"] = send_fallback
        # terminal
        if first_answer is not None and stable >= 15 and s["stop"] is None:
            break
        if first_answer is not None and stable >= 25:
            break
        # fast no-submit detection: composer retained text, no user echo
        if local_echo is None and (time.time() - t0) > 12.0 and (s.get("ta_val") or 0) > 0:
            fail_fast = "no_submit"
            samples.append({"t": round((time.time() - t0) * 1000), "no_submit": True})
            break
        # no output
        if first_answer_raw is None and (time.time() - t0) > max_no_output:
            break
        time.sleep(0.1)
    end = state(c)
    seg = read_segments(mark, cherry)
    try:
        last_txt = c.evaluate("(() => { const a=document.querySelectorAll('.message.message-assistant'); const l=a[a.length-1]; return l?(l.innerText||''):''; })()") or ''
    except Exception:
        last_txt = ''
    err_hits = [k for k in ERRKEY if k in (ans_tail or '')]
    if not err_hits:
        err_hits = [k for k in ERRKEY if k in last_txt]
    success = (first_answer is not None and not err_hits)
    fail_reason = None
    if err_hits:
        fail_reason = 'error_card'
    if fail_fast:
        fail_reason = fail_fast
    if not success:
        if first_answer_raw is not None:
            fail_reason = "thinking_only_no_answer" if first_think is not None else "assistant_text_no_answer"
        elif reload_detected:
            fail_reason = "reload"
        elif local_echo is None and send_fallback and not send_fallback.get("ok"):
            fail_reason = "no_submit"
        else:
            fail_reason = "no_output_60s"
    return {
        "tag": tag, "prompt_idx": prompt_idx, "prompt": prompt,
        "set_textarea": setres, "base": {"asst": base["asst"], "user": base["user"], "to": base_to},
        "t_send_page_ms": t_send,
        "first_answer_ms": first_answer,
        "first_answer_body_len": first_answer_len,
        "first_answer_raw_ms": first_answer_raw,
        "first_think_ms": first_think,
        "local_echo_ms": local_echo,
        "grow_events": grow_events,
        "incremental": (grow_events >= 2),
        "send_registered": send_registered,
        "send_fallback": send_fallback,
        "reload_detected": reload_detected,
        "success": success,
        "fail_reason": fail_reason,
        "error_hits": err_hits,
        "fail_fast": fail_fast,
        "last_asst_tail": (last_txt or "")[-160:],
        "answer_tail": (ans_tail or "")[-160:],
        "answer_tail_full": first_answer_tail,
        "terminal": bool(success and end["stop"] is None),
        "sample_count": len(samples),
        "samples": samples,
        "end_state": end,
        "segments": seg,
        "shot": shot_path,
        "elapsed_s": round(time.time() - t0, 1),
    }


def load_json(p, d):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return d


def save_json(p, o):
    json.dump(o, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def preflight(c):
    pre = json.loads(c.evaluate(r"""(() => {
      const sw=document.querySelector('[role=switch]');
      const ta=document.querySelector('textarea');
      return JSON.stringify({
        ready:document.readyState, to:performance.timeOrigin, href:location.href,
        sw:sw?sw.getAttribute('aria-checked'):null, ta:!!ta,
        sessions:document.querySelectorAll('[data-testid^="session-item-"]').length,
        root:!!(document.querySelector('#messages')||document.querySelector('#agent-messages-scroll'))
      });
    })()"""))
    return pre


def avail():
    try:
        out = os.popen('powershell -NoProfile -Command "(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory"').read().strip()
        return round(int(float(out)) / 1024)
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["preflight", "probe", "cold", "warm"], required=True)
    ap.add_argument("--maxwall", type=float, default=290.0)
    args = ap.parse_args()
    start = time.time()

    def remain():
        return args.maxwall - (time.time() - start)

    ev = load_json(EVID, {"meta": {}, "preflight": {}, "cold": [], "warm": [], "warmup": [],
                          "phase_log": [], "anomalies": []})
    st = load_json(STATE, {"cold_ok": 0, "cold_attempts": 0, "warm_ok": 0, "warm_attempts": 0,
                           "warm_session": {"created": False, "cold_first_done": False, "sid": None}})
    ev["meta"].update({"cdp_port": CDP_PORT, "prompts": PROMPTS,
                       "collected_at": datetime.datetime.now().isoformat(timespec="seconds"),
                       "avail_mb": avail()})

    c = connect_agents()
    ev["meta"]["page_url"] = c.cur_url
    ev["meta"]["recorder"] = install(c)

    if args.mode == "preflight":
        pre = preflight(c)
        ev["preflight"] = pre
        ev["meta"]["timeOrigin_preflight"] = pre.get("to")
        ok = pre.get("ready") == "complete" and pre.get("sw") == "true" and pre.get("sessions", 0) > 0 and pre.get("ta")
        ev["preflight_ok"] = ok
        save_json(EVID, ev)
        print(json.dumps({"preflight": pre, "ok": ok, "recorder": ev["meta"]["recorder"]}, ensure_ascii=False, indent=1))
        c.close(); return

    if args.mode == "probe":
        ns = new_session(c)
        if not ns.get("switched"):
            print(json.dumps({"probe": "new session failed", "ns": ns}, ensure_ascii=False, indent=1))
            c.close(); return
        cherry = (ns.get("sid_after") or "").replace("session-item-", "")
        time.sleep(0.6)
        t = run_turn(c, PROMPTS[0], 0, min(90, remain() - 5), "probe", cherry, do_shot=True,
                     shot_name="_probe_first.png", max_no_output=60)
        ev.setdefault("warmup", []).append(t)
        save_json(EVID, ev)
        # diagnostics: examine assistant/think DOM at end
        diag = json.loads(c.evaluate(r"""(() => {
          const asst=Array.from(document.querySelectorAll('.message.message-assistant'));
          const last=asst[asst.length-1];
          const thinks=Array.from(document.querySelectorAll('[class*="thinking"],[class*="reasoning"],[class*="thought"],details'))
             .filter(e=>(e.offsetWidth||e.offsetHeight) && (e.innerText||'').length>0);
          return JSON.stringify({
            asstN:asst.length,
            lastHead: last?(last.innerText||'').slice(0,160):null,
            lastLen: last?(last.innerText||'').length:0,
            thinks: thinks.map(e=>({cls:(e.className||'').toString().slice(0,50), tag:e.tagName, len:(e.innerText||'').length})).slice(0,6)
          });
        })()"""))
        print(json.dumps({"probe_summary": {k: t[k] for k in ("first_answer_ms","first_answer_raw_ms","first_think_ms","local_echo_ms","incremental","success","fail_reason","elapsed_s","segments")}, "dom": diag}, ensure_ascii=False, indent=1))
        c.close(); return

    if args.mode == "cold":
        TARGET = 5; CAP = 12
        while st["cold_ok"] < TARGET and st["cold_attempts"] < CAP:
            if remain() < 25:
                ev["phase_log"].append({"phase": "cold", "stop": "deadline", "ok": st["cold_ok"], "att": st["cold_attempts"]})
                break
            st["cold_attempts"] += 1
            aidx = st["cold_attempts"]
            ns = new_session(c)
            if not ns.get("switched"):
                ev["phase_log"].append({"phase": "cold", "attempt": aidx, "error": "new_session_failed", "ns": ns})
                save_json(STATE, st); save_json(EVID, ev)
                break
            cherry = (ns.get("sid_after") or "").replace("session-item-", "")
            pidx = (aidx - 1) % len(PROMPTS)
            time.sleep(0.6)
            t = run_turn(c, PROMPTS[pidx], pidx, min(90, max(15, remain() - 6)), f"cold_{aidx}", cherry,
                         do_shot=(st["cold_ok"] == 0), shot_name="cold_first.png")
            t["new_session"] = ns
            t["cold_success_index"] = (st["cold_ok"] + 1) if t["success"] else None
            ev["cold"].append(t)
            if t["success"]:
                st["cold_ok"] += 1
            ev["phase_log"].append({"phase": "cold", "attempt": aidx, "success": bool(t["success"]),
                                    "ok": st["cold_ok"], "first_answer": t["first_answer_ms"],
                                    "first_think": t["first_think_ms"], "fail": t["fail_reason"],
                                    "elapsed_s": t["elapsed_s"]})
            save_json(STATE, st); save_json(EVID, ev)
        ev["meta"]["timeOrigin_end"] = float(c.evaluate("performance.timeOrigin"))
        save_json(EVID, ev)
        print(json.dumps({"mode": "cold", "ok": st["cold_ok"], "attempts": st["cold_attempts"],
                          "phase_log": ev["phase_log"][-6:]}, ensure_ascii=False, indent=1))
        c.close(); return

    if args.mode == "warm":
        ws = st["warm_session"]
        if not ws.get("cold_first_done"):
            if remain() < 30:
                ev["phase_log"].append({"phase": "warm", "stop": "deadline-before-create"})
                save_json(EVID, ev); print(json.dumps({"mode": "warm", "error": "no budget"})); c.close(); return
            ns = new_session(c)
            if not ns.get("switched"):
                ev["phase_log"].append({"phase": "warm", "error": "new_session_failed", "ns": ns})
                save_json(EVID, ev); print(json.dumps({"mode": "warm", "error": "new session"})); c.close(); return
            cherry = (ns.get("sid_after") or "").replace("session-item-", "")
            time.sleep(0.6)
            t = run_turn(c, PROMPTS[0], 0, min(90, max(15, remain() - 6)), "warm_cold_first", cherry)
            t["_is_cold_first"] = True; t["new_session"] = ns
            ev["warm"].append(t)
            ws.update({"cold_first_done": True, "created": True, "sid": ns.get("sid_after"), "cherry": cherry})
            save_json(STATE, st); save_json(EVID, ev)
        cherry = ws.get("cherry")
        cur = json.loads(c.evaluate(ACTIVE_JS))
        if ws.get("sid") and cur.get("activeSid") != ws.get("sid"):
            ev["phase_log"].append({"phase": "warm", "stop": "continuity-mismatch", "sid_now": cur.get("activeSid"), "expected": ws.get("sid")})
            save_json(EVID, ev); print(json.dumps({"mode": "warm", "stop": "continuity-mismatch"})); c.close(); return
        TARGET = 10; CAP = 26
        seen_tails = set(st.get("seen_tails", []))
        while st["warm_ok"] < TARGET and st["warm_attempts"] < CAP:
            if remain() < 26:
                ev["phase_log"].append({"phase": "warm", "stop": "deadline", "ok": st["warm_ok"], "att": st["warm_attempts"]})
                break
            st["warm_attempts"] += 1
            aidx = st["warm_attempts"]
            pidx = (aidx) % len(PROMPTS)
            time.sleep(1.5)
            t = run_turn(c, PROMPTS[pidx], pidx, min(90, max(15, remain() - 6)), f"warm_{aidx}", cherry,
                         do_shot=(st["warm_ok"] == 0 and not ev.get("_warm_shot_done")), shot_name="warm_first.png",
                         seen_tails=seen_tails)
            t["attempt_index"] = aidx
            t["warm_success_index"] = (st["warm_ok"] + 1) if t["success"] else None
            ev["warm"].append(t)
            if t["success"]:
                st["warm_ok"] += 1
                if t.get("answer_tail_full"):
                    seen_tails.add(t["answer_tail_full"])
                    st["seen_tails"] = list(seen_tails)
                if t.get("shot"):
                    ev["_warm_shot_done"] = True
            ev["phase_log"].append({"phase": "warm", "attempt": aidx, "success": bool(t["success"]),
                                    "ok": st["warm_ok"], "first_answer": t["first_answer_ms"],
                                    "first_think": t["first_think_ms"], "fail": t["fail_reason"],
                                    "elapsed_s": t["elapsed_s"]})
            save_json(STATE, st); save_json(EVID, ev)
        ev["meta"]["timeOrigin_end"] = float(c.evaluate("performance.timeOrigin"))
        save_json(EVID, ev)
        print(json.dumps({"mode": "warm", "ok": st["warm_ok"], "attempts": st["warm_attempts"],
                          "phase_log": ev["phase_log"][-6:]}, ensure_ascii=False, indent=1))
        c.close(); return


if __name__ == "__main__":
    main()
