# -*- coding: utf-8 -*-
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import drive  # noqa: E402
from cdp import call  # noqa: E402


def dismiss():
    for _ in range(2):
        call("Input.dispatchKeyEvent", {"type": "keyDown", "key": "Escape", "code": "Escape",
                                        "windowsVirtualKeyCode": 27, "nativeVirtualKeyCode": 27})
        call("Input.dispatchKeyEvent", {"type": "keyUp", "key": "Escape", "code": "Escape",
                                        "windowsVirtualKeyCode": 27, "nativeVirtualKeyCode": 27})
        time.sleep(0.2)


EXPR = r"""() => {
  const cnt = document.querySelectorAll('.icon-ic_send').length;
  const icons = [...document.querySelectorAll('.icon-ic_send')].map(el=>{
    const b = el.closest('button'); const r0=(b||el).getBoundingClientRect();
    return {tag:el.tagName, btn: !!b, rect:[Math.round(r0.x),Math.round(r0.y),Math.round(r0.width),Math.round(r0.height)],
            btnaria: b? (b.getAttribute('aria-label')||''):''};
  });
  const composer = [...document.querySelectorAll('button')].filter(b=>{const r=b.getBoundingClientRect();return r.y>480&&r.width>2;})
    .map(b=>{const r=b.getBoundingClientRect();return {aria:b.getAttribute('aria-label')||'', html:(b.innerHTML||'').slice(0,70), x:Math.round(r.x), y:Math.round(r.y)};});
  return {sendIconCount:cnt, sendIcons:icons, composer, body:(document.body.innerText||'').slice(-200)};
}"""


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    dismiss()
    print(json.dumps(drive.ev("(" + EXPR + ")()"), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
