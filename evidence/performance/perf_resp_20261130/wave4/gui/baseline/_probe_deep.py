import sys, os, json, time
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _w4_baseline import CDP, shot

c = CDP().connect(); c.send("Runtime.enable"); c.send("Page.enable")

JS = r"""(() => {
  const items=Array.from(document.querySelectorAll('[data-testid^="session-item-"]'));
  const root=document.querySelector('#messages')||document.querySelector('#agent-messages-scroll');
  const asst=Array.from(document.querySelectorAll('.message.message-assistant'));
  const sel=items.filter(e=>/active|selected|current/i.test(e.className||''));
  return JSON.stringify({
    items: items.map(e=>({tid:e.getAttribute('data-testid'),cls:(e.className||'').slice(0,80),txt:(e.innerText||'').trim().slice(0,20)})).slice(0,10),
    activeCount: sel.length,
    activeIds: sel.map(e=>e.getAttribute('data-testid')),
    asst: asst.length,
    user: document.querySelectorAll('.message.message-user').length,
    asstTexts: asst.map(e=>(e.innerText||'').slice(0,30)),
    rootTextLen: root?(root.innerText||'').length:-1,
    bodyHead:(document.body.innerText||'').slice(0,140)
  });
})()"""


def deep(tag):
    print("---", tag, "---")
    print(json.dumps(json.loads(c.evaluate(JS)), ensure_ascii=False, indent=1))


deep("now")
shot(c, "_diag_now.png")
r = c.evaluate(r"""(() => {
  const btns=Array.from(document.querySelectorAll('button'));
  let b=btns.find(x=>(x.innerText||'').trim()==='添加会话');
  if(!b) return 'nobtn';
  b.click(); return 'clicked';
})()""")
print("click", r)
time.sleep(2.5)
deep("after2.5s")
shot(c, "_diag_after_add.png")
time.sleep(2.5)
deep("after5s")
c.close()
