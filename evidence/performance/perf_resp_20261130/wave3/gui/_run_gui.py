import sys, os, json, time, base64, datetime
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _cdp import CDP

OUT = os.path.dirname(os.path.abspath(__file__))
CDP_PORT = 9455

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
  let tokenish=[];
  document.querySelectorAll('*').forEach(e=>{ if(e.children.length===0){const t=(e.textContent||'').trim(); if(/^[↑↓]\s*\d|tokens?$|tok\b/i.test(t) && t.length<40) tokenish.push(t);} });
  const metas=Array.from(document.querySelectorAll('.message-footer-metadata')).map(e=>(e.innerText||'').trim()).filter(Boolean);
  return JSON.stringify({
    now: performance.now(), to: performance.timeOrigin,
    asst: asst.length, user: user.length,
    lastAsstLen: txt.length, tail: txt.slice(-40),
    rootLen: root?(root.innerText||'').length:-1,
    stop: stop, tokenish: tokenish.slice(0,6), metas: metas.slice(-4)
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
    c.send("Input.dispatchKeyEvent", {"type":"keyDown","key":"Enter","code":"Enter","windowsVirtualKeyCode":13,"nativeVirtualKeyCode":13,"text":"\r","unmodifiedText":"\r"})
    c.send("Input.dispatchKeyEvent", {"type":"char","key":"Enter","code":"Enter","windowsVirtualKeyCode":13,"text":"\r","unmodifiedText":"\r"})
    c.send("Input.dispatchKeyEvent", {"type":"keyUp","key":"Enter","code":"Enter","windowsVirtualKeyCode":13,"nativeVirtualKeyCode":13})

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

def run_turn(c, prompt, max_wait_s, tag, do_shots=True):
    t0 = time.time()
    base = state(c)
    base_asst = base["asst"]; base_user = base["user"]; base_time_origin = base["to"]
    setres = set_textarea(c, prompt)
    time.sleep(0.05)
    # tSend from page clock just before enter
    t_send = float(c.evaluate("performance.now()"))
    press_enter(c)
    samples = []
    first_assistant_ms = None
    local_echo_ms = None
    first_visible_shot = None
    mid_shot = None
    saw_growth = False
    stable = 0
    last_len = None
    reload_detected = False
    first_visible_at = None
    while True:
        el = time.time() - t0
        if el > max_wait_s:
            break
        try:
            s = state(c)
        except Exception as e:
            samples.append({"t": round((time.time()-t0)*1000), "err": str(e)[:120]})
            time.sleep(0.2); continue
        if abs(s["to"] - base_time_origin) > 1:
            reload_detected = True
            break
        dt = round(s["now"] - t_send, 1)
        rec = {"dt": dt, "asst": s["asst"], "user": s["user"], "len": s["lastAsstLen"],
               "tail": s["tail"], "stop": s["stop"], "rootLen": s["rootLen"]}
        samples.append(rec)
        # local echo render
        if local_echo_ms is None and s["user"] > base_user:
            local_echo_ms = dt
        # new assistant message appeared with text
        if first_assistant_ms is None and s["asst"] > base_asst and s["lastAsstLen"] > 0:
            first_assistant_ms = dt
            first_visible_at = time.time()
            if do_shots:
                first_visible_shot = shot(c, f"{tag}_first.png")
        if s["lastAsstLen"] > 0 and s["asst"] > base_asst:
            saw_growth = True
        if first_visible_at and do_shots and mid_shot is None and (time.time()-first_visible_at) > 2.5:
            mid_shot = shot(c, f"{tag}_mid.png")
        if last_len is not None and s["lastAsstLen"] == last_len and s["asst"] > base_asst:
            stable += 1
        else:
            stable = 0
        last_len = s["lastAsstLen"]
        # terminal: stop button gone for several samples AND stable text, or stable long enough
        if saw_growth and stable >= 8 and (s["stop"] is None):
            break
        if saw_growth and stable >= 20:
            break
        # enter not registered -> fallback click
        if (time.time()-t0) > 3.5 and s["user"] <= base_user and s["asst"] <= base_asst:
            cl = click_send_fallback(c)
            rec["fallback_click"] = cl
            if not cl.get("ok"):
                pass
        time.sleep(0.2)
    end = state(c)
    if do_shots:
        end_shot = shot(c, f"{tag}_end.png")
    else:
        end_shot = None
    return {
        "tag": tag,
        "prompt": prompt,
        "set_textarea": setres,
        "base": {"asst": base_asst, "user": base_user, "to": base_time_origin},
        "t_send_page_ms": t_send,
        "local_echo_render_ms": local_echo_ms,
        "first_assistant_visible_ms": first_assistant_ms,
        "saw_growth": saw_growth,
        "reload_detected": reload_detected,
        "sample_count": len(samples),
        "samples": samples,
        "end_state": end,
        "shots": {"first": first_visible_shot, "mid": mid_shot, "end": end_shot},
        "elapsed_s": round(time.time()-t0, 1),
    }

def main():
    c = CDP().connect()
    c.send("Runtime.enable"); c.send("Page.enable")
    result = {"meta": {
        "cdp_port": CDP_PORT,
        "collected_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "page_url": c.cur_url, "page_title": c.cur_title,
    }}
    # preflight snapshot (器械自检: page loaded, eureka mode, session exists)
    pre = json.loads(c.evaluate(r"""(() => {
      const sw=document.querySelector('[role=switch]');
      return JSON.stringify({
        ready: document.readyState,
        timeOrigin: performance.timeOrigin,
        href: location.href,
        eurekaSwitch: sw?sw.getAttribute('aria-checked'):null,
        textarea: !!document.querySelector('textarea'),
        messagesRoot: !!(document.querySelector('#messages')||document.querySelector('#agent-messages-scroll')),
        sessionItems: document.querySelectorAll('[data-testid^="session-item-"]').length,
        assistantMsgs: document.querySelectorAll('.message.message-assistant').length,
        userMsgs: document.querySelectorAll('.message.message-user').length
      });
    })()"""))
    result["preflight"] = pre
    if (not pre.get("textarea")) or pre.get("eurekaSwitch") != "true":
        result["verdict"] = "BLOCKED"
        result["reason"] = "preflight failed: textarea or eureka switch not available"
        with open(os.path.join(OUT, "evidence.json"), "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=1)
        print(json.dumps({k:result[k] for k in ("verdict","reason","preflight")}, ensure_ascii=False, indent=1))
        c.close(); return

    # baseline screenshot
    result["baseline_shot"] = shot(c, "w3_baseline.png")

    prompt1 = "请用中文分点解释：为什么长程实践的 agent 需要独立的治理层，而不是把治理写进提示词？给出三点理由，每点两三句话，最后一句总结。"
    turn1 = run_turn(c, prompt1, 75, "w3_t1", do_shots=True)
    result["turn1"] = turn1

    # P0 regression: tool call turn (read-only command)
    prompt2 = "请用 bash 执行一条只读命令 `echo EUREKA_GUI_P0_OK`，然后把命令输出原样贴出来。"
    turn2 = run_turn(c, prompt2, 75, "w3_p0", do_shots=True)
    result["turn2"] = turn2

    result["meta"]["end_timeOrigin"] = float(c.evaluate("performance.timeOrigin"))
    c.close()
    with open(os.path.join(OUT, "evidence.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    # summary
    def summ(t):
        return {k: t[k] for k in ("tag","local_echo_render_ms","first_assistant_visible_ms","saw_growth","reload_detected","sample_count","elapsed_s")}
    print(json.dumps({
        "preflight": pre,
        "turn1": summ(turn1),
        "turn2": summ(turn2),
        "turn1_end": turn1["end_state"],
        "turn2_end": turn2["end_state"],
    }, ensure_ascii=False, indent=1))

if __name__ == "__main__":
    main()
