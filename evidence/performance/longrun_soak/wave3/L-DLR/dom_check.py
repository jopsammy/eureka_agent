# -*- coding: utf-8 -*-
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import drive, cdp

EXPR = r"""(() => {
  const sw = document.querySelector('[data-madoka-switch]');
  return {
    href: location.href, hash: location.hash, ready: document.readyState,
    title: document.title,
    hasSwitch: !!sw,
    madoka: sw ? sw.getAttribute('data-madoka-state') : null,
    phase: sw ? sw.getAttribute('data-madoka-phase') : null,
    textareas: document.querySelectorAll('textarea').length,
    addBtn: [...document.querySelectorAll('button')].filter(b=>(b.innerText||'').trim()==='添加会话').length,
    bodyStart: (document.body ? document.body.innerText : '').slice(0,200),
  };
})()"""

print(json.dumps(cdp.page_target(), ensure_ascii=False)[:400])
print(json.dumps(drive.ev(EXPR), ensure_ascii=False, indent=2))
