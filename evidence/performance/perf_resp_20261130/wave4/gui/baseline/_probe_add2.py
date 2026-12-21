import sys, os, json, time
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _w4_baseline import CDP

c = CDP().connect(); c.send("Runtime.enable"); c.send("Page.enable")

def rd():
    return json.loads(c.evaluate(r"""(() => {
      const items=Array.from(document.querySelectorAll('[data-testid^="session-item-"]'));
      const act=items.find(e=>/active|selected|current/i.test(e.className||''));
      const body=document.body.innerText||'';
      return JSON.stringify({
        sid: act?act.getAttribute('data-testid'):null,
        asst: document.querySelectorAll('.message.message-assistant').length,
        user: document.querySelectorAll('.message.message-user').length,
        ta: !!document.querySelector('textarea'),
        hasDeep: body.indexOf('deepseek-flash')>=0,
        hasEsc: body.indexOf('ESC')>=0,
        bodyHead: body.slice(0,200)
      });
    })()"""))

print("before", json.dumps(rd(), ensure_ascii=False))
r = c.evaluate(r"""(() => {
  const btns=Array.from(document.querySelectorAll('button'));
  let b=btns.find(x=>(x.innerText||'').trim()==='添加会话');
  if(!b)b=btns.find(x=>(x.innerText||'').includes('添加会话'));
  if(!b)return 'nobtn';
  b.click(); return JSON.stringify({txt:(b.innerText||'').trim(),
    rect:b.getBoundingClientRect()});
})()""")
print("click", r)
for i in range(20):
    time.sleep(0.5)
    print(i, json.dumps(rd(), ensure_ascii=False))
c.close()
