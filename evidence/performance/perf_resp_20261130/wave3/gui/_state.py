import sys, os, json
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _cdp import CDP
c = CDP().connect(); c.send("Runtime.enable")
res = json.loads(c.evaluate(r"""(() => {
  const root=document.querySelector('#agent-messages-scroll');
  const ta=document.querySelector('textarea');
  const sw=document.querySelector('[role=switch]');
  return JSON.stringify({
    href: location.href,
    timeOrigin: performance.timeOrigin,
    hasScroll: !!root,
    scrollLen: root?(root.innerText||'').length:-1,
    taPh: ta?ta.getAttribute('placeholder'):null,
    eurekaSw: sw?sw.getAttribute('aria-checked'):null,
    bodyLen: (document.body.innerText||'').length,
    lastBody: (document.body.innerText||'').slice(-400)
  });
})()"""))
print(json.dumps(res, ensure_ascii=False, indent=1))
c.close()
