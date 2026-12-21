import sys, os, json, time
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _cdp import CDP
c = CDP().connect(); c.send("Runtime.enable"); c.send("Page.enable")
print("before", c.evaluate("performance.timeOrigin"))
r = c.evaluate(r"""(() => {
  const btns=Array.from(document.querySelectorAll('button'));
  let b=btns.find(x=>(x.innerText||'').trim()==='添加会话');
  if(!b) b=btns.find(x=>(x.innerText||'').includes('添加会话'));
  if(!b) return JSON.stringify({ok:false,n:btns.length});
  b.click();
  return JSON.stringify({ok:true, txt:(b.innerText||'').trim()});
})()""")
print("click", r)
time.sleep(2.5)
snap = json.loads(c.evaluate(r"""(() => {
  const root=document.querySelector('#messages')||document.querySelector('#agent-messages-scroll');
  return JSON.stringify({
    to:performance.timeOrigin,
    url:location.href,
    asst:document.querySelectorAll('.message.message-assistant').length,
    user:document.querySelectorAll('.message.message-user').length,
    rootLen: root?(root.innerText||'').length:-1,
    bodyLen:(document.body.innerText||'').length,
    bodyHead:(document.body.innerText||'').slice(0,300),
    taPh: (document.querySelector('textarea')||{}).getAttribute?document.querySelector('textarea').getAttribute('placeholder'):null
  });
})()"""))
print(json.dumps(snap, ensure_ascii=False, indent=1))
c.close()
