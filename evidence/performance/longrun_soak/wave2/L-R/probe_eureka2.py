# -*- coding: utf-8 -*-
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import drive  # noqa: E402
from cdp import call  # noqa: E402


def state():
    return drive.ev("(" + r"""() => {
      const sw = document.querySelector('[data-madoka-switch]');
      const rs = sw ? sw.querySelector('[role=switch]') : null;
      const r = (rs||sw||document.body).getBoundingClientRect();
      return {
        state: sw?sw.getAttribute('data-madoka-state'):null,
        phase: sw?sw.getAttribute('data-madoka-phase'):null,
        ariaDisabled: rs?rs.getAttribute('aria-disabled'):null,
        tabindex: rs?rs.getAttribute('tabindex'):null,
        rect: [Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)],
        hash: location.hash,
        bodyTail: (document.body?document.body.innerText:'').slice(-200),
      };
    }""" + ")()")


def mouse_click(x, y):
    call("Input.dispatchMouseEvent", {"type": "mousePressed", "x": x, "y": y, "button": "left", "clickCount": 1}, port=9673)
    call("Input.dispatchMouseEvent", {"type": "mouseReleased", "x": x, "y": y, "button": "left", "clickCount": 1}, port=9673)


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    st = state()
    print("BEFORE", json.dumps(st, ensure_ascii=False))
    x, y, w, h = st["rect"]
    cx, cy = x + max(1, w // 2), y + max(1, h // 2)
    print("click at", cx, cy)
    mouse_click(cx, cy)
    for i in range(25):
        time.sleep(1.0)
        s = state()
        print(i, "state", s.get("state"), "phase", s.get("phase"), "hash", s.get("hash"))
        if s.get("state") == "eureka" and s.get("phase") in (None, "idle"):
            break
    print("END", json.dumps(state(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
