import sys, os, json, time
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"D:\eureka_agent\test_reports\perf_resp_20261130\wave3\gui")
from _cdp import CDP

c = CDP(port=9333).connect()
c.send("Runtime.enable"); c.send("Page.enable")

# ensure on agents page
c.evaluate("if(!location.hash.includes('/agents')) location.hash='#/agents'")
time.sleep(2)

# create fresh session
print("add:", c.evaluate(r"""(function(){var b=Array.from(document.querySelectorAll('button')).find(x=>(x.innerText||'').trim()==='添加会话');if(b){b.click();return 'clicked'}return 'notfound'})()"""))
time.sleep(1.2)
# close any model popover
c.send("Input.dispatchKeyEvent", {"type":"keyDown","key":"Escape","code":"Escape","windowsVirtualKeyCode":27})
c.send("Input.dispatchKeyEvent", {"type":"keyUp","key":"Escape","code":"Escape","windowsVirtualKeyCode":27})
time.sleep(0.4)

def set_ta(text):
    js = r"""(()=>{const el=document.querySelector('textarea');if(!el)return JSON.stringify({ok:false});el.focus();const d=Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value');d.set.call(el,%s);el.dispatchEvent(new Event('input',{bubbles:true}));el.dispatchEvent(new Event('change',{bubbles:true}));return JSON.stringify({ok:true,v:el.value.length});})()""" % json.dumps(text)
    return json.loads(c.evaluate(js))

STATE = r"""(()=>{
  const asst=document.querySelectorAll('.message.message-assistant');
  let last=asst[asst.length-1]; let t=last?last.innerText:'';
  // reasoning block heuristic: look for thinking/折叠 text
  return JSON.stringify({now:performance.now(),to:performance.timeOrigin,asst:asst.length,len:t.length,tail:t.slice(-30)});
})()"""

ta = set_ta("用一个具体例子说明：为什么把治理逻辑写进提示词不如独立治理层可靠？两三句话即可。")
print("set_ta:", ta)
time.sleep(0.1)
base = json.loads(c.evaluate(STATE))
t_send = float(c.evaluate("performance.now()"))
c.send("Input.dispatchKeyEvent", {"type":"keyDown","key":"Enter","code":"Enter","windowsVirtualKeyCode":13,"nativeVirtualKeyCode":13,"text":"\r","unmodifiedText":"\r"})
c.send("Input.dispatchKeyEvent", {"type":"char","key":"Enter","code":"Enter","windowsVirtualKeyCode":13,"text":"\r","unmodifiedText":"\r"})
c.send("Input.dispatchKeyEvent", {"type":"keyUp","key":"Enter","code":"Enter","windowsVirtualKeyCode":13,"nativeVirtualKeyCode":13})

first_any=None; first_grow=None; last_len=0; stable=0; t0=time.time()
samples=[]
while time.time()-t0 < 60:
    try: s=json.loads(c.evaluate(STATE))
    except Exception as e:
        samples.append({"t":round((time.time()-t0)*1000),"err":str(e)[:80]}); time.sleep(0.15); continue
    dt=round(s["now"]-t_send,1)
    if abs(s["to"]-base["to"])>1:
        samples.append({"t":round((time.time()-t0)*1000),"reload":True}); break
    if first_any is None and s["asst"]>base["asst"] and s["len"]>0:
        first_any=dt
    if s["len"]>last_len: 
        if first_grow is None and s["asst"]>base["asst"]: first_grow=dt
        stable=0
    else:
        stable+=1
    last_len=s["len"]
    samples.append({"dt":dt,"asst":s["asst"],"len":s["len"]})
    if s["asst"]>base["asst"] and s["len"]>0 and stable>=10:
        break
    time.sleep(0.15)

print(json.dumps({"base_asst":base["asst"],"first_any_ms":first_any,"first_grow_ms":first_grow,"final_len":last_len,"n_samples":len(samples),"elapsed_s":round(time.time()-t0,1),"last_samples":samples[-5:]}, ensure_ascii=False, indent=1))
c.close()
