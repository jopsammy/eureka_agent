import sys, json, time
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"D:\eureka_agent\test_reports\perf_resp_20261130\wave3\gui")
from _cdp import CDP

c = CDP(port=9333).connect(); c.send("Runtime.enable"); c.send("Page.enable")
c.evaluate(r"""(()=>{const el=document.querySelector('textarea');el.focus();const d=Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value');d.set.call(el,'测试');el.dispatchEvent(new Event('input',{bubbles:true}));el.dispatchEvent(new Event('change',{bubbles:true}));})()""")
time.sleep(0.6)
r = c.evaluate(r"""(() => {
  const res={};
  const sel='[class*="send" i],[id*="send" i],[aria-label*="发送"],[title*="发送"],[data-testid*="send" i]';
  try { res.sendish = Array.from(document.querySelectorAll(sel)).slice(0,20).map(e=>({
    tag:e.tagName, cls:(e.className||'').toString().slice(0,70), aria:e.getAttribute('aria-label'),
    title:e.getAttribute('title'), txt:(e.innerText||'').slice(0,10), vis:!!(e.offsetWidth||e.offsetHeight),
    x:Math.round(e.getBoundingClientRect().left), y:Math.round(e.getBoundingClientRect().top)}));
  } catch(e){ res.selErr=String(e); }
  const btns=[];
  document.querySelectorAll('button').forEach(b=>{ const rc=b.getBoundingClientRect();
    if(!(b.offsetWidth||b.offsetHeight)) return; if(rc.left<700) return;
    btns.push({cls:(b.className||'').toString().slice(0,60), aria:b.getAttribute('aria-label'),
      title:b.getAttribute('title'), x:Math.round(rc.left), y:Math.round(rc.top),
      w:Math.round(rc.width), svg:(b.querySelector('svg')?'yes':'no')}); });
  res.rightButtons=btns;
  const ta=document.querySelector('textarea'); let box=ta; for(let i=0;i<6&&box&&box.parentElement;i++) box=box.parentElement;
  res.composerHtmlHasSend = box? /send/i.test(box.innerHTML): null;
  res.composerSvgCount = box? box.querySelectorAll('svg').length: null;
  res.composerButtons = box? Array.from(box.querySelectorAll('button')).map(b=>({
    cls:(b.className||'').toString().slice(0,50), aria:b.getAttribute('aria-label'), title:b.getAttribute('title'),
    x:Math.round(b.getBoundingClientRect().left), y:Math.round(b.getBoundingClientRect().top),
    w:Math.round(b.getBoundingClientRect().width)})) : null;
  return JSON.stringify(res);
})()""")
print(r)
c.evaluate(r"""(()=>{const el=document.querySelector('textarea');const d=Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value');d.set.call(el,'');el.dispatchEvent(new Event('input',{bubbles:true}));})()""")
c.close()
