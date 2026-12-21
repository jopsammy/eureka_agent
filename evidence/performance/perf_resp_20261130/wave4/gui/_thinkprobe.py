import sys, json, time
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"D:\eureka_agent\test_reports\perf_resp_20261130\wave3\gui")
from _cdp import CDP
c = CDP(port=9333).connect(); c.send("Runtime.enable"); c.send("Page.enable")
c.evaluate("if(!location.hash.includes('/agents')) location.hash='#/agents'")
time.sleep(2)
c.evaluate(r"""(function(){var b=Array.from(document.querySelectorAll('button')).find(x=>(x.innerText||'').trim()==='添加会话');if(b)b.click();})()""")
time.sleep(1.2)
for t in ("keyDown","keyUp"):
    c.send("Input.dispatchKeyEvent", {"type":t,"key":"Escape","code":"Escape","windowsVirtualKeyCode":27})
time.sleep(0.4)
js_set = r"""(()=>{const el=document.querySelector('textarea');el.focus();const d=Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value');d.set.call(el,%s);el.dispatchEvent(new Event('input',{bubbles:true}));return el.value.length;})()""" % json.dumps("举一个生活中的类比，说明独立裁判比自我检查更可靠。两三句话。")
print("set", c.evaluate(js_set)); time.sleep(0.1)
PROBE = r"""(()=>{
  function q(s){return Array.from(document.querySelectorAll(s));}
  const asst=q('.message.message-assistant');
  const last=asst[asst.length-1];
  // find reasoning/thinking blocks in last message or anywhere recent
  const thinkSel=['[class*="reasoning"]','[class*="thinking"]','[class*="think"]','details','[class*="thought"]'];
  let thinkLen=0, thinkCount=0;
  thinkSel.forEach(s=>{ q(s).forEach(e=>{ if(e.offsetWidth||e.offsetHeight){thinkCount++; thinkLen+=(e.innerText||'').length;} }); });
  return JSON.stringify({now:performance.now(),to:performance.timeOrigin,
    asstN:asst.length, lastLen: last?(last.innerText||'').length:0,
    lastHTML: last? (last.innerHTML||'').slice(0,300):'',
    thinkCount: thinkCount, thinkLen: thinkLen});
})()"""
base=json.loads(c.evaluate(PROBE)); t_send=float(c.evaluate("performance.now()"))
c.send("Input.dispatchKeyEvent", {"type":"keyDown","key":"Enter","code":"Enter","windowsVirtualKeyCode":13,"text":"\r","unmodifiedText":"\r"})
c.send("Input.dispatchKeyEvent", {"type":"char","key":"Enter","code":"Enter","windowsVirtualKeyCode":13,"text":"\r","unmodifiedText":"\r"})
c.send("Input.dispatchKeyEvent", {"type":"keyUp","key":"Enter","code":"Enter","windowsVirtualKeyCode":13})
timeline=[]; t0=time.time()
while time.time()-t0<30:
    try: s=json.loads(c.evaluate(PROBE))
    except Exception as e: timeline.append({"t":round((time.time()-t0)*1000),"err":str(e)[:60]}); time.sleep(0.15); continue
    dt=round(s["now"]-t_send,0)
    timeline.append({"dt":dt,"asstN":s["asstN"],"lastLen":s["lastLen"],"thinkLen":s["thinkLen"]})
    if s["asstN"]>base["asstN"] and s["lastLen"]>0 and len(timeline)>4:
        # stop a bit after stable
        pass
    if dt>12000: break
    time.sleep(0.2)
# print key moments: first think>0, first lastLen>0
first_think=next((x["dt"] for x in timeline if x.get("thinkLen",0)>0), None)
first_last=next((x["dt"] for x in timeline if x.get("lastLen",0)>0 and x.get("asstN",0)>base["asstN"]), None)
print(json.dumps({"base":base,"first_think_ms":first_think,"first_assistant_text_ms":first_last,"tail":timeline[-8:]}, ensure_ascii=False, indent=1))
c.close()
