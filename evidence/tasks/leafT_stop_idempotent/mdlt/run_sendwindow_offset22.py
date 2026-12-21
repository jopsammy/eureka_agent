# -*- coding: utf-8 -*-
"""叶 T · offset-22 MDLT send-window: send 后立即点 pause（根未 busy）→ pending-stop 应中断 run。

硬判据：同 runId 终止记录恰 1（重复点击不产第二条）；DOM pause→收回；run 不得跑满 60s（被中断）。
四值如实（观测未发生=UNDECIDABLE；session.terminal 无直接计数=UNDECIDABLE 子项）。
"""
import asyncio, json, os, sys, time
for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass
sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live\pw_probe")
sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live")
import pw_prewarm
from playwright.async_api import async_playwright

ENDPOINT="http://127.0.0.1:9355"; T0=time.monotonic(); CASE_WALL=118.0
PROMPT=("请只做一件事：运行一条 bash 命令并等待它结束，不要做其他分析或规划。"
        "命令：python -c \"import time; time.sleep(60)\" 。运行期间不要输出多余文字。")

CLICK_ADDSESSION=r"""(() => {const n=(s)=>(s||'').replace(/\s+/g,'').trim();
 const b=Array.from(document.querySelectorAll('button,[role="button"]')).find(e=>n(e.textContent)==='添加会话');
 if(!b)return{clicked:false}; (b.closest('button')||b).click(); return{clicked:true};})()"""
OPEN_FIRST_SESSION=r"""(() => {const items=Array.from(document.querySelectorAll('[data-rfd-drag-handle-draggable-id]'))
   .filter(e=>/^session_\d+_/.test(e.getAttribute('data-rfd-drag-handle-draggable-id')||''));
 if(!items.length)return{opened:false,n:0}; const el=items[0];
   el.scrollIntoView({block:'center'}); (el.closest('button')||el).click();
   return{opened:true,id:el.getAttribute('data-rfd-drag-handle-draggable-id'),n:items.length};})()"""
VIS_TA="(() => Array.from(document.querySelectorAll('textarea')).filter(t=>t.offsetParent!==null).length)()"
INSTALL=r"""(() => {
 if (window.__mdlt_h){ try{ window.removeEventListener('eureka:cluster-terminal',window.__mdlt_h.push,true); window.removeEventListener('eureka:session-terminal',window.__mdlt_h.push,true); document.removeEventListener('click',window.__mdlt_h.click,true);}catch(_){} }
 window.__mdlt={term:[],clicks:0,t0:Math.round(performance.now())};
 const push=(e)=>{try{const d=e.detail||{};window.__mdlt.term.push({t:Math.round(performance.now()),id:d.id,state:d.state,scope:d.scope,runId:d.runId||null});}catch(_){}};
 const click=()=>{window.__mdlt.clicks++;}; window.__mdlt_h={push,click};
 window.addEventListener('eureka:cluster-terminal',push,true); window.addEventListener('eureka:session-terminal',push,true);
 document.addEventListener('click',click,true); return true;})()"""
TYPE_SEND=r"""(() => {const tas=Array.from(document.querySelectorAll('textarea')).filter(t=>t.offsetParent!==null);
 const text=%s; const p=Object.getPrototypeOf(document.createElement('textarea')); const set=Object.getOwnPropertyDescriptor(p,'value')?.set;
 for (const ta of tas){ try{ ta.focus(); if(set)set.call(ta,text); else ta.value=text;
   ta.dispatchEvent(new Event('input',{bubbles:true})); ta.dispatchEvent(new Event('change',{bubbles:true}));
   if((ta.value||'').length>0) return {found:true,len:ta.value.length, ph:ta.getAttribute('placeholder'), tas:tas.length}; }catch(e){} }
 return {found:false, tas:tas.length};})()"""
PRESS_ENTER=r"""(() => {const tas=Array.from(document.querySelectorAll('textarea'));
 const ta=tas.find(t=>(t.value||'').length>0)||tas.find(t=>(t.getAttribute('placeholder')||'').includes('在这里输入消息'))||tas.find(t=>t.offsetParent!==null)||tas[0]; if(!ta)return{found:false};
 ta.focus(); const ev=(ty)=>new KeyboardEvent(ty,{key:'Enter',code:'Enter',keyCode:13,which:13,bubbles:true,cancelable:true});
 ta.dispatchEvent(ev('keydown'));ta.dispatchEvent(ev('keypress'));ta.dispatchEvent(ev('keyup'));return{ok:true};})()"""
STATE=r"""(() => {const qa=(s)=>Array.from(document.querySelectorAll(s));
 return {pause:qa('svg.lucide-circle-pause').length, send:qa('svg.lucide-send').length,
  clicks:(window.__mdlt&&window.__mdlt.clicks)||0, term_n:(window.__mdlt&&window.__mdlt.term.length)||0};})()"""
CLICK_PAUSE=r"""(() => {const b=document.querySelector('svg.lucide-circle-pause')?.closest('button')||document.querySelector('svg.lucide-circle-pause');
 if(!b)return{clicked:false}; b.click(); return{clicked:true};})()"""
DOUBLE_PAUSE=r"""(() => {const b=document.querySelector('svg.lucide-circle-pause')?.closest('button')||document.querySelector('svg.lucide-circle-pause');
 if(!b)return{clicked:false}; const t0=performance.now(); b.click(); b.click(); return{clicked:true,dt_ms:Math.round(performance.now()-t0)};})()"""
GET_TERM="(() => (window.__mdlt&&window.__mdlt.term)?window.__mdlt.term.slice():[])()"

async def poll(page, js, cond, timeout, poll_s=0.2):
    t0=time.monotonic(); last=None
    while time.monotonic()-t0<timeout and time.monotonic()-T0<CASE_WALL:
        last=await page.evaluate(js)
        if cond(last): return last, round(time.monotonic()-t0,2)
        await asyncio.sleep(poll_s)
    return last, round(time.monotonic()-t0,2)

async def main():
    res={"recipe_id":"ui_stop_idempotent_double","variant":"send_window","version":"0.0.0","phase":"P1/P2",
         "ts":time.strftime("%Y-%m-%d %H:%M:%S"),"steps":[]}
    await pw_prewarm.prewarm(endpoint=ENDPOINT)
    pw=await async_playwright().start()
    try:
        browser=await pw.chromium.connect_over_cdp(ENDPOINT,timeout=15000)
        pages=[p for ctx in browser.contexts for p in ctx.pages]
        page=next((p for p in pages if "5195" in (p.url or "")),pages[0])
        await poll(page,"() => (document.body?.innerHTML||'').length",lambda v:v>1000,15)
        add=await page.evaluate(CLICK_ADDSESSION); await asyncio.sleep(2.0)
        vis=await page.evaluate(VIS_TA)
        open_fallback=None
        if vis==0:
            open_fallback=await page.evaluate(OPEN_FIRST_SESSION)
            await poll(page,"() => 1",lambda v:False,0)  # no-op keep
            try:
                await poll(page,VIS_TA,lambda v:(v or 0)>0,8)
            except Exception: pass
            vis=await page.evaluate(VIS_TA)
        res["steps"].append({"add_session":add,"visible_textarea":vis,"open_fallback":open_fallback})
        if vis==0: res["verdict"]="BLOCKED"; res["reason"]="no_input_face"; print(json.dumps(res,ensure_ascii=False,indent=2)); return
        await page.evaluate(INSTALL)
        typ=await page.evaluate(TYPE_SEND % json.dumps(PROMPT)); res["steps"].append({"type":typ})
        if not typ.get("found") or (typ.get("len") or 0)==0:
            res["verdict"]="UNDECIDABLE"; res["reason"]="type_failed_no_input"; print(json.dumps(res,ensure_ascii=False,indent=2)); return
        t_enter=time.monotonic(); await page.evaluate(PRESS_ENTER)
        # 等 pause 出现（runIntent 在 send 同步置位，通常 <1s）；一出现即点停（根尚未 busy 的 send 窗）。
        ps,_=await poll(page,STATE,lambda v:(v.get("pause",0)>0),3.0)
        if (ps.get("pause") or 0)==0:
            res["verdict"]="UNDECIDABLE"; res["reason"]="no_pause_after_send"; res["type"]=typ
            print(json.dumps(res,ensure_ascii=False,indent=2)); return
        dc=await page.evaluate(DOUBLE_PAUSE); res["send_window_double_click"]=dc; res["click_after_enter_ms"]=round((time.monotonic()-t_enter)*1000)
        # poll terminal (run 应被中断 → 早终态)
        term=[]; flips=[]; prev=None; tclick=time.monotonic()
        while time.monotonic()-tclick < 75 and time.monotonic()-T0 < CASE_WALL:
            s=await page.evaluate(STATE)
            cur="pause" if (s.get("pause") or 0)>0 else "send" if (s.get("send") or 0)>0 else "none"
            if cur!=prev: flips.append({"t":round(time.monotonic()-tclick,2),"to":cur}); prev=cur
            te=await page.evaluate(GET_TERM)
            if len(te)>len(term): term=te
            if term: break
            await asyncio.sleep(0.25)
        res["flips_after_click"]=flips
        res["term_events"]=term
        res["time_to_terminal_s"]=round(time.monotonic()-tclick,2) if term else None
        res["final_state"]=await page.evaluate(STATE)
        # second repeat click after terminal to test no 2nd record
        await asyncio.sleep(0.5)
        rep=await page.evaluate(CLICK_PAUSE); res["repeat_click_after_terminal"]=rep
        await asyncio.sleep(1.0)
        term2=await page.evaluate(GET_TERM); res["term_events_after_repeat"]=term2
        # terminal 去重 by (id,state,runId)；raw 投递数仅诊断（不作硬判据）。
        def _k(t): return (t.get("id"), t.get("state"), t.get("runId"))
        uq=[]; _seen=set()
        for t in term:
            k=_k(t)
            if k in _seen: continue
            _seen.add(k); uq.append(t)
        uq2=[]; _seen2=set()
        for t in term2:
            k=_k(t)
            if k in _seen2: continue
            _seen2.add(k); uq2.append(t)
        distinct=set([t.get("runId") for t in uq if t.get("runId")])
        dist2=set([t.get("runId") for t in uq2 if t.get("runId")])
        actual_clicks=res["final_state"].get("clicks") or 0
        ttt=res["time_to_terminal_s"]
        full60 = (ttt is None) or (ttt>=55)
        res["diagnostics"]={"raw_terminal_events":len(term),"raw_terminal_events_after_repeat":len(term2),"actual_click_count":actual_clicks}
        res["hard"]={"actual_click_count":actual_clicks,"distinct_runId":len(distinct),"distinct_runId_after_repeat":len(dist2),
                     "time_to_terminal_s":ttt,"run_completed_full_60s":full60,
                     "session_terminal":"UNDECIDABLE(no direct kernel count)"}
        # 硬判据：send-window ⇒ run_completed_full_60s=false ∧ ttt<10 ∧ distinctRunId==1（raw 不作判据）。
        if not uq:
            res["verdict"]="UNDECIDABLE"; res["reason"]="no_terminal_observed_within_window"
        elif len(distinct)>1 or len(dist2)>1:
            res["verdict"]="FAIL"; res["reason"]="multiple_run_terminal_records"
        elif ttt is not None and ttt<10 and len(distinct)==1 and len(dist2)==1:
            res["verdict"]="PASS"
        elif ttt is not None and (ttt>=10 or full60):
            res["verdict"]="FAIL"; res["reason"]="run_not_interrupted_in_10s(ttt=%s)" % ttt
        else:
            res["verdict"]="UNDECIDABLE"
        res["elapsed_s"]=round(time.monotonic()-T0,1)
        txt=json.dumps(res,ensure_ascii=False,indent=2); print(txt)
        open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"result_sendwindow_offset22.json"),"w",encoding="utf-8").write(txt)
        await browser.close()
    finally:
        await pw.stop()

asyncio.run(main())
