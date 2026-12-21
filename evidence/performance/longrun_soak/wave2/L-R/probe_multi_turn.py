# -*- coding: utf-8 -*-
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import drive  # noqa: E402

ST = r"""() => {
  const body = document.body ? document.body.innerText : '';
  return {nodes: document.getElementsByTagName('*').length,
          msgLike: document.querySelectorAll('[class*=message],[class*=Message],[class*=bubble],[class*=Bubble]').length,
          acks: (body.match(/SOAK-ACK/g)||[]).length,
          bodyLen: body.length};
}"""


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    for i in range(n):
        before = drive.ev("(" + ST + ")()")
        drive.set_input("eureka soak turn %d please acknowledge" % (i + 2))
        time.sleep(0.3)
        snd = drive.click_send()
        ok = False
        t0 = time.time()
        for k in range(15):
            time.sleep(1.0)
            s = drive.ev("(" + ST + ")()")
            if s.get("acks", 0) > before.get("acks", 0):
                ok = True
                break
        s = drive.ev("(" + ST + ")()")
        print("turn", i + 2, "send", snd, "live_ack", ok, "dt", round(time.time() - t0, 1),
              "acks", s.get("acks"), "nodes", s.get("nodes"), "msgLike", s.get("msgLike"))


if __name__ == "__main__":
    main()
