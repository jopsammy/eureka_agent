# -*- coding: utf-8 -*-
"""Read-only onboarding/localStorage inspection for offset 47 (no product oracle)."""
import asyncio
import json
import os
import sys

ROOT = r"D:\eureka_agent"
TR = os.path.join(ROOT, "test_reports")
for p in (ROOT, TR, os.path.join(TR, "f16_live", "pw_probe")):
    if p not in sys.path:
        sys.path.insert(0, p)

import pw_lib

pw_lib.ENDPOINT = "http://127.0.0.1:9380"

JS = r"""(() => {
  const keys = {};
  for (let i = 0; i < localStorage.length; i++) {
    const k = localStorage.key(i);
    const v = localStorage.getItem(k);
    keys[k] = (v || '').slice(0, 80);
  }
  const btns = Array.from(document.querySelectorAll('button,[role="button"],a'))
    .map(e => (e.textContent || '').replace(/\s+/g, ' ').trim())
    .filter(t => t && t.length < 40);
  return {
    hash: location.hash,
    onb: localStorage.getItem('onboarding-completed'),
    keys: keys,
    textareas: document.querySelectorAll('textarea').length,
    buttons: Array.from(new Set(btns)).slice(0, 60),
    bodyText: (document.body.innerText || '').replace(/\s+/g, ' ').slice(0, 600),
  };
})()"""


async def main():
    async with pw_lib.pw_connect(do_prewarm=False) as w:
        out = await pw_lib.ev(w.page, JS)
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    asyncio.run(main())
