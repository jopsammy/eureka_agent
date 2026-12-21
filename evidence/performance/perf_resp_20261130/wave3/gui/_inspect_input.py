import sys, os, json
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _cdp import CDP
c = CDP().connect(); c.send("Runtime.enable")
res = json.loads(c.evaluate(r"""(() => {
  const ta=document.querySelector('textarea');
  let box=ta; for(let i=0;i<6&&box&&box.parentElement;i++){box=box.parentElement;}
  const scopes=[['textarea',ta],['box',box]];
  const btns=Array.from(document.querySelectorAll('button')).map((e,i)=>({
    i, aria:e.getAttribute('aria-label'), title:e.getAttribute('title'),
    tid:e.getAttribute('data-testid'), cls:(e.className||'').toString().slice(0,45),
    html:(e.innerHTML||'').slice(0,80).replace(/\s+/g,' '),
    vis:!!(e.offsetWidth||e.offsetHeight)
  }));
  // near textarea: buttons inside box
  let near=[]; if(box){ near=Array.from(box.querySelectorAll('button')).map(e=>({aria:e.getAttribute('aria-label'),title:e.getAttribute('title'),cls:(e.className||'').toString().slice(0,40),html:(e.innerHTML||'').slice(0,60).replace(/\s+/g,' ')})); }
  // token-ish text
  const tk=[...document.querySelectorAll('*')].filter(e=>e.children.length===0 && /token|Token|↑|↓|\btok\b/.test(e.textContent||'')).slice(0,20).map(e=>({tag:e.tagName,txt:(e.textContent||'').slice(0,40),cls:(e.className||'').toString().slice(0,40)}));
  return JSON.stringify({near, btns, tokenish:tk});
})()"""))
print(json.dumps(res, ensure_ascii=False, indent=1))
c.close()
