import sys, os, json
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _cdp import CDP
c = CDP().connect(); c.send("Runtime.enable")
res = json.loads(c.evaluate(r"""(() => {
  const root=document.querySelector('#agent-messages-scroll');
  if(!root) return JSON.stringify({err:'no root'});
  const kids=Array.from(root.children).map((e,i)=>({
    i, tag:e.tagName, cls:(e.className||'').slice(0,80),
    tid:e.getAttribute('data-testid'),
    len:(e.innerText||'').length,
    txt:(e.innerText||'').slice(0,60)
  }));
  // deeper: find message-like nodes
  const all=Array.from(root.querySelectorAll('[class]')).slice(0,120).map(e=>({
    cls:(e.className||'').toString().slice(0,60), len:(e.innerText||'').length
  })).filter(x=>x.len>0).slice(0,40);
  return JSON.stringify({kids, scrollLen:(root.innerText||'').length, all});
})()"""))
print(json.dumps(res, ensure_ascii=False, indent=1))
c.close()
