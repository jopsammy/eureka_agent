# -*- coding: utf-8 -*-
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import drive  # noqa: E402

INSPECT = r"""() => {
  const desc = (el) => {
    const r = el.getBoundingClientRect();
    return {tag: el.tagName, cls: (typeof el.className==='string'?el.className:'').slice(0,70),
            ph: el.getAttribute('placeholder')||'', aria: el.getAttribute('aria-label')||'',
            text: (el.innerText||'').trim().slice(0,40),
            rect: [Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)],
            vis: r.width>2&&r.height>2};
  };
  const tas = [...document.querySelectorAll('textarea')].map(desc);
  const btns = [...document.querySelectorAll('button')].filter(b=>{const r=b.getBoundingClientRect();return r.width>2&&r.height>2;}).map(desc);
  const overlays = [...document.querySelectorAll('[class*=modal],[class*=Modal],[class*=overlay],[class*=Overlay],[class*=mask],[class*=Mask],[role=dialog]')]
    .map(desc).filter(o=>o.vis);
  return {tas, btns, overlays, active: document.activeElement?document.activeElement.tagName:''};
}"""


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    # close any palette
    from cdp import call
    for _ in range(2):
        call("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Escape", "code": "Escape",
                                        "windowsVirtualKeyCode": 27, "nativeVirtualKeyCode": 27}, port=9673)
        call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Escape", "code": "Escape",
                                        "windowsVirtualKeyCode": 27, "nativeVirtualKeyCode": 27}, port=9673)
        time.sleep(0.2)
    print(json.dumps(drive.ev("(" + INSPECT + ")()"), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
