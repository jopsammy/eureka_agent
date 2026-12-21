"""Engage Eureka (Madoka) mode in the offset-26 dev instance via CDP (read/drive own instance)."""
import asyncio
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
for p in (r"D:\eureka_agent\test_reports\f27\r9\probes", r"D:\eureka_agent\test_reports\f27\r9\t3t5\probes", HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import cdp_common as C  # noqa: E402

STATE_JS = r"""
(() => {
  const sw = document.querySelector('[data-madoka-switch="true"]');
  const tg = document.querySelector('[aria-label="Eureka 模式开关（Madoka 启闭）"]');
  const bodyText = document.body ? document.body.innerText.slice(0, 200) : null;
  return {
    switchState: sw ? sw.getAttribute('data-madoka-state') : null,
    switchPhase: sw ? sw.getAttribute('data-madoka-phase') : null,
    ariaChecked: tg ? tg.getAttribute('aria-checked') : null,
    bodyText,
    href: location.href,
    hash: location.hash,
  };
})()
"""

CLICK_JS = r"""
(() => {
  const tg = document.querySelector('[aria-label="Eureka 模式开关（Madoka 启闭）"]');
  if (!tg) return {clicked: false, reason: 'no-toggle'};
  tg.click();
  return {clicked: true};
})()
"""


async def main():
    out = {}
    async with C.Cdp() as cdp:
        out["before"] = await cdp.eval(STATE_JS)
        out["click"] = await cdp.eval(CLICK_JS)
        deadline = time.time() + 40
        last = None
        while time.time() < deadline:
            await asyncio.sleep(1.0)
            last = await cdp.eval(STATE_JS)
            if last.get("switchState") not in (None, "chatbox"):
                break
        out["after"] = last
        await asyncio.sleep(3.0)
        out["after3s"] = await cdp.eval(STATE_JS)
    target = os.path.join(HERE, "engage_state.json")
    with open(target, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print("wrote", target, "click=", out.get("click"), "state=", (out.get("after3s") or {}).get("switchState"))


if __name__ == "__main__":
    asyncio.run(main())
