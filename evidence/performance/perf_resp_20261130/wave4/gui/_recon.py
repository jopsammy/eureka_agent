import sys, os, json, urllib.request
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"D:\eureka_agent\test_reports\perf_resp_20261130\wave3\gui")
from _cdp import CDP

PORT = 9333
c = CDP(port=PORT).connect()
c.send("Runtime.enable"); c.send("Page.enable")
print("URL", c.cur_url, "TITLE", c.cur_title)
info = c.evaluate(r"""(() => {
  const q=s=>Array.from(document.querySelectorAll(s));
  const sw=document.querySelector('[role=switch]');
  return {
    readyState: document.readyState,
    timeOrigin: performance.timeOrigin,
    href: location.href,
    eurekaSwitch: sw?sw.getAttribute('aria-checked'):null,
    textarea: !!document.querySelector('textarea'),
    textareas: q('textarea').map(e=>({ph:e.getAttribute('placeholder'),id:e.id})),
    messagesRoot: !!(document.querySelector('#messages')||document.querySelector('#agent-messages-scroll')),
    sessionItems: q('[data-testid^="session-item-"]').length,
    asstMsgs: q('.message.message-assistant').length,
    userMsgs: q('.message.message-user').length,
    newChatButtons: q('button').filter(b=>/新建|新会话|new|new chat/i.test((b.getAttribute('aria-label')||'')+(b.getAttribute('title')||'')+(b.innerText||''))).map(b=>({aria:b.getAttribute('aria-label'),txt:(b.innerText||'').slice(0,20),tid:b.getAttribute('data-testid')})).slice(0,8),
    bodyText: (document.body.innerText||'').slice(0,600)
  };
})()""")
print(json.dumps(info, ensure_ascii=False, indent=1))
c.close()
