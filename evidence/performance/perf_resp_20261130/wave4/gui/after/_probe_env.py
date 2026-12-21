import sys, json, time
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"D:\eureka_agent\test_reports\perf_resp_20261130\wave3\gui")
from _cdp import CDP

c = CDP(port=9333).connect(); c.send("Runtime.enable"); c.send("Page.enable")
print("url", c.cur_url)
c.evaluate("if(!location.hash.includes('/agents')) location.hash='#/agents'")
time.sleep(1.5)
pre = json.loads(c.evaluate(r"""(() => {
  const sw=document.querySelector('[role=switch]');
  const ta=document.querySelector('textarea');
  return JSON.stringify({
    ready:document.readyState, to:performance.timeOrigin, href:location.href,
    sw:sw?sw.getAttribute('aria-checked'):null,
    ta:!!ta, taPh:ta?ta.getAttribute('placeholder'):null,
    sessions:document.querySelectorAll('[data-testid^="session-item-"]').length,
    root:!!(document.querySelector('#messages')||document.querySelector('#agent-messages-scroll'))
  });
})()"""))
print("pre", json.dumps(pre, ensure_ascii=False))

# inspector: buttons within composer box (ancestors of textarea)
btns = json.loads(c.evaluate(r"""(() => {
  const ta=document.querySelector('textarea');
  if(!ta) return JSON.stringify({nobtns:true});
  let box=ta; for(let i=0;i<7&&box&&box.parentElement;i++) box=box.parentElement;
  const out=[];
  box.querySelectorAll('button').forEach(b=>{
    const r=b.getBoundingClientRect();
    if(!(b.offsetWidth||b.offsetHeight)) return;
    out.push({txt:(b.innerText||'').trim().slice(0,12), aria:b.getAttribute('aria-label'), title:b.getAttribute('title'),
      cls:(b.className||'').toString().slice(0,70), x:Math.round(r.left), y:Math.round(r.top), w:Math.round(r.width)});
  });
  return JSON.stringify(out);
})()"""))
print("composer_buttons", json.dumps(btns, ensure_ascii=False, indent=1))

# thinking selector sanity
th = json.loads(c.evaluate(r"""(() => {
  const sels=['[class*="thinking"]','[class*="reasoning"]','details','[class*="thought"]'];
  const out={};
  for(const s of sels){ out[s]=document.querySelectorAll(s).length; }
  return JSON.stringify(out);
})()"""))
print("thinking_present", json.dumps(th, ensure_ascii=False))
c.close()
