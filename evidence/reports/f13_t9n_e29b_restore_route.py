import sys
sys.path.insert(0, r"d:\eureka_agent\test_reports")
from f13_t9n_e29b_cdp import ev

JS = r"""(async () => {
  if (!location.hash.includes('/agents')) location.hash = '#/agents';
  await new Promise(r => setTimeout(r, 5000));
  return JSON.stringify({ href: location.href,
    navPresent: !!document.querySelector('.agent-navbar'),
    inputShell: document.querySelectorAll('[data-testid=agent-session-inputbar-shell]').length });
})()"""

print(ev(JS, timeout=60))
