"""Wave-5 leaf_warm probe v2: reliable cold+warm thinking-first latency (CDP 9333).

Read-only against running dev; writes only under leaf_warm/.
Design facts verified on this page:
  - assistant messages are NEWEST-FIRST in DOM; a new turn's message is the first
    assistant node WITHOUT the pre-send expando marker (falls back to index 0).
  - the answer text lives in `.markdown` inside the assistant message; the
    `.message-thought-container` exists only during streaming and is removed after
    completion -> first_think must be latched while streaming.
  - submitting clears the composer textarea immediately -> textarea-empty is the
    real-time submit confirmation (user-message count is NOT reliable here).
  - provider can transiently emit `fetch failed` (bridge/kernel blip): a turn with
    a stream error and no reasoning/text is classified provider_error and retried
    once (same session) instead of being faked.

Usage:
  python _probe_warm.py --mode cold --cold-want 3 --out leaf_warm/cold.json
  python _probe_warm.py --mode warm --warm-want 10 --out leaf_warm/warm.json
"""
import sys, os, json, time, argparse, urllib.request, ctypes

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
    "为什么说执行者不能兼任自己的裁判？两句。",
    "把治理层比作重力场，解释 agent 为何感知不到它。两三句。",
    "检查点为什么必须由独立于执行者的角色确认？一句。",
    "用一句话解释无知之幕审查的意义。",
]

SETUP = r"""(() => {
  if (window.__w5v2_ready) return 'already';
  window.__w5v2_ready = true;
  window.__w5v2 = [];
  const prev = window.fetch;
  window.fetch = async function(...args) {
    const resp = await prev.apply(this, args);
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
              const m = ev.match(/data:\s*([\s\S]*)/); if (!m) continue;
              const payload = m[1].trim();
              const t = performance.now();
              if (payload === '[DONE]') { window.__w5v2.push({ t: t, type: '[DONE]' }); continue; }
              try {
                const j = JSON.parse(payload);
                const rec = { t: t, type: j.type };
                if (j.type === 'reasoning-delta' || j.type === 'text-delta') rec.len = (j.textDelta || j.text || '').length;
                if (j.type === 'error') rec.err = JSON.stringify(j).slice(0, 300);
                if (j.type === 'finish') rec.finish = j.finishReason;
                window.__w5v2.push(rec);
              } catch (e) { window.__w5v2.push({ t: t, type: 'unparsed', raw: payload.slice(0,120) }); }
            }
          }
        })().catch((e) => { window.__w5v2.push({ t: performance.now(), type: 'STREAM_ERR', err: String(e).slice(0,120) }); });
      }
    } catch (e) {}
    return resp;
  };
  return 'ok';
})()"""

MARK_JS = r"""(() => { const a = document.querySelectorAll('.message.message-assistant'); a.forEach(e => { e.__w5_seen = 1; }); window.__w5_nm = null; return a.length; })()"""

SNAP_JS = r"""(() => {
  const asst = Array.from(document.querySelectorAll('.message.message-assistant'));
  const ta = document.querySelector('textarea');
  const send = document.querySelector('[aria-label="发送"]');
  const stop = document.querySelector('[aria-label="停止"]');
  let nm = window.__w5_nm || null;
  let nmIdx = -1;
  if (nm && !document.body.contains(nm)) nm = null;
  if (!nm) {
    for (let i = 0; i < asst.length; i++) { if (!asst[i].__w5_seen) { nm = asst[i]; nmIdx = i; break; } }
    if (nm) window.__w5_nm = nm;
  }
  let nmThinkN = 0, nmThinkVis = 0, nmThinkLen = 0, nmMdLen = 0;
  if (nm) {
    const th = nm.querySelectorAll('.message-thought-container');
    nmThinkN = th.length;
    th.forEach(e => {
      const r = e.getBoundingClientRect();
      const cs = getComputedStyle(e);
      if (r.height > 1 && cs.visibility !== 'hidden' && cs.display !== 'none') nmThinkVis++;
      nmThinkLen = Math.max(nmThinkLen, (e.innerText || '').trim().length);
    });
    nm.querySelectorAll('.markdown, .markdown-body, [class*="markdown"]').forEach(e => {
      if (!e.closest('.message-thought-container')) nmMdLen = Math.max(nmMdLen, (e.innerText || '').trim().length);
    });
  }
  return JSON.stringify({
    now: performance.now(),
    asstN: asst.length,
    userN: document.querySelectorAll('.message.message-user').length,
    thinkAll: document.querySelectorAll('.message-thought-container').length,
    taEmpty: ta ? (ta.value === '') : true,
    send: !!send, stop: !!stop,
    sendDisabled: send ? (send.getAttribute('aria-disabled') === 'true') : true,
    nmPresent: !!nm, nmIdx: nmIdx,
    nmThinkN: nmThinkN, nmThinkVis: nmThinkVis, nmThinkLen: nmThinkLen, nmMdLen: nmMdLen
  });
})()"""


def avail_mb():
    class MS(ctypes.Structure):
        _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
    m = MS(); m.dwLength = ctypes.sizeof(MS)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return round(m.ullAvailPhys / 1048576.0, 1)


def connect_agents():
    d = json.load(urllib.request.urlopen("http://127.0.0.1:9333/json/list", timeout=6))
    pages = [t for t in d if t.get("type") == "page"
             and "127.0.0.1:5173" in (t.get("url") or "") and "#/agents" in (t.get("url") or "")]
    if not pages:
        raise RuntimeError("no 5173 #/agents target")
    from websockets.sync.client import connect as wsconnect
    c = CDP(port=9333)
    c.ws = wsconnect(pages[0]["webSocketDebuggerUrl"], open_timeout=10, max_size=None)
    c.cur_url = pages[0].get("url")
    c.send("Runtime.enable"); c.send("Page.enable")
    # defeat background-tab render throttling: emulate focus + keep lifecycle active
    try:
        c.send("Emulation.setFocusEmulationEnabled", {"enabled": True})
    except Exception:
        pass
    try:
        c.send("Page.setWebLifecycleState", {"state": "active"})
    except Exception:
        pass
    return c


def snap(c):
    return json.loads(c.evaluate(SNAP_JS))


def set_textarea(c, text):
    # clear via native setter first (also fires input/change)
    c.evaluate(r"""(() => {
  const el = document.querySelector('textarea');
  if (!el) return 'no';
  el.focus();
  const d = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value');
  d.set.call(el, '');
  el.dispatchEvent(new Event('input', {bubbles:true}));
  el.dispatchEvent(new Event('change', {bubbles:true}));
  return 'ok';
})()""")
    time.sleep(0.03)
    # real typing through the input pipeline (most reliable for controlled React inputs)
    try:
        c.send("Input.insertText", {"text": text})
    except Exception:
        pass
    time.sleep(0.05)
    v = c.evaluate(r"""(() => { const el = document.querySelector('textarea'); return el ? el.value : '__none__'; })()""")
    if v != text:
        # fallback: programmatic native setter
        js = r"""(() => {
  const el = document.querySelector('textarea');
  if (!el) return JSON.stringify({ok:false, err:'no textarea'});
  el.focus();
  const d = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value');
  d.set.call(el, %s);
  el.dispatchEvent(new Event('input', {bubbles:true}));
  el.dispatchEvent(new Event('change', {bubbles:true}));
  return JSON.stringify({ok: el.value === %s, vlen: el.value.length});
})()""" % (json.dumps(text), json.dumps(text))
        return json.loads(c.evaluate(js))
    return {"ok": True, "vlen": len(text), "via": "insertText"}


def press_enter_cdp(c):
    c.send("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Enter", "code": "Enter",
                                      "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13,
                                      "text": "\r", "unmodifiedText": "\r"})
    c.send("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Enter", "code": "Enter",
                                      "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13})


def press_enter_js(c):
    js = r"""(() => {
  const el = document.querySelector('textarea'); if (!el) return 'no ta';
  el.focus();
  for (const type of ['keydown','keypress','keyup'])
    el.dispatchEvent(new KeyboardEvent(type, {key:'Enter', code:'Enter', keyCode:13, which:13, bubbles:true, cancelable:true}));
  return 'sent';
})()"""
    return c.evaluate(js)


def click_send(c):
    js = r"""(() => { const i=document.querySelector('[aria-label="发送"]'); if(!i) return 'none'; const b=i.closest('button')||i; b.click(); return 'clicked'; })()"""
    return c.evaluate(js)


def esc(c):
    for t in ("keyDown", "keyUp"):
        c.send("Input.dispatchKeyEvent", {"type": t, "key": "Escape", "code": "Escape", "windowsVirtualKeyCode": 27})


def new_session(c):
    js = r"""(() => { const btns=Array.from(document.querySelectorAll('button')); let b=btns.find(x=>(x.innerText||'').trim()==='添加会话')||btns.find(x=>(x.innerText||'').includes('添加会话')); if(!b) return 'nobtn'; b.click(); return 'clicked'; })()"""
    r = c.evaluate(js)
    time.sleep(1.2)
    esc(c)
    time.sleep(0.3)
    return r


def clear_textarea(c):
    js = r"""(() => {
  const el = document.querySelector('textarea');
  if (!el) return -1;
  el.focus();
  const d = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value');
  d.set.call(el, '');
  el.dispatchEvent(new Event('input', {bubbles:true}));
  el.dispatchEvent(new Event('change', {bubbles:true}));
  return el.value.length;
})()"""
    try:
        return c.evaluate(js)
    except Exception:
        return -1


def ensure_idle(c, max_s):
    t0 = time.time()
    while time.time() - t0 < max_s:
        try:
            s = snap(c)
        except Exception:
            time.sleep(0.25); continue
        if s.get("send") and not s.get("stop") and s.get("taEmpty"):
            time.sleep(0.55)
            try:
                s2 = snap(c)
            except Exception:
                s2 = {}
            if s2.get("send") and not s2.get("stop") and s2.get("taEmpty"):
                return True
        time.sleep(0.25)
    return False


def submit(c, text):
    """Returns (ok, strategy, t_click_ms). t_click = page performance.now() right before the submit action."""
    st = set_textarea(c, text)
    if not st.get("ok"):
        return False, "set_failed", None
    # wait for the send control to become enabled (aria-disabled=false) after input
    t0 = time.time()
    r = snap(c)
    while time.time() - t0 < 10.0 and r.get("sendDisabled"):
        time.sleep(0.2)
        r = snap(c)
    if not (r.get("send") and not r.get("stop")):
        return False, "not_ready", None
    if r.get("sendDisabled"):
        return False, "send_locked", None
    # drop any stale stream events that may have arrived during the enable-wait
    try:
        c.evaluate("window.__w5v2=[]")
    except Exception:
        pass
    t_click = snap(c)["now"]
    click_send(c)
    t0 = time.time()
    while time.time() - t0 < 2.5:
        if snap(c).get("taEmpty"):
            return True, "click", t_click
        time.sleep(0.1)
    # fallback 1: CDP Enter
    if not snap(c).get("taEmpty"):
        press_enter_cdp(c)
        t0 = time.time()
        while time.time() - t0 < 2.5:
            if snap(c).get("taEmpty"):
                return True, "enter_cdp", t_click
            time.sleep(0.1)
    # fallback 2: JS KeyboardEvent Enter
    if not snap(c).get("taEmpty"):
        press_enter_js(c)
        t0 = time.time()
        while time.time() - t0 < 2.5:
            if snap(c).get("taEmpty"):
                return True, "enter_js", t_click
            time.sleep(0.1)
    return False, "all_failed", None


def measure_once(c, prompt, max_s, deadline):
    # mark existing assistants, capture pre-turn think baseline, reset tee
    c.evaluate(MARK_JS)
    base_think = snap(c)["thinkAll"]
    c.evaluate("window.__w5v2=[]")
    ok, strat, t0 = submit(c, prompt)
    if not ok:
        try:
            pos = snap(c)
        except Exception:
            pos = {}
        return {"prompt": prompt, "submit_ok": False, "strategy": strat,
                "turn_ok": False, "status": "submit_failed",
                "first_think_ms": None, "sse_reasoning_start_ms": None, "sse_text_start_ms": None,
                "first_answer_dom_ms": None, "incremental": {}, "sse_errors": [],
                "post_snap": {"send": pos.get("send"), "stop": pos.get("stop"),
                              "sendDisabled": pos.get("sendDisabled"), "taEmpty": pos.get("taEmpty")}}
    first_think = None
    first_think_vis = None
    first_answer_dom = None
    think_steps = 0
    md_steps = 0
    last_think_len = -1
    last_md = -1
    timeline = []
    saw_reasoning = False
    saw_text = False
    end_at = None
    tstart = time.time()
    while True:
        wall = time.time()
        if wall - tstart > max_s or wall > deadline:
            break
        try:
            s = snap(c)
        except Exception as e:
            timeline.append({"dt": round((time.time() - tstart) * 1000), "err": str(e)[:60]})
            time.sleep(0.1); continue
        dt = round(s["now"] - t0)
        if first_think is None and s["nmPresent"] and (s["nmThinkN"] > 0 or s["thinkAll"] > base_think):
            first_think = dt
            first_think_vis = s["nmThinkVis"] > 0
        if first_answer_dom is None and s["nmMdLen"] > 0:
            first_answer_dom = dt
        if s["nmThinkLen"] != last_think_len:
            think_steps += 1; last_think_len = s["nmThinkLen"]
        if s["nmMdLen"] != last_md:
            md_steps += 1; last_md = s["nmMdLen"]
        timeline.append({"dt": dt, "asstN": s["asstN"], "thinkAll": s["thinkAll"],
                         "nmThinkN": s["nmThinkN"], "nmThinkVis": s["nmThinkVis"],
                         "nmThinkLen": s["nmThinkLen"], "nmMdLen": s["nmMdLen"],
                         "taEmpty": s["taEmpty"], "stop": s["stop"]})
        try:
            evs = json.loads(c.evaluate("JSON.stringify(window.__w5v2||[])"))
        except Exception:
            evs = []
        for e in evs:
            et = e.get("type")
            if et == "reasoning-start": saw_reasoning = True
            if et in ("text-start", "text-delta"): saw_text = True
            if et in ("text-end", "error", "[DONE]", "STREAM_ERR"):
                if end_at is None:
                    end_at = time.time()
        if end_at is not None and (time.time() - end_at) > 0.5:
            break
        if first_answer_dom is not None and len(timeline) >= 3:
            if timeline[-1]["nmMdLen"] == timeline[-2]["nmMdLen"] == timeline[-3]["nmMdLen"] and (time.time() - tstart) > 1.6:
                break
        time.sleep(0.1)
    try:
        sse = json.loads(c.evaluate("JSON.stringify(window.__w5v2||[])"))
    except Exception:
        sse = []
    sse_first, sse_hist, errs = {}, {}, []
    for e in sse:
        et = e.get("type")
        sse_hist[et] = sse_hist.get(et, 0) + 1
        if et not in sse_first:
            sse_first[et] = round(e["t"] - t0)
        if et == "error":
            errs.append(e.get("err"))
    finish = [e.get("finish") for e in sse if e.get("type") == "finish"]
    turn_ok = bool(saw_reasoning or saw_text)
    status = "ok" if turn_ok else ("provider_error" if (errs or "error" in sse_hist or "STREAM_ERR" in sse_hist) else "no_content")
    return {
        "prompt": prompt,
        "submit_ok": True,
        "strategy": strat,
        "turn_ok": turn_ok,
        "status": status,
        "first_think_ms": first_think,
        "first_think_visible_at_appear": first_think_vis,
        "first_answer_dom_ms": first_answer_dom,
        "sse_reasoning_start_ms": sse_first.get("reasoning-start"),
        "sse_text_start_ms": sse_first.get("text-start"),
        "sse_raw_ms": sse_first.get("raw"),
        "sse_first_ms_rel_send": sse_first,
        "sse_hist": sse_hist,
        "finish": finish,
        "sse_errors": errs,
        "think_steps": think_steps,
        "answer_steps": md_steps,
        "incremental": {
            "reasoning_delta_n": sse_hist.get("reasoning-delta", 0),
            "text_delta_n": sse_hist.get("text-delta", 0),
            "dom_think_steps": think_steps,
            "dom_answer_steps": md_steps,
        },
        "n_samples": len(timeline),
        "timeline": timeline,
    }


def run_turn(c, prompt, max_s, deadline, max_tries=3):
    attempts = []
    for k in range(max_tries):
        if time.time() > deadline:
            break
        r = measure_once(c, prompt, max_s, deadline)
        attempts.append({"try": k + 1, "status": r.get("status"), "strategy": r.get("strategy"),
                         "errors": r.get("sse_errors"), "turn_ok": r.get("turn_ok")})
        if r.get("turn_ok"):
            r["attempts"] = attempts
            return r
        # provider blip / submit fail: clear leftover input, wait for composer to unlock, retry
        clear_textarea(c)
        rec_t0 = time.time()
        while time.time() - rec_t0 < 18 and time.time() < deadline:
            try:
                s = snap(c)
            except Exception:
                s = {}
            if s.get("send") and not s.get("stop") and s.get("taEmpty"):
                break
            time.sleep(0.5)
    r = r if 'r' in dir() else {"prompt": prompt, "turn_ok": False, "status": "no_attempt"}
    r["attempts"] = attempts
    return r


def pct(a, p):
    if not a:
        return None
    a2 = sorted(a)
    k = min(len(a2) - 1, max(0, int(round((p / 100.0) * (len(a2) - 1)))))
    return a2[k]


def stats(a):
    if not a:
        return {"n": 0, "p50": None, "p95": None, "min": None, "max": None}
    return {"n": len(a), "p50": pct(a, 50), "p95": pct(a, 95), "min": min(a), "max": max(a)}


def summarize(results):
    turns = results["turns"]
    ok = [t for t in turns if t.get("turn_ok")]
    warm_only = [t for t in ok if not t.get("is_first")]
    def col(ts, key):
        return [t.get(key) for t in ts if t.get(key) is not None]
    def block(ts):
        return {
            "valid_turns": len(ts),
            "first_think_ms": stats(col(ts, "first_think_ms")),
            "sse_reasoning_start_ms": stats(col(ts, "sse_reasoning_start_ms")),
            "sse_text_start_ms": stats(col(ts, "sse_text_start_ms")),
            "first_answer_dom_ms": stats(col(ts, "first_answer_dom_ms")),
            "incr_reasoning_delta_n": stats([t["incremental"]["reasoning_delta_n"] for t in ts]),
            "incr_text_delta_n": stats([t["incremental"]["text_delta_n"] for t in ts]),
            "first_think_visible_all": all(t.get("first_think_visible_at_appear") for t in ts if t.get("first_think_ms") is not None),
            "first_think_before_text_all": all((t.get("first_think_ms") is None or t.get("sse_text_start_ms") is None or t["first_think_ms"] < t["sse_text_start_ms"]) for t in ts),
        }
    return {
        "mode": results["mode"],
        "turns_total": len(turns),
        "valid_turns": len(ok),
        "provider_error_turns": sum(1 for t in turns if t.get("status") == "provider_error"),
        "submit_failed_turns": sum(1 for t in turns if t.get("status") == "submit_failed"),
        "no_content_turns": sum(1 for t in turns if t.get("status") == "no_content"),
        "all": block(ok),
        "warm_only_excluding_first": block(warm_only),
        "first_turn": block([t for t in ok if t.get("is_first")]),
        "strategies": {s: sum(1 for t in turns if t.get("strategy") == s) for s in {t.get("strategy") for t in turns}},
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["cold", "warm"], default="warm")
    ap.add_argument("--cold-want", type=int, default=3)
    ap.add_argument("--warm-want", type=int, default=10)
    ap.add_argument("--max-attempts", type=int, default=16)
    ap.add_argument("--reuse-session", action="store_true",
                    help="warm: do NOT create a new session; measure consecutive turns in the current active session")
    ap.add_argument("--out", required=True)
    ap.add_argument("--max-s", type=float, default=22.0)
    ap.add_argument("--deadline-s", type=float, default=285.0)
    ap.add_argument("--post-settle", type=float, default=2.0,
                    help="seconds to settle after a successful turn before next (avoid terminal-state loss)")
    args = ap.parse_args()

    av = avail_mb()
    if av < 6144:
        print(json.dumps({"BLOCKED": "avail_MB=%s < 6144" % av}))
        return
    deadline = time.time() + args.deadline_s
    c = connect_agents()
    print("tee:", c.evaluate(SETUP), "avail_MB:", av, file=sys.stderr)
    results = {"mode": args.mode, "started": time.strftime("%Y-%m-%d %H:%M:%S"),
               "avail_MB_start": av, "turns": []}
    try:
        if args.mode == "cold":
            valid = 0; attempt = 0
            while valid < args.cold_want and attempt < args.max_attempts and time.time() < deadline:
                attempt += 1
                ns = new_session(c)
                if not ensure_idle(c, 12):
                    results["turns"].append({"idx": attempt, "status": "not_idle", "new_session": ns})
                    continue
                r = run_turn(c, PROMPTS[(attempt - 1) % len(PROMPTS)], args.max_s, deadline)
                r["idx"] = attempt; r["new_session"] = ns
                results["turns"].append(r)
                if r.get("turn_ok"):
                    valid += 1
                ensure_idle(c, 25)
        else:  # warm
            ns = None
            if not args.reuse_session:
                ns = new_session(c)
            clear_textarea(c)
            if not ensure_idle(c, 12):
                results["abort"] = "composer not idle at warm start"
            else:
                first = run_turn(c, PROMPTS[0], args.max_s, deadline)
                first["idx"] = "warm-0(cold-first)"; first["new_session"] = ns; first["is_first"] = True
                results["turns"].append(first)
                time.sleep(args.post_settle)
                ensure_idle(c, 25)
                valid = 0; attempt = 0
                while valid < args.warm_want and attempt < args.max_attempts and time.time() < deadline:
                    attempt += 1
                    if not ensure_idle(c, 25):
                        results["turns"].append({"idx": "warm-%d" % attempt, "status": "not_idle",
                                                 "note": "composer not idle (prev still streaming?)"})
                        clear_textarea(c)
                        continue
                    r = run_turn(c, PROMPTS[attempt % len(PROMPTS)], args.max_s, deadline)
                    r["idx"] = "warm-%d" % attempt
                    results["turns"].append(r)
                    if r.get("turn_ok"):
                        valid += 1
                        time.sleep(args.post_settle)
                        ensure_idle(c, 25)
                    else:
                        clear_textarea(c)
                        ensure_idle(c, 12)
    finally:
        c.close()

    results["ended"] = time.strftime("%Y-%m-%d %H:%M:%S")
    results["avail_MB_end"] = avail_mb()
    results["summary"] = summarize(results)
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=1)
    print(json.dumps(results["summary"], ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
