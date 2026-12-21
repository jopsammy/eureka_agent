import sys, os, json, time
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"D:\eureka_agent\test_reports\perf_resp_20261130\wave3\gui")
from _cdp import CDP
PORT=9333
c = CDP(port=PORT).connect()
c.send("Runtime.enable"); c.send("Page.enable"); c.send("Log.enable")
c.send("Page.reload", {"ignoreCache": True})
time.sleep(5)
info = c.evaluate(r"""(() => {
  const q=s=>Array.from(document.querySelectorAll(s));
  const sw=document.querySelector('[role=switch]');
  return {
    readyState: document.readyState, timeOrigin: performance.timeOrigin, href: location.href,
    eurekaSwitch: sw?sw.getAttribute('aria-checked'):null,
    textarea: !!document.querySelector('textarea'),
    messagesRoot: !!(document.querySelector('#messages')||document.querySelector('#agent-messages-scroll')),
    sessionItems: q('[data-testid^="session-item-"]').length,
    asstMsgs: q('.message.message-assistant').length,
    bodyText: (document.body.innerText||'').slice(0,700)
  };
})()""")
print(json.dumps(info, ensure_ascii=False, indent=1))
c.close()
