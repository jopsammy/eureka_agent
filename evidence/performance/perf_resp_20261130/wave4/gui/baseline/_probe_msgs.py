import sys, os, json, time
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _w4_baseline import CDP

c = CDP().connect(); c.send("Runtime.enable"); c.send("Page.enable")

JS = r"""(() => {
  const msgs=Array.from(document.querySelectorAll('.message'));
  const tail=msgs.slice(-6).map(e=>{
    const attrs={}; for(const a of e.attributes){ if(/data-|id|key/.test(a.name)) attrs[a.name]=a.value.slice(0,40); }
    return {cls:(e.className||'').slice(0,70), len:(e.innerText||'').length, head:(e.innerText||'').slice(0,24), attrs};
  });
  const ta=document.querySelector('textarea');
  const root=document.querySelector('#messages')||document.querySelector('#agent-messages-scroll');
  return JSON.stringify({
    totalMsgs: msgs.length,
    asst: document.querySelectorAll('.message.message-assistant').length,
    user: document.querySelectorAll('.message.message-user').length,
    lastRole: msgs.length? (/message-assistant/.test(msgs[msgs.length-1].className)?'assistant':(/message-user/.test(msgs[msgs.length-1].className)?'user':'other')) : null,
    tail, taVal: ta?ta.value.length:null, rootLen: root?(root.innerText||'').length:-1,
    rootScroll: root? root.scrollTop : null, rootScrollH: root? root.scrollHeight:null
  });
})()"""


def rd(tag):
    print("---", tag, "---")
    print(json.dumps(json.loads(c.evaluate(JS)), ensure_ascii=False, indent=1))


rd("now")
# test send
r = c.evaluate(r"""(() => {
  const ta=document.querySelector('textarea');
  if(!ta) return 'no ta';
  ta.focus();
  const d=Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype,'value');
  d.set.call(ta, 'PROBE_SEND_TEST');
  ta.dispatchEvent(new Event('input',{bubbles:true}));
  ta.dispatchEvent(new Event('change',{bubbles:true}));
  return 'set:'+ta.value.length;
})()""")
print("set", r)
time.sleep(0.2)
rd("after-set")
# press enter
c.send("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13, "text": "\r", "unmodifiedText": "\r"})
c.send("Input.dispatchKeyEvent", {"type": "char", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13, "text": "\r", "unmodifiedText": "\r"})
c.send("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Enter", "code": "Enter", "windowsVirtualKeyCode": 13, "nativeVirtualKeyCode": 13})
for i in range(8):
    time.sleep(0.5)
    rd("t+%.1f" % ((i+1)*0.5))
c.close()
