import sys, os, json, time
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _w4_baseline import CDP

c = CDP().connect(); c.send("Runtime.enable"); c.send("Page.enable")

def snap(tag):
    r = json.loads(c.evaluate(r"""(() => {
      const items=Array.from(document.querySelectorAll('[data-testid^="session-item-"]'));
      const btns=Array.from(document.querySelectorAll('button')).filter(b=>(b.offsetWidth||b.offsetHeight));
      const cand=btns.filter(b=>/会话|新建|添加|new|加/.test((b.innerText||'')+(b.getAttribute('aria-label')||'')+(b.getAttribute('title')||'')));
      return JSON.stringify({
        to: performance.timeOrigin,
        sessions: items.length,
        sessionHeads: items.slice(0,4).map(e=>({tid:e.getAttribute('data-testid'),txt:(e.innerText||'').trim().slice(0,40),cls:(e.className||'').slice(0,60)})),
        activeSessions: items.filter(e=>/active|selected|current/i.test(e.className||'')).length,
        asst: document.querySelectorAll('.message.message-assistant').length,
        user: document.querySelectorAll('.message.message-user').length,
        ta: !!document.querySelector('textarea'),
        candBtns: cand.map(b=>({txt:(b.innerText||'').trim().slice(0,20),aria:b.getAttribute('aria-label'),title:b.getAttribute('title'),cls:(b.className||'').slice(0,40)}))
      });
    })()"""))
    print("---", tag, "---")
    print(json.dumps(r, ensure_ascii=False, indent=1))
    return r

snap("before")
# click exact add session
r = c.evaluate(r"""(() => {
  const btns=Array.from(document.querySelectorAll('button'));
  let b=btns.find(x=>(x.innerText||'').trim()==='添加会话');
  if(!b)b=btns.find(x=>(x.innerText||'').includes('添加会话'));
  if(!b)return 'nobtn:'+btns.length;
  b.click(); return 'clicked:'+((b.innerText||'').trim());
})()""")
print("click", r)
time.sleep(2.0)
snap("after2s")
time.sleep(2.0)
snap("after4s")
c.close()
