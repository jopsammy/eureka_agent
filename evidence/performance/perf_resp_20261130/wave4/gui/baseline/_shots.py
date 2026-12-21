import sys, os, json, time
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _w4_baseline import CDP, shot

c = CDP().connect(); c.send("Runtime.enable"); c.send("Page.enable")

COLD_SID = "session-item-session_1796130514976_6p7lpp93p"
WARM_SID = "session-item-session_1796131088371_6om1sv5gz"

CLICK = r"""(() => {
  const sid=%s;
  const el=document.querySelector('[data-testid="'+sid+'"]');
  if(!el) return 'notfound';
  el.click(); return 'clicked';
})()"""

INFO = r"""(() => {
  const root=document.querySelector('#messages')||document.querySelector('#agent-messages-scroll');
  const items=Array.from(document.querySelectorAll('[data-testid^="session-item-"]'));
  const act=items.find(e=>/active|selected|current/i.test(e.className||''));
  return JSON.stringify({active:act?act.getAttribute('data-testid'):null,
    rootLen:root?(root.innerText||'').length:-1,
    asst:document.querySelectorAll('.message.message-assistant').length,
    user:document.querySelectorAll('.message.message-user').length});
})()"""


def go(sid, name, wait=2.0):
    r = c.evaluate(CLICK % json.dumps(sid))
    print("click", sid, r)
    time.sleep(wait)
    for _ in range(10):
        info = json.loads(c.evaluate(INFO))
        if info["rootLen"] > 0:
            break
        time.sleep(0.4)
    print("info", json.dumps(info, ensure_ascii=False))
    p = shot(c, name)
    print("shot", p)
    return info


go(COLD_SID, "cold_first.png")
go(WARM_SID, "warm_first.png")
c.close()
