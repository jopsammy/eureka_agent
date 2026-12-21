import sys, json, time
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"D:\eureka_agent\test_reports\perf_resp_20261130\wave3\gui")
from _cdp import CDP
c = CDP(port=9333).connect()
c.send("Runtime.enable"); c.send("Page.enable")
c.evaluate("location.hash = '#/agents'")
time.sleep(6)
info = c.evaluate(r"""(() => {
  const q=s=>Array.from(document.querySelectorAll(s));
  const sw=document.querySelector('[role=switch]');
  return {
    readyState: document.readyState, href: location.href,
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
