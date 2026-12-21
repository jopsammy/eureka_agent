# -*- coding: utf-8 -*-
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import drive  # noqa: E402
from cdp import call  # noqa: E402


def st():
    return drive.ev("(" + r"""() => {
      const body = document.body ? document.body.innerText : '';
      const sw = document.querySelector('[data-madoka-switch]');
      return {
        hash: location.hash,
        madoka: sw?sw.getAttribute('data-madoka-state'):null,
        phase: sw?sw.getAttribute('data-madoka-phase'):null,
        ready: document.readyState,
        nodes: document.getElementsByTagName('*').length,
        hasAck: body.includes('SOAK-ACK'),
        bodyLen: body.length,
        tail: body.slice(-300),
      };
    }""" + ")()")


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    print("before", json.dumps(st(), ensure_ascii=False))
    t0 = time.time()
    print("reload", call("Page.reload", {"ignoreCache": False}, port=9673, timeout=10).get("_error"))
    for i in range(45):
        time.sleep(1.0)
        s = st()
        if i % 3 == 0 or s.get("hasAck"):
            print(i, "ready", s.get("ready"), "madoka", s.get("madoka"), "hash", s.get("hash"),
                  "ack", s.get("hasAck"), "nodes", s.get("nodes"), "bodyLen", s.get("bodyLen"))
        if s.get("ready") == "complete" and s.get("hasAck"):
            break
    print("after", json.dumps(st(), ensure_ascii=False, indent=2))
    print("reload_elapsed_s", round(time.time() - t0, 1))


if __name__ == "__main__":
    main()
