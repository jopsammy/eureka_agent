# -*- coding: utf-8 -*-
"""叶 T · offset-22 MDLT P1/P2: ui_stop_idempotent_double (DOM flip + root terminal-event count).

只读驱动（除注入一次提示词 + 连点 pause 外不改产品）。代码级时间墙（step<=30s / case<=120s / stall 30s）。
输出 result JSON（stdout + 文件）。不伪造：观测未发生即 UNDECIDABLE。
"""
import asyncio, json, os, sys, time
for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live\pw_probe")
sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live")
import pw_prewarm
from playwright.async_api import async_playwright

ENDPOINT = "http://127.0.0.1:9355"
T0 = time.monotonic()
CASE_WALL = 118.0

PROMPT = ("请只做一件事：运行一条 bash 命令并等待它结束，不要做其他分析或规划。"
          "命令：python -c \"import time; time.sleep(40)\" 。运行期间不要输出多余文字。")

INSTALL = r"""(() => {
  if (window.__mdlt_h) {
    try {
      window.removeEventListener('eureka:cluster-terminal', window.__mdlt_h.push, true);
      window.removeEventListener('eureka:session-terminal', window.__mdlt_h.push, true);
      document.removeEventListener('click', window.__mdlt_h.click, true);
    } catch(_){}
  }
  window.__mdlt = { term: [], clicks: 0, t0: Math.round(performance.now()), installed: true };
  const push = (e) => { try { const d=e.detail||{}; window.__mdlt.term.push({t:Math.round(performance.now()), id:d.id, state:d.state, scope:d.scope, runId:d.runId||null}); } catch(_){} };
  const click = () => { window.__mdlt.clicks++; };
  window.__mdlt_h = { push, click };
  window.addEventListener('eureka:cluster-terminal', push, true);
  window.addEventListener('eureka:session-terminal', push, true);
  document.addEventListener('click', click, true);
  return {installed:true};
})()"""

TYPE_SEND = r"""(() => {
  const tas = Array.from(document.querySelectorAll('textarea'));
  const ta = tas.find(t => (t.getAttribute('placeholder')||'').includes('在这里输入消息')) || tas.find(t => t.offsetParent!==null) || tas[0];
  if (!ta) return {found:false};
  const proto = Object.getPrototypeOf(ta);
  const setter = Object.getOwnPropertyDescriptor(proto, 'value')?.set;
  const text = %s;
  ta.focus();
  if (setter) setter.call(ta, text); else ta.value = text;
  ta.dispatchEvent(new Event('input', {bubbles:true}));
  ta.dispatchEvent(new Event('change', {bubbles:true}));
  return {found:true, len:ta.value.length, ph: ta.getAttribute('placeholder')};
})()"""

PRESS_ENTER = r"""(() => {
  const tas = Array.from(document.querySelectorAll('textarea'));
  const ta = tas.find(t => (t.getAttribute('placeholder')||'').includes('在这里输入消息')) || tas.find(t => t.offsetParent!==null) || tas[0];
  if (!ta) return {found:false};
  ta.focus();
  const ev=(type)=>new KeyboardEvent(type,{key:'Enter',code:'Enter',keyCode:13,which:13,bubbles:true,cancelable:true});
  ta.dispatchEvent(ev('keydown'));
  ta.dispatchEvent(ev('keypress'));
  ta.dispatchEvent(ev('keyup'));
  return {dispatched:true};
})()"""

STATE = r"""(() => {
  const qa=(s)=>Array.from(document.querySelectorAll(s));
  return { pause: qa('svg.lucide-circle-pause').length, send: qa('svg.lucide-send').length,
           clicks: (window.__mdlt&&window.__mdlt.clicks)||0,
           term_n: (window.__mdlt&&window.__mdlt.term.length)||0 };
})()"""

DOUBLE_CLICK_PAUSE = r"""(() => {
  const btn = document.querySelector('svg.lucide-circle-pause')?.closest('button') || document.querySelector('svg.lucide-circle-pause');
  if (!btn) return {clicked:false, reason:'pause_not_found'};
  const r = btn.getBoundingClientRect();
  const t0 = performance.now();
  btn.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,clientX:r.x+r.width/2,clientY:r.y+r.height/2}));
  btn.click();
  btn.click();
  btn.dispatchEvent(new MouseEvent('mouseup',{bubbles:true,clientX:r.x+r.width/2,clientY:r.y+r.height/2}));
  return {clicked:true, dt_ms: Math.round(performance.now()-t0), rect:{x:r.x,y:r.y,w:r.width,h:r.height}};
})()"""

GET_TERM = "(() => (window.__mdlt && window.__mdlt.term) ? window.__mdlt.term.slice() : [])()"

async def poll(page, js, cond, timeout, poll_s=0.25):
    t0=time.monotonic(); last=None
    while time.monotonic()-t0 < timeout and time.monotonic()-T0 < CASE_WALL:
        last=await page.evaluate(js)
        if cond(last): return last, round(time.monotonic()-t0,1)
        await asyncio.sleep(poll_s)
    return last, round(time.monotonic()-t0,1)

async def main():
    res={"recipe_id":"ui_stop_idempotent_double","version":"0.0.0","phase":"P1/P2",
         "ts":time.strftime("%Y-%m-%d %H:%M:%S"),"steps":[], "verdict":None}
    await pw_prewarm.prewarm(endpoint=ENDPOINT)
    pw = await async_playwright().start()
    try:
        browser = await pw.chromium.connect_over_cdp(ENDPOINT, timeout=15000)
        pages=[p for ctx in browser.contexts for p in ctx.pages]
        page=next((p for p in pages if "5195" in (p.url or "")), pages[0])
        # ensure content
        await poll(page, "() => (document.body?.innerHTML||'').length", lambda v: v>1000, 10)
        st=await page.evaluate(STATE); res["steps"].append({"ensure":st})
        if (st.get("pause") or 0)==0 and await page.evaluate("() => !!document.querySelector('textarea')") is False:
            res["verdict"]="BLOCKED"; res["reason"]="no_input_face"; print(json.dumps(res,ensure_ascii=False,indent=2)); return
        await page.evaluate(INSTALL)
        res["steps"].append({"install":True})
        typed=await page.evaluate(TYPE_SEND % json.dumps(PROMPT)); res["steps"].append({"type":typed})
        if not typed.get("found"): res["verdict"]="UNDECIDABLE"; res["reason"]="no_textarea"; print(json.dumps(res,ensure_ascii=False,indent=2)); return
        await page.evaluate(PRESS_ENTER); res["steps"].append({"enter":True})
        # 等真正 run 起来（recipe 要求「等 running」）：pause 可能在 send 瞬间就由 runIntent 点亮，
        # 故等 >=12s 让模型进入工具执行/长任务，再做连点（避免落在 send→run 窗口造成 no-op）。
        enter_t = time.monotonic()
        run_evidence = []
        while time.monotonic() - enter_t < 12 and time.monotonic() - T0 < CASE_WALL:
            s = await page.evaluate(STATE)
            body = await page.evaluate("() => (document.body?.innerText||'').length")
            run_evidence.append({"t": round(time.monotonic()-enter_t,1), "pause": s.get("pause"), "send": s.get("send"), "body_len": body})
            await asyncio.sleep(1.0)
        res["run_wait"] = run_evidence
        pause_state = await page.evaluate(STATE)
        res["pause_state"] = pause_state
        if (pause_state.get("pause") or 0) == 0:
            res["verdict"]="UNDECIDABLE"; res["reason"]="pause_lost_before_click"; res["term"]=await page.evaluate(GET_TERM)
            print(json.dumps(res,ensure_ascii=False,indent=2)); return
        # double click
        dc=await page.evaluate(DOUBLE_CLICK_PAUSE); res["double_click"]=dc
        # poll for terminal: pause gone and send present OR term events
        flip_hist=[]; flips=0; prev="pause"; tdc=time.monotonic()
        term_seen=[]
        while time.monotonic()-tdc < 55 and time.monotonic()-T0 < CASE_WALL:
            s=await page.evaluate(STATE)
            cur = "pause" if (s.get("pause") or 0)>0 else ("send" if (s.get("send") or 0)>0 else "none")
            if cur!=prev:
                flips+=1; flip_hist.append({"t":round(time.monotonic()-tdc,2),"from":prev,"to":cur}); prev=cur
            te=await page.evaluate(GET_TERM)
            if len(te)>len(term_seen): term_seen=te
            if term_seen and cur in ("send","none"):
                break
            await asyncio.sleep(0.25)
        res["flip_hist"]=flip_hist; res["flips"]=flips
        res["term_events"]=term_seen
        res["final_state"]=await page.evaluate(STATE)
        res["elapsed_s"]=round(time.monotonic()-T0,1)
        # judge：terminal 按 (id,state,runId) 去重；raw 投递数仅诊断（不作硬判据）。
        def _key(t): return (t.get("id"), t.get("state"), t.get("runId"))
        uniq=[]; _seen=set()
        for t in term_seen:
            k=_key(t)
            if k in _seen: continue
            _seen.add(k); uniq.append(t)
        root_terms=[t for t in uniq if (t.get("scope") in ("root","subtree") or t.get("state") in ("cancelled","failed"))]
        distinct_run=set([t.get("runId") for t in root_terms if t.get("runId")])
        actual_clicks=res["final_state"].get("clicks") or 0
        res["diagnostics"]={"raw_terminal_events":len(term_seen)}
        res["hard"]={"actual_click_count":actual_clicks,"distinct_run_terminal":len(distinct_run),
                     "dom_flip_count":flips,"session_terminal":"UNDECIDABLE(no direct kernel count)"}
        if not dc.get("clicked"):
            res["verdict"]="UNDECIDABLE"; res["reason"]="pause_click_failed"
        elif actual_clicks!=2:
            res["verdict"]="UNDECIDABLE"; res["reason"]="click_count_not_2(actual=%d)" % actual_clicks
        elif len(distinct_run)>1 or flips>1:
            res["verdict"]="FAIL"; res["reason"]="multiple_terminal_or_flip"
        elif len(distinct_run)==1 and flips==1:
            res["verdict"]="PASS"
        else:
            res["verdict"]="UNDECIDABLE"
        txt=json.dumps(res,ensure_ascii=False,indent=2); print(txt)
        open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"result_ui_stop_idempotent_double.json"),"w",encoding="utf-8").write(txt)
        await browser.close()
    finally:
        await pw.stop()

asyncio.run(main())
