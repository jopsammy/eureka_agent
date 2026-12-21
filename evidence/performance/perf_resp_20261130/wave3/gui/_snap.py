import sys, os, json
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _cdp import CDP
c = CDP().connect(); c.send("Runtime.enable")
res = json.loads(c.evaluate(r"""(() => {
  const msgs=Array.from(document.querySelectorAll('.message')).map((e,i)=>({
    i, role: e.classList.contains('message-assistant')?'assistant':(e.classList.contains('message-user')?'user':'other'),
    len:(e.innerText||'').length, head:(e.innerText||'').slice(0,70).replace(/\s+/g,' '), tail:(e.innerText||'').slice(-40).replace(/\s+/g,' ')
  }));
  const tas=Array.from(document.querySelectorAll('textarea')).map((e,i)=>({i, ph:e.getAttribute('placeholder'), vis:!!(e.offsetWidth||e.offsetHeight), vlen:(e.value||'').length}));
  const meta=[...document.querySelectorAll('.message-footer-metadata')].map(e=>(e.innerText||'').trim()).filter(Boolean);
  const root=document.querySelector('#messages')||document.querySelector('#agent-messages-scroll');
  return JSON.stringify({
    href:location.href, timeOrigin:performance.timeOrigin,
    msgs, textareas:tas, metas:meta, rootLen:root?(root.innerText||'').length:-1,
    bodyLen:(document.body.innerText||'').length,
    assistantCount:document.querySelectorAll('.message.message-assistant').length,
    userCount:document.querySelectorAll('.message.message-user').length
  });
})()"""))
print(json.dumps(res, ensure_ascii=False, indent=1))
c.close()
