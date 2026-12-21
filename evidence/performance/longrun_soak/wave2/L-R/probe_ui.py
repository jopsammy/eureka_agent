# -*- coding: utf-8 -*-
"""Inspect Eureka renderer DOM to locate chat/agent controls."""
import json
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cdp  # noqa: E402

EXPR = r"""() => {
  const txt = (el) => (el.innerText || el.textContent || '').trim().replace(/\s+/g,' ').slice(0,60);
  const cls = (el) => (typeof el.className === 'string' ? el.className : '').slice(0,80);
  const cols = document.querySelectorAll('button,a,[role=button],textarea,input,[contenteditable],.ant-btn,.lucide');
  const seen = new Set(); const out = [];
  for (const el of cols) {
    const key = el.tagName + '|' + cls(el) + '|' + txt(el);
    if (seen.has(key)) continue; seen.add(key);
    const r = el.getBoundingClientRect();
    if (r.width < 2 || r.height < 2) continue;
    out.push({tag: el.tagName, cls: cls(el), text: txt(el),
              aria: el.getAttribute('aria-label') || el.getAttribute('title') || '',
              editable: el.isContentEditable, visible: r.width>2&&r.height>2});
    if (out.length >= 80) break;
  }
  return {
    url: location.href, hash: location.hash,
    title: document.title,
    timeOrigin: performance.timeOrigin,
    nodeCount: document.getElementsByTagName('*').length,
    textSample: (document.body ? document.body.innerText : '').slice(0, 1200),
    controls: out,
    counts: {
      'aside': document.querySelectorAll('aside').length,
      'nav': document.querySelectorAll('nav').length,
      'textarea': document.querySelectorAll('textarea').length,
      'contenteditable': document.querySelectorAll('[contenteditable]').length,
      'msgLike': document.querySelectorAll('[class*=message],[class*=Message]').length,
      'agentLike': document.querySelectorAll('[class*=agent],[class*=Agent]').length,
    }
  };
}"""


def main():
    print(json.dumps(cdp.evaluate("(" + EXPR + ")()"), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    main()
