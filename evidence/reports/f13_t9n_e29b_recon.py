# -*- coding: utf-8 -*-
"""T9-N6a/E29-β：页面前置 recon（agent 挂点 / 黑盒 api / 一键启动按钮）。"""
import json
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"d:\eureka_agent\test_reports")
from f13_t9n_e29b_cdp import ev  # noqa: E402

EXPR = r"""JSON.stringify({
  href: location.href,
  navPresent: !!document.querySelector('.agent-navbar'),
  navText: (document.querySelector('.agent-navbar')||{}).innerText || null,
  bbNodes: document.querySelectorAll('[data-blackbox]').length,
  inputShell: !!document.querySelector('[data-testid=agent-session-inputbar-shell]'),
  buttons: Array.from(document.querySelectorAll('button')).map(b=>(b.innerText||'').trim()).filter(Boolean).slice(0,50),
  apiTop: window.api ? Object.keys(window.api).slice(0,40) : null,
  bb: window.api && window.api.blackbox ? Object.keys(window.api.blackbox) : null,
  idePanel: window.api && window.api.idePanel ? Object.keys(window.api.idePanel) : null,
})"""

if __name__ == "__main__":
    print(json.dumps(ev(EXPR, timeout=60), ensure_ascii=False, indent=1))
