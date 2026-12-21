import sys, json, time
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"D:\eureka_agent\test_reports\perf_resp_20261130\wave3\gui")
from _cdp import CDP
c = CDP(port=9333).connect()
c.send("Runtime.enable"); c.send("Page.enable")
# click "添加会话" or a session item; then report textarea state
js = r"""(function(){
  function vis(e){return e && (e.offsetWidth||e.offsetHeight);}
  var btns = Array.from(document.querySelectorAll('button'));
  var add = btns.find(b=>vis(b) && /添加会话/.test(b.innerText||''));
  if(add){ add.click(); return JSON.stringify({clicked:'add-session', txt:(add.innerText||'').slice(0,20)}); }
  // fallback: click first session item
  var si = document.querySelector('[data-testid^="session-item-"]');
  if(si){ si.click(); return JSON.stringify({clicked:'session-item'}); }
  return JSON.stringify({clicked:null});
})()"""
print("click:", c.evaluate(js))
time.sleep(3)
info = c.evaluate(r"""(() => {
  const q=s=>Array.from(document.querySelectorAll(s));
  return {
    href: location.href,
    textarea: !!document.querySelector('textarea'),
    textareas: q('textarea').map(e=>({ph:e.getAttribute('placeholder')})).slice(0,4),
    messagesRoot: !!(document.querySelector('#messages')||document.querySelector('#agent-messages-scroll')),
    asstMsgs: q('.message.message-assistant').length,
    userMsgs: q('.message.message-user').length,
    bodyText: (document.body.innerText||'').slice(-400)
  };
})()""")
print(json.dumps(info, ensure_ascii=False, indent=1))
c.close()
