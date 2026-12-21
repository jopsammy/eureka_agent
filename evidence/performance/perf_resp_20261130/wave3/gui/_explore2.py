import sys, os, json
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _cdp import CDP
c = CDP().connect(); c.send("Runtime.enable"); c.send("Page.enable")
info = json.loads(c.evaluate(r"""(() => {
  const q=s=>Array.from(document.querySelectorAll(s));
  return JSON.stringify({
    readyState: document.readyState,
    timeOrigin: performance.timeOrigin,
    testids: q('[data-testid]').map(e=>({id:e.getAttribute('data-testid'),tag:e.tagName,txt:(e.innerText||'').slice(0,30)})),
    textareas: q('textarea').map(e=>({ph:e.getAttribute('placeholder'),id:e.id,cls:(e.className||'').slice(0,60),vis:!!(e.offsetWidth||e.offsetHeight)})),
    editables: q('[contenteditable]').map(e=>({tag:e.tagName,ce:e.getAttribute('contenteditable'),cls:(e.className||'').slice(0,50)})),
    buttons: q('button').map(e=>({aria:e.getAttribute('aria-label'),txt:(e.innerText||'').slice(0,20),tid:e.getAttribute('data-testid'),cls:(e.className||'').slice(0,40)})),
    switches: q('[role=switch]').map(e=>({aria:e.getAttribute('aria-label'),checked:e.getAttribute('aria-checked'),cls:(e.className||'').slice(0,40)})),
    bodyText: (document.body.innerText||'').slice(0,2500)
  });
})()"""))
print(json.dumps(info, ensure_ascii=False, indent=1))
c.close()
