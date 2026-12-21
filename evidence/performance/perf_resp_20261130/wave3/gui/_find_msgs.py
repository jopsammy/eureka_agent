import sys, os, json
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _cdp import CDP
c = CDP().connect(); c.send("Runtime.enable")
res = json.loads(c.evaluate(r"""(() => {
  const all=Array.from(document.querySelectorAll('*'));
  const hits=all.filter(e=>e.children.length===0 && (e.textContent||'').includes('顺带一句现状感知'));
  const out=[];
  for(const h of hits.slice(0,2)){
    let chain=[]; let e=h;
    for(let d=0; d<10 && e; d++){ chain.push({tag:e.tagName, tid:e.getAttribute&&e.getAttribute('data-testid'), id:e.id, cls:(e.className||'').toString().slice(0,70), len:(e.innerText||'').length}); e=e.parentElement; }
    out.push(chain);
  }
  // candidate scroll containers
  const cands=[...document.querySelectorAll('[id*="message"],[class*="message"],[id*="Message"]')].slice(0,30).map(e=>({id:e.id,cls:(e.className||'').toString().slice(0,60),len:(e.innerText||'').length,tid:e.getAttribute('data-testid')}));
  return JSON.stringify({hits:hits.length, chains:out, cands});
})()"""))
print(json.dumps(res, ensure_ascii=False, indent=1))
c.close()
